"""Small retrieval layer: TF-IDF over a curated set of strategy cards.

For 16 short cards, TF-IDF is fast, free and explainable. Embeddings become
worthwhile once the collection is larger or users phrase things very differently.
"""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

CARDS = json.loads((Path(__file__).parent / "knowledge.json").read_text())


class Retriever:
    def __init__(self, cards=CARDS):
        self.cards = cards
        self.vec = TfidfVectorizer(sublinear_tf=True, analyzer="char_wb", ngram_range=(3, 5))
        self.m = self.vec.fit_transform([f"{c['title']} {c['tags']} {c['tags']} {c['text']}" for c in cards])

    def search(self, query, k=3):
        s = linear_kernel(self.vec.transform([query]), self.m)[0]
        return [{**self.cards[i], "score": round(float(s[i]), 3)} for i in s.argsort()[::-1][:k] if s[i] > 0]
