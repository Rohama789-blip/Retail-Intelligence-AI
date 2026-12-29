
"""Five agents on a LangGraph with shared state and conditional routing."""

import os
import re
import time
from typing import TypedDict

from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END

import core
import rag

load_dotenv()


class State(TypedDict):
    question: str
    plan: list
    results: dict
    sources: list
    log: list
    answer: str


def llm(prompt):
    key = os.getenv("GEMINI_API_KEY")

    if not key:
        return None, "no GEMINI_API_KEY"

    try:
        from google import genai

        client = genai.Client(api_key=key)

        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            contents=prompt
        )

        return response.text, None

    except Exception as e:
        return None, f"Gemini error: {type(e).__name__}: {str(e)[:400]}"


def route(q):
    q = q.lower()
    has = lambda p: re.search(p, q)

    if has("recommend|improve|investigat"):
        return [
            "classification",
            "analyst",
            "knowledge",
            "recommendation"
        ]

    plan = []

    if has("revenue|sales|sold|month|discount|top|categor|city|cities|order trend"):
        plan.append("analyst")

    if has("complain|review|feedback|defect rate|most defect"):
        plan.append("classification")

    if has("polic|refund|return|warrant|replace|deliver|billing|missing|can a customer"):
        plan.append("knowledge")

    return plan or ["knowledge"]


def analyst(s):
    o, *_ = core.load()

    return {
        "kpis": core.kpis(o),
        "products": core.by(o, "product_name").to_dict("records"),
        "cities": core.by(o, "city").to_dict("records"),
        "categories": core.by(o, "category").to_dict("records"),
        "monthly": (
            core.sales(o)
            .groupby("month")
            .net.sum()
            .round()
            .to_dict()
        )
    }


def classification(s):
    _, r, p, _ = core.load()

    return {
        "label_counts": r.label.value_counts().to_dict(),
        "defects_by_product": core.defects(r, p).to_dict("records")
    }


def knowledge(s):
    q = s["question"]

    if "recommendation" in s["plan"]:
        q = (
            "defective product warranty replacement repair, "
            "delayed delivery courier, missing items, refund"
        )

    hits, mode = rag.search(q, k=6)

    s["sources"].extend(hits)

    return {
        "retrieval": mode,
        "passages": [
            f"[{h['source']}#{h['chunk']}] {h['text']}"
            for h in hits
        ]
    }


def recommendation(s):
    res = s["results"]
    recs = []

    bad = [
        d for d in res["classification"]["defects_by_product"]
        if d["investigate"]
    ][:3]

    recs += [
        (
            f"Investigate {d['product_name']}: "
            f"{d['defects']} defect complaints in "
            f"{d['reviews']} reviews ({d['defect_rate']}%)."
        )
        for d in bad
    ]

    n = res["classification"]["label_counts"]

    for label, action, doc in [
        (
            "Delivery",
            "Escalate delayed orders to the courier team and track delays",
            "Delivery_Policy.txt"
        ),
        (
            "Order Fulfillment",
            "Add a packing check for items and accessories",
            "Order_Fulfillment.txt"
        ),
        (
            "Billing",
            "Audit duplicate charges, fees and pending refunds",
            "Billing_Policy.txt"
        )
    ]:
        recs.append(
            f"{action} ({n.get(label, 0)} {label} complaints; see {doc})."
        )

    return {"recommendations": recs}


AGENTS = {
    "analyst": analyst,
    "classification": classification,
    "knowledge": knowledge,
    "recommendation": recommendation
}


def node(name):
    def run(s):
        t = time.time()

        try:
            out = AGENTS[name](s)
            status = "ok"

        except Exception as e:
            out = {"error": str(e)}
            status = "failed"

        return {
            "results": {
                **s["results"],
                name: out
            },
            "sources": s["sources"],
            "log": s["log"] + [
                {
                    "agent": name,
                    "status": status,
                    "seconds": round(time.time() - t, 2)
                }
            ]
        }

    return run


def manager(s):
    plan = route(s["question"])

    return {
        "plan": plan,
        "log": [
            {
                "agent": "manager",
                "status": "ok",
                "task": "delegate to " + ", ".join(plan)
            }
        ]
    }


def next_step(s):
    done = s["results"]

    return next(
        (a for a in s["plan"] if a not in done),
        "synthesize"
    )


def fallback(s):
    res = s["results"]
    out = []
    q = s["question"].lower()

    if (
        "recommendation" in res
        and "recommendations" in res["recommendation"]
    ):
        out += res["recommendation"]["recommendations"]

    else:
        if "analyst" in res and "products" in res["analyst"]:
            top = res["analyst"]["products"][0]
            k = res["analyst"]["kpis"]

            if re.search("city|cities", q):
                c = res["analyst"]["cities"][0]
                out.append(
                    f"Top city by net revenue: {c['city']} "
                    f"(PKR {c['net']:,.0f})."
                )

            if "month" in q:
                out.append(
                    "Monthly net revenue (PKR): "
                    + ", ".join(
                        f"{m}: {v:,.0f}"
                        for m, v in res["analyst"]["monthly"].items()
                    )
                )

            out.append(
                f"Top product by net revenue: {top['product_name']} "
                f"(PKR {top['net']:,.0f}). "
                f"Total net revenue: PKR {k['net_revenue']:,.0f}."
            )

        if (
            "classification" in res
            and "defects_by_product" in res["classification"]
        ):
            d = res["classification"]["defects_by_product"]
            m = max(d, key=lambda x: x["defects"])
            h = d[0]

            out.append(
                "Reviews by category: "
                + ", ".join(
                    f"{a}: {b}"
                    for a, b in res["classification"]["label_counts"].items()
                )
            )

            out.append(
                f"Most defect complaints: {m['product_name']} "
                f"({m['defects']}). "
                f"Highest defect rate: {h['product_name']} "
                f"({h['defect_rate']}%)."
            )

    if "knowledge" in res:
        out += (
            res["knowledge"].get("passages", [])[:4]
            or ["The company documents do not support an answer."]
        )

    return "\n\n".join(out)


def synthesize(s):
    text, err = llm(
        "Answer the business question using ONLY the agent results below. "
        "Cite policy passages as [file#chunk]. "
        "If they do not support an answer, say so. "
        "Never invent facts.\n"
        f"Question: {s['question']}\n"
        f"Results: {s['results']}"
    )

    if not text:
        text = (
            f"Basic answer without Gemini ({err}):\n\n"
            + fallback(s)
        )

    return {
        "answer": text,
        "log": s["log"] + [
            {
                "agent": "manager",
                "status": "ok",
                "task": "synthesize final answer"
            }
        ]
    }


g = StateGraph(State)

g.add_node("manager", manager)
g.add_node("synthesize", synthesize)

for n in AGENTS:
    g.add_node(n, node(n))

g.add_edge(START, "manager")
g.add_edge("synthesize", END)

for n in ["manager", *AGENTS]:
    g.add_conditional_edges(
        n,
        next_step,
        [*AGENTS, "synthesize"]
    )

graph = g.compile()


def ask(q, on_step=None):
    state = {
        "question": q,
        "plan": [],
        "results": {},
        "sources": [],
        "log": [],
        "answer": ""
    }

    seen = 0

    for state in graph.stream(state, stream_mode="values"):
        for entry in state["log"][seen:]:
            if on_step:
                on_step(entry)

        seen = len(state["log"])

    return state
