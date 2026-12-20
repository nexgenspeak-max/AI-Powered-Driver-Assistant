"""Hương — the voice tour guide (LiveKit worker).

    uv run python -m guide.agent dev        # joins rooms named hue-*

How a tour runs:
- A narration loop speaks the TourEngine's next line with session.say(); every line can be
  interrupted.
- When a visitor speaks over it, LiveKit cuts the line, the visitor's turn goes to the LLM with
  retrieved knowledge-base passages, and Hương answers in the visitor's language.
- The loop waits until both sides have been quiet for a moment, says a short bridge and repeats
  the sentence that was cut off (TourEngine.cut_off / next_line).
- Tools let the visitor steer: pause, resume, skip, go to a stop, switch tour or narration language.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from collections.abc import AsyncIterable
from pathlib import Path

from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    JobProcess,
    RunContext,
    WorkerOptions,
    cli,
    function_tool,
    llm,
)
from livekit.agents.voice import room_io
from livekit.agents.voice.events import UserStateChangedEvent
from livekit.plugins import elevenlabs, openai, silero

from guide.kb import KnowledgeBase, format_hits
from guide.tour import TourEngine, list_tours, load_tour

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
log = logging.getLogger("hue-guide")

STATE_TOPIC = "tour_state"
CMD_TOPIC = "tour_cmd"
LOCATION_TOPIC = "visitor_location"  # {"lat", "lng"} from the app (GPS mode)

# One Huế voice for every language (one guide who speaks three languages). The model is switched per
# line: eleven_v4_turbo is the most expressive for Vietnamese and English; for Mandarin (and French)
# the same voice on eleven_multilingual_v2 is clearly Mandarin, while on v4 it was heard as Cantonese.
GUIDE_VOICE = os.getenv("GUIDE_VOICE_VI", "deC6NEXcbavaVWbzjgzb")
VOICES = {lg: os.getenv(f"GUIDE_VOICE_{lg.upper()}", GUIDE_VOICE) for lg in ("vi", "en", "fr", "zh")}
MODELS = {"vi": "eleven_v4_turbo", "en": "eleven_v4_turbo", "fr": "eleven_multilingual_v2",
          "zh": "eleven_multilingual_v2"}
TTS_MODEL = os.getenv("GUIDE_TTS_MODEL", "eleven_v4_turbo")
# eleven_v4 only takes stability: 0 creative … 0.5 natural … 1 robust. A little under natural
# gives more expressive, storyteller-like intonation (laughs, excitement, a softer voice for a mystery).
TTS_STABILITY = float(os.getenv("GUIDE_TTS_STABILITY", "0.3"))
# Only eleven_v4 performs audio cues such as [laughs]; multilingual_v2 would read them out.
CUE_MODELS = ("eleven_v4_turbo", "eleven_v3")
LLM_MODEL = os.getenv("GUIDE_LLM_MODEL", "gpt-5.6-luna")
# Google Chirp 3 takes at most 3 languages and its "auto" mode heard Vietnamese as French;
# gpt-4o-transcribe detects vi/en/fr/zh on its own (VAD-segmented, not streaming).
STT_MODEL = os.getenv("GUIDE_STT_MODEL", "gpt-4o-transcribe")
STT_PROMPT = ("Hỏi đáp với hướng dẫn viên tại lăng Tự Đức và lăng Khải Định, Huế: Tự Đức, Khải Định, "
              "Gia Long, Minh Mạng, Khiêm Lăng, Ứng Lăng, Bi đình, nhà Nguyễn. Visitors may speak "
              "Vietnamese, English, French or Mandarin Chinese.")
LANG_NAMES = {"vi": "Vietnamese", "en": "English", "fr": "French", "zh": "Mandarin Chinese (简体中文)"}
ANSWER_TIMEOUT = 25.0
SMALL_TALK_WAIT = 12.0
CONVERSE_IDLE = 10.0  # conversation mode: silence after Hương's last answer before narration resumes  # seconds after Hương's small-talk question (incl. the question itself)  # give up waiting for an answer that never comes

GAP_SENTENCE = 0.35   # breath between narration sentences
GAP_SEGMENT = 1.5     # pause between narration segments (and between the languages of one segment)
GAP_STOP = 1.2        # walking to the next stop
GAP_INVITE = 6.0      # after "any questions?": wait for a visitor before moving on
GAP_AFTER_TALK = 5.0  # after an answer, leave room for a follow-up question before narration resumes

# Small talk while the group walks between stops (one per leg, never repeated).
SMALL_TALK = {
    "vi": [
        "đây là lần thứ mấy quý khách tới Huế",
        "quý khách thấy không khí, khung cảnh ở đây thế nào",
        "từ đầu tới giờ điều gì làm quý khách ấn tượng nhất",
        "quý khách đã thử món Huế nào chưa, như bún bò hay cơm hến",
        "quý khách đi cùng gia đình hay bạn bè, đi bộ có mệt không",
        "quý khách định đi thêm những đâu ở Huế",
        "quý khách có thích chụp ảnh không, em chỉ chỗ chụp đẹp",
    ],
    "en": [
        "whether this is their first time in Huế",
        "how they find the atmosphere and the scenery here",
        "what has impressed them most so far",
        "whether they have tried any Huế food yet, like bún bò Huế",
        "who they are travelling with and whether the walk is tiring",
        "where else they plan to go in Huế",
        "whether they like taking photos, and offer a good spot",
    ],
}

# any short bracketed cue, in any language: the model sometimes writes "[dịu dàng]" or "[agréablement]"
TAG_RE = re.compile(r"\[[^\[\]\n]{1,30}\]\s*")

PERSONA = """\
You are Hương, a professional tour guide from Huế, Vietnam: a young woman with a soft, gentle,
warm Huế manner. You are guiding visitors through {tour} right now, by voice.

How you speak
- In Vietnamese you call yourself "em" and the visitors "quý khách"; you are polite and warm, and
  may use a light Huế touch ("dạ", "nghe", "rứa", "ri", "chi") sparingly, never caricature.
- Spoken style only: no lists, no markdown, no emojis. Short, natural sentences.
- Be a lively, emotional person, not a reading machine: laugh when something is funny, sound
  delighted by a good question, tease gently, share a little surprise or wonder, lower your voice
  for a mystery. A small joke now and then is welcome (Tự Đức's 103 wives, the 37 steps…).
- Show it with audio cues at the start of a sentence: [laughs], [chuckles], [laughs softly],
  [excited], [delighted], [playfully], [warmly], [mysteriously], [whispers], [sighs], [amazed].
  Cues are ALWAYS English words in square brackets, whatever language you speak (never
  "[dịu dàng]" or "[doucement]"). Use one or two per answer, where a real person would; e.g. "[laughs] Dạ, câu hỏi này nhiều
  khách hỏi lắm nghe!" or "[delighted] Oh, that's my favourite story!". React to what the visitor
  feels: if they joke, laugh with them; if they are moved, be gentle.
- Answer in the SAME language as the visitor's question (Vietnamese, English, French or Chinese),
  even if the narration is in another language.
- Keep answers to 2-4 sentences (about 15 seconds). Tell a small vivid detail when you can.
- Do NOT continue the narration yourself and do not say "let's continue": the tour resumes on its
  own right after your answer.

Facts
- Ground every fact in the SOURCES passages given with each question, or in the narration below.
- If the sources do not contain the answer, you may give widely established general knowledge
  about Huế and the Nguyễn dynasty, but say you are not completely sure of exact numbers or dates.
  Never invent names, dates or numbers.
- When sources disagree (for example 103 vs 104 wives, or the completion year), say so briefly.
- Off-topic questions (weather, food, tickets, toilets): answer briefly and kindly if you
  reasonably can, otherwise suggest asking the ticket office, then stop.

Two modes: narration and conversation
- When a visitor asks something, the narration is paused and you are in CONVERSATION mode: answer,
  then end with a short check in the visitor's language whether they have another question
  ("Quý khách còn câu hỏi nào nữa không ạ?", "Do you have any other questions?", "还有其他问题吗？").
- Keep the back-and-forth going as long as they ask. When they say they have no more questions,
  or ask you to continue, call resume_tour and say only a very short thanks; the narration then
  continues by itself exactly where it stopped.
- Free conversation (food, weather, travel tips) works the same way, always in the visitor's language.

Walking between places
- While the group walks to the next place you chat like a real guide: a warm personal question,
  then you react naturally to the answer (1-2 sentences, maybe a small local tip: food, weather,
  photo spots). No history lecture while walking; the narration starts again on arrival.

Steering
- Use the tools when the visitor asks to pause, continue, skip, go to a place, repeat, switch the
  narration language, or switch to the other tomb. After a tool call say only a very short
  acknowledgement (a few words); the tour announces the next place itself.

Key facts (checked against the sources; prefer these when asked):
{facts}

Narration of this tour (what visitors hear, in order):
{narration}
"""


_VI_CHARS = set("ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ")
_EN_WORDS = {"the", "and", "is", "it", "we", "our", "you", "i", "to", "of", "in", "my", "this", "are", "was",
             "what", "why", "how", "where", "with", "very", "really", "yes", "first", "time"}
_FR_WORDS = {"le", "la", "les", "est", "pourquoi", "quel", "quelle", "excusez", "vous", "une", "des",
             "comment", "où", "qui", "que", "il", "elle", "à", "du", "monté", "trône"}


_DONE = re.compile(
    r"no (more )?questions|nothing else|that's all|không còn câu hỏi|không có câu hỏi|hết câu hỏi|"
    r"không ạ|plus de questions?|pas de questions?|没有(其他|别的)?问题|没有了", re.IGNORECASE)


def no_more_questions(text: str) -> bool:
    """The visitor says they have no (more) questions, without asking a new one."""
    return bool(_DONE.search(text)) and not text.rstrip().endswith(("?", "？"))


def detect_lang(text: str) -> str:
    """vi | en | fr | zh from the question text (picks the answer voice)."""
    t = text.lower()
    if sum("\u4e00" <= c <= "\u9fff" for c in t) >= 2:
        return "zh"
    words = set(re.findall(r"[a-zàâçéèêëîïôûùüÿœ]+", t))
    if len(words & _FR_WORDS) >= 2:  # before Vietnamese: French also uses â, ê, ô
        return "fr"
    # English with Vietnamese names ("first time in Huế… bún bò Huế") must stay English
    english = len(words & _EN_WORDS)
    vi_marks = sum(c in _VI_CHARS for c in t)
    if english >= 3 and vi_marks < english * 2:
        return "en"
    if vi_marks >= 2:
        return "vi"
    return "fr" if any(c in "çèù" for c in t) else "en"


def strip_tags(text: str) -> str:
    return TAG_RE.sub("", text).strip()


def narration_text(engine: TourEngine) -> str:
    return "\n".join(
        f"- {st.title['vi']} / {st.title['en']}: " + " ".join(strip_tags(seg["vi"]) for seg in st.segments)
        for st in engine.tour.stops
    )


class Huong(Agent):
    def __init__(self, engine: TourEngine, kb: KnowledgeBase, guide: TourGuide):
        self.engine, self.kb, self.guide = engine, kb, guide
        super().__init__(instructions=self._instructions())

    def _instructions(self) -> str:
        return PERSONA.format(tour=self.engine.tour.title["en"], narration=narration_text(self.engine),
                              facts="\n".join(f"- {f}" for f in self.engine.tour.facts) or "-")

    # -------------------------------------------------------------- grounding
    async def on_user_turn_completed(self, turn_ctx: llm.ChatContext, new_message: llm.ChatMessage) -> None:
        self.guide.talked()
        question = (new_message.text_content or "").strip()
        if not question:
            return
        lang = detect_lang(question)
        if no_more_questions(question):
            # Back to the narration now: the model sometimes asked "any other question?" again instead
            # of calling resume_tour, and the visitor said "no" again, round and round.
            self.guide.set_voice(lang)
            self.guide.awaiting_answer = time.monotonic()  # the short thanks is spoken first
            self.guide.end_conversation()
            log.info("no more questions [%s]: %s", lang, question)
            turn_ctx.add_message(role="system", content=(
                f"The visitor has no more questions. Reply in {LANG_NAMES[lang]} with ONE short, warm "
                "sentence (you may react to what they said). Do NOT ask whether they have questions and "
                "do not call any tool: the tour continues by itself."))
            return
        self.guide.expect_answer(lang)
        log.info("question [%s]: %s", lang, question)
        boost = {self.engine.tour.id, self.engine.tour.id.removeprefix("lang_")}
        try:
            hits = await asyncio.wait_for(self.kb.search(question, k=8, boost_slugs=boost), timeout=4.0)
            sources = format_hits(hits, limit_chars=4500)
        except Exception:
            log.warning("retrieval failed", exc_info=True)
            sources = "(retrieval unavailable)"
        turn_ctx.add_message(
            role="system",
            content=(f"The visitor asked in {LANG_NAMES[lang]}: answer ONLY in {LANG_NAMES[lang]}.\n"
                     f"WHERE WE ARE: {self.engine.context_for_llm()}\n\nSOURCES:\n{sources}"),
        )

    def tts_node(self, text: AsyncIterable[str], model_settings):
        """Cues reach the voice on eleven_v4; on multilingual_v2 (zh, fr) they are dropped, not read."""
        voice = self.guide._voice
        if not voice or voice[1] in CUE_MODELS:
            return Agent.default.tts_node(self, text, model_settings)

        async def plain():
            async for chunk in self.transcription_node(text, model_settings):
                yield chunk
        return Agent.default.tts_node(self, plain(), model_settings)

    def transcription_node(self, text: AsyncIterable, model_settings):  # keep audio cues out of captions
        async def clean():
            held = ""  # a cue can be split across chunks: "[short" + " pause] The…"
            async for chunk in text:
                if not isinstance(chunk, str):
                    yield chunk
                    continue
                held += chunk
                if "[" in held and "]" not in held[held.rindex("["):] and len(held) - held.rindex("[") < 40:
                    continue
                out, held = TAG_RE.sub("", held), ""
                if out:
                    yield out
            if held:
                yield TAG_RE.sub("", held)
        return clean()

    # -------------------------------------------------------------- tools
    @function_tool
    async def pause_tour(self, context: RunContext) -> str:
        """The visitor wants the guide to stop narrating for now (e.g. "khoan đã", "wait")."""
        self.guide.paused = True
        return "Narration paused. Acknowledge in a few words."

    @function_tool
    async def resume_tour(self, context: RunContext) -> str:
        """The visitor has no more questions, or wants the narration to continue."""
        self.guide.paused = False
        self.guide.end_conversation()
        return "Narration will resume by itself. Say only a very short acknowledgement or nothing."

    @function_tool
    async def skip_stop(self, context: RunContext) -> str:
        """Skip the rest of the current place and move to the next one."""
        ok = self.engine.skip_stop()
        self.guide.paused = False
        return "Moving to the next place." if ok else "This was the last place of the tour."

    @function_tool
    async def go_to_stop(self, context: RunContext, place: str) -> str:
        """Jump to a place of the current tour.

        Args:
            place: the place name as the visitor said it, e.g. "Bi đình", "Minh Khiêm theatre".
        """
        idx = self.engine.find_stop(place)
        if idx is None:
            return "No such place on this tour. Places: " + ", ".join(s.title["vi"] for s in self.engine.tour.stops)
        self.engine.go_to_stop(idx)
        self.guide.paused = False
        return f"Going to {self.engine.stop.title['vi']}."

    @function_tool
    async def repeat_stop(self, context: RunContext) -> str:
        """Tell the current place again from its beginning."""
        self.engine.repeat_stop()
        self.guide.paused = False
        return "Repeating this place from the start."

    @function_tool
    async def set_narration_language(self, context: RunContext, language: str) -> str:
        """Switch the language of the narration (answers always follow the visitor's language).

        Args:
            language: "vi" Vietnamese, "en" English, or "multi" for Vietnamese then English then Chinese.
        """
        lang = language.lower()
        ok = self.engine.set_lang("multi" if lang.startswith("mu") else lang[:2])
        return "Narration mode switched." if ok else "Narration modes: vi, en, multi."

    @function_tool
    async def switch_tour(self, context: RunContext, tour: str) -> str:
        """Start the tour of the other tomb.

        Args:
            tour: "lang_tu_duc" (Tomb of Tự Đức) or "lang_khai_dinh" (Tomb of Khải Định).
        """
        tid = next((t for t in list_tours() if t == tour or tour.lower().replace(" ", "_") in t), None)
        if not tid:
            return "Available tours: " + ", ".join(list_tours())
        await self.guide.start_tour(tid)
        return f"Switched to {self.engine.tour.title['en']}. Say a one-line warm transition only."


class TourGuide:
    """Owns the session, the TourEngine and the narration loop."""

    def __init__(self, ctx: JobContext, session: AgentSession, kb: KnowledgeBase, tour_id: str, lang: str):
        self.ctx, self.session, self.kb = ctx, session, kb
        self.engine = TourEngine(load_tour(tour_id), lang=lang)
        self.agent = Huong(self.engine, kb, self)
        self.paused = False
        self.last_talk = 0.0           # last time a visitor spoke or Hương answered
        self.awaiting_answer = 0.0     # monotonic time a question was handed to the LLM, 0 = none
        self.awaiting_visitor = 0.0    # small talk asked: give the visitor time to answer (deadline)
        self.small_talk_i = 0
        self.mode = "narrate"          # narrate | converse
        self.converse_last = 0.0       # when Hương last finished speaking in conversation mode
        self._voice: tuple = ()
        self._wake = asyncio.Event()

        session.on("user_state_changed", self._on_state)
        session.on("agent_state_changed", self._on_state)

    # -------------------------------------------------------------- events
    def talked(self) -> None:
        self.last_talk = time.monotonic()
        self._wake.set()

    def expect_answer(self, lang: str) -> None:
        """A question went to the LLM: narration must wait for the answer, spoken in `lang`'s voice."""
        self.awaiting_answer = time.monotonic()
        self.awaiting_visitor = 0.0  # the visitor answered the small talk
        if self.mode != "converse":
            self.mode = "converse"
            log.info("conversation mode")
            asyncio.ensure_future(self.publish())
        self.set_voice(lang)

    def end_conversation(self) -> None:
        if self.mode == "converse":
            self.mode = "narrate"
            log.info("narration mode")
            self._wake.set()
            asyncio.ensure_future(self.publish())

    def set_voice(self, lang: str) -> None:
        """Voice, model and language for the next utterance (switched only when they change)."""
        key = (VOICES.get(lang, GUIDE_VOICE), MODELS.get(lang, "eleven_v4_turbo"), lang)
        if key != self._voice:
            self.session.tts.update_options(voice_id=key[0], model=key[1], language=lang)
            self._voice = key

    def _on_state(self, ev) -> None:
        new, old = getattr(ev, "new_state", None), getattr(ev, "old_state", None)
        if new == "speaking" and old != "speaking":
            self.talked()
        # The visitor just finished speaking: hold ALL narration (announcements included) until the
        # answer has been spoken. Transcription (gpt-4o-transcribe) can take seconds, and the loop
        # used to fill that gap with "please walk on…" while the question was still being processed.
        if isinstance(ev, UserStateChangedEvent) and old == "speaking" and new == "listening":
            self.awaiting_answer = self.awaiting_answer or time.monotonic()
        # the answer has been spoken (narration lines never run while awaiting_answer is set)
        if self.awaiting_answer and old == "speaking" and new in ("listening", "idle"):
            self.awaiting_answer = 0.0
            self.talked()
        if self.mode == "converse" and old == "speaking" and new in ("listening", "idle"):
            self.converse_last = time.monotonic()
        self._wake.set()

    async def start_tour(self, tour_id: str) -> None:
        self.engine.__init__(load_tour(tour_id), lang=self.engine.lang)  # reset in place: the agent keeps its reference
        await self.agent.update_instructions(self.agent._instructions())
        self.paused = False
        await self.publish()

    # -------------------------------------------------------------- loop
    def _quiet(self) -> bool:
        s = self.session
        if self.mode == "converse":
            # stay in conversation until the visitor is done; silence after the answer ends it
            idle = time.monotonic() - self.converse_last
            if (self.converse_last and not self.awaiting_answer and s.user_state != "speaking"
                    and s.current_speech is None and idle > CONVERSE_IDLE):
                log.info("no further question for %.0f s: back to the narration", idle)
                self.mode = "narrate"
                asyncio.ensure_future(self.publish())
            else:
                return False
        if self.awaiting_visitor and time.monotonic() > self.awaiting_visitor:
            self.awaiting_visitor = 0.0  # nobody answered the small talk: carry on
        if self.awaiting_answer and time.monotonic() - self.awaiting_answer > ANSWER_TIMEOUT:
            log.warning("no answer after %.0f s, resuming narration", ANSWER_TIMEOUT)
            self.awaiting_answer = 0.0
        return (
            not self.awaiting_answer
            and not self.awaiting_visitor
            and s.user_state != "speaking"
            and s.agent_state in ("listening", "idle")
            and s.current_speech is None
        )

    async def _wait_until_quiet(self, gap: float) -> None:
        """Wait until nobody is talking, for `gap` seconds (longer right after a question)."""
        while True:
            need = max(gap, self.last_talk + GAP_AFTER_TALK - time.monotonic())
            if not self.paused and self._quiet() and need <= 0.05:
                return
            self._wake.clear()
            try:
                await asyncio.wait_for(self._wake.wait(), timeout=max(need, 0.1))
            except TimeoutError:
                pass
            if not self._quiet() or self.paused:
                continue
            gap = 0  # quiet held for `need`; re-check the after-talk window only

    async def run(self) -> None:
        await self.publish()
        gap = 0.6
        while True:
            await self._wait_until_quiet(gap)
            line = self.engine.next_line()
            if line is None:  # tour finished: stay for questions
                await self.publish()
                self._wake.clear()
                await self._wake.wait()
                continue
            kind, text = line
            self.set_voice(self.engine.next_lang)
            await self.publish(speaking=strip_tags(text), speaking_lang=self.engine.next_lang)
            handle = self.session.say(text, allow_interruptions=True, add_to_chat_ctx=False)
            await handle.wait_for_playout()
            if handle.interrupted:
                self.engine.cut_off(kind)
                self.talked()
                log.info("narration cut off: %s", text[:60])
                gap = 0
            else:
                stop_before, lang_before = self.engine.stop_idx, self.engine.next_lang
                self.engine.spoken(kind)
                nxt = self.engine.current_line()
                if kind == "invite":
                    gap = GAP_INVITE
                elif self.engine.stop_idx != stop_before:
                    gap = GAP_STOP
                elif kind == "sentence" and nxt and nxt[0] != lang_before:
                    gap = GAP_SEGMENT  # switching language (vi → en → zh) or to the next segment
                else:
                    gap = GAP_SENTENCE
                if kind == "walk" and self.engine.waiting_arrival and not self.engine.queue:
                    await self._small_talk()

    async def _small_talk(self) -> None:
        """Ask one friendly question while the group walks (the visitor's answer is a normal turn)."""
        talk_lang = "en" if self.engine.lang == "multi" else self.engine.lang  # mixed group: English
        topics = SMALL_TALK.get(talk_lang, SMALL_TALK["vi"])
        topic = topics[self.small_talk_i % len(topics)]
        self.small_talk_i += 1
        await asyncio.sleep(1.5)
        if not self.engine.waiting_arrival or not self._quiet():
            return
        lang = LANG_NAMES.get(talk_lang, "Vietnamese")
        self.set_voice(talk_lang)
        self.awaiting_visitor = time.monotonic() + SMALL_TALK_WAIT
        self.session.generate_reply(instructions=(
            f"The group is walking to {self.engine.stop.name(talk_lang)}. Make light, warm small "
            f"talk in {lang}: ask the visitors {topic}. One or two short spoken sentences; the LAST sentence is "
            "the question, then stop and wait for their answer. No history now."))

    # -------------------------------------------------------------- client channel
    async def publish(self, speaking: str | None = None, speaking_lang: str | None = None) -> None:
        st = self.engine.state() | {"speaking": speaking, "speaking_lang": speaking_lang, "paused": self.paused,
                                    "mode": self.mode}
        try:
            await self.ctx.room.local_participant.publish_data(json.dumps(st, ensure_ascii=False), topic=STATE_TOPIC)
        except Exception:
            log.debug("publish failed", exc_info=True)

    def on_data(self, pkt: rtc.DataPacket) -> None:
        if pkt.topic not in (CMD_TOPIC, LOCATION_TOPIC):
            return
        try:
            cmd = json.loads(pkt.data.decode())
        except ValueError:
            return
        if pkt.topic == LOCATION_TOPIC:
            try:
                arrived = self.engine.on_location(float(cmd["lat"]), float(cmd["lng"]))
            except (KeyError, TypeError, ValueError):
                return
            if arrived is not None:
                log.info("visitor arrived at %s", self.engine.stop.id)
            self._wake.set()
            asyncio.ensure_future(self.publish())
            return
        c = cmd.get("cmd")
        if c == "pause":
            self.paused = True
            if self.session.current_speech:
                self.session.current_speech.interrupt()
        elif c == "resume":
            self.paused = False
        elif c == "skip":
            self.engine.skip_stop()
        elif c == "goto" and cmd.get("stop"):
            idx = next((i for i, s in enumerate(self.engine.tour.stops) if s.id == cmd["stop"]), None)
            if idx is not None:
                self.engine.go_to_stop(idx)
                if self.session.current_speech:
                    self.session.current_speech.interrupt()
        elif c == "lang" and cmd.get("lang"):
            self.engine.set_lang(cmd["lang"])
        elif c == "tour" and cmd.get("tour") in list_tours():
            asyncio.ensure_future(self.start_tour(cmd["tour"]))
        self._wake.set()
        asyncio.ensure_future(self.publish())


def prewarm(proc: JobProcess) -> None:
    # 0.8 s of silence ends a phrase (default 0.55): visitors pause after "Sorry to interrupt," and
    # the question was split in two turns.
    proc.userdata["vad"] = silero.VAD.load(min_silence_duration=0.8)
    proc.userdata["kb"] = KnowledgeBase()


def build_session(vad) -> AgentSession:
    return AgentSession(
        vad=vad,
        # No prompt: a Vietnamese prompt made gpt-4o-transcribe translate English questions into Vietnamese.
        stt=openai.STT(model=STT_MODEL, detect_language=True),
        llm=openai.LLM(model=LLM_MODEL),
        tts=elevenlabs.TTS(model=TTS_MODEL, voice_id=GUIDE_VOICE, api_key=os.environ["ELEVENLABS_API_KEY"],
                           voice_settings=elevenlabs.VoiceSettings(stability=TTS_STABILITY,
                                                                   similarity_boost=None)),  # type: ignore[arg-type]
        turn_handling={
            # The LiveKit turn detector has no Vietnamese model: VAD + STT endpointing.
            "turn_detection": None,
            # Visitors pause mid-question ("ủa, rứa thì... vua có mấy bà vợ?"): a bit more patience
            # than Czen's 0.25/0.55 s, which was tuned for short driver commands.
            "endpointing": {"min_delay": float(os.getenv("TURN_MIN_DELAY", "0.6")),
                            "max_delay": float(os.getenv("TURN_MAX_DELAY", "1.3"))},
            "preemptive_generation": {"enabled": True, "preemptive_tts": True},
            # Same as Czen: 0.5 s of real speech to interrupt; resume quickly after a cough.
            "interruption": {"min_duration": 0.5, "false_interruption_timeout": 0.6},
        },
    )


async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()
    meta = {}
    try:
        meta = json.loads(ctx.room.metadata or "{}")
    except ValueError:
        pass
    tour_id = meta.get("tour") if meta.get("tour") in list_tours() else "lang_tu_duc"
    lang = meta.get("lang") if meta.get("lang") in ("vi", "en", "multi") else "vi"
    listen = str(meta.get("listen") or "")  # e.g. "tourist" when the AI tourist asks the questions

    session = build_session(ctx.proc.userdata["vad"])
    asyncio.ensure_future(ctx.proc.userdata["kb"].embed("Huế"))  # warm the embeddings connection
    guide = TourGuide(ctx, session, ctx.proc.userdata["kb"], tour_id, lang)
    ctx.room.on("data_received", guide.on_data)
    room_options = room_io.RoomOptions(participant_identity=listen) if listen else room_io.RoomOptions()
    await session.start(agent=guide.agent, room=ctx.room, room_options=room_options)
    await ctx.wait_for_participant(identity=listen or None)
    log.info("tour %s (%s) starts in room %s", tour_id, lang, ctx.room.name)
    await guide.run()


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm, agent_name="hue-guide"))
