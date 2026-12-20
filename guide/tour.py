"""TourEngine: where the guide is in the narration, and how to resume after a question.

Pure logic (no LiveKit), so the interrupt-and-resume rules are unit-tested:
- the narration is spoken one line (sentence) at a time; every line carries its language;
- narration mode "vi" or "en" tells every segment in that language; mode "multi" tells the
  segments flagged `multi` in Vietnamese, then English, then Chinese (an international group);
- a line cut off by the visitor is NOT counted as heard: after the answer the guide says a short
  bridge and repeats that line;
- GPS mode: after a stop the guide invites the group to walk on and waits until the visitor is
  within ARRIVE_M of the next stop;
- the visitor can skip, jump to a stop, switch tour or narration mode at any time.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

TOUR_DIR = Path(__file__).resolve().parent.parent / "data" / "tour"
MODES = ("vi", "en", "multi")
MULTI = ("vi", "en", "zh")

BRIDGES = {"vi": "Dạ, mình tiếp tục nghe.", "en": "Alright, let's continue.", "zh": "好，我们继续。"}
STOP_INTRO = {"vi": "Mình đi tiếp tới {title} nghe.", "en": "Let's move on to {title}.", "zh": "我们接着去{title}。"}
WALK_TO = {
    "vi": "Mời quý khách đi tiếp tới {title}, tới nơi em kể tiếp nghe.",
    "en": "Please walk on to {title}; I'll tell you more when we get there.",
    "zh": "请大家跟我走到{title}，到了我再接着讲。",
}
HERE = {"vi": "[excited] Dạ, mình đã tới {title} rồi.", "en": "[excited] Here we are at {title}.", "zh": "我们到{title}了。"}
# End of a stop: a real guide pauses and invites questions before moving on.
INVITE = {
    "vi": "[warmly] Quý khách có muốn hỏi gì thêm về chỗ này không ạ?",
    "en": "[warmly] Does anyone have a question about this place?",
    "zh": "大家对这里还有什么问题吗？",
}
ARRIVE_M = 25.0

_SENT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÀ-Ỹ\"“\[])")  # "[" = an audio cue starting the next sentence
_ZH_SENT = re.compile(r"(?<=[。！？])")


def split_sentences(text: str, lang: str = "vi") -> list[str]:
    """Split narration into sentences; short fragments stay attached to a neighbour."""
    if lang == "zh":
        parts = [p.strip() for p in _ZH_SENT.split(text.strip()) if p.strip()]
        min_len = 6
    else:
        parts = [p.strip() for p in _SENT.split(text.strip()) if p.strip()]
        min_len = 12
    out: list[str] = []
    carry = ""  # a short leading fragment ("Dạ.") is said together with the next sentence
    joiner = "" if lang == "zh" else " "
    for p in parts:
        p = f"{carry}{joiner}{p}".strip() if carry else p
        carry = ""
        if len(p) < min_len:
            if out:
                out[-1] = f"{out[-1]} {p}" if lang != "zh" else out[-1] + p
            else:
                carry = p
        else:
            out.append(p)
    if carry:
        out.append(carry)
    return out


def _fold(s: str) -> str:
    """Lowercase without Vietnamese diacritics, for matching stop names said by the visitor."""
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in s if unicodedata.category(c) != "Mn"))


@dataclass
class Stop:
    id: str
    title: dict[str, str]
    segments: list[dict]
    lat: float | None = None
    lng: float | None = None
    path_from_prev: list[list[float]] | None = None  # walking route from the previous stop, [lng, lat]

    def lines(self, mode: str) -> list[tuple[str, str]]:
        """(lang, sentence) in speaking order for a narration mode."""
        if mode == "multi":
            segs = [s for s in self.segments if s.get("multi")] or self.segments[:1]
            return [(lang, t) for seg in segs for lang in MULTI if seg.get(lang)
                    for t in split_sentences(seg[lang], lang)]
        return [(mode, t) for seg in self.segments for t in split_sentences(seg[mode], mode)]

    def sentences(self, lang: str) -> list[str]:
        return [t for _, t in self.lines(lang)]

    def name(self, lang: str) -> str:
        return self.title.get(lang) or self.title["vi"]


@dataclass
class Tour:
    id: str
    title: dict[str, str]
    stops: list[Stop]
    facts: list[str] = field(default_factory=list)


def load_tour(tour_id: str, tour_dir: Path = TOUR_DIR) -> Tour:
    d = json.loads((tour_dir / f"{tour_id}.json").read_text(encoding="utf-8"))
    stops = [Stop(s["id"], s["title"], s["segments"], s.get("lat"), s.get("lng"), s.get("path_from_prev"))
             for s in d["stops"]]
    return Tour(d["id"], d["title"], stops, d.get("facts", []))


def list_tours(tour_dir: Path = TOUR_DIR) -> list[str]:
    return sorted(p.stem for p in tour_dir.glob("*.json"))


def distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


@dataclass
class TourEngine:
    tour: Tour
    lang: str = "vi"  # narration mode: vi | en | multi
    stop_idx: int = 0
    sent_idx: int = 0
    # set when a line was cut off; the next line spoken is the bridge, then that line again
    interrupted: bool = False
    # one-shot announcements still to say, in order: (kind, lang, text)
    queue: list[tuple[str, str, str]] = field(default_factory=list)
    history: list[str] = field(default_factory=list)
    # GPS mode: on once the first position arrives
    gps: bool = False
    waiting_arrival: bool = False   # finished a stop, invited to walk on, waiting to arrive
    pending_stop: int | None = None  # arrived somewhere else mid-narration: jump after this line
    visited: set[int] = field(default_factory=set)
    position: tuple[float, float] | None = None
    next_lang: str = "vi"           # language of the line last returned by next_line()

    # ---------------------------------------------------------------- reading
    @property
    def stop(self) -> Stop:
        return self.tour.stops[self.stop_idx]

    @property
    def finished(self) -> bool:
        return self.stop_idx >= len(self.tour.stops)

    @property
    def langs(self) -> tuple[str, ...]:
        return MULTI if self.lang == "multi" else (self.lang,)

    def _lines(self) -> list[tuple[str, str]]:
        return [] if self.finished else self.stop.lines(self.lang)

    def current_line(self) -> tuple[str, str] | None:
        lines = self._lines()
        return lines[self.sent_idx] if self.sent_idx < len(lines) else None

    def current_sentence(self) -> str | None:
        line = self.current_line()
        return line[1] if line else None

    def _announce(self, kind: str, templates: dict[str, str]) -> None:
        self.queue = [(kind, lg, templates[lg].format(title=self.stop.name(lg))) for lg in self.langs]

    def next_line(self) -> tuple[str, str] | None:
        """(kind, text) of what to say next — 'bridge' | 'stop' | 'walk' | 'here' | 'sentence' —
        or None when there is nothing to say (tour done, or walking to the next stop).
        `next_lang` holds the language of the returned line. Call `spoken(kind)` when it finished.
        """
        if self.finished:
            return None
        if self.interrupted:
            cur = self.current_line()
            self.next_lang = cur[0] if cur else self.langs[0]
            return "bridge", BRIDGES[self.next_lang]
        if self.queue:
            kind, self.next_lang, text = self.queue[0]
            return kind, text
        if self.waiting_arrival:
            return None  # wait for on_location()
        cur = self.current_line()
        if not cur:
            return None
        self.next_lang = cur[0]
        return "sentence", cur[1]

    # ---------------------------------------------------------------- events
    def spoken(self, kind: str) -> None:
        """The line returned by next_line() was played to the end."""
        if kind == "bridge":
            self.interrupted = False
        elif kind in ("stop", "walk", "here", "invite"):
            if self.queue:
                self.queue.pop(0)
        elif kind == "sentence":
            self.history.append(self.current_sentence() or "")
            self.visited.add(self.stop_idx)
            self.sent_idx += 1
            if self.pending_stop is not None:
                self._arrive(self.pending_stop)
            elif self.sent_idx >= len(self._lines()):
                self.stop_idx += 1
                self.sent_idx = 0
                if not self.finished:
                    if self.gps:
                        self.waiting_arrival = True
                        self._announce("walk", WALK_TO)
                    else:
                        self._announce("stop", STOP_INTRO)
                    # one invitation (English for a mixed group), then the walk/next-stop lines
                    lg = "en" if self.lang == "multi" else self.lang
                    self.queue.insert(0, ("invite", lg, INVITE[lg]))

    def cut_off(self, kind: str) -> None:
        """The visitor started talking over the line: answer first, then resume at that line."""
        if kind in ("sentence", "bridge"):
            self.interrupted = True
        # an interrupted announcement stays at the head of the queue and is said again

    # ---------------------------------------------------------------- GPS
    def nearest_stop(self, lat: float, lng: float) -> tuple[int, float] | None:
        best = None
        for i, st in enumerate(self.tour.stops):
            if st.lat is None or st.lng is None:
                continue
            d = distance_m(lat, lng, st.lat, st.lng)
            if best is None or d < best[1]:
                best = (i, d)
        return best

    def on_location(self, lat: float, lng: float) -> int | None:
        """New visitor position. Returns the index of a stop that just became the current one."""
        self.gps = True
        self.position = (lat, lng)
        near = self.nearest_stop(lat, lng)
        if near is None or near[1] > ARRIVE_M:
            return None
        idx = near[0]
        if self.waiting_arrival and idx not in self.visited:
            self._arrive(idx)
            return idx
        if not self.waiting_arrival and idx != self.stop_idx and idx not in self.visited and not self.finished:
            self.pending_stop = idx  # finish the line being spoken, then move
        return None

    def _arrive(self, idx: int) -> None:
        self.stop_idx, self.sent_idx = idx, 0
        self.waiting_arrival = False
        self.pending_stop = None
        self.interrupted = False
        self._announce("here", HERE)

    # ---------------------------------------------------------------- steering (LLM tools)
    def set_lang(self, lang: str) -> bool:
        if lang not in MODES:
            return False
        if lang != self.lang:
            # line counts differ between modes: keep the same relative position in the stop
            ratio = self.sent_idx / max(len(self._lines()), 1)
            self.lang = lang
            self.sent_idx = int(ratio * len(self._lines()))
            self.queue = [q for q in self.queue if q[1] in self.langs]
        return True

    def skip_stop(self) -> bool:
        if self.finished:
            return False
        self.stop_idx += 1
        self.sent_idx = 0
        self.interrupted = self.waiting_arrival = False
        self.queue = []
        if not self.finished:
            self._announce("stop", STOP_INTRO)
        return True

    def find_stop(self, name: str) -> int | None:
        q = set(_fold(name).split()) - {"lang", "dien", "nha", "the", "of", "and", "va", "toi", "di"}
        if not q:
            return None
        best, best_score = None, 0
        for i, st in enumerate(self.tour.stops):
            words = set(_fold(st.title["vi"] + " " + st.title["en"] + " " + st.id.replace("_", " ")).split())
            score = len(q & words)
            if score > best_score:
                best, best_score = i, score
        return best

    def go_to_stop(self, idx: int) -> bool:
        if not 0 <= idx < len(self.tour.stops):
            return False
        self.stop_idx, self.sent_idx = idx, 0
        self.interrupted = self.waiting_arrival = False
        self._announce("stop", STOP_INTRO)
        return True

    def repeat_stop(self) -> None:
        if self.finished:
            self.stop_idx = len(self.tour.stops) - 1
        self.sent_idx = 0
        self.interrupted = False

    # ---------------------------------------------------------------- for the LLM and the client
    def state(self) -> dict:
        total = sum(len(s.lines(self.lang)) for s in self.tour.stops)
        done = sum(len(s.lines(self.lang)) for s in self.tour.stops[: self.stop_idx]) + self.sent_idx
        ui = "vi" if self.lang == "multi" else self.lang
        return {
            "tour_id": self.tour.id,
            "tour": self.tour.title[ui],
            "lang": self.lang,
            "stop_index": min(self.stop_idx, len(self.tour.stops) - 1),
            "stop_id": None if self.finished else self.stop.id,
            "stop": None if self.finished else self.stop.name(ui),
            "stops": [s.name(ui) for s in self.tour.stops],
            "stop_ids": [s.id for s in self.tour.stops],
            "coords": [[s.lng, s.lat] for s in self.tour.stops],
            # walking route between consecutive stops along real paths (OpenStreetMap), legs[0] = []
            "legs": [s.path_from_prev or [] for s in self.tour.stops],
            "visited": sorted(self.visited),
            "waiting_arrival": self.waiting_arrival,
            "gps": self.gps,
            "sentence": self.current_sentence(),
            "progress": round(done / max(total, 1), 3),
            "finished": self.finished,
        }

    def context_for_llm(self) -> str:
        """Where we are, so an answer can refer to 'this building' correctly."""
        if self.finished:
            return f"Tour '{self.tour.title['vi']}' has finished."
        heard = " ".join(self.history[-4:])
        return (
            f"Tour: {self.tour.title['vi']} / {self.tour.title['en']}. "
            f"Current stop: {self.stop.title['vi']} ({self.stop.title['en']}). "
            f"Stops in order: {', '.join(s.title['vi'] for s in self.tour.stops)}. "
            f"Last narration the visitors heard: {heard or '(none yet)'}"
        )
