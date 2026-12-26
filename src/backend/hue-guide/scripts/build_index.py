"""Chunk the downloaded articles and embed them for retrieval.

    uv run python scripts/build_index.py      # -> data/index/kb.npz
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "index" / "kb.npz"
MODEL = "text-embedding-3-small"
CHUNK = 1100   # characters, about 250-350 tokens of Vietnamese
OVERLAP = 150


def chunks(text: str) -> list[str]:
    """Paragraph-aware chunks; the section heading is kept at the top of each chunk."""
    out, buf, heading = [], "", ""
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        m = re.match(r"^=+\s*(.+?)\s*=+$", para)
        if m:
            heading = m.group(1)
            continue
        while len(para) > CHUNK:  # very long paragraph: cut at a sentence end
            cut = para.rfind(". ", 0, CHUNK)
            cut = cut + 1 if cut > CHUNK // 2 else CHUNK
            out.append(f"[{heading}] {para[:cut]}".strip() if heading else para[:cut])
            para = para[max(cut - OVERLAP, 0):]
        if len(buf) + len(para) > CHUNK and buf:
            out.append(buf)
            buf = buf[-OVERLAP:] + " " if len(buf) > OVERLAP else ""
        buf += (f"[{heading}] " if heading and not buf else "") + para + "\n"
    if buf.strip():
        out.append(buf)
    return [c.strip() for c in out if len(c.strip()) > 80]


def main() -> None:
    load_dotenv(ROOT / ".env")
    sources = {(s["slug"], s["lang"]): s for s in json.loads((RAW / "sources.json").read_text(encoding="utf-8"))}
    rows = []
    for (slug, lang), src in sorted(sources.items()):
        body = (RAW / lang / f"{slug}.txt").read_text(encoding="utf-8").split("\n", 2)[-1]
        for c in chunks(body):
            rows.append({"text": f"{src['title']}: {c}", "slug": slug, "lang": lang,
                         "title": src["title"], "url": src["url"]})
    print(f"{len(rows)} chunks from {len(sources)} articles", file=sys.stderr)

    client = OpenAI()
    embs = []
    for i in range(0, len(rows), 128):
        r = client.embeddings.create(model=MODEL, input=[x["text"] for x in rows[i:i + 128]])
        embs.extend(d.embedding for d in r.data)
    emb = np.asarray(embs, dtype=np.float32)
    emb /= np.linalg.norm(emb, axis=1, keepdims=True)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, emb=emb, model=MODEL,
                        **{k: np.asarray([x[k] for x in rows]) for k in ("text", "slug", "lang", "title", "url")})
    print(f"wrote {OUT.relative_to(ROOT)} {emb.shape}", file=sys.stderr)


if __name__ == "__main__":
    main()
