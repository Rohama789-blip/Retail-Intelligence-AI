"""Classifier built only from examples.csv, compared with the hand-checked labels."""
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import core

ex = pd.read_csv(core.ROOT / "data" / "examples.csv")
vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
X = vec.fit_transform(ex.review_text)

def predict(texts):
    """Nearest labelled example. Returns (label, similarity) pairs."""
    sim = cosine_similarity(vec.transform(texts), X)
    return [(ex.label[row.argmax()] if row.max() > 0 else "Unclassified", round(float(row.max()), 2)) for row in sim]

def validate():
    r = core.load()[1][["review_id", "review_text", "label"]].copy()
    r[["example_label", "similarity"]] = pd.DataFrame(predict(r.review_text), index=r.index)
    r["agrees"] = r.label == r.example_label
    return r

if __name__ == "__main__":
    v = validate(); u = v.drop_duplicates("review_text")
    v.to_csv(core.ROOT / "processed" / "validation.csv", index=False)
    print(f"reviews {v.agrees.mean():.1%} ({v.agrees.sum()}/{len(v)}), distinct {u.agrees.sum()}/{len(u)}")
    print(u[~u.agrees][["review_text", "label", "example_label", "similarity"]].to_string(index=False))
