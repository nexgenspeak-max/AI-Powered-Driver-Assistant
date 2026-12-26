"""Download one freely licensed Wikimedia Commons photo per tour stop.

    python3 scripts/fetch_photos.py     # -> data/photos/<tour>/<stop>.jpg + data/photos/credits.json

Files were picked by hand from Category:Tomb of Emperor Tự Đức / Khải Định (free-text search
returned unrelated places). The licence of each file is checked at download time; only CC BY,
CC BY-SA, CC0 and public-domain files are kept, with author and licence recorded for credits.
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
OUT = ROOT / "data" / "photos"
UA = "hue-guide-research/0.1 (educational project)"
API = "https://commons.wikimedia.org/w/api.php"
FREE = re.compile(r"^(CC BY(-SA)? [0-9.]+|CC0|Public domain|PD)", re.IGNORECASE)

FILES: dict[str, dict[str, str]] = {
    "lang_tu_duc": {
        "vu_khiem_mon": "File:TuDuc LakePavilion.JPG",
        "ho_luu_khiem": "File:Xung Khiêm Tạ (Lăng Tự Đức) 2.JPG",
        "chay_voi": "File:Annam - Hué - Arc de Triomphe au Tombeau de Tu-Duc (Règne 1847 à 1883).jpg",
        "dien_hoa_khiem": "File:Điện Lương Khiêm (Lăng Tự Đức).JPG",
        "minh_khiem_duong": "File:Nhà hát Minh Khiêm (Lăng Tự Đức).JPG",
        "bi_dinh": "File:Hue - Tomb of Emperor Tu Duc - 004.jpg",
        "buu_thanh": "File:Grave tu duc.jpg",
        "khiem_tho": "File:Temple de Kien Phuc.jpg",
    },
    "lang_khai_dinh": {
        "chan_nui_chau_chu": "File:Huế (2024) - Mausoleum of Emperor Khải Định - exterior - img 01.jpg",
        "lich_su": "File:Huế (2024) - Mausoleum of Emperor Khải Định - exterior - img 03.jpg",
        "bac_cap_rong": "File:Dragon (Tombeau de Khai Dinh) (4378237815).jpg",
        "bai_dinh_bi_dinh": "File:Stone statues at the tombs of emperor Khải Định 01.jpg",
        "cung_thien_dinh": "File:Điện Khải Thành (Lăng Khải Định).JPG",
        "tuong_dong": "File:Tượng vua Khải Định ở cung Thiên Định (Ứng Lăng).JPG",
    },
}


def get(params: dict) -> dict:
    q = urllib.parse.urlencode({"format": "json", "formatversion": "2", **params})
    for attempt in range(5):
        try:
            req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(10 * (attempt + 1))
    raise RuntimeError("rate limited")


def plain(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def main() -> None:
    titles = [t for stops in FILES.values() for t in stops.values()]
    d = get({"action": "query", "titles": "|".join(titles), "prop": "imageinfo",
             "iiprop": "url|extmetadata|size", "iiurlwidth": "1280"})
    norm = {n["from"]: n["to"] for n in d["query"].get("normalized", [])}
    info = {p["title"]: (p.get("imageinfo") or [{}])[0] for p in d["query"]["pages"]}
    credits = []
    for tour, stops in FILES.items():
        (OUT / tour).mkdir(parents=True, exist_ok=True)
        for stop, title in stops.items():
            ii = info.get(norm.get(title, title), {})
            meta = ii.get("extmetadata", {})
            lic = plain(meta.get("LicenseShortName", {}).get("value", ""))
            if not ii or not FREE.match(lic):
                print(f"  - {tour}/{stop}: {title} skipped (licence {lic or 'unknown'})")
                continue
            req = urllib.request.Request(ii.get("thumburl") or ii["url"], headers={"User-Agent": UA})
            for attempt in range(4):
                try:
                    with urllib.request.urlopen(req, timeout=60) as r:
                        (OUT / tour / f"{stop}.jpg").write_bytes(r.read())
                    break
                except urllib.error.HTTPError as e:
                    if e.code != 429:
                        raise
                    time.sleep(10 * (attempt + 1))
            author = plain(meta.get("Artist", {}).get("value", ""))[:120] or "unknown"
            credits.append({"tour": tour, "stop": stop, "file": f"{tour}/{stop}.jpg", "title": title,
                            "author": author, "license": lic, "url": ii.get("descriptionurl", "")})
            print(f"  ✓ {tour}/{stop}: {title[5:60]} ({lic}, {author[:40]})")
            time.sleep(2)
    (OUT / "credits.json").write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(credits)} photos")


if __name__ == "__main__":
    main()
