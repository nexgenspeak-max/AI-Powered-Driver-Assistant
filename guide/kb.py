"""Retrieval over the Wikipedia knowledge base (data/index/kb.npz, built by scripts/build_index.py)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from openai import AsyncOpenAI

INDEX = Path(__file__).resolve().parent.parent / "data" / "index" / "kb.npz"
# Chunks from the article about the tomb being visited win ties against general articles.
TOUR_BOOST = 0.04


@dataclass
class Hit:
    score: float
    text: str
    slug: str
    lang: str
    title: str
    url: str


class KnowledgeBase:
    def __init__(self, path: Path = INDEX):
        d = np.load(path, allow_pickle=False)
        self.emb = d["emb"]
        self.model = str(d["model"])
        self.cols = {k: d[k] for k in ("text", "slug", "lang", "title", "url")}
        self._client: AsyncOpenAI | None = None

    def __len__(self) -> int:
        return len(self.emb)

    async def embed(self, text: str) -> np.ndarray:
        self._client = self._client or AsyncOpenAI()
        r = await self._client.embeddings.create(model=self.model, input=[text])
        v = np.asarray(r.data[0].embedding, dtype=np.float32)
        return v / np.linalg.norm(v)

    def rank(self, qv: np.ndarray, k: int = 6, boost_slugs: set[str] | None = None) -> list[Hit]:
        scores = self.emb @ qv
        if boost_slugs:
            scores = scores + TOUR_BOOST * np.isin(self.cols["slug"], list(boost_slugs))
        top = np.argsort(-scores)[:k]
        return [Hit(float(scores[i]), *(str(self.cols[c][i]) for c in ("text", "slug", "lang", "title", "url")))
                for i in top]

    async def search(self, query: str, k: int = 6, boost_slugs: set[str] | None = None) -> list[Hit]:
        return self.rank(await self.embed(query), k, boost_slugs)


def format_hits(hits: list[Hit], limit_chars: int = 5000) -> str:
    out, n = [], 0
    for h in hits:
        block = f"[{h.title} ({h.lang})] {h.text}"
        if n + len(block) > limit_chars:
            break
        out.append(block)
        n += len(block)
    return "\n\n".join(out)
