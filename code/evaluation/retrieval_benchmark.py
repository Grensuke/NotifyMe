"""Compare per-conversation TF-IDF with latent semantic analysis on past messages."""

import csv
import json
import sys
from pathlib import Path

from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_loader import ROOT, DataLoader
from retrieval.evidence_retriever import index


def compare():
    data = DataLoader()
    examples = ROOT / "benchmarks" / "retrieval.csv"
    with examples.open(encoding="utf-8") as handle:
        cases = list(csv.DictReader(handle))
    corpus = [
        r["message_text"]
        for rows in data.history.values()
        for r in rows
        if r["created_at"] < "2026-08-01" and r["message_text"]
    ]
    terms = TfidfVectorizer(stop_words="english", sublinear_tf=True)
    latent = TruncatedSVD(n_components=48, random_state=42)
    latent.fit(terms.fit_transform(corpus))
    results = {key: [] for key in ["tfidf", "lsa", "hybrid"]}
    for case in cases:
        rows = data.previous({**case, "created_at": "2026-08-01", "conversation_type": "group"})
        texts = tuple(r["message_text"] for r in rows if r["message_text"])
        truth = [case["relevant_pattern"].lower() in t.lower() for t in texts]
        if not any(truth) or all(truth):
            raise ValueError("Each query needs relevant and distractor candidates")
        vectorizer, matrix = index(texts)
        lexical = cosine_similarity(vectorizer.transform([case["query"]]), matrix)[0]
        vectors = latent.transform(terms.transform([case["query"], *texts]))
        semantic = cosine_similarity(vectors[:1], vectors[1:])[0]
        for method, scores in [
            ("tfidf", lexical),
            ("lsa", semantic),
            ("hybrid", (lexical + semantic) / 2),
        ]:
            best = scores.argsort(kind="stable")[-1]
            results[method].append(bool(scores[best] >= 0.08 and truth[best]))
    return {"queries": len(cases), "top1_hits": {k: sum(v) for k, v in results.items()}}


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        print(json.dumps(compare(), indent=2))
