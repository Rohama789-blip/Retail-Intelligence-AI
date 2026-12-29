import core, agents

def test_cleaning_and_labels():
    o, r, p, rep = core.load()
    assert rep["duplicates_removed"] == 15 and o.order_id.is_unique and len(r) == 1200
    assert set(r.label) == set(core.LABELS) and (o.net <= o.gross).all()

def test_routing_and_graph():
    assert agents.route("What is the company's refund policy?") == ["knowledge"]
    s = agents.ask("Analyze customer complaints and recommend improvements based on company policies.")
    assert [x["agent"] for x in s["log"]][1:-1] == ["classification", "analyst", "knowledge", "recommendation"]
    assert s["sources"] and all(x["status"] == "ok" for x in s["log"])
