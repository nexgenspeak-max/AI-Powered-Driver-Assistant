"""Walking routes between consecutive stops along the real paths inside each tomb (OpenStreetMap).

    python3 scripts/build_paths.py      # adds stops[i].path_from_prev = [[lng, lat], ...] to data/tour/*.json

The app draws these instead of straight lines, and the AI tourist walks along them when recording.
Ways used: footway, path, pedestrian, steps, service, track, living_street, residential, unclassified.
Map data © OpenStreetMap contributors (ODbL).
"""
from __future__ import annotations

import heapq
import itertools
import json
import math
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "hue-guide-research/0.1 (educational project)"
WALKABLE = "footway|path|pedestrian|steps|service|track|living_street|residential|unclassified|corridor"


def dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    """metres between (lng, lat) points (equirectangular is plenty at this scale)."""
    k = math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot((a[0] - b[0]) * k, a[1] - b[1]) * 111_320


def overpass(bbox: tuple[float, float, float, float]) -> dict:
    s, w, n, e = bbox
    q = f'[out:json][timeout:60];way["highway"~"^({WALKABLE})$"]({s},{w},{n},{e});out geom;'
    req = urllib.request.Request("https://overpass-api.de/api/interpreter",
                                 data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def graph(ways: list[dict]) -> tuple[dict, dict]:
    pos: dict[int, tuple[float, float]] = {}
    adj: dict[int, list[tuple[int, float]]] = {}
    for w in ways:
        nodes, geom = w.get("nodes", []), w.get("geometry", [])
        for nid, g in zip(nodes, geom, strict=False):
            pos[nid] = (g["lon"], g["lat"])
        for a, b in itertools.pairwise(nodes):
            d = dist(pos[a], pos[b])
            adj.setdefault(a, []).append((b, d))
            adj.setdefault(b, []).append((a, d))
    return pos, adj


def shortest(adj: dict, src: int, dst: int) -> list[int] | None:
    best, prev, heap = {src: 0.0}, {}, [(0.0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == dst:
            path = [u]
            while u in prev:
                u = prev[u]
                path.append(u)
            return path[::-1]
        if d > best.get(u, math.inf):
            continue
        for v, w in adj.get(u, []):
            nd = d + w
            if nd < best.get(v, math.inf):
                best[v], prev[v] = nd, u
                heapq.heappush(heap, (nd, v))
    return None


def main() -> None:
    for p in sorted((ROOT / "data" / "tour").glob("*.json")):
        tour = json.loads(p.read_text(encoding="utf-8"))
        pts = [(s["lng"], s["lat"]) for s in tour["stops"]]
        pad = 0.0015
        bbox = (min(y for _, y in pts) - pad, min(x for x, _ in pts) - pad,
                max(y for _, y in pts) + pad, max(x for x, _ in pts) + pad)
        pos, adj = graph(overpass(bbox)["elements"])
        nearest = [min(adj, key=lambda n, q=q: dist(pos[n], q)) for q in pts]
        total = 0.0
        for i, st in enumerate(tour["stops"]):
            if i == 0:
                st.pop("path_from_prev", None)
                continue
            route = shortest(adj, nearest[i - 1], nearest[i])
            line = [pts[i - 1]] + ([pos[n] for n in route] if route else []) + [pts[i]]
            # straight line if OSM has no connected path, or the detour is absurd (> 4x the distance)
            length = sum(dist(a, b) for a, b in itertools.pairwise(line))
            if not route or length > 4 * dist(pts[i - 1], pts[i]) + 60:
                line, length = [pts[i - 1], pts[i]], dist(pts[i - 1], pts[i])
            st["path_from_prev"] = [[round(x, 6), round(y, 6)] for x, y in line]
            total += length
            print(f"  {tour['id']} {i}: {st['id']:<20} {len(line):>3} pts {length:6.0f} m")
        tour["route_source"] = "OpenStreetMap contributors (ODbL), shortest walkable path"
        p.write_text(json.dumps(tour, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{tour['id']}: {total:.0f} m walk, {len(adj)} path nodes")


if __name__ == "__main__":
    main()
