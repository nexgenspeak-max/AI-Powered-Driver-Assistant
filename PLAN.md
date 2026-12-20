# Hương — AI voice tour guide for Huế

A real-time voice guide that narrates the Huế monuments (Imperial City, the royal tombs, Thiên Mụ
pagoda) in a gentle Huế female voice. When a visitor interrupts with a question it stops, answers,
and resumes the narration where it left off. It narrates in Vietnamese or English and answers
questions in Vietnamese, English, French and Chinese.

Built on the same stack as Czen (LiveKit Agents, Google Chirp 3 STT, OpenAI LLM, ElevenLabs TTS),
reusing its lessons on VAD, endpointing, false interruptions and preemptive generation.

## 1. Goals and acceptance criteria

| # | Criterion | How it is checked |
|---|---|---|
| G1 | Narrates a full tour of at least 8 sites from curated, sourced content | tour runs end to end |
| G2 | Barge-in: the guide stops speaking within 0.5 s of the visitor speaking | log `agent_state`, recording |
| G3 | Answers the question, then resumes from the interrupted sentence (not from the start of the site) with a short bridge ("Mình xin tiếp tục…") | scripted tourist test, 20 interruptions |
| G4 | Answers in the language the visitor used: vi, en, fr, zh | tourist bot asks in each language |
| G5 | Factual answers grounded in the knowledge base; says it does not know rather than inventing | 40-question eval set, ≥ 90% correct, 0 invented dates/names |
| G6 | Turn latency P50 ≤ 1.5 s from end of question to first audio | agent metrics |
| G7 | A 5–8 minute video: guide narrates, an AI tourist interrupts in 4 languages | `video/hue_guide_demo.mp4` |

Non-goals: ticketing, GPS-triggered narration on a real phone, offline mode.

## 2. Architecture

```
 Browser (Vue 3 + livekit-client)          LiveKit Cloud room "hue-tour-*"
 ├─ mic / speaker  ───────────────────────►  ├─ guide agent  (Python, livekit-agents)
 ├─ site card: photo, map, live captions ◄──  │    ├─ Silero VAD + Google Chirp 3 (vi/en/fr/zh)
 └─ language + site picker (data channel)    │    ├─ TourEngine: site → segments → sentences
                                              │    ├─ Q&A: RAG over knowledge base → LLM
 Tourist bot (video only) ─── audio ────────► │    └─ ElevenLabs multilingual TTS (one voice)
 Recorder (video only) ◄── all audio tracks ─ └─ data topic "tour_state" → captions, progress
```

### TourEngine (the core)
- Each site has a narration script split into **segments** (one idea each, 2–4 sentences), written in
  Vietnamese and English from the sources, stored as JSON with citations.
- The engine speaks one sentence at a time with `session.say(..., allow_interruptions=True)` and
  records the index of the sentence being spoken.
- On a real interruption (≥ 0.5 s of speech, false-interruption timeout 0.5 s, as tuned in Czen) the
  engine pauses, the visitor's question goes to the Q&A path, and after the answer it says a short
  bridge in the narration language and continues **from the interrupted sentence**.
- The visitor can also steer: "bỏ qua", "kể thêm về vua Tự Đức", "chuyển sang tiếng Anh",
  "đi tới lăng Khải Định" — handled as LLM tools (`skip_segment`, `go_to_site`, `set_language`,
  `tell_more`).
- Background noise / non-speech transcripts are dropped (same filter idea as Czen's `stt_noise.py`).

### Languages
- STT: Chirp 3 with `languages=[vi-VN, en-US, fr-FR, cmn-Hans-CN]`; the detected language of the
  final transcript decides the answer language.
- Narration language: Vietnamese or English (switchable live). Answers follow the visitor.
- TTS: one ElevenLabs multilingual voice so "Hương" sounds like the same person in every language.

### Knowledge base
- Sources: Wikipedia (vi + en, CC BY-SA 4.0) articles on the Nguyễn dynasty, its 13 emperors, the
  Huế citadel, the Imperial City and its main buildings, the royal tombs, Thiên Mụ, Đàn Nam Giao,
  Điện Hòn Chén, the Perfume River, Nhã nhạc cung đình; UNESCO listing text.
- Pipeline: download → clean → chunk (~400 tokens) → OpenAI embeddings → local vector index.
- Narration scripts are written once from these sources and reviewed by hand; every segment keeps
  the source it came from. Attribution is shown in the app and the video credits.

## 3. Plan

| Phase | Output | Estimate |
|---|---|---|
| P0 Setup | repo, env reuse from Czen, voice chosen | 0.5 day |
| P1 Data | `data/raw` (articles), `data/sites/*.json` (narration vi/en with sources), photos with licences | 1 day |
| P2 Guide agent | TourEngine, Q&A with RAG, tools, multilingual STT/TTS, unit tests for resume logic | 1.5 days |
| P3 Web client | Vue page: site card, captions, language/site picker | 0.5 day |
| P4 Tourist bot + eval | scripted AI tourist (male voice, 4 languages), 40-question eval, latency report | 1 day |
| P5 Video | record room audio + screen, edit to 5–8 min with captions | 0.5 day |
| P6 Write-up | short report for the advisor: design, results, limits | 0.5 day |

Riskiest first: P2's interrupt-and-resume and the Huế voice. A Huế accent is not available in Google
TTS; it depends on an ElevenLabs library voice (the current API key cannot list the library, so the
voice id has to be picked in the ElevenLabs web app).

## 4. Tours

1. Kinh thành Huế & Ngọ Môn · 2. Điện Thái Hòa · 3. Tử Cấm Thành & Thế Miếu (Cửu Đỉnh) ·
4. Chùa Thiên Mụ · 5. Lăng Gia Long · 6. Lăng Minh Mạng · 7. Lăng Thiệu Trị · 8. Lăng Tự Đức ·
9. Lăng Đồng Khánh · 10. Lăng Khải Định · plus an overview of the 13 Nguyễn emperors (1802–1945).
