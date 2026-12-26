"""Download the plain-text Wikipedia articles the guide's knowledge base is built from.

    python3 scripts/fetch_wiki.py          # writes data/raw/{vi,en}/<slug>.txt and data/raw/sources.json

Wikipedia text is CC BY-SA 4.0: sources.json keeps title, URL and revision for attribution.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw"
UA = "hue-guide-research/0.1 (educational project)"

# slug -> (Vietnamese title, English title or None)
ARTICLES: dict[str, tuple[str, str | None]] = {
    "nha_nguyen": ("Nhà Nguyễn", "Nguyễn dynasty"),
    "quan_the_di_tich_co_do_hue": ("Quần thể di tích Cố đô Huế", "Complex of Huế Monuments"),
    "kinh_thanh_hue": ("Kinh thành Huế", "Imperial City of Huế"),
    "hoang_thanh_hue": ("Hoàng thành Huế", None),
    "tu_cam_thanh_hue": ("Tử Cấm Thành Huế", None),
    "ngo_mon_hue": ("Ngọ Môn (Huế)", None),
    "dien_thai_hoa": ("Điện Thái Hòa (Huế)", None),
    "the_mieu": ("Thế Miếu", None),
    "cuu_dinh": ("Cửu Đỉnh", "Nine Dynastic Urns"),
    "hien_lam_cac": ("Hiển Lâm Các", None),
    "chua_thien_mu": ("Chùa Thiên Mụ", "Thiên Mụ Pagoda"),
    "dan_nam_giao_hue": ("Đàn Nam Giao Huế", None),
    "dien_hon_chen": ("Điện Hòn Chén", None),
    "song_huong": ("Sông Hương", "Perfume River"),
    "nha_nhac_cung_dinh_hue": ("Nhã nhạc cung đình Huế", "Nhã nhạc"),
    "lang_gia_long": ("Lăng Gia Long", "Tomb of Gia Long"),
    "lang_minh_mang": ("Lăng Minh Mạng", "Tomb of Minh Mạng"),
    "lang_thieu_tri": ("Lăng Thiệu Trị", None),
    "lang_tu_duc": ("Lăng Tự Đức", "Tomb of Tự Đức"),
    "lang_duc_duc": ("Lăng Dục Đức", None),
    "lang_dong_khanh": ("Lăng Đồng Khánh", None),
    "lang_khai_dinh": ("Lăng Khải Định", "Tomb of Khải Định"),
    # The 13 emperors (1802–1945)
    "gia_long": ("Gia Long", "Gia Long"),
    "minh_mang": ("Minh Mạng", "Minh Mạng"),
    "thieu_tri": ("Thiệu Trị", "Thiệu Trị"),
    "tu_duc": ("Tự Đức", "Tự Đức"),
    "duc_duc": ("Dục Đức", "Dục Đức"),
    "hiep_hoa": ("Hiệp Hòa", "Hiệp Hòa"),
    "kien_phuc": ("Kiến Phúc", "Kiến Phúc"),
    "ham_nghi": ("Hàm Nghi", "Hàm Nghi"),
    "dong_khanh": ("Đồng Khánh", "Đồng Khánh"),
    "thanh_thai": ("Thành Thái", "Thành Thái"),
    "duy_tan": ("Duy Tân", "Duy Tân"),
    "khai_dinh": ("Khải Định", "Khải Định"),
    "bao_dai": ("Bảo Đại", "Bảo Đại"),
}

DROP_SECTIONS = re.compile(
    r"^==+\s*(Xem thêm|Chú thích|Tham khảo|Liên kết ngoài|Ghi chú|Thư mục|Đọc thêm|"
    r"See also|References|Notes|External links|Further reading|Bibliography|Citations|Sources)\s*==+\s*$",
    re.MULTILINE,
)


def get(url: str) -> dict:
    """GET JSON with backoff on 429 (Wikipedia rate limit)."""
    for attempt in range(6):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 5:
                raise
            wait = int(e.headers.get("Retry-After") or 0) or 5 * 2**attempt
            time.sleep(min(wait, 60))
    raise RuntimeError("unreachable")


def search(lang: str, title: str) -> str | None:
    """Best search hit for a title that does not exist as written (must mention Huế)."""
    q = urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": "2",
                                "list": "search", "srsearch": f"{title} Huế", "srlimit": "5"})
    hits = get(f"https://{lang}.wikipedia.org/w/api.php?{q}")["query"]["search"]
    base = title.split(" (")[0].lower()
    for h in hits:
        if base in h["title"].lower():
            return h["title"]
    return None


def fetch(lang: str, title: str, retry_search: bool = True) -> dict | None:
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "formatversion": "2", "redirects": "1",
        "prop": "extracts|info|revisions", "explaintext": "1", "inprop": "url", "rvprop": "ids",
        "titles": title,
    })
    page = get(f"https://{lang}.wikipedia.org/w/api.php?{q}")["query"]["pages"][0]
    if page.get("missing") or len(page.get("extract") or "") < 500:  # missing or a stub/disambiguation
        alt = search(lang, title) if retry_search else None
        return fetch(lang, alt, retry_search=False) if alt and alt != title else None
    text = page["extract"]
    m = DROP_SECTIONS.search(text)
    if m:
        text = text[: m.start()]
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return {
        "title": page["title"], "url": page["fullurl"],
        "revision": page["revisions"][0]["revid"], "chars": len(text), "text": text,
    }


def main() -> None:
    src_file = OUT / "sources.json"
    sources = json.loads(src_file.read_text(encoding="utf-8")) if src_file.exists() else []
    have = {(s["slug"], s["lang"]) for s in sources if (OUT / s["lang"] / f"{s['slug']}.txt").exists()}
    sources = [s for s in sources if (s["slug"], s["lang"]) in have]
    for slug, (vi, en) in ARTICLES.items():
        for lang, title in (("vi", vi), ("en", en)):
            if not title or (slug, lang) in have:
                continue
            try:
                doc = fetch(lang, title)
            except Exception as e:  # noqa: BLE001 - network hiccup: report and keep going
                print(f"  ! {lang}:{title}: {e}")
                continue
            if not doc:
                print(f"  - {lang}:{title} not found")
                continue
            path = OUT / lang / f"{slug}.txt"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"# {doc['title']}\n\n{doc['text']}\n", encoding="utf-8")
            sources.append({"slug": slug, "lang": lang, "title": doc["title"], "url": doc["url"],
                            "revision": doc["revision"], "chars": doc["chars"],
                            "license": "CC BY-SA 4.0"})
            print(f"  ✓ {lang}:{doc['title']} ({doc['chars']} chars)")
            time.sleep(1.5)
    sources.sort(key=lambda s: (s["slug"], s["lang"]))
    src_file.write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(sources)} articles, {sum(s['chars'] for s in sources):,} chars")


if __name__ == "__main__":
    main()
