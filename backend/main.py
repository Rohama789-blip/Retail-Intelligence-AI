import json
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import core, rag, agents

app = FastAPI(title="Retail Intelligence AI")
rows = lambda df: json.loads(df.to_json(orient="records", date_format="iso"))

@app.get("/api/dashboard")
def dashboard(start: str = "", end: str = "", category: str = "", city: str = ""):
    o, r, products, report = core.load()
    f = o
    if start: f = f[f.order_date >= start]
    if end: f = f[f.order_date <= end]
    if category: f = f[f.category == category]
    if city: f = f[f.city == city]
    c = core.sales(f)
    out = {"report": report, "empty": c.empty, "options": {"category": sorted(o.category.unique()), "city": sorted(o.city.unique()), "start": str(o.order_date.min().date()), "end": str(o.order_date.max().date())},
           "reviews": len(r), "labels": r.label.value_counts().to_dict(),
           "defects": rows(core.defects(r, products).merge(core.by(o, "product_name"), on="product_name"))}
    if not c.empty:
        out.update(kpis=core.kpis(f), monthly=rows(c.groupby("month", as_index=False)[["gross", "net"]].sum()),
                   products=rows(core.by(f, "product_name")), categories=rows(core.by(f, "category")), cities=rows(core.by(f, "city")),
                   status=rows(f.groupby(["month", "status"], as_index=False).size()),
                   discount=rows(c.groupby("discount_pct", as_index=False).units.mean()))
    return out

@app.get("/api/reviews")
def reviews():
    return rows(core.load()[1][["review_id", "order_id", "product_name", "review_text", "label", "confidence"]])

@app.get("/api/reviews.csv")
def reviews_csv():
    return Response(core.load()[1].to_csv(index=False), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=classified_reviews.csv"})

@app.get("/api/documents")
def documents():
    return [{"name": p.name, "words": len(p.read_text().split())} for p in sorted((core.ROOT / "knowledge_base").glob("*.txt"))]

@app.post("/api/refresh")
def refresh():
    try: return {"message": f"Indexed {rag.refresh()} passages."}
    except Exception as e: return {"message": f"Indexing failed: {type(e).__name__}. Check the installation and internet connection."}

@app.get("/api/search")
def search(q: str, source: str = ""):
    hits, mode = rag.search(q, source=source or None)
    answer, error = agents.llm(f"Answer only from these passages, citing [file]. If unsupported, say so.\nQuestion: {q}\nPassages: {hits}") if hits else (None, None)
    return {"hits": hits, "mode": mode, "answer": answer, "error": error}

class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=500)

@app.post("/api/ask")
def ask(body: Ask):
    def stream():
        state = {"question": body.question, "plan": [], "results": {}, "sources": [], "log": [], "answer": ""}
        seen = 0
        try:
            for state in agents.graph.stream(state, stream_mode="values"):
                for entry in state["log"][seen:]: yield json.dumps({"step": entry}) + "\n"
                seen = len(state["log"])
            yield json.dumps({"done": state}, default=str) + "\n"
        except Exception as e:
            yield json.dumps({"error": type(e).__name__}) + "\n"
    return StreamingResponse(stream(), media_type="application/x-ndjson")

app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "frontend", html=True))
