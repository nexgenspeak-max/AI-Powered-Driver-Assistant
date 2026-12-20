"""TourEngine: where the guide is in the narration, and how to resume after a question.

Pure logic (no LiveKit), so the interrupt-and-resume rules are unit-tested:
- the narration is spoken one sentence at a time;
- a sentence that was cut off by the visitor is NOT counted as heard: after the answer the guide
  says a short bridge and repeats that sentence;
- the visitor can skip, jump to a stop, switch tour or narration language at any time.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

TOUR_DIR = Path(__file__).resolve().parent.parent / "data" / "tour"
LANGS = ("vi", "en")

BRIDGES = {
    "vi": "Dạ, mình tiếp tục nghe.",
    "en": "Alright, let's continue.",
}
STOP_INTRO = {
    "vi": "Mình đi tiếp tới {title} nghe.",
    "en": "Let's move on to {title}.",
}

# GPS mode (the app sends the visitor's position): after a stop the guide invites the group to walk
# on and waits; the next stop starts when the visitor is within ARRIVE_M of it.
WALK_TO = {
    "vi": "Mời quý khách đi tiếp tới {title}, tới nơi em kể tiếp nghe.",
    "en": "Please walk on to {title}; I'll tell you more when we get there.",
}
HERE = {
    "vi": "Dạ, mình đã tới {title} rồi.",
    "en": "Here we are at {title}.",
}
ARRIVE_M = 25.0

_SENT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÀ-Ỹ\"“])")


def split_sentences(text: str) -> list[str]:
    """Split narration into sentences; short fragments stay attached to the previous one."""
    parts = [p.strip() for p in _SENT.split(text.strip()) if p.strip()]
    out: list[str] = []
    carry = ""  # a short leading fragment ("Dạ.") is said together with the next sentence
    for p in parts:
        p = f"{carry} {p}".strip() if carry else p
        carry = ""
        if len(p) < 12:
            if out:
                out[-1] = f"{out[-1]} {p}"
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
    segments: list[dict[str, str]]
    lat: float | None = None
    lng: float | None = None

    def sentences(self, lang: str) -> list[str]:
        return [s for seg in self.segments for s in split_sentences(seg[lang])]


@dataclass
class Tour:
    id: str
    title: dict[str, str]
    stops: list[Stop]
    facts: list[str] = field(default_factory=list)


def load_tour(tour_id: str, tour_dir: Path = TOUR_DIR) -> Tour:
    d = json.loads((tour_dir / f"{tour_id}.json").read_text(encoding="utf-8"))
    stops = [Stop(s["id"], s["title"], s["segments"], s.get("lat"), s.get("lng")) for s in d["stops"]]
    return Tour(d["id"], d["title"], stops, d.get("facts", []))


def distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def list_tours(tour_dir: Path = TOUR_DIR) -> list[str]:
    return sorted(p.stem for p in tour_dir.glob("*.json"))


@dataclass
class TourEngine:
    tour: Tour
    lang: str = "vi"
    stop_idx: int = 0
    sent_idx: int = 0
    # set when a sentence was cut off; the next line spoken is the bridge, then that sentence again
    interrupted: bool = False
    # set by skip/go_to: the next line spoken announces the new stop
    announce_stop: bool = False
    history: list[str] = field(default_factory=list)
    # GPS mode: on once the first position arrives
    gps: bool = False
    waiting_arrival: bool = False   # finished a stop, invited to walk on, waiting to arrive
    walk_said: bool = False
    arrived_here: bool = False      # next line announces "we are at …" (GPS arrival)
    pending_stop: int | None = None  # arrived somewhere else mid-narration: jump after this sentence
    visited: set[int] = field(default_factory=set)
    position: tuple[float, float] | None = None

    # ---------------------------------------------------------------- reading
    @property
    def stop(self) -> Stop:
        return self.tour.stops[self.stop_idx]

    @property
    def finished(self) -> bool:
        return self.stop_idx >= len(self.tour.stops)

    def current_sentence(self) -> str | None:
        if self.finished:
            return None
        sents = self.stop.sentences(self.lang)
        return sents[self.sent_idx] if self.sent_idx < len(sents) else None

    def next_line(self) -> tuple[str, str] | None:
        """(kind, text) of what to say next: 'bridge' | 'stop' | 'sentence', or None when done.

        Bridges and stop announcements are one-shot; call `spoken(kind)` after each finishes.
        """
        if self.finished:
            return None
        if self.interrupted:
            return "bridge", BRIDGES[self.lang]
        if self.waiting_arrival:
            if not self.walk_said:
                return "walk", WALK_TO[self.lang].format(title=self.stop.title[self.lang])
            return None  # wait for on_location()
        if self.arrived_here:
            return "here", HERE[self.lang].format(title=self.stop.title[self.lang])
        if self.announce_stop:
            return "stop", STOP_INTRO[self.lang].format(title=self.stop.title[self.lang])
        s = self.current_sentence()
        return ("sentence", s) if s else None

    # ---------------------------------------------------------------- events
    def spoken(self, kind: str) -> None:
        """The line returned by next_line() was played to the end."""
        if kind == "bridge":
            self.interrupted = False
        elif kind == "stop":
            self.announce_stop = False
        elif kind == "walk":
            self.walk_said = True
        elif kind == "here":
            self.arrived_here = False
            self.announce_stop = False
        elif kind == "sentence":
            self.history.append(self.current_sentence() or "")
            self.visited.add(self.stop_idx)
            self.sent_idx += 1
            if self.pending_stop is not None:
                self._arrive(self.pending_stop)
            elif self.sent_idx >= len(self.stop.sentences(self.lang)):
                self.stop_idx += 1
                self.sent_idx = 0
                self.announce_stop = not self.finished
                if self.gps and not self.finished:
                    self.waiting_arrival, self.walk_said, self.announce_stop = True, False, False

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
            self.pending_stop = idx  # finish the sentence being spoken, then move
        return None

    def _arrive(self, idx: int) -> None:
        self.stop_idx, self.sent_idx = idx, 0
        self.waiting_arrival = self.walk_said = False
        self.pending_stop = None
        self.interrupted = False
        self.arrived_here, self.announce_stop = True, False

    def cut_off(self, kind: str) -> None:
        """The visitor started talking over the line: answer first, then resume at that sentence."""
        if kind in ("sentence", "bridge"):
            self.interrupted = True
        # an interrupted stop announcement is simply said again (announce_stop stays True)

    # ---------------------------------------------------------------- steering (LLM tools)
    def set_lang(self, lang: str) -> bool:
        if lang not in LANGS:
            return False
        if lang != self.lang:
            # sentence counts differ between languages: keep the same relative position in the stop
            old = self.stop.sentences(self.lang) if not self.finished else []
            ratio = self.sent_idx / max(len(old), 1)
            self.lang = lang
            if not self.finished:
                self.sent_idx = int(ratio * len(self.stop.sentences(lang)))
        return True

    def skip_stop(self) -> bool:
        if self.finished:
            return False
        self.stop_idx += 1
        self.sent_idx = 0
        self.interrupted = False
        self.announce_stop = not self.finished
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
        self.interrupted = False
        self.announce_stop = True
        return True

    def repeat_stop(self) -> None:
        if self.finished:
            self.stop_idx = len(self.tour.stops) - 1
        self.sent_idx = 0
        self.interrupted = False

    # ---------------------------------------------------------------- for the LLM and the client
    def state(self) -> dict:
        total = sum(len(s.sentences(self.lang)) for s in self.tour.stops)
        done = sum(len(s.sentences(self.lang)) for s in self.tour.stops[: self.stop_idx]) + self.sent_idx
        return {
            "tour_id": self.tour.id,
            "tour": self.tour.title[self.lang],
            "lang": self.lang,
            "stop_index": min(self.stop_idx, len(self.tour.stops) - 1),
            "stop_id": None if self.finished else self.stop.id,
            "stop": None if self.finished else self.stop.title[self.lang],
            "stops": [s.title[self.lang] for s in self.tour.stops],
            "stop_ids": [s.id for s in self.tour.stops],
            "coords": [[s.lng, s.lat] for s in self.tour.stops],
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
