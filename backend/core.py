"""Cleaning, analytics, classification, charts."""
from functools import lru_cache
from pathlib import Path
import pandas as pd, numpy as np, plotly.express as px

ROOT = Path(__file__).parent
# All 25 distinct review texts in the dataset, mapped by hand. New wording falls back to keywords.
LABELS = {
 "Delivery": ["Tracking stopped updating.", "The parcel arrived at the wrong address.", "My order arrived three days late.", "Delivery was postponed twice.", "The courier never contacted me."],
 "Product Defect": ["The casing cracked during normal use.", "The product keeps switching off.", "The power button is broken.", "It overheats within minutes.", "The product stopped working after two days."],
 "Billing": ["I was charged an additional fee.", "My refund is still pending.", "The invoice amount is incorrect.", "I was charged twice.", "My discount was not applied."],
 "Order Fulfillment": ["Part of my order was missing.", "The box was empty.", "I received a different colour.", "I received the wrong product.", "An accessory was missing."],
 "Positive Feedback": ["Everything works perfectly.", "Great value for money.", "Excellent product quality.", "I am very satisfied with my purchase.", "I would definitely purchase again."]}
EXACT = {t: c for c, ts in LABELS.items() for t in ts}
KEYS = {"Billing": "charge refund invoice payment discount", "Order Fulfillment": "missing empty wrong received", "Delivery": "deliver courier late tracking parcel", "Product Defect": "broken crack overheat stopped defect", "Positive Feedback": "great excellent satisfied perfect"}

def classify(text):
    if text.strip() in EXACT: return EXACT[text.strip()], 1.0, "verified template"
    from validation import predict  # unseen wording: nearest labelled example first
    label, score = predict([text])[0]
    if score >= 0.3: return label, score, "examples.csv match"
    hits = {c: sum(w in text.lower() for w in k.split()) for c, k in KEYS.items()}
    best = max(hits, key=hits.get); total = sum(hits.values())
    return (best, round(0.8 * hits[best] / total, 2), "keyword") if total else ("Unclassified", 0.0, "needs review")

@lru_cache
def load():
    d = ROOT / "data"
    raw, products, reviews = [pd.read_csv(d / f"{n}.csv") for n in ("orders", "products", "reviews")]
    o = raw.drop_duplicates().copy()
    o["order_date"] = pd.to_datetime(o.order_date, errors="coerce")
    ok = o.order_date.notna() & (o.units > 0) & o.discount_pct.between(0, 100) & o.product_id.isin(products.product_id) & ~o.order_id.duplicated(keep=False)
    report = {"raw_orders": len(raw), "duplicates_removed": len(raw) - len(o), "invalid_removed": int((~ok).sum())}
    o = o[ok].merge(products, on="product_id", validate="many_to_one")
    o["gross"] = o.units * o.price_pkr
    o["net"] = o.gross * (1 - o.discount_pct / 100)
    o["month"] = o.order_date.dt.strftime("%Y-%m")
    r = reviews.merge(o[["order_id", "product_id", "product_name", "category"]].rename(columns={"category": "product_category"}), on="order_id", how="left")
    r[["label", "confidence", "method"]] = pd.DataFrame([classify(t) for t in r.review_text], index=r.index)
    report["unmatched_reviews"] = int(r.product_id.isna().sum())
    return o, r, products, report

def sales(o):  # revenue counts Completed orders only
    return o[o.status == "Completed"]

def kpis(o):
    c = sales(o)
    return {"gross_revenue": float(c.gross.sum()), "net_revenue": float(c.net.sum()), "orders": len(o), "completed_orders": len(c), "units_sold": int(c.units.sum()), "avg_discount_pct": float(c.discount_pct.mean())}

def by(o, col):
    return sales(o).groupby(col, as_index=False)[["units", "gross", "net"]].sum().sort_values("net", ascending=False)

def defects(r, products):
    g = r.groupby("product_name").agg(reviews=("review_id", "size"), defects=("label", lambda s: (s == "Product Defect").sum()))
    g = g.reindex(products.product_name, fill_value=0)
    g["defect_rate"] = np.where(g.reviews > 0, g.defects / g.reviews.replace(0, 1) * 100, 0).round(2)
    g["investigate"] = g.defect_rate > (r.label == "Product Defect").mean() * 100
    return g.sort_values(["defect_rate", "defects"], ascending=False).reset_index()

def charts(o, r, products):
    d = defects(r, products); c = sales(o)
    return {
     "monthly": px.line(c.groupby("month", as_index=False).net.sum(), x="month", y="net", markers=True, title="Monthly net revenue (PKR)"),
     "top_products": px.bar(by(o, "product_name"), x="net", y="product_name", orientation="h", title="Net revenue by product"),
     "category": px.bar(by(o, "category"), x="category", y="net", title="Net revenue by category"),
     "reviews": px.pie(r, names="label", hole=.5, title="Review categories"),
     "defects": px.bar(d, x="product_name", y="defect_rate", color="investigate", title="Defect complaint rate (%)"),
     "patterns": px.imshow(pd.crosstab(r.product_name, r.label), text_auto=True, title="Feedback by product"),
     "discount": px.bar(c.groupby("discount_pct", as_index=False)[["units"]].mean(), x="discount_pct", y="units", title="Average units per order by discount %")}

if __name__ == "__main__":
    o, r, p, report = load(); out = ROOT / "processed"
    o.to_csv(out / "clean_orders.csv", index=False); r.to_csv(out / "classified_reviews.csv", index=False)
    for n, f in charts(o, r, p).items(): f.write_html(out / "charts" / f"{n}.html", include_plotlyjs="cdn")
    print(report, kpis(o), r.label.value_counts().to_dict(), defects(r, p).to_string(), by(o, "product_name").head(3).to_string(), sep="\n")
