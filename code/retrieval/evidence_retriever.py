from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@lru_cache(maxsize=128)
def index(texts):
    vectorizer = TfidfVectorizer(stop_words="english", sublinear_tf=True)
    return vectorizer, vectorizer.fit_transform(texts)


class EvidenceRetriever:
    def __init__(self, loader):
        self.data = loader

    def retrieve(self, message, query, top_k=3):
        candidates = [r for r in self.data.previous(message) if r["message_text"].strip()]
        if not query.strip() or not candidates:
            return []
        try:
            vectorizer, matrix = index(tuple(r["message_text"] for r in candidates))
        except ValueError:  # Empty vocabulary after stop-word filtering
            return []
        scores = cosine_similarity(vectorizer.transform([query]), matrix)[0]
        results = []
        for i in scores.argsort(kind="stable")[::-1]:
            if scores[i] < 0.08 or len(results) >= top_k:
                break
            row = candidates[i]
            results.append(
                {
                    "message_id": row["message_id"],
                    "text": row["message_text"][:400],
                    "similarity": round(float(scores[i]), 3),
                    "opened": bool(row["message_opened"]),
                    "replied": bool(row["message_replied"]),
                    "dismissed": bool(row["notification_dismissed"]),
                    "reported": bool(row["message_reported"]),
                }
            )
        return results
