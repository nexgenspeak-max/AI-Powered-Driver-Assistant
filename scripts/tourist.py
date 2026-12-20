"""AI tourist: joins a tour room, interrupts Hương with questions (real voice, real barge-in) and
records the whole room for the demo video.

    uv run python scripts/tourist.py --tour lang_tu_duc --out recordings/tu_duc_1
    uv run python scripts/tourist.py --tour lang_tu_duc --no-questions --max-seconds 60   # smoke test

Writes <out>/audio.wav (mono 48 kHz mix of guide + tourist) and <out>/timeline.jsonl
({"t": seconds since start, "type": "state" | "caption" | "question", ...}).
"""
from __future__ import annotations

import argparse
import asyncio
import itertools
import json
import math
import os
import sys
import time
import wave
from pathlib import Path

import aiohttp
import numpy as np
from dotenv import load_dotenv
from livekit import api, rtc

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # for guide.agent.detect_lang
load_dotenv(ROOT / ".env")
SR = 48000
FRAME = SR // 100  # 10 ms
# A small group of visitors: a Vietnamese visitor asks in Vietnamese with a native voice (an English
# voice reading Vietnamese was transcribed as "Xi oi yoem hoi…"), a foreign visitor asks the rest.
TOURIST_VOICES = {
    "vi": os.getenv("TOURIST_VOICE_VI", "qByVAGjXwGlkcRDJoiHg"),  # Vietnamese female voice used by Czen
    "other": os.getenv("TOURIST_VOICE_ID", "JBFqnCBsd6RMkjVDRZzb"),  # ElevenLabs premade male voice
}
# eleven_v4_turbo + language_code: multilingual_v2 without a language code mispronounced Vietnamese so
# badly that both gpt-4o-transcribe and Chirp 3 got it wrong; with it, all 5 questions transcribe exactly.
VISITOR_PERSONA = (
    "Bạn là Minh Anh, một du khách 28 tuổi từ Hà Nội, lần đầu tới Huế cùng chồng và mẹ, đang tham quan "
    "lăng Tự Đức với hướng dẫn viên Hương. Trả lời câu hỏi xã giao của Hương thật tự nhiên như người thật: "
    "1-2 câu ngắn, thân thiện, có chi tiết cụ thể (trời, cảnh, món ăn, cảm xúc). Hương hỏi tiếng Anh thì "
    "trả lời tiếng Anh, hỏi tiếng Trung thì trả lời tiếng Trung. Khi Hương hỏi 'còn câu hỏi nào không' "
    "sau khi trả lời bạn, hãy hỏi thêm MỘT câu ngắn liên quan đến điều vừa nghe, bằng ngôn ngữ Hương vừa dùng. "
    "Bạn là người vui tính, giàu cảm xúc: hay cười, hay trầm trồ, thỉnh thoảng đùa nhẹ (ví dụ về 103 bà vợ "
    "của vua, về trời nắng Huế, về món bún bò). Thể hiện cảm xúc bằng MỘT thẻ âm thanh ở đầu câu khi hợp: "
    "[laughs], [chuckles], [excited], [amazed], [curious], [warmly]. Mỗi câu trả lời phải khác các câu trước, "
    "không lặp lại kiểu 'không còn câu hỏi, cảm ơn' rập khuôn: khi hết câu hỏi thì nói ngắn, kèm một cảm nhận "
    "hay câu đùa mới. Tiếng Việt: xưng 'em', gọi Hương là 'chị' (không xưng 'con'). "
    "Không dùng emoji, không kể lể dài."
)
TOURIST_MODEL = os.getenv("TOURIST_TTS_MODEL", "eleven_v4_turbo")


class Recorder:
    """Places every 10 ms frame (guide or tourist) at its wall-clock offset, then mixes."""

    def __init__(self, t0: float):
        self.t0 = t0
        self.chunks: list[tuple[int, np.ndarray]] = []

    def add(self, pcm: np.ndarray, at: float | None = None) -> None:
        start = int(((at if at is not None else time.monotonic()) - self.t0) * SR)
        self.chunks.append((max(start, 0), pcm.astype(np.float32)))

    def write(self, path: Path) -> float:
        n = max((s + len(p) for s, p in self.chunks), default=0)
        mix = np.zeros(n, dtype=np.float32)
        for s, p in self.chunks:
            mix[s:s + len(p)] += p
        mix = np.clip(mix, -32768, 32767).astype(np.int16)
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(mix.tobytes())
        return n / SR


async def tts(http: aiohttp.ClientSession, text: str, lang: str) -> np.ndarray:
    """ElevenLabs REST → int16 PCM at 48 kHz."""
    voice = TOURIST_VOICES["vi" if lang == "vi" else "other"]
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_24000"
    body = {"text": text, "model_id": TOURIST_MODEL, "language_code": lang, "voice_settings": {"stability": 0.35}}
    async with http.post(url, json=body, headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}) as r:
        if r.status != 200:
            raise RuntimeError(f"tourist TTS {r.status}: {(await r.text())[:200]}")
        pcm = np.frombuffer(await r.read(), dtype=np.int16).astype(np.float32)
    x = np.arange(len(pcm) * 2) / 2  # 24 k → 48 k
    return np.interp(x, np.arange(len(pcm)), pcm).astype(np.int16)


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tour", default="lang_tu_duc")
    ap.add_argument("--lang", default="vi")
    ap.add_argument("--script", help="questions JSON (default data/tourist/<tour>.json)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--room", default=None, help="join an existing hue-* room (opened by the app)")
    ap.add_argument("--walk-sim", default=None, metavar="UDID",
                    help="when Hương invites the group to walk on, move this simulator's GPS to the next stop")
    ap.add_argument("--no-questions", action="store_true")
    ap.add_argument("--max-seconds", type=float, default=1200)
    args = ap.parse_args()

    out = Path(args.out or f"recordings/{args.tour}_{time.strftime('%H%M%S')}")
    out.mkdir(parents=True, exist_ok=True)
    questions = [] if args.no_questions else json.loads(
        Path(args.script or ROOT / "data" / "tourist" / f"{args.tour}.json").read_text(encoding="utf-8"))

    # --room joins a room the app already opened (video: the app shows the tour, the tourist talks);
    # otherwise the tourist creates its own room and Hương is dispatched into it.
    room_name = args.room or f"hue-{args.tour}-{os.urandom(3).hex()}"
    if not args.room:
        async with api.LiveKitAPI() as lk:
            await lk.room.create_room(api.CreateRoomRequest(
                name=room_name, empty_timeout=60,
                metadata=json.dumps({"tour": args.tour, "lang": args.lang, "listen": "tourist"}),
                agents=[api.RoomAgentDispatch(agent_name="hue-guide")]))
    token = (api.AccessToken().with_identity("tourist").with_name("Khách")
             .with_grants(api.VideoGrants(room_join=True, room=room_name)).to_jwt())

    t0 = time.monotonic()
    rec = Recorder(t0)
    tl = (out / "timeline.jsonl").open("w", encoding="utf-8")

    def log(kind: str, **kw) -> None:
        tl.write(json.dumps({"t": round(time.monotonic() - t0, 3), "type": kind, **kw}, ensure_ascii=False) + "\n")
        tl.flush()

    state: dict = {}
    lines_at_stop: dict[str, int] = {}
    last_speaking = [None]
    changed = asyncio.Event()

    room = rtc.Room()

    @room.on("data_received")
    def _on_data(pkt: rtc.DataPacket) -> None:
        if pkt.topic != "tour_state":
            return
        st = json.loads(pkt.data.decode())
        state.clear()
        state.update(st)
        # count only narration lines at a stop, not the walk/arrival announcements
        if st.get("speaking") and st["speaking"] != last_speaking[0] and not st.get("waiting_arrival"):
            lines_at_stop[st.get("stop_id")] = lines_at_stop.get(st.get("stop_id"), 0) + 1
        last_speaking[0] = st.get("speaking")
        log("state", **{k: st.get(k) for k in ("stop_id", "stop", "speaking", "lang", "progress", "finished")})
        changed.set()

    async def on_caption(reader: rtc.TextStreamReader, identity: str) -> None:
        text = await reader.read_all()
        attrs = reader.info.attributes or {}
        if text.strip():
            log("caption", who="tourist" if identity == "tourist" else "guide", text=text.strip(),
                final=attrs.get("lk.transcription_final") == "true", lang=attrs.get("lk.transcription_language"))
        # Hương asked us something while walking (small talk): answer like a real visitor would.
        asks = identity != "tourist" and ("?" in text or "？" in text) and http_ref
        if asks and state.get("waiting_arrival") and not answered_leg.get(state.get("stop_index")):
            answered_leg[state.get("stop_index")] = True  # one reply per walk
            asyncio.ensure_future(chat_back(text.strip()))
        elif asks and state.get("mode") == "converse" and not state.get("waiting_arrival"):
            # "any other questions?": one follow-up question, then "no more questions, thanks"
            followups["n"] += 1
            asyncio.ensure_future(chat_back(text.strip(), done=followups["n"] > 1))

    room.register_text_stream_handler("lk.transcription",
                                      lambda r, ident: asyncio.ensure_future(on_caption(r, ident)))

    async def record_track(track: rtc.Track) -> None:
        # Frames arrive in bursts (network jitter). Placing each one at its arrival time overlapped
        # some and left gaps between others: the guide sounded crackly. Lay them end to end and only
        # jump to the wall clock when the stream really drifted (a pause, a reconnect).
        pos = None
        async for ev in rtc.AudioStream(track, sample_rate=SR, num_channels=1):
            pcm = np.frombuffer(ev.frame.data, dtype=np.int16)
            now = int((time.monotonic() - rec.t0) * SR)
            if pos is None or abs(now - pos) > SR // 4:
                pos = now
            rec.chunks.append((max(pos, 0), pcm.astype(np.float32)))
            pos += len(pcm)

    @room.on("track_subscribed")
    def _on_track(track: rtc.Track, *_):
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            asyncio.ensure_future(record_track(track))

    await room.connect(os.environ["LIVEKIT_URL"], token)
    source = rtc.AudioSource(SR, 1)
    mic = rtc.LocalAudioTrack.create_audio_track("tourist-mic", source)
    await room.local_participant.publish_track(mic, rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE))
    print(f"room {room_name} → {out}")

    speak_lock = asyncio.Lock()  # one voice at a time: a small-talk reply and a scripted question never overlap

    async def speak(pcm: np.ndarray) -> None:
        async with speak_lock:
            await _speak(pcm)

    async def _speak(pcm: np.ndarray) -> None:
        start = time.monotonic()
        for i in range(0, len(pcm), FRAME):
            chunk = pcm[i:i + FRAME]
            if len(chunk) < FRAME:
                chunk = np.pad(chunk, (0, FRAME - len(chunk)))
            await source.capture_frame(rtc.AudioFrame(chunk.tobytes(), SR, 1, FRAME))
        rec.add(pcm, at=start)
        await source.wait_for_playout()

    walking = [False]
    http_ref: list = []
    answered_leg: dict = {}
    followups = {"n": 0}  # follow-ups since the last scripted question
    history: list[dict] = []

    async def chat_back(question: str, done: bool = False) -> None:
        """One natural reply from the visitor persona (LLM), spoken with the Vietnamese visitor voice."""
        cue = ("\n(Reply that you have no more questions and thank her warmly, in the language she used.)"
               if done else "")
        history.append({"role": "user", "content": question + cue})
        async with http_ref[0].post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
            json={"model": os.getenv("TOURIST_LLM_MODEL", "gpt-5.6-luna"), "messages": [
                {"role": "system", "content": VISITOR_PERSONA}, *history[-6:]]},
        ) as r:
            if r.status != 200:
                print(f"  ! chat_back {r.status}")
                return
            answer = (await r.json())["choices"][0]["message"]["content"].strip()
        history.append({"role": "assistant", "content": answer})
        # language of the ANSWER (a question like "first time in Huế?" contains Vietnamese letters)
        from guide.agent import (
            detect_lang,  # same rule as Hương: English with Vietnamese names stays English
            strip_tags,
        )
        lang = detect_lang(strip_tags(answer))
        pcm = await tts(http_ref[0], answer if lang in ("vi", "en") else strip_tags(answer), lang)
        await asyncio.sleep(1.0)
        print(f"  💬 [{lang}] {answer}")
        log("smalltalk", lang=lang, guide=question, text=strip_tags(answer))
        await speak(pcm)

    async def walk_to_next() -> None:
        """Glide the simulator's location to the next stop over ~8 s (the app reports it to Hương)."""
        idx, coords = state.get("stop_index", 0), state.get("coords") or []
        if walking[0] or idx >= len(coords) or not args.walk_sim:
            return
        walking[0] = True
        legs = state.get("legs") or []
        route = legs[idx] if idx < len(legs) and len(legs[idx]) >= 2 else [coords[max(idx - 1, 0)], coords[idx]]
        print(f"  🚶 walking to stop {idx + 1} ({len(route)} path points)")
        log("walk", to=idx)
        # resample the real path into ~22 evenly spaced steps (one per second)
        seg = [math.dist(a, b) for a, b in itertools.pairwise(route)]
        total = sum(seg) or 1e-9
        steps = 22  # ~22 s walk: room for small talk, the visitor's answer and Hương's reaction
        for k in range(1, steps + 1):
            target, acc, j = total * k / steps, 0.0, 0
            while j < len(seg) - 1 and acc + seg[j] < target:
                acc += seg[j]
                j += 1
            f = 0 if seg[j] == 0 else (target - acc) / seg[j]
            lng = route[j][0] + (route[j + 1][0] - route[j][0]) * f
            lat = route[j][1] + (route[j + 1][1] - route[j][1]) * f
            await asyncio.create_subprocess_exec("xcrun", "simctl", "location", args.walk_sim, "set",
                                                 f"{lat:.6f},{lng:.6f}")
            await asyncio.sleep(1.0)
        walking[0] = False

    async with aiohttp.ClientSession() as http:
        http_ref.append(http)
        # synthesize all questions up front so each one starts exactly on cue
        voices = [await tts(http, q["text"], q["lang"]) for q in questions]
        deadline = t0 + args.max_seconds
        qi = 0
        while time.monotonic() < deadline:
            if state.get("finished") and qi >= len(questions):
                await asyncio.sleep(6)  # closing words
                break
            if state.get("waiting_arrival") and not walking[0]:
                await asyncio.sleep(1.5)  # let "mời quý khách đi tiếp" finish
                asyncio.ensure_future(walk_to_next())
            if qi < len(questions):
                q = questions[qi]
                due = (state.get("stop_id") == q["at_stop"] and state.get("speaking")
                       and not state.get("waiting_arrival") and not walking[0] and not speak_lock.locked()
                       and lines_at_stop.get(q["at_stop"], 0) >= q.get("after_sentences", 1))
                if due:
                    await asyncio.sleep(q.get("delay", 2.0))  # cut in mid-sentence
                    print(f"  ? [{q['lang']}] {q['text']}")
                    log("question", lang=q["lang"], text=q["text"])
                    followups["n"] = 0
                    await speak(voices[qi])
                    qi += 1
                    continue
            changed.clear()
            try:
                await asyncio.wait_for(changed.wait(), timeout=0.5)
            except TimeoutError:
                pass

    await room.disconnect()
    secs = rec.write(out / "audio.wav")
    tl.close()
    print(f"recorded {secs:.0f} s, {qi} questions asked")


if __name__ == "__main__":
    asyncio.run(main())
