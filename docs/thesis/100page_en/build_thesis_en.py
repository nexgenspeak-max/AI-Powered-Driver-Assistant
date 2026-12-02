#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build docs/thesis/100page_en/THESIS_EN_TruongBaChinh.docx — English edition of the ~100-page thesis.

Copy of ../100page/build_thesis_100page.py with the same layout, styles and logic, but:
every Vietnamese string translated into English (see TRANSLATION_RULES.md in this folder),
Markdown parsing switched to the English labels (Figure, Table, Chapter, Appendix, Section,
Chapter Summary), and the document proofing language set to English (en-US).

Chapter Markdown files are read from this folder (override with THESIS_EN_MD_DIR); images are
resolved from docs/thesis exactly as in the Vietnamese build. THESIS_OUT overrides the output path.

Stylesheet locked (same as the Vietnamese edition — thesis_mse_docx_rules):
  A4; TNR Unicode; body 13 black justify 1.5; H1 15 bold center; H2/H3 13 bold;
  caption 12 bold; table 11; margins T/B 2.5 L 3.5 R 2 cm; refs/table line 1.0;
  TOC field; bordered tables; cite→bookmark hyperlinks.
"""
from __future__ import annotations

import re
import unicodedata
import shutil
import os
import tempfile
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Inches
from docx.text.paragraph import Paragraph

try:
    from PIL import Image as _PILImage
except Exception:  # pragma: no cover - Pillow optional
    _PILImage = None

HERE = Path(__file__).resolve().parent          # docs/thesis/100page_en (chapter md, output)
ROOT = HERE.parent                                # docs/thesis (images, diagrams, template)
VI_DIR = ROOT / "100page"                         # Vietnamese edition (style template fallback)

# Proofing language written into styles, settings and every run.
DOC_LANG = "en-US"

# English Markdown labels the parser looks for (TRANSLATION_RULES.md, "Markdown structure").
FIGURE_LABEL = "Figure"
TABLE_LABEL = "Table"
CHAPTER_SUMMARY_HEADINGS = ("Chapter Summary",)
# A chapter body stops at any of these second-level headings (notes kept after the chapter text).
CHAPTER_STOP_HEADINGS = ("## References cited", "## Cited references", "## Works cited", "## Self-review")
# Caption line: **Figure 4.1.** text / **Table 4.6.** text / **Figure 5.2a.** text
CAPTION_RE = re.compile(r"^\*\*(Figure|Table)\s+[A-Z]?\d*\.?\d+[a-z]?\.?\*\*")

# Max drawn size for an embedded figure (fits A4 text area after locked margins)
FIG_MAX_W_CM = 14.5
FIG_MAX_H_CM = 13.0
SEQ_MAX_H_CM = 12.0      # sequence diagram: smaller than in the 200-page edition (17) but text stays legible
ROW_CELL_W_CM = 4.6      # phone screenshots laid out 3 per row


def clean_inline(text: str) -> str:
    """Strip leftover Markdown inline syntax so it doesn't show up literally in the DOCX.

    Removes bold/italic asterisks and inline-code backticks; a leading blockquote
    marker is handled by the caller. Emphasis is dropped (single run per paragraph),
    but quoted text keeps its surrounding quotation marks.
    """
    return text.replace("**", "").replace("*", "").replace("`", "")


def is_caption(line: str, label: str) -> bool:
    """True for a bold caption line such as **Figure 4.1.** … or **Table 4.6.** …"""
    m = CAPTION_RE.match(line)
    return bool(m) and m.group(1) == label


def figure_width_cm(img_path: Path, max_w: float = FIG_MAX_W_CM, max_h: float = FIG_MAX_H_CM) -> float:
    """Pick a draw width so portrait phone screenshots don't overflow the page."""
    if _PILImage is None:
        return 12.0
    try:
        with _PILImage.open(img_path) as im:
            w, h = im.size
    except Exception:
        return 12.0
    if not w or not h:
        return 12.0
    aspect = w / h
    width = min(max_w, aspect * max_h)
    return round(width, 2)


CONCLUSION_PARAS = [
    "The thesis has completed all the steps of design science research: specifying requirements for four user groups, reasoning about the architecture from five non-functional requirements through architectural tactics, implementing a usable prototype in the driver app (WebRTC) and over phone calls (SIP) and evaluating it against 19 acceptance criteria (all 19 criteria were evaluated; AC-09 and AC-12 passed in functional testing on real devices).",
    "Answers to the research questions (details in Section 6.12):",
    "- RQ1: The microservices architecture achieves resilience at the component level (none of the 200 fault injections broke the conversation flow), but in-progress sessions are lost when an agent replica is stopped. With simulated AI providers, latency did not increase as the number of concurrent sessions grew from 1 to 40; the limiting factor is memory (each additional session requires 150–430 MB, depending on load; a task with 2 GB of memory can hold only two to three sessions). AC-16 passed in the simulated environment but has not been verified on AWS with real AI providers.",
    "- RQ2: In the first measurement run (120 turns, 15 November 2026), the P95 latency to first audio was 2.58 s, missing the 2 s threshold. After the filler phrase mechanism was fixed, over 200 turns the P50 was 1.79 s and the P95 was 1.99 s, narrowly meeting the threshold; the filler phrase was played in 44.5% of turns, while the time to the actual answer did not decrease (P95 2.90 s). Two stages dominate latency in nearly equal measure, each taking about 1 s at the median: waiting for STT to return the final result of the utterance and waiting for the LLM to generate its first token; both are performed by external AI providers.",
    "- RQ3: The word error rate rose from 3.1% to 7.3% under simulated cabin noise; with one reader and 22 sentences, this result only indicates a trend.",
    "- RQ4: In 37/43 turns (86.0%) the agent selected the correct tool, and 32/43 (74.4%) were completed correctly on the first attempt; the confidence intervals are wide because of the small sample size, and there was only one grader. The main errors were choosing the wrong action (caused by a shortcut branch that has since been removed), using incorrect parameters and replying without actually performing the action. For usability (AC-14), 100% of risky actions have a confirmation step; the checklist of behaviors while driving reached 6/6 after one round of fixes.",
    "Main contributions: a reference architecture derived from the non-functional requirements; a conversational agent developed by the author on top of LiveKit Agents (Section 4.6.1); an open-source prototype, together with a set of user interface designs and screen flows for each user group (the design/ folder, Section 4.8), a demonstration video and an installation guide (Section 5.8); an evaluation framework tied to the acceptance criteria; and evidence that latency is dominated by two stages performed by the AI providers (the final STT result and the first LLM token), while the way the services are divided adds almost no latency as the number of sessions grows (in the simulated environment).",
    "Limitations and future work:",
    "- Latency only narrowly meets the threshold, and only thanks to the filler phrase (NFR-02): try an STT provider that returns final results faster, a faster language model or an end-to-end speech model to shorten the time to the actual answer; repeat the measurement on other days, with real speakers and with turns that place calls, send SMS messages or change trip status.",
    "- Scalability has only been measured in a simulated environment (NFR-03): repeat SC-01 and SC-02 on LiveKit Cloud and Fargate with real AI providers; configure auto-scaling based on memory usage or the number of sessions.",
    "- Hang faults make the driver wait 6–8 s, and in-progress sessions are lost when a replica is stopped (NFR-04): shorten the timeouts, keep at least two replicas, request a new token automatically and measure the end-to-end recovery path.",
    "- Two implementation defects (logs containing full phone numbers, error messages exposing technical information) were fixed, and the fixes passed re-testing (Tables 6.12 and 6.9): delete the old logs and automate the log-scanning step.",
    "- The system has not been fully deployed on AWS (Section 5.6.1): deploy all the stacks and re-measure on Lambda, API Gateway and Fargate.",
    "- Small sample sizes, with only one reader (RQ3) and one grader (RQ4): add more readers and noise levels; use two independent graders and report the inter-rater agreement coefficient.",
    "- Recording the video with real voices (Section 5.8) revealed two weaknesses in turn-taking: when the driver pauses for breath mid-sentence, one request is split into two turns, and if the second part arrives just as the agent is switching to the customer call, the call is canceled. The end-of-turn timeout can now be adjusted through configuration without changing the default measured in Chapter 6; add an end-of-turn detector that supports Vietnamese and a mechanism that prevents interruptions during call handoff.",
    "- SMS messages have not yet been delivered to Vietnamese subscribers (AC-11 has passed only in testing): register a sender ID with Twilio; verify the X-Twilio-Signature header at the webhook (Section 6.13).",
    "- AC-09 (wake word) and AC-12 (dispatcher sending a trip offer to a driver) passed in functional testing on real devices but have no quantitative measurements yet, and the English language pack has not been evaluated quantitatively either: measure the correct-wake and false-wake rates, automate testing of the trip offer flow and measure the word error rate and latency in English.",
    "- There is no user study yet (the requirements have only been checked through informal conversations with drivers, Section 3.1): run a structured survey to validate the requirement set; conduct a controlled experiment with drivers in a simulated driving scenario, measuring task completion time, the number of glances at the screen and cognitive load.",
]

APPENDIX_A_INTRO = (
    "Table A.1 lists the 48 tools (function tools) of the Vietnamese language pack: 42 tools for the in-app driver "
    "session and 7 tools for the customer self-booking web session (answer_app_faq is shared by both; confirm_trip and "
    "reject_trip belong to the driver group and are the only two tools available in the trip offer session). The customer "
    "self-booking web session is outside the scope of the thesis (Section 3.5). The English language pack has the same "
    "set of 42 driver tools. Tool names are kept exactly as in the source code (voicebot/locales/vn/tools_definition.py)."
)

APPENDIX_A_TOOLS = [
    ("check_upcoming_trips", "Count or list upcoming trips by scope and by day."),
    ("create_walkup_trip", "Create a trip with confirmed status for a walk-up customer."),
    ("refresh_latest_data", "Fetch the latest data for the topic just answered."),
    ("get_current_trip_info", "Information on the ongoing trip: customer, pickup – drop-off points, fare, status."),
    ("suggest_next_stop", "Suggest the next pickup/drop-off point based on location and schedule."),
    ("get_optimal_route", "Propose the order in which to visit stops, based on road distance."),
    ("get_trip_traffic", "Traffic conditions and estimated travel time of the trip."),
    ("update_trip_status", "Update the progress of an accepted trip."),
    ("call_customer", "Call the trip's customer."),
    ("call_custom_number", "Step 1: repeat the number read out by the driver for confirmation."),
    ("confirm_call_custom_number", "Step 2: call the read-out number after the driver confirms."),
    ("find_contact", "Step 1: find a contact by name to call."),
    ("select_contact_match", "Choose the right person when several contacts share the same name."),
    ("confirm_contact_call", "Final step: call the confirmed person in the contacts."),
    ("send_sms_to_customer", "Send an SMS to the customer of the active trip."),
    ("send_sms_to_custom_number", "Step 1: repeat the number and SMS content read out by the driver for confirmation."),
    ("confirm_send_sms_to_custom_number", "Step 2: send the SMS after the number and content are confirmed."),
    ("find_contact_to_message", "Step 1: find a person in the contacts to message."),
    ("select_contact_match_for_sms", "Choose the right person when searching the contacts to message."),
    ("confirm_send_sms_to_contact", "Final step: send the message to the confirmed person."),
    ("get_customer_location", "Get the customer's current pickup location."),
    ("confirm_trip_with_customer", "Send a trip confirmation SMS to the customer."),
    ("summarize_last_call", "Read out the summary of the most recent call with the customer."),
    ("check_customer_call_status", "Check whether the background customer call is still in progress."),
    ("create_reminder", "Set a reminder before the pickup time."),
    ("request_cancel_trip", "Step 1: ask for confirmation before canceling the trip."),
    ("confirm_cancel_trip", "Step 2: cancel the trip after the driver confirms."),
    ("get_today_earnings", "Today's earnings: revenue, number of trips, bonuses, online hours."),
    ("get_earnings_summary", "Earnings by period: 7 days, 30 days, yesterday, last week."),
    ("check_trip_history", "Count completed/canceled trips today, yesterday or over the past 7 days."),
    ("get_driver_stats", "Driver statistics: rating, acceptance rate, completion rate."),
    ("get_active_bonuses", "Read out the bonuses and incentives currently in effect."),
    ("get_driver_status", "Report whether the driver is online or offline (view only)."),
    ("get_vehicle_info", "Read out the registered vehicle type, license plate and vehicle name."),
    ("report_customer_no_show", "Report that the customer did not show up at the pickup point."),
    ("report_trip_issue", "Report an issue during the trip."),
    ("extend_wait_time", "Ask for more time to wait for the customer."),
    ("set_driver_status", "Switch the driver status between online and offline."),
    ("confirm_trip", "Accept the new trip being offered."),
    ("reject_trip", "Decline the new trip being offered."),
    ("book_trip", "Book a new trip for the customer (customer self-booking web session)."),
    ("get_my_trip", "Show the customer the current trip: status, driver, estimated time."),
    ("request_cancel_my_trip", "Step 1: ask for confirmation before the customer cancels the trip."),
    ("confirm_cancel_my_trip", "Step 2: cancel the trip after the customer confirms."),
    ("get_driver_eta", "Driver's estimated arrival time and location (customer session)."),
    ("call_driver", "Connect the customer with the driver by phone."),
    ("answer_app_faq", "Look up the user guide to answer questions about the app."),
    ("end_conversation", "End the call with the assistant on request."),
]

APPENDIX_B_INTRO = (
    "This appendix quotes several turns verbatim from session logs to illustrate the STT → LLM tool call → TTS "
    "flow and the filler phrase. Scenario B.1 is taken from a session of the second latency measurement run on "
    "15 November 2026 (Section 6.4), in which the speaker was a virtual driver and the test account had no trips that day. "
    "Notes in square brackets state what the agent did in that turn and the time from when the driver finished "
    "speaking to the agent's first audio."
)

# Utterances stay in Vietnamese in quotes, followed by an English translation in parentheses.
APPENDIX_B_DIALOGUES = [
    (
        "Scenario B.1 — Questions and Answers with a Filler Phrase (In-App Session, 15 November 2026)",
        [
            "Assistant: \"Chào bạn, mình là Czen, trợ lý AI của bạn.\" (Hello, I'm Czen, your AI assistant.)",
            "Assistant: \"Hôm nay bạn chưa có chuyến nào, thu nhập đang là 0đ. Cần gì bạn cứ nói nhé.\" (You don't have any trips yet today, and your earnings are 0đ. Just tell me if you need anything.)",
            "Driver: \"Hôm nay có thưởng không?\" (Are there any bonuses today?) [tool call to look up incentives; 1.58 s]",
            "Assistant: \"Đang có một ưu đãi: Vùng trung tâm — tăng giá 1.2x, 20%, đến 23:59 hôm nay.\" (There is one incentive: Central zone — 1.2x surge, 20%, until 23:59 today.)",
            "Driver: \"Bạn có thể giúp gì?\" (What can you help with?) [the LLM produced its first token before 1.6 s, so no filler phrase was played, but the audio arrived slightly late; 2.01 s]",
            "Assistant: \"Mình xem chuyến, điểm đón, giao thông, thu nhập, thưởng và hỗ trợ thao tác gọi nhắn khách trong app nha.\" (I can check trips, pickup points, traffic, earnings and bonuses, and help you call or message customers in the app.)",
            "Driver: \"Làm sao để gọi khách?\" (How do I call a customer?) [the LLM had produced no token by 1.6 s, so the reply began with a filler phrase; 1.79 s]",
            "Assistant: \"Đợi mình một chút… Bạn mở chuyến đang chạy, bấm Gọi khách rồi chọn gọi bằng ứng dụng; nếu muốn mình gọi hộ, nói 'gọi khách'.\" (Give me a moment… Open the ongoing trip, tap 'Gọi khách' (Call customer), then choose to call through the app; if you want me to call for you, say 'gọi khách' (call customer).)",
            "Driver: \"Tôi hủy chuyến thì làm thế nào?\" (How do I cancel a trip?) [filler phrase, then a tool call to look up the user guide; 1.80 s]",
            "Assistant: \"Đợi mình một chút… Bạn có thể hủy chuyến bằng cách nhấn nút hủy trên ứng dụng hoặc nói với AI 'Tôi muốn hủy chuyến'. AI sẽ hỏi xác nhận trước khi thực hiện hủy.\" (Give me a moment… You can cancel a trip by tapping the cancel button in the app or by telling the AI 'Tôi muốn hủy chuyến' (I want to cancel the trip). The AI will ask for confirmation before canceling.)",
            "Driver: \"Trời mưa lái sao cho an toàn?\" (How do I drive safely in the rain?) [out of scope; the LLM declined and asked a follow-up question; 1.78 s]",
            "Assistant: \"Mình chưa hỗ trợ tư vấn an toàn giao thông; bạn xem hướng dẫn trên ứng dụng bản đồ hoặc gọi hotline, bạn đang hỏi để chuẩn bị cho chuyến nào?\" (I can't give traffic safety advice yet; please check the guidance in your map app or call the hotline. Which trip are you preparing for?)",
        ],
    ),
    (
        "Scenario B.2 — Accepting a Trip through a Trip Offer Phone Call (a Session with Only the Two Tools for Accepting and Declining Trips)",
        [
            "Assistant: \"Có chuyến mới đón tại 88 Pasteur, Quận 3. Bạn có nhận chuyến này không?\" (There is a new trip with a pickup at 88 Pasteur, District 3. Will you accept this trip?)",
            "Driver: \"Xác nhận nhận chuyến.\" (Confirmed, I accept the trip.) [tool call to accept the trip]",
            "Assistant: \"Đã nhận chuyến. Chúc bạn đi đường an toàn.\" (Trip accepted. Have a safe drive.)",
        ],
    ),
]

APPENDIX_D_INTRO = (
    "Table D.1 summarizes the main configuration of the conversational agent. Non-secret configuration is in "
    "envs/config.<environment>.toml; secret keys are in .env and are not committed to the source repository "
    "(sample files: envs/config.example.toml, envs/.env.example). The last column gives the current configuration "
    "value; any value that differed when the real conversation sessions were measured (Section 6.2.1) is noted "
    "alongside. Load tests and fault injection use simulated AI providers (Section 6.2.2)."
)

APPENDIX_D_ENV = [
    ("AGENT_LANG", "Default language pack of the agent", "vn (alternative: en)"),
    ("STT_PROVIDER", "Speech recognition provider", "google (alternatives: openai / deepgram / inference)"),
    ("GOOGLE_STT_MODEL", "Google STT model", "chirp_3"),
    ("STT_LANGUAGE", "Recognition language (BCP-47)", "vi-VN"),
    ("LLM_PROVIDER", "Language model provider", "openai (alternatives: gemini / kimi)"),
    ("LLM_MODEL", "Language model", "gpt-5.6-luna"),
    ("TTS_PROVIDER", "Speech synthesis provider", "elevenlabs, model eleven_v4_turbo, voice Kiều Linh (female, Southern accent); the 5–6 September 2026 measurement run used google (alternatives: gemini / openai)"),
    ("GOOGLE_TTS_VOICE", "Vietnamese voice of Google TTS (fallback)", "vi-VN-Chirp3-HD-Kore"),
    ("GOOGLE_TTS_SPEAKING_RATE", "Speaking rate", "0.95"),
    ("GOOGLE_TTS_PITCH", "Voice pitch", "-2.0"),
    ("STT_FALLBACK, LLM_FALLBACK, TTS_FALLBACK", "Fallback providers (comma-separated list)", "TTS_FALLBACK = google; no fallback configured for STT and LLM in the measurement run"),
    ("EXTERNAL_API_SERVICE_URL", "Address of the Trip and Dispatch Service", "http://localhost:8002 (local)"),
    ("CALL_RECORDS_SERVICE_URL", "Address of the Call Records Service", "http://localhost:8001 (local)"),
    ("LIVEKIT_URL", "LiveKit Cloud address", "wss://<project-name>.livekit.cloud"),
]

# Appendix C — UI screenshot gallery (original images; any redaction is done directly in the DOCX if needed)
APPENDIX_C_FIGURES = [
    ("thesis_screenshots/register.jpg", "Figure C.1. Registering as a driver."),
    ("thesis_screenshots/chuyenmoi_offer.jpg", "Figure C.2. Trip offer sheet: fare, 30-second countdown, route."),
    ("thesis_screenshots/trolyczen2.jpg", "Figure C.3. Assistant panel while connecting, with quick suggestions."),
    ("thesis_screenshots/trolyczen_goiy.jpg", "Figure C.4. Quick suggestions below the assistant's greeting."),
    ("thesis_screenshots/caidattroly.jpg", "Figure C.5. Assistant settings: language, customer call mode, hands-free."),
    ("thesis_screenshots/caidattroly2.jpg", "Figure C.6. Settings for the customer reminder radius and stop suggestions."),
    ("thesis_screenshots/mapdetails.jpg", "Figure C.7. Navigation screen on the map."),
    ("thesis_screenshots/chuyendidangchay.jpg", "Figure C.8. Trips tab: optimized route and trip cards (customer numbers blurred)."),
    ("thesis_screenshots/themchuyen2.jpg", "Figure C.9. The driver creates a trip for a walk-up customer."),
    ("thesis_screenshots/profile.jpg", "Figure C.10. Driver profile and operating metrics."),
    ("thesis_screenshots/thunhap.jpg", "Figure C.11. Earnings by period and trip history."),
    ("thesis_screenshots/admin/bangchuyen.png", "Figure C.12. Admin console: trip dispatch board and driver assignment."),
    ("thesis_screenshots/admin/taochuyen.png", "Figure C.13. Admin console: the dispatcher creates a trip from a customer request."),
    ("thesis_screenshots/admin/taixe.png", "Figure C.14. Admin console: driver list and account locking."),
    ("thesis_screenshots/admin/khachhang.png", "Figure C.15. Admin console: customer list."),
    ("thesis_screenshots/admin/nhatkicuocgoi.png", "Figure C.16. Admin console: call log with summaries."),
    ("thesis_screenshots/superadmin/tongquan2.png", "Figure C.17. Monitoring console: status of the backend services (6/6)."),
    ("thesis_screenshots/superadmin/config.png", "Figure C.18. Monitoring console: STT – LLM – TTS chain configuration by language pack."),
    ("thesis_screenshots/superadmin/logs.png", "Figure C.19. Monitoring console: real-time logs, with TTFB latency."),
    ("thesis_screenshots/superadmin/cuocgoi.png", "Figure C.20. Monitoring console: call records and summaries."),
    ("thesis_screenshots/superadmin/baocaongay.png", "Figure C.21. Monitoring console: daily operations report, aggregate metrics (data from 18 October 2026)."),
    ("thesis_screenshots/superadmin/baocaongay_xuhuong.png", "Figure C.22. Monitoring console: answers scored as incorrect and the 7-day trend (data from 18 October 2026)."),
]
APPENDIX_A_GROUPS = [
    ("Trips and schedule (driver)", ["check_upcoming_trips", "create_walkup_trip", "refresh_latest_data", "get_current_trip_info",
        "suggest_next_stop", "get_optimal_route", "get_trip_traffic", "update_trip_status", "get_customer_location",
        "confirm_trip_with_customer", "create_reminder", "request_cancel_trip", "confirm_cancel_trip",
        "report_customer_no_show", "report_trip_issue", "extend_wait_time", "confirm_trip", "reject_trip"]),
    ("Phone calls (driver)", ["call_customer", "call_custom_number", "confirm_call_custom_number", "find_contact",
        "select_contact_match", "confirm_contact_call", "summarize_last_call", "check_customer_call_status"]),
    ("SMS messaging (driver)", ["send_sms_to_customer", "send_sms_to_custom_number", "confirm_send_sms_to_custom_number",
        "find_contact_to_message", "select_contact_match_for_sms", "confirm_send_sms_to_contact"]),
    ("Earnings, statistics and profile (driver)", ["get_today_earnings", "get_earnings_summary", "check_trip_history",
        "get_driver_stats", "get_active_bonuses", "get_vehicle_info"]),
    ("Status and session (driver)", ["get_driver_status", "set_driver_status", "answer_app_faq", "end_conversation"]),
    ("Customer self-booking web session", ["book_trip", "get_my_trip", "request_cancel_my_trip", "confirm_cancel_my_trip",
        "get_driver_eta", "call_driver"]),
]
assert sorted(n for _, ns in APPENDIX_A_GROUPS for n in ns) == sorted(n for n, _ in APPENDIX_A_TOOLS)

# The thesis prints only eight main images; all 22 are in docs/thesis/supplement/anh_giao_dien.md.
_APPENDIX_C_KEEP = (
    "chuyenmoi_offer.jpg", "caidattroly.jpg", "chuyendidangchay.jpg", "admin/bangchuyen.png",
    "admin/nhatkicuocgoi.png", "superadmin/tongquan2.png", "superadmin/baocaongay.png",
    "superadmin/baocaongay_xuhuong.png",
)
APPENDIX_C_FIGURES = [
    (p, re.sub(rf"^{FIGURE_LABEL} C\.\d+", f"{FIGURE_LABEL} C.{i}", c))
    for i, (p, c) in enumerate(
        [(p, c) for p, c in APPENDIX_C_FIGURES if p.endswith(_APPENDIX_C_KEEP)], 1
    )
]
assert len(APPENDIX_C_FIGURES) == len(_APPENDIX_C_KEEP)

# Appendix C uses the image set in the design/ folder (same D/A/S screen codes as the flow diagram in
# Figure 4.13 and the Figma file), with 20 representative screens; all 43 screens are in design/ and Figma.
_DESIGN = "../../design/screens/"
APPENDIX_C_FIGURES = [
    (_DESIGN + p, f"{FIGURE_LABEL} C.{i}. {c}")
    for i, (p, c) in enumerate([
        ("driver/D02_login.jpg", "D02 – Login"),
        ("driver/D03_register.jpg", "D03 – Driver registration"),
        ("driver/D05_home_navigation.jpg", "D05 – Turn-by-turn navigation"),
        ("driver/D07_add_trip.jpg", "D07 – Adding a walk-up trip"),
        ("driver/D08_earnings.jpg", "D08 – Earnings by period"),
        ("driver/D09_profile.jpg", "D09 – Profile and operating metrics"),
        ("driver/D10_assistant_settings.jpg", "D10 – Assistant settings"),
        ("driver/D21b_qa_and_status.jpg", "D21 – Asking about the number of trips and earnings"),
        ("driver/D21d_arrived_after_moving.jpg", "D21 – Reporting arrival after reaching the pickup point"),
        ("dispatcher/A04_create_trip.jpg", "A04 – Dispatcher console: creating a trip from a customer request"),
        ("dispatcher/A03_live_map.jpg", "A03 – Dispatcher console: map of online drivers"),
        ("dispatcher/A07_call_logs.jpg", "A07 – Dispatcher console: call log with summaries"),
        ("sysadmin/S02_overview.jpg", "S02 – Monitoring console: status of the six services"),
        ("sysadmin/S07_logs.jpg", "S07 – Monitoring console: logs by service and room"),
        ("sysadmin/S06_daily_report.jpg", "S06 – Monitoring console: daily operations report"),
        ("../../docs/thesis/thesis_screenshots/superadmin/baocaongay_xuhuong.png",
         "S06 – Monitoring console: answers scored as incorrect and the 7-day trend (data from 18 October 2026)"),
    ], 1)
]

# Appendix C contact sheet: phone screenshots 3 per row, web pages 2 per row
APPENDIX_C_PHONE = [(p, c) for p, c in APPENDIX_C_FIGURES if "/driver/" in p]
APPENDIX_C_WEB = [(p, c) for p, c in APPENDIX_C_FIGURES if "/driver/" not in p]
APPENDIX_C_BACKUP_LINK = (
    "This appendix also shows screens beyond those in the main body (Figures 5.1–5.3); the screen codes (D, A, S) match the screen flow diagram in Figure 4.13. "
    "All 43 screens at original resolution and the flow diagrams of the four user groups are in the design folder "
    "of the source repository (https://github.com/nexgenspeak-max/AI-Powered-Driver-Assistant/tree/master/design) "
    "and on Figma (https://www.figma.com/design/LpzMSR0au7GgBAxSu5NkZ7)."
)

# Appendix E — requirements traceability matrix (Requirements Traceability Matrix)
APPENDIX_E_RTM = [
    # (ID, RQ, component, sequence, main implementation, Ch.6 scenario, result)
    ("FR-T01, FR-T02", "RQ4", "Agent; Trip and Dispatch Service", "S2, S3", "check_upcoming_trips, get_current_trip_info; routes/drivers.ts", "UC01", "Table 6.7"),
    ("FR-T03", "RQ4", "Agent; Trip and Dispatch Service", "S3", "update_trip_status; routes/trips.ts", "UC03", "Insufficient samples"),
    ("FR-T04", "RQ4", "Trip and Dispatch Service; LiveKit SIP", "S4", "confirm_trip, reject_trip; dispatchService.ts", "UC02", "Table 6.7"),
    ("FR-T05", "RQ4", "Agent; Trip and Dispatch Service", "S3", "request_cancel_trip, confirm_cancel_trip", "UC05", "Table 6.9"),
    ("FR-T06, FR-T07", "RQ4", "Trip and Dispatch Service; map service", "S3 (tool call pattern)", "create_walkup_trip; suggest_next_stop, get_optimal_route, get_trip_traffic; routeOptimizationService.ts", "UC16", "Automated tests passed: test_create_walkup_trip (2 cases), traffic in test_f7_f12_driver_tools and test_f1_f12_text_checklist; stop order: Table 6.14"),
    ("FR-C01, FR-C02", "RQ4", "Agent; Trip and Dispatch Service; LiveKit SIP", "S5", "call_customer, call_custom_number; callService.ts", "UC04", "Tables 6.7 and 6.13"),
    ("FR-C03", "RQ4", "Trip and Dispatch Service; Messaging Service", "S5", "send_sms_to_customer; smsService.ts", "UC04", "Table 6.13 (tests passed); Table 6.11 (RS-04); no real message delivered to Vietnamese subscribers yet (Section 6.13)"),
    ("FR-C04", "RQ4", "Trip and Dispatch Service", "S3 (tool call pattern)", "get_customer_location", "UC15", "Table 6.12"),
    ("FR-C05", "RQ4", "Call Records Service", "S6", "summarize_last_call; conversation_service.py", "UC04", "Table 6.13"),
    ("FR-W01, FR-W02", "RQ4", "Agent; Trip and Dispatch Service", "S3 (tool call pattern)", "create_reminder, extend_wait_time", "UC15", "Automated tests passed: wait extension 3 cases (test_trip_on_route_actions); reminders 4 cases (test_create_reminder)"),
    ("FR-I01, FR-I02", "RQ4", "Trip and Dispatch Service", "S3 (tool call pattern)", "report_customer_no_show, report_trip_issue", "UC06", "Table 6.9"),
    ("FR-E01, FR-E02", "RQ4", "Trip and Dispatch Service", "S3 (tool call pattern)", "get_today_earnings, get_earnings_summary, set_driver_status", "UC08", "Table 6.7"),
    ("FR-F01", "RQ4", "Agent (knowledge retrieval)", "S3 (tool call pattern)", "answer_app_faq; app/rag", "UC07", "Table 6.7"),
    ("FR-L01", "Outside the RQs (compliance check)", "Agent", "S2 (language chosen when the session opens)", "voicebot/locales/vn, voicebot/locales/en", "All driver UCs", "Automated tests passed: test_locale_loader, test_locale_service, test_session_lang, test_tool_parity (17 cases); English word error rate not yet measured"),
    ("FR-L02", "RQ4", "Agent", "S3 (silence tracking between turns)", "Silence tracking in session.py", "UC09", "Table 6.9"),
    ("FR-L03", "RQ4", "Agent", "S4", "Tool set by session type in locales/*/agent.py", "UC02", "Table 6.7"),
    ("FR-A01", "Outside the RQs (compliance check)", "Driver app", "S2", "wakeWordService.ts", "UC10", "Functional testing on real devices passed (Table 6.15); correct-wake and false-wake rates not yet measured quantitatively"),
    ("FR-A02", "Outside the RQs (compliance check)", "Agent", "S5", "Phrase that ends direct-talk mode", "UC04", "Automated tests passed: choosing direct-talk mode (test_outbound_call_modes, 9 cases); end phrase and handing control back to the assistant (test_bridge_end_phrase, 4 cases)"),
    ("FR-K01, FR-K04", "RQ4", "Agent (background customer call, agent-call mode); Call Records Service", "S5", "Room custcall-…; test_customer_outbound_opening, test_record_customer_request, test_customer_call_faq", "UC12", "Table 6.13"),
    ("FR-K02", "RQ4", "Agent; LiveKit SIP", "S5", "Direct-talk (bridge) mode; test_outbound_call_modes", "UC12", "Table 6.13"),
    ("FR-K03", "RQ4", "Trip and Dispatch Service; Messaging Service", "S5", "confirm_trip_with_customer, send_sms_to_customer", "UC13", "Table 6.11 (RS-04, error path)"),
    ("FR-Q01 to FR-Q05", "Outside the RQs (compliance check)", "Operations admin console; Trip and Dispatch Service; Identity Service; Call Records Service", "S4", "admin-panel: TripBoardPage, CreateTripPage, DriversPage, CustomerPage, CallLogsPage", "UC14, UC17", "Figures C.12–C.16"),
    ("FR-S01 to FR-S03", "Outside the RQs (compliance check)", "System monitoring console; Operations Monitoring Service", "Flow ⑰ (Table E.1)", "super-admin-panel: OverviewPage, AgentPage, LogsPage", "UC18", "Figures C.17–C.19"),
    ("FR-O01, FR-O02", "Outside the RQs (compliance check)", "Operations Monitoring Service; Call Records Service; agent", "S7", "session_metrics.py; ops-service/src/services/reports; ReportsPage.tsx", "UC11", "Table 6.13"),
    ("NFR-01", "RQ4", "Agent", "S3", "Session classification; actions awaiting confirmation; error messages (test_call_error_message)", "Behavior checklist", "Table 6.9 (passed after one round of fixes)"),
    ("NFR-02", "RQ2", "Agent; AI providers", "S2, S3", "turn_filler.py; prefetch.py; context_store.py", "UC01, UC03, UC04, UC07", "Tables 6.3 and 6.4"),
    ("NFR-03", "RQ1", "Agent (ECS); Lambda functions; DynamoDB", "S2 (agent replica assignment)", "infra/llm-orchestrator/cfn.yaml (DesiredCount); infra/*/sam.yaml", "SC-01 to SC-03", "Table 6.10 (passed in the simulated environment)"),
    ("NFR-04", "RQ1", "Agent; Call Records Service; AI providers", "S3, S6", "providers/fallback.py; backend_api.py; conversation_service.py", "RS-01 to RS-05", "Table 6.11"),
    ("NFR-05", "Outside the RQs (compliance check)", "Identity Service; all services", "S1", "tokenService.ts; JWT verification middleware; NoEcho parameters; phone number masking in logger/format", "Security checklist", "Table 6.12 (passed after one round of fixes)"),
    ("CON-01", "Outside the RQs (compliance check)", "Agent", "S3", "backend_api.py", "Source code review", "Table 6.12"),
    ("CON-02", "Outside the RQs (compliance check)", "All services", "All sequences", "Separate DynamoDB tables per stack", "Configuration review", "Table 5.6"),
    ("CON-03", "Outside the RQs (compliance check)", "Identity Service", "S1", "tokenService.ts", "Source code review", "Table 6.12"),
    ("CON-04", "Outside the RQs (compliance check)", "All services", "Flow ⑱ (Table E.1)", "Logs tagged with room ID and conversation ID", "Log review", "Table 6.12"),
]



# Appendix F — reproducing the experimental results
APPENDIX_F_INTRO = (
    "Table F.1 lists the scripts and commands that regenerate the main groups of results in Chapter 6; the scripts are "
    "in docs/thesis and docs/thesis/experiments (Section 5.2). Load tests and fault injection were run in an isolated "
    "environment (simulated database, fake AWS credentials, simulated phone numbers), without calling AWS or external providers."
)
APPENDIX_F_ROWS = [
    ("Response latency and per-stage latency (Tables 6.3 and 6.4)",
     "docs/thesis/experiments/latency_20261115: audio_probe.py (measurement); python3 analyze.py turns_inline_filler.jsonl agent_metrics_inline_filler.txt (recomputes the second run)",
     "Two runs of the virtual driver on 15 November 2026 (120 and 200 turns); metric lines extracted from the agent log",
     "P50, P90, P95 by three measurement methods; per-stage latency"),
    ("Word error rate (Table 6.6)",
     "python3 docs/thesis/compute_wer.py --room <room ID> --label A|B",
     "STT log of the session reading the 22 reference sentences",
     "WER by audio condition"),
    ("SC-03 – API load test (Section 6.8, for reference)",
     "docs/thesis/experiments/sc03_setup.sh; sc03_run.sh; python3 sc03_analyze.py",
     "bench-trips table (200 simulated drivers × 3 trips) on simulated DynamoDB; k6",
     "P50, P95 by number of virtual users; error rate"),
    ("RS-01, RS-02, RS-04 – component-level fault injection (Table 6.11)",
     "PYTHONPATH=. .venv/bin/python docs/thesis/experiments/rs_component_faults.py --trials 20 (run in src/backend/llm-orchestrator)",
     "Fault injection server returning 503, hanging or refusing connections",
     "Share of passing turns; time until the agent reports the error"),
    ("RS-05 – LLM provider fallback (Table 6.11)",
     ".venv/bin/python docs/thesis/experiments/rs05_provider_fallback.py --trials 30 (run in src/backend/llm-orchestrator)",
     "LiveKit Agents FallbackAdapter with simulated providers",
     "Success rate; time to first token on switchover"),
    ("SC-01, SC-02 – concurrent conversation sessions (Table 6.10)",
     "LiveKit server: docker run livekit/livekit-server --dev; python3 experiments/fake_ai_server.py; source experiments/sc_agent_env.sh; agent replica: python -m app.main start or experiments/bench_worker.py; python3 experiments/sc_sessions.py --levels 1 5 10 20 40",
     "Real agent, simulated AI providers (STT 0.3 s, LLM 0.8 s, TTS 0.2 s), lk perf agent-load-test",
     "Sessions served; P50, P95 response latency; session join time; CPU, RAM"),
    ("RS-03 – stopping an agent replica (Table 6.11)",
     "python3 docs/thesis/experiments/rs03_replica_kill.py --trials 10 (run in src/backend/llm-orchestrator, same environment as SC-01)",
     "Two agent replicas; SIGKILL of the replica serving the session",
     "New sessions served; in-progress sessions retained; replica recovery time"),
    ("Re-checking logs after phone number masking (Table 6.12, row 4)",
     ".venv/bin/python docs/thesis/experiments/log_masking_check.py --trials 20 (run in src/backend/llm-orchestrator)",
     "Re-run RS-01, RS-02, RS-04 with DEBUG-level logs; replay old logs through the masking function",
     "Number of occurrences of full phone numbers (expected 0)"),
    ("Stop ordering (Table 6.14)",
     "node docs/thesis/experiments/route_opt_quality.js (run in src/backend/external-api-service)",
     "600 randomly generated stop sets, seed 20261013",
     "Share of optimal solutions; distance gap versus the optimum and versus list order"),
    ("Tool call accuracy, completion rate and error classification (Tables 6.7 and 6.8)",
     "Manual scoring according to docs/thesis/ch6_manual_scoring.md (criteria, per-session scoring sheet)",
     "Agent logs agent.*.log from 5–6 September 2026, 13 sessions, 43 turns; one grader",
     "Correct tool; completed on the first attempt; error code"),
    ("Tool choice evaluation with the real model (Section 6.11)",
     ".venv/bin/python -m app.voicebot.testing.tool_choice_eval [number of runs] (run in src/backend/llm-orchestrator; requires OPENAI_API_KEY)",
     "23 sample utterances, each run 12 times with the real model",
     "Number of turns with the correct tool and parameters"),
    ("Customer flows and daily report (Table 6.13)",
     "pytest in src/backend/llm-orchestrator (733 cases, including test_send_sms_flow); npm run verify:ops; npm run verify:records; npm run verify:sms (two services); npm run verify:logger",
     "Automated test suite",
     "Pass/fail results"),
]

# Appendix D — English–Vietnamese glossary. The second column deliberately keeps the Vietnamese term
# (that is the purpose of this glossary); explanatory notes inside it are translated into English.
APPENDIX_G_TERMS = [
    ("Acceptance criterion", "Tiêu chí chấp nhận", "ISTQB (n.d.)"),
    ("Architectural driver", "Động lực kiến trúc", "Bass et al. (2021)"),
    ("Architectural pattern", "Mẫu kiến trúc", "Bass et al. (2021)"),
    ("Architectural tactic", "Chiến thuật kiến trúc", "Bass et al. (2021)"),
    ("Artifact (design science)", "Sản phẩm thiết kế", "Hevner et al. (2004)"),
    ("Availability", "Tính sẵn sàng", "ISO/IEC (2023)"),
    ("Bounded context", "Ngữ cảnh giới hạn", "Newman (2021)"),
    ("Cold start", "Khởi động nguội", "Jonas et al. (2019)"),
    ("Hallucination", "Bịa thông tin (information produced by the model that is not in the data)", "Section 2.1"),
    ("System prompt", "Lời nhắc hệ thống", "Section 4.5.3"),
    ("Token", "Token (the basic unit of text that a language model processes and generates)", "Section 2.1"),
    ("Webhook", "Webhook (a callback from an external service into the system to report an event)", "Section 4.5.5"),
    ("Cascaded pipeline", "Chuỗi xử lý theo tầng", "Section 2.1"),
    ("Conclusion validity", "Độ tin cậy của kết luận", "Wohlin et al. (2012)"),
    ("Construct validity", "Độ tin cậy cấu trúc", "Wohlin et al. (2012)"),
    ("Design for failure", "Thiết kế cho lỗi", "Lewis & Fowler (2014)"),
    ("Design science research", "Nghiên cứu khoa học thiết kế", "Hevner et al. (2004)"),
    ("End-of-utterance detection", "Phát hiện kết thúc phát ngôn", "Skantze (2021)"),
    ("External validity", "Độ tin cậy bên ngoài", "Wohlin et al. (2012)"),
    ("Failure", "Sự cố", "Bass et al. (2021)"),
    ("Fault", "Lỗi", "Bass et al. (2021)"),
    ("Fault injection", "Tiêm lỗi", "Section 6.2.2"),
    ("Fault tolerance", "Khả năng chịu lỗi", "ISO/IEC (2023)"),
    ("Filler phrase", "Câu đệm", "Section 2.8"),
    ("Flexibility", "Tính linh hoạt", "ISO/IEC (2023)"),
    ("Function calling", "Gọi công cụ", "Schick et al. (2023)"),
    ("Graceful degradation", "Suy giảm có kiểm soát", "Bass et al. (2021)"),
    ("Interaction capability", "Năng lực tương tác", "ISO/IEC (2023)"),
    ("Favored user class", "Lớp người dùng ưu tiên", "Wiegers & Beatty (2013)"),
    ("Internal validity", "Độ tin cậy nội tại", "Wohlin et al. (2012)"),
    ("Persona", "Chân dung người dùng", "Cooper et al. (2014)"),
    ("Performance efficiency", "Hiệu quả hiệu năng (short form: hiệu năng)", "ISO/IEC (2023)"),
    ("Quality attribute scenario", "Kịch bản thuộc tính chất lượng", "Bass et al. (2021)"),
    ("Recoverability", "Khả năng khôi phục", "ISO/IEC (2023)"),
    ("Redundant spare", "Dự phòng thay thế", "Bass et al. (2021)"),
    ("Reliability", "Độ tin cậy", "ISO/IEC (2023)"),
    ("Resilience", "Khả năng phục hồi (comprising availability, fault tolerance and recoverability)", "Section 2.4.2"),
    ("Scalability", "Khả năng mở rộng", "ISO/IEC (2023)"),
    ("Sensitivity point", "Điểm nhạy", "Kazman et al. (2000)"),
    ("Technology heterogeneity", "Đa dạng công nghệ", "Newman (2021)"),
    ("Time to first token", "Thời gian sinh token đầu", "Section 2.1"),
    ("Tradeoff point", "Điểm đánh đổi", "Kazman et al. (2000)"),
    ("Usability", "Tính khả dụng", "Bass et al. (2021)"),
    ("Usability heuristic", "Nguyên tắc khả dụng", "Nielsen (1994)"),
    ("Use case (user-goal level)", "Use case ở mức mục tiêu người dùng", "Cockburn (2001)"),
    ("User class", "Lớp người dùng", "Wiegers & Beatty (2013)"),
    ("User requirement", "Yêu cầu người dùng", "Sommerville (2016)"),
    ("Utility tree", "Cây tiện ích", "Kazman et al. (2000)"),
    ("Wake word", "Từ khóa đánh thức", "Section 1.5.2"),
]


# Style/section template. Prefer the original supervisor-approved source if present; else reuse the
# previous English build or the Vietnamese 100-page build via a temp copy (styles only — the body is cleared).
_SRC_PRIMARY = ROOT / "LUẬN VĂN THẠC SĨ _ TRƯƠNG BÁ CHÍNH.docx"
# THESIS_OUT lets a preview build run while Word holds the output file open.
OUT = Path(os.environ["THESIS_OUT"]) if os.environ.get("THESIS_OUT") else HERE / "THESIS_EN_TruongBaChinh.docx"
_TEMPLATE_FALLBACK = VI_DIR / "LUAN_VAN_THAC_SI_FINAL_100Page.docx"
if _SRC_PRIMARY.is_file():
    SRC = _SRC_PRIMARY
elif OUT.is_file() or _TEMPLATE_FALLBACK.is_file():
    _tmp = Path(tempfile.gettempdir()) / "avda_thesis_100page_en_style_template.docx"
    shutil.copy2(OUT if OUT.is_file() else _TEMPLATE_FALLBACK, _tmp)
    SRC = _tmp
else:
    SRC = _SRC_PRIMARY  # will fail with a clear PackageNotFoundError
# THESIS_EN_MD_DIR points the build at another folder of English chapter files (e.g. a test copy).
MD_DIR = Path(os.environ["THESIS_EN_MD_DIR"]).resolve() if os.environ.get("THESIS_EN_MD_DIR") else HERE
CHAPTER_MDS = [
    MD_DIR / "Chapter1_Introduction.md",
    MD_DIR / "Chapter2_Background.md",
    MD_DIR / "Chapter3_Requirements_Analysis.md",
    MD_DIR / "Chapter4_System_Design.md",
    MD_DIR / "Chapter5_Implementation.md",
    MD_DIR / "Chapter6_Experiments.md",
]

# Locked stylesheet (UIT/UEH-style VN thesis)
FONT_NAME = "Times New Roman"
BODY_PT = 13
H1_PT = 15
H2_PT = 13
H3_PT = 13
CAPTION_PT = 12
TABLE_PT = 11
BODY_LINE = 1.5
REF_LINE = 1.0
MARGIN_TOP_CM = 2.5
MARGIN_BOTTOM_CM = 2.5
MARGIN_LEFT_CM = 3.5
MARGIN_RIGHT_CM = 2.0
FIRST_INDENT_CM = 1.0
TEXT_BLACK = RGBColor(0, 0, 0)

# «…» in the reference entries marks italic text (APA 7); the marks do not appear in the output.
REFERENCES = [
    (
        "ref_aws_waf2024",
        "Amazon Web Services. (2024). «AWS Well-Architected Framework» (Reliability Pillar; "
        "Performance Efficiency Pillar). https://docs.aws.amazon.com/wellarchitected/latest/framework/",
        "Amazon Web Services, 2024",
    ),
    (
        "ref_alvestrand2021",
        "Alvestrand, H. (2021). «Overview: Real-time protocols for browser-based applications» "
        "(RFC 8825). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc8825",
        "Alvestrand, 2021",
    ),
    (
        "ref_alvarado2024",
        "Alvarado Contreras, R. E., Escobedo, L., & Beltrán, J. (2024). "
        "AI companions in ride-hailing: Enhancing sense of safety with voice chatbots. "
        "«Avances en Interacción Humano-Computadora, 9»(1), 11–15. "
        "https://doi.org/10.47756/aihc.y9i1.138",
        "Alvarado Contreras et al., 2024",
    ),
    (
        "ref_bass2021",
        "Bass, L., Clements, P., & Kazman, R. (2021). «Software architecture in practice» (4th ed.). "
        "Addison-Wesley.",
        "Bass et al., 2021",
    ),
    (
        "ref_chen2024_voicebench",
        "Chen, Y., Yue, X., Zhang, C., Gao, X., Tan, R. T., & Li, H. (2024). "
        "«VoiceBench: Benchmarking LLM-based voice assistants» [Preprint]. arXiv. "
        "https://doi.org/10.48550/arXiv.2410.17196",
        "Chen et al., 2024",
    ),
    (
        "ref_dingus2016",
        "Dingus, T. A., Guo, F., Lee, S., Antin, J. F., Perez, M., Buchanan-King, M., & Hankey, J. (2016). "
        "Driver crash risk factors and prevalence evaluation using naturalistic driving data. "
        "«Proceedings of the National Academy of Sciences, 113»(10), 2636–2641. "
        "https://doi.org/10.1073/pnas.1513271113",
        "Dingus et al., 2016",
    ),
    (
        "ref_dragoni2017",
        "Dragoni, N., Giallorenzo, S., Lluch Lafuente, A., Mazzara, M., Montesi, F., Mustafin, R., & Safina, L. (2017). "
        "Microservices: Yesterday, today, and tomorrow. In M. Mazzara & B. Meyer (Eds.), "
        "«Present and ulterior software engineering» (pp. 195–216). Springer. "
        "https://doi.org/10.1007/978-3-319-67425-4_12",
        "Dragoni et al., 2017",
    ),
    (
        "ref_iihs_distracted",
        "Insurance Institute for Highway Safety. (n.d.). «Distracted driving». "
        "https://www.iihs.org/research-areas/distracted-driving",
        "Insurance Institute for Highway Safety, n.d.",
    ),
    (
        "ref_iso25010_2023",
        "ISO/IEC. (2023). «ISO/IEC 25010:2023 Systems and software engineering — Systems and software "
        "Quality Requirements and Evaluation (SQuaRE) — Product quality model». "
        "https://www.iso.org/standard/78176.html",
        "ISO/IEC, 2023",
    ),
    (
        "ref_jonas2019",
        "Jonas, E., Schleier-Smith, J., Sreekanti, V., Tsai, C.-C., Khandelwal, A., Pu, Q., Shankar, V., "
        "Carreira, J., Krauth, K., Yadwadkar, N., Gonzalez, J. E., Popa, R. A., Stoica, I., & Patterson, D. A. (2019). "
        "«Cloud programming simplified: A Berkeley view on serverless computing» [Preprint]. arXiv. "
        "https://doi.org/10.48550/arXiv.1902.03383",
        "Jonas et al., 2019",
    ),
    (
        "ref_lewis_fowler2014",
        "Lewis, J., & Fowler, M. (2014, March 25). «Microservices: A definition of this new architectural term». "
        "https://martinfowler.com/articles/microservices.html",
        "Lewis & Fowler, 2014",
    ),
    (
        "ref_grab2026",
        "Grab. (2026, April 8). «Driving smarter with the new Driver AI Assistant». https://www.grab.com/sg/inside-grab/stories/grabx-driver-ai-assistant/",
        "Grab, 2026",
    ),
    (
        "ref_greensm2026",
        "Green SM. (2026, September 23). «Ra mắt tính năng mới: Theo dõi tỷ lệ vận doanh trên Trợ lý tài xế» [New feature launch: Tracking the operating rate in the Driver Assistant]. https://www.greensm.com/vn-vi/news/ra-mat-tinh-nang-moi-theo-doi-ty-le-van-doanh-tren-tro-ly-tai-xe",
        "Green SM, 2026",
    ),
    (
        "ref_google_androidauto",
        "Google. (n.d.). «Android Auto». https://www.android.com/auto/",
        "Google, n.d.",
    ),
    (
        "ref_apple_carplay",
        "Apple. (n.d.). «CarPlay». https://www.apple.com/ios/carplay/",
        "Apple, n.d.",
    ),
    (
        "ref_openai_sip",
        "OpenAI. (n.d.). «Telephony and SIP». OpenAI API Documentation. https://developers.openai.com/api/docs/guides/realtime-sip",
        "OpenAI, n.d.",
    ),
    (
        "ref_ray2026",
        "Ray, S., Dhandhania, K., Barres, V., & Narasimhan, K. (2026). «τ-Voice: Benchmarking full-duplex voice agents on real-world domains» [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2603.13686",
        "Ray et al., 2026",
    ),
    (
        "ref_nielsen1993",
        "Nielsen, J. (1993). «Response times: The 3 important limits». Nielsen Norman Group. https://www.nngroup.com/articles/response-times-3-important-limits/",
        "Nielsen, 1993",
    ),
    (
        "ref_rosenberg2002",
        "Rosenberg, J., Schulzrinne, H., Camarillo, G., Johnston, A., Peterson, J., Sparks, R., Handley, M., & Schooler, E. (2002). «SIP: Session Initiation Protocol» (RFC 3261). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc3261",
        "Rosenberg et al., 2002",
    ),
    (
        "ref_lewis2020",
        "Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. «Advances in Neural Information Processing Systems, 33». https://doi.org/10.48550/arXiv.2005.11401",
        "Lewis et al., 2020",
    ),
    (
        "ref_shiwa2009",
        "Shiwa, T., Kanda, T., Imai, M., Ishiguro, H., Hagita, N., & Anzai, Y. (2009). How quickly should communication robots respond? «Journal of the Robotics Society of Japan, 27»(1), 87–95. https://doi.org/10.7210/jrsj.27.87",
        "Shiwa et al., 2009",
    ),
    (
        "ref_livekit_agents",
        "LiveKit Inc. (n.d.). «Agents». LiveKit Documentation. https://docs.livekit.io/agents/",
        "LiveKit Inc., n.d.",
    ),
    (
        "ref_lyu2025",
        "Lyu, T., Feng, S., Liu, H., & Yang, H. (2025). "
        "«LLM-ODDR: A large language model framework for joint order dispatching and driver repositioning» "
        "[Preprint]. arXiv. https://doi.org/10.48550/arXiv.2505.22695",
        "Lyu et al., 2025",
    ),
    (
        "ref_nhtsa2013",
        "National Highway Traffic Safety Administration. (2013). «Visual-manual NHTSA driver distraction "
        "guidelines for in-vehicle electronic devices». Federal Register, 78 FR 24817. https://www.transportation.gov/regulations/federal-register-documents/2013-09883",
        "National Highway Traffic Safety Administration, 2013",
    ),
    (
        "ref_newman2021",
        "Newman, S. (2021). «Building microservices: Designing fine-grained systems» (2nd ed.). "
        "O'Reilly Media.",
        "Newman, 2021",
    ),
    (
        "ref_richardson2018",
        "Richardson, C. (2018). «Microservices patterns: With examples in Java». Manning.",
        "Richardson, 2018",
    ),
    (
        "ref_schick2023",
        "Schick, T., Dwivedi-Yu, J., Dessì, R., Raileanu, R., Lomeli, M., Hambro, E., "
        "Zettlemoyer, L., Cancedda, N., & Scialom, T. (2023). "
        "«Toolformer: Language models can teach themselves to use tools» [Preprint]. arXiv. "
        "https://doi.org/10.48550/arXiv.2302.04761",
        "Schick et al., 2023",
    ),
    (
        "ref_iihs2022_gig",
        "Insurance Institute for Highway Safety. (2022, November 3). «Smartphone apps drive gig workers, parents to distraction». "
        "https://www.iihs.org/news/detail/smartphone-apps-drive-gig-workers-parents-to-distraction",
        "Insurance Institute for Highway Safety, 2022",
    ),
    (
        "ref_song2023",
        "Song, X., Li, X., Yin, K., Qi, H., & Fang, X. (2023). «Analyze factors influencing drivers' cell phone "
        "online ride-hailing software using while driving: A case study in China» [Preprint]. arXiv. "
        "https://doi.org/10.48550/arXiv.2311.14689",
        "Song et al., 2023",
    ),
    (
        "ref_defossez2024",
        'Défossez, A., Mazaré, L., Orsini, M., Royer, A., Pérez, P., Jégou, H., Grave, E., & Zeghidour, N. (2024). «Moshi: A speech-text foundation model for real-time dialogue» [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2410.00037',
        'Défossez et al., 2024',
    ),
    (
        "ref_hevner2004",
        'Hevner, A. R., March, S. T., Park, J., & Ram, S. (2004). Design science in information systems research. «MIS Quarterly, 28»(1), 75–105. https://doi.org/10.2307/25148625',
        'Hevner et al., 2004',
    ),
    (
        "ref_kazman2000",
        'Kazman, R., Klein, M., & Clements, P. (2000). «ATAM: Method for architecture evaluation» (Technical Report CMU/SEI-2000-TR-004). Software Engineering Institute, Carnegie Mellon University.',
        'Kazman et al., 2000',
    ),
    (
        "ref_patil2023",
        'Patil, S. G., Zhang, T., Wang, X., & Gonzalez, J. E. (2023). «Gorilla: Large language model connected with massive APIs» [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2305.15334',
        'Patil et al., 2023',
    ),
    (
        "ref_patil2025",
        'Patil, S. G., Mao, H., Yan, F., Ji, C. C.-J., Suresh, V., Stoica, I., & Gonzalez, J. E. (2025). The Berkeley Function Calling Leaderboard (BFCL): From tool use to agentic evaluation of large language models. In «Proceedings of the 42nd International Conference on Machine Learning» (PMLR 267, pp. 48371–48392). https://proceedings.mlr.press/v267/patil25a.html',
        'Patil et al., 2025',
    ),
    (
        "ref_radford2023",
        'Radford, A., Kim, J. W., Xu, T., Brockman, G., McLeavey, C., & Sutskever, I. (2023). Robust speech recognition via large-scale weak supervision. In «Proceedings of the 40th International Conference on Machine Learning» (PMLR 202, pp. 28492–28518). https://proceedings.mlr.press/v202/radford23a.html',
        'Radford et al., 2023',
    ),
    (
        "ref_peffers2007",
        'Peffers, K., Tuunanen, T., Rothenberger, M. A., & Chatterjee, S. (2007). A design science research methodology for information systems research. «Journal of Management Information Systems, 24»(3), 45–77. https://doi.org/10.2753/MIS0742-1222240302',
        'Peffers et al., 2007',
    ),
    (
        "ref_qin2023",
        'Qin, Y., Liang, S., Ye, Y., Zhu, K., Yan, L., Lu, Y., Lin, Y., Cong, X., Tang, X., Qian, B., Zhao, S., Hong, L., Tian, R., Xie, R., Zhou, J., Gerstein, M., Li, D., Liu, Z., & Sun, M. (2023). «ToolLLM: Facilitating large language models to master 16000+ real-world APIs» [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2307.16789',
        'Qin et al., 2023',
    ),
    (
        "ref_skantze2021",
        'Skantze, G. (2021). Turn-taking in conversational systems and human-robot interaction: A review. «Computer Speech & Language, 67», 101178. https://doi.org/10.1016/j.csl.2020.101178',
        'Skantze, 2021',
    ),
    (
        "ref_strayer2019",
        'Strayer, D. L., Cooper, J. M., Goethe, R. M., McCarty, M. M., Getty, D. J., & Biondi, F. (2019). Assessing the visual and cognitive demands of in-vehicle information systems. «Cognitive Research: Principles and Implications, 4», 18. https://doi.org/10.1186/s41235-019-0166-3',
        'Strayer et al., 2019',
    ),
    (
        "ref_taibi2017",
        'Taibi, D., Lenarduzzi, V., & Pahl, C. (2017). Processes, motivations, and issues for migrating to microservices architectures: An empirical investigation. «IEEE Cloud Computing, 4»(5), 22–32. https://doi.org/10.1109/MCC.2017.4250931',
        'Taibi et al., 2017',
    ),
    (
        "ref_twilio_vn",
        'Twilio. (n.d.). «Vietnam: SMS guidelines». https://www.twilio.com/en-us/guidelines/vn/sms',
        'Twilio, n.d.',
    ),
    (
        "ref_venable2016",
        'Venable, J., Pries-Heje, J., & Baskerville, R. (2016). FEDS: A framework for evaluation in design science research. «European Journal of Information Systems, 25»(1), 77–89. https://doi.org/10.1057/ejis.2014.36',
        'Venable et al., 2016',
    ),
    (
        "ref_wohlin2012",
        'Wohlin, C., Runeson, P., Höst, M., Ohlsson, M. C., Regnell, B., & Wesslén, A. (2012). «Experimentation in software engineering». Springer. https://doi.org/10.1007/978-3-642-29044-2',
        'Wohlin et al., 2012',
    ),
    (
        "ref_yao2024",
        'Yao, S., Shinn, N., Razavi, P., & Narasimhan, K. (2024). «τ-bench: A benchmark for tool-agent-user interaction in real-world domains» [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2406.12045',
        'Yao et al., 2024',
    ),
    (
        "ref_cockburn2001",
        'Cockburn, A. (2001). «Writing effective use cases». Addison-Wesley.',
        'Cockburn, 2001',
    ),
    (
        "ref_cooper2014",
        'Cooper, A., Reimann, R., Cronin, D., & Noessel, C. (2014). «About face: The essentials of interaction design» (4th ed.). Wiley.',
        'Cooper et al., 2014',
    ),
    (
        "ref_sommerville2016",
        'Sommerville, I. (2016). «Software engineering» (10th ed.). Pearson.',
        'Sommerville, 2016',
    ),
    (
        "ref_wiegers2013",
        'Wiegers, K., & Beatty, J. (2013). «Software requirements» (3rd ed.). Microsoft Press.',
        'Wiegers & Beatty, 2013',
    ),
    (
        "ref_istqb_glossary",
        "ISTQB. (n.d.). «ISTQB Glossary: Acceptance criteria». International Software Testing Qualifications Board. "
        "https://glossary.istqb.org/en_US/term/acceptance-criteria",
        "ISTQB, n.d.",
    ),
    (
        "ref_nielsen1994",
        "Nielsen, J. (1994). «10 usability heuristics for user interface design». Nielsen Norman Group. "
        "https://www.nngroup.com/articles/ten-usability-heuristics/",
        "Nielsen, 1994",
    ),
    (
        "ref_north2006",
        "North, D. (2006). Introducing BDD. «Better Software Magazine». https://dannorth.net/introducing-bdd/",
        "North, 2006",
    ),
    (
        "ref_soldani2018",
        "Soldani, J., Tamburri, D. A., & van den Heuvel, W.-J. (2018). The pains and gains of microservices: "
        "A systematic grey literature review. «Journal of Systems and Software, 146», 215–232. "
        "https://doi.org/10.1016/j.jss.2018.09.082",
        "Soldani et al., 2018",
    ),
    (
        "ref_stivers2009",
        "Stivers, T., Enfield, N. J., Brown, P., Englert, C., Hayashi, M., Heinemann, T., Hoymann, G., "
        "Rossano, F., de Ruiter, J. P., Yoon, K.-E., & Levinson, S. C. (2009). Universals and cultural "
        "variation in turn-taking in conversation. «Proceedings of the National Academy of Sciences, "
        "106»(26), 10587–10592. https://doi.org/10.1073/pnas.0903616106",
        "Stivers et al., 2009",
    ),
]


# ---- Table column widths ----
# Word splits columns evenly when no width is set, which makes code columns (UC01, NFR-02) as wide
# as long description columns. Widths are computed from text widths measured with the real
# Times New Roman font: short columns fit on one line, text columns are never narrower than their
# longest word, and the rest is shared among text columns by amount of text.
CELL_PAD_CM = 2 * 90 / 567 + 0.12   # left + right cell margin (tblCellMar 90 twips) + safety allowance
SHORT_MAX_CM = 3.0                  # a column whose cells all fit on one line within this is a short column
_TNR = {}


def _font(bold: bool):
    if bold not in _TNR:
        try:
            from PIL import ImageFont
            name = "Times New Roman Bold.ttf" if bold else "Times New Roman.ttf"
            _TNR[bold] = ImageFont.truetype(f"/System/Library/Fonts/Supplemental/{name}", 110)
        except Exception:  # no PIL or font: use an estimate
            _TNR[bold] = None
    return _TNR[bold]


def text_cm(text: str, bold: bool = False) -> float:
    """Width of one line of text at TABLE_PT (11 pt), in cm."""
    font = _font(bold)
    if font is None:
        return len(text) * 0.21
    return font.getlength(text) / 10 / 72 * 2.54


def table_layout(rows: list[list[str]], usable_cm: float) -> tuple[list[float], list[bool]]:
    n = max(len(r) for r in rows)
    cols = [[(r[c] if c < len(r) else "") for r in rows] for c in range(n)]
    one_line, min_word, weight = [], [], []
    for col in cols:
        head, body = col[0], (col[1:] or [""])
        body_line = max(text_cm(x) for x in body)
        head_word = max((text_cm(w, True) for w in head.split()), default=0.0)
        body_word = max((text_cm(w) for x in body for w in x.split()), default=0.0)
        one_line.append(max(body_line, head_word) + CELL_PAD_CM)
        min_word.append(min(max(body_word, head_word), 4.0) + CELL_PAD_CM)
        weight.append(max(sum(text_cm(x) for x in body) / len(body), 1.5) ** 0.75)
    short = [one_line[i] <= SHORT_MAX_CM + CELL_PAD_CM for i in range(n)]
    # Too many short columns squeeze the text columns: turn the widest short column into a text column.
    while sum(one_line[i] for i in range(n) if short[i]) > usable_cm * 0.6 and any(short):
        widest = max((i for i in range(n) if short[i]), key=lambda i: one_line[i])
        short[widest] = False
    if all(short):
        scale = usable_cm / sum(one_line)
        return [w * scale for w in one_line], short
    widths = [one_line[i] if short[i] else 0.0 for i in range(n)]
    free = usable_cm - sum(widths)
    # Iterative split: a column whose share is smaller than its longest word is pinned at that width,
    # and the remainder is shared again by weight among the other text columns.
    pending = [i for i in range(n) if not short[i]]
    while pending:
        total_w = sum(weight[i] for i in pending)
        pinned = [i for i in pending if free * weight[i] / total_w < min_word[i]]
        if not pinned:
            for i in pending:
                widths[i] = free * weight[i] / total_w
            break
        for i in pinned:
            widths[i] = min_word[i]
            free -= min_word[i]
            pending.remove(i)
    total = sum(widths)
    if total > usable_cm:  # only happens with tables that have too many columns: shrink evenly
        widths = [w * usable_cm / total for w in widths]
    return widths, short


_BREAK_AFTER = re.compile(r"([/_.?&,=-])")


def soft_breaks(text: str, width_cm: float) -> str:
    """Let Word break long identifiers (paths, tool names, environment variables)
    after / _ . ? & , = - instead of mid-word: insert a zero-width space when a word is wider than the cell."""
    out = []
    for word in text.split(" "):
        if text_cm(word) + CELL_PAD_CM > width_cm:
            word = _BREAK_AFTER.sub("\\1\u200b", word)
        out.append(word)
    return " ".join(out)

# English translation of the Vietnamese "Tóm tắt" section, printed as "Summary".
SUMMARY_PARAS = [
    "Ride-hailing drivers often have to operate their phones while driving to view trips, update status and contact customers, which takes their eyes off the road and their hands off the steering wheel. This situation is most evident at transport operators that take bookings through a call center and have dispatchers create the trips. Applying the design science research methodology, the thesis designs, implements and evaluates an AI voice assistant that helps drivers perform these tasks without using their hands.",
    "Functional requirements are specified for four user groups (driver, customer, dispatcher, system administrator). Five non-functional requirements (usability, performance, scalability, resilience, security) are classified according to ISO/IEC 25010 and specified with quality attribute scenarios and 19 acceptance criteria in Given–When–Then form. Starting from these requirements and applying architectural tactics, the thesis derives and selects a microservices architecture targeting Amazon Web Services (AWS). The Real-time Conversational Communication Service is separated from the business services and processes each turn through a pipeline of speech recognition (STT), then a large language model (LLM) with tool calling, then speech synthesis (TTS), with fallback providers and filler phrases (short phrases signaling that processing is under way). The conversational agent in this service is developed in this thesis on top of the open-source LiveKit Agents library: the thesis itself designs the prompts, the 42 driver tools, the turn controller and the mechanism for handing off from the driver agent to the agents used when calling customers. The prototype runs in the driver app (Web Real-Time Communication, WebRTC) and over phone calls (Session Initiation Protocol, SIP).",
    "All 19 acceptance criteria were evaluated. Resilience and scalability were tested in a local simulated environment with simulated AI providers. None of the 200 component-level fault injections broke the conversation flow, but hang faults made the driver wait 6–8 s; when an agent replica was abruptly stopped, new sessions were still served, while all in-progress sessions were lost (0/10 sessions retained). Latency did not increase as the number of concurrent sessions grew from 1 to 40; the limiting factor was memory, with each additional session costing about 150–430 MB depending on load. The 95th-percentile (P95) latency to first audio was 2.58 s in the first measurement run (120 turns), missing the 2 s threshold; after a fix that made the filler phrase play earlier, the median over 200 turns was 1.79 s and the P95 was 1.99 s, narrowly meeting the threshold, but the time to the actual answer did not decrease (P95 2.90 s). Latency was dominated in nearly equal measure by two stages, each about 1 s: waiting for the final recognition result of the utterance and waiting for the language model's first token. Both are performed by external AI providers, so latency depends more on the providers than on how the services are divided. The word error rate (WER) rose from 3.1% to 7.3% under simulated cabin noise (22 sentences, one reader). Of 43 conversation turns scored by one grader, the agent selected the correct tool in 37 (86.0%), and 32 (74.4%) were completed correctly on the first attempt. Two implementation defects in usability and security (an error message exposing technical information, logs recording full phone numbers) were fixed, and the fixes passed re-testing. On simulated data with 2–4 trips, the route following the stop order proposed by the system was on average 1.2–6.3% longer than that of the optimal solution.",
    "The results show that the proposed architecture is technically feasible at the prototype level. Response latency is the hardest criterion to meet: it reaches the threshold only narrowly, and only thanks to the filler phrase. The system has not yet been tested with real drivers or validated on AWS with real AI providers.",
    "Keywords: AI voice assistant, ride-hailing driver, microservices architecture, architectural tactics, ISO/IEC 25010, tool calling, design science research.",
]

ABSTRACT_EN_PARAS = [
    "Ride-hailing drivers often operate their phones while driving to check trips, update trip status and contact customers, which takes their eyes off the road and their hands off the wheel. The problem is most acute at operators where customers book through a call center and a dispatcher creates the trips. Following the design science research methodology, this thesis designs, implements and evaluates an AI voice assistant that lets drivers perform these tasks hands-free.",
    "Functional requirements are specified for four user groups (driver, customer, dispatcher, system administrator). Five non-functional requirements (usability, performance, scalability, resilience, security) are classified according to ISO/IEC 25010 and specified as quality attribute scenarios and 19 Given–When–Then acceptance criteria. Reasoning from these requirements through architectural tactics, the thesis adopts a microservices architecture targeting Amazon Web Services (AWS). The Real-time Conversational Communication Service, separated from the business services, processes each turn through a pipeline of speech recognition (STT), then a large language model (LLM) with tool calling, then speech synthesis (TTS), with fallback providers and filler phrases (short phrases signaling that processing is under way). The conversational agent in this service is developed in this thesis on top of the open-source LiveKit Agents library: the prompts, the 42 driver tools, the turn controller and the handoff from the driver agent to the agents used during customer calls were all designed by the author. The prototype runs in the driver app (Web Real-Time Communication, WebRTC) and over phone calls (Session Initiation Protocol, SIP).",
    "All 19 acceptance criteria were evaluated. Resilience and scalability were tested in a local simulated environment with simulated AI providers. All 200 component-level fault injections left the conversation flow intact, although hang faults made the driver wait 6–8 s; when an agent replica was abruptly stopped, new sessions were still served but all in-progress sessions were lost (0/10 retained). Latency did not increase as the number of concurrent sessions grew from 1 to 40; the limiting factor was memory, with each additional session costing about 150–430 MB depending on load. The 95th-percentile (P95) latency to first audio was 2.58 s in the first measurement run (120 turns), missing the 2 s threshold; after the filler phrase was changed to play earlier, the median over 200 turns was 1.79 s and the P95 was 1.99 s, narrowly meeting the threshold, although the time to the actual answer did not decrease (P95 2.90 s). Two stages dominated latency in roughly equal measure, at about 1 s each: waiting for the final speech recognition result of the utterance and waiting for the language model's first token. Both are performed by external AI providers, so latency depends more on the providers than on how the services are divided. The word error rate (WER) rose from 3.1% to 7.3% under simulated cabin noise (22 sentences, one reader). Of 43 conversation turns scored by one grader, the agent selected the correct tool in 37 (86.0%), and 32 (74.4%) were completed correctly on the first attempt. Two implementation defects in usability and security (an error message exposing technical information, full phone numbers in logs) were fixed, and the fixes passed re-testing. On simulated data with 2–4 trips, the route following the stop order proposed by the system was on average 1.2–6.3% longer than that of the optimal solution.",
    "The results show that the proposed architecture is technically feasible at the prototype level. Response latency is the hardest criterion to meet: it passes only narrowly, and only thanks to the filler phrase. The system has not yet been tested with real drivers or validated on AWS with real AI providers.",
    "Keywords: AI voice assistant, ride-hailing driver, microservices architecture, architectural tactics, ISO/IEC 25010, tool calling, design science research.",
]

# List of abbreviations — standard thesis practice: alphabetical; the first use in the body still gives
# the full term with the abbreviation in parentheses.
# Columns: abbreviation | English full form | note (English translation of the extra information that the
# Vietnamese edition gave in its Vietnamese-meaning column; empty when that column only restated the term).
ABBREVIATIONS_EN = [
    ("AC", "Acceptance Criterion", "codes in Chapter 3"),
    ("ADR", "Architecture Decision Record", ""),
    ("AI", "Artificial Intelligence", ""),
    ("API", "Application Programming Interface", ""),
    ("AWS", "Amazon Web Services", "Amazon's cloud computing platform"),
    ("ATAM", "Architecture Tradeoff Analysis Method", ""),
    ("BDD", "Behavior-Driven Development", ""),
    ("BFCL", "Berkeley Function Calling Leaderboard", ""),
    ("CPU", "Central Processing Unit", ""),
    ("DSR", "Design Science Research", ""),
    ("GPS", "Global Positioning System", ""),
    ("CI", "Confidence Interval", ""),
    ("NR", "Non-Risk", "codes in Table 4.12"),
    ("RAM", "Random-Access Memory", ""),
    ("RS", "Resilience Scenario", "resilience evaluation scenario; codes in Chapter 6"),
    ("SC", "Scalability Scenario", "scalability evaluation scenario; codes in Chapter 6"),
    ("CLI", "Command-Line Interface", ""),
    ("CON", "Constraint", "architectural constraint; codes in Chapter 3"),
    ("ECR", "Elastic Container Registry", "AWS container image registry"),
    ("ECS", "Elastic Container Service", "AWS container orchestration service"),
    ("FaaS", "Function as a Service", ""),
    ("FAQ", "Frequently Asked Questions", ""),
    ("FR", "Functional Requirement", ""),
    ("HTTP", "Hypertext Transfer Protocol", ""),
    ("HTTPS", "Hypertext Transfer Protocol Secure", "encrypted HTTP"),
    ("IAM", "Identity and Access Management", ""),
    ("IIHS", "Insurance Institute for Highway Safety", "United States"),
    ("JWT", "JSON Web Token", "used for authentication"),
    ("LLM", "Large Language Model", ""),
    ("NFR", "Non-Functional Requirement", ""),
    ("NHTSA", "National Highway Traffic Safety Administration", "United States"),
    ("P50", "50th Percentile", "median; half of the measurements are at or below this value"),
    ("P90", "90th Percentile", "90% of the measurements are at or below this value"),
    ("P95", "95th Percentile", "95% of the measurements are at or below this value; only the slowest 5% exceed it"),
    ("PSTN", "Public Switched Telephone Network", ""),
    ("RAG", "Retrieval-Augmented Generation", "answer generation with knowledge retrieval"),
    ("REST", "Representational State Transfer", "an API architectural style"),
    ("RQ", "Research Question", ""),
    ("SAM", "Serverless Application Model", "AWS; infrastructure as code"),
    ("SDK", "Software Development Kit", ""),
    ("SIP", "Session Initiation Protocol", "protocol for setting up voice sessions"),
    ("SMS", "Short Message Service", ""),
    ("STT", "Speech-to-Text", "speech recognition"),
    ("TLS", "Transport Layer Security", ""),
    ("TTFB", "Time to First Byte", "time until the first byte (of audio) is received"),
    ("TTL", "Time to Live", "lifetime of a record or token"),
    ("TTS", "Text-to-Speech", "speech synthesis"),
    ("UC", "Use Case", ""),
    ("URL", "Uniform Resource Locator", "address of a resource on the network"),
    ("UUID", "Universally Unique Identifier", ""),
    ("VAD", "Voice Activity Detection", ""),
    ("VPC", "Virtual Private Cloud", "private network on AWS"),
    ("WebRTC", "Web Real-Time Communication", "real-time communication on the web and in apps"),
    ("WER", "Word Error Rate", "proportion of words recognized incorrectly relative to the reference transcript"),
    ("WSS", "WebSocket Secure", "encrypted WebSocket"),
]

# Front-matter metadata (academic cover — do not clone the English UofT-style template)
THESIS_TITLE = (
    # Explicit break so the line never splits inside "RIDE-HAILING".
    "DEVELOPMENT OF AN AI VOICE ASSISTANT\nTO SUPPORT RIDE-HAILING DRIVERS"
)
AUTHOR_NAME = "Trương Bá Chính"
DEGREE_EN = "Master of Software Engineering"
MINISTRY_LINE = "MINISTRY OF EDUCATION AND TRAINING"
UNIVERSITY_LINE = "FPT UNIVERSITY"
SCHOOL_LINE = "FPT School of Business & Technology (FSB)"
SUPERVISORS = [
    "Dr. Lê Minh Đức",
]
PLACE_YEAR = "Hanoi — 2026"


def _supervisors_phrase() -> str:
    if len(SUPERVISORS) == 1:
        return SUPERVISORS[0]
    if len(SUPERVISORS) == 2:
        return f"{SUPERVISORS[0]} and {SUPERVISORS[1]}"
    return ", ".join(SUPERVISORS[:-1]) + f" and {SUPERVISORS[-1]}"


THANKS_PARAS = [
    "First and foremost, I would like to express my deep gratitude to "
    f"{_supervisors_phrase()}, "
    "my supervisor, who guided me with dedication, gave me academic direction and offered valuable feedback throughout my work on this thesis.",
    "I sincerely thank the Board of Rectors, the lecturers and all the staff of "
    "FPT School of Business & Technology (FSB) for providing a supportive environment for my studies and research.",
    "I would also like to thank my colleagues and friends, who were always ready to share their experience, "
    "offer professional support and encourage me while I was building the prototype system.",
    "In particular, I am deeply grateful to my family, my steadfast source of support, who always encouraged "
    "me and made it possible for me to complete this thesis.",
    "Although I have devoted considerable time and effort to this work, the thesis inevitably still contains some shortcomings. "
    "I would welcome comments from the lecturers and readers so that it can be further improved.",
    "With sincere thanks.",
]

DECLARATION_PARAS = [
    (
        "I hereby declare that this thesis is my own research work, carried out under the supervision of "
        f"{_supervisors_phrase()}. The data and results presented in this thesis are genuine and have not been "
        "published in any other work submitted for a degree; all sources have been fully cited."
    ),
    (
        "I am fully accountable to the University for the authenticity of this thesis."
    ),
]


def set_document_language(doc: Document, lang: str = DOC_LANG) -> None:
    """Set the proofing language to English: every w:lang in the styles part (including the document
    defaults), the theme font language in settings, and the default run properties."""
    styles_el = doc.styles.element
    for el in styles_el.iter(qn("w:lang")):
        el.set(qn("w:val"), lang)
    doc_defaults = styles_el.find(qn("w:docDefaults"))
    if doc_defaults is not None:
        rpr_default = doc_defaults.find(qn("w:rPrDefault"))
        if rpr_default is None:
            rpr_default = OxmlElement("w:rPrDefault")
            doc_defaults.insert(0, rpr_default)
        rpr = rpr_default.find(qn("w:rPr"))
        if rpr is None:
            rpr = OxmlElement("w:rPr")
            rpr_default.append(rpr)
        if rpr.find(qn("w:lang")) is None:
            el = OxmlElement("w:lang")
            el.set(qn("w:val"), lang)
            rpr.append(el)
    settings = doc.settings.element
    tfl = settings.find(qn("w:themeFontLang"))
    if tfl is None:
        tfl = OxmlElement("w:themeFontLang")
        settings.append(tfl)
    tfl.set(qn("w:val"), lang)


_RPR_AFTER_LANG = (qn("w:eastAsianLayout"), qn("w:specVanish"), qn("w:oMath"))


def _set_rpr_lang(rPr, lang: str = DOC_LANG) -> None:
    """Put <w:lang w:val=lang/> in a run's properties, at its schema position (re-placed on every call,
    so elements appended to rPr earlier never end up after it)."""
    for old in rPr.findall(qn("w:lang")):
        rPr.remove(old)
    el = OxmlElement("w:lang")
    el.set(qn("w:val"), lang)
    for child in rPr:
        if child.tag in _RPR_AFTER_LANG:
            child.addprevious(el)
            return
    rPr.append(el)



def enable_update_fields_on_open(doc: Document) -> None:
    settings = doc.settings.element
    # w:updateFields so Word refreshes TOC when opening
    existing = settings.find(qn("w:updateFields"))
    if existing is None:
        el = OxmlElement("w:updateFields")
        el.set(qn("w:val"), "true")
        settings.append(el)
    else:
        existing.set(qn("w:val"), "true")


def set_run_font(run, size_pt=BODY_PT, bold=None, *, color: RGBColor | None = TEXT_BLACK) -> None:
    run.font.name = FONT_NAME
    if bold is not None:
        run.bold = bold
    if size_pt:
        run.font.size = Pt(size_pt)
    if color is not None:
        run.font.color.rgb = color
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), FONT_NAME)
    rFonts.set(qn("w:hAnsi"), FONT_NAME)
    rFonts.set(qn("w:eastAsia"), FONT_NAME)
    _set_rpr_lang(rPr)


def apply_section_margins(sec) -> None:
    sec.top_margin = Cm(MARGIN_TOP_CM)
    sec.bottom_margin = Cm(MARGIN_BOTTOM_CM)
    sec.left_margin = Cm(MARGIN_LEFT_CM)
    sec.right_margin = Cm(MARGIN_RIGHT_CM)


def configure_base_styles(doc: Document) -> None:
    """Push locked sizes into Word styles so cloned front-matter stays closer to standard."""
    try:
        normal = doc.styles["Normal"]
        normal.font.name = FONT_NAME
        normal.font.size = Pt(BODY_PT)
        normal.font.color.rgb = TEXT_BLACK
        normal.paragraph_format.line_spacing = BODY_LINE
        normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    except KeyError:
        pass
    for name, size, bold in (
        ("Heading 1", H1_PT, True),
        ("Heading 2", H2_PT, True),
        ("Heading 3", H3_PT, True),
    ):
        try:
            st = doc.styles[name]
            st.font.name = FONT_NAME
            st.font.size = Pt(size)
            st.font.bold = bold
            st.font.color.rgb = TEXT_BLACK
        except KeyError:
            pass


def add_bookmark(paragraph: Paragraph, name: str, bookmark_id: int) -> None:
    """Wrap paragraph content with a bookmark start/end."""
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bookmark_id))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bookmark_id))
    p = paragraph._p
    p.insert(0, start)
    p.append(end)


def wrap_runs_in_external_link(paragraph: Paragraph, url: str) -> None:
    """Make a table cell that holds a bare URL clickable. The visible text keeps its
    zero-width break points so it wraps inside the cell, while the link target is the
    clean URL, so clicking it never carries those invisible characters."""
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    hyperlink.set(qn("w:history"), "1")
    for run in list(paragraph.runs):
        rPr = run._r.get_or_add_rPr()
        color = OxmlElement("w:color")
        color.set(qn("w:val"), "0563C1")
        rPr.append(color)
        u = OxmlElement("w:u")
        u.set(qn("w:val"), "single")
        rPr.append(u)
        _set_rpr_lang(rPr)
        hyperlink.append(run._r)
    paragraph._p.append(hyperlink)


def add_internal_hyperlink(paragraph: Paragraph, bookmark: str, text: str) -> None:
    """Hyperlink to a bookmark inside the same document."""
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("w:anchor"), bookmark)
    hyperlink.set(qn("w:history"), "1")
    run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), FONT_NAME)
    rFonts.set(qn("w:hAnsi"), FONT_NAME)
    rFonts.set(qn("w:eastAsia"), FONT_NAME)
    rPr.append(rFonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(BODY_PT * 2))  # half-points
    rPr.append(sz)
    _set_rpr_lang(rPr)
    run.append(rPr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def add_page_numbers(doc: Document) -> None:
    """Footer: ONE page number in the bottom-right corner (Arabic numerals, whole document).

    Clears every existing footer content (including page numbers from the original template), then
    rebuilds exactly one right-aligned paragraph holding a PAGE field. Word computes the number on open.
    """
    for section in doc.sections:
        footer = section.footer
        footer.is_linked_to_previous = False
        ftr = footer._element  # <w:ftr>
        # Remove ALL existing content: paragraphs, tables and content controls <w:sdt>
        # (the original template wraps the page number in <w:sdt>, so footer.paragraphs cannot see it).
        for child in list(ftr):
            if child.tag in (qn("w:p"), qn("w:tbl"), qn("w:sdt")):
                ftr.remove(child)
        para = footer.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        run = para.add_run()
        for typ in ("begin",):
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), typ); run._r.append(el)
        instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
        run._r.append(instr)
        for typ in ("separate", "end"):
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), typ); run._r.append(el)
        set_run_font(run, CAPTION_PT)


def add_toc_field(paragraph: Paragraph) -> None:
    """Insert a Word TOC field with hyperlinks (\\h)."""
    run = paragraph.add_run()
    r = run._r

    def fld_char(typ: str):
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), typ)
        return el

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    # \\h = hyperlinks; \\z = hide tab/page in web view; \\u = outline levels
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '

    r.append(fld_char("begin"))
    r.append(instr)
    r.append(fld_char("separate"))
    # Placeholder until Word updates the field
    run2 = paragraph.add_run(
        "Right-click and choose Update Field to show the table of contents. "
        "Then click an entry to jump to the corresponding content."
    )
    run2.italic = True
    set_run_font(run2, CAPTION_PT)
    run3 = paragraph.add_run()
    run3._r.append(fld_char("end"))


def drop_orphan_images(doc) -> None:
    """The previous FINAL is the style template, so images from earlier builds stay
    related to the cleared body and pile up in word/media; drop those no longer embedded."""
    part = doc.part
    used = {blip.get(qn("r:embed")) for blip in part.element.iter(qn("a:blip"))}
    for rid in [r for r, rel in part.rels.items() if rel.reltype == RT.IMAGE and r not in used]:
        part.rels.pop(rid)


def build() -> Path:
    src = Document(str(SRC))
    new = Document(str(SRC))
    enable_update_fields_on_open(new)
    configure_base_styles(new)
    set_document_language(new)

    body = new.element.body
    sectPr = body.find(qn("w:sectPr"))
    for child in list(body):
        if child is not sectPr:
            body.remove(child)

    for sec in new.sections:
        apply_section_margins(sec)
    add_page_numbers(new)

    bookmark_id = 1

    def insert_before_sect(el):
        if sectPr is not None:
            sectPr.addprevious(el)
        else:
            body.append(el)

    landscape_open = False

    def section_break(landscape: bool, host=None):
        """End the current section with a copy of the main sectPr (keeps the page-number footer,
        no renumbering). landscape=True: the section just ended is a landscape A4 page."""
        sp = deepcopy(sectPr)
        for tag in ("w:pgNumType", "w:titlePg"):
            for el in sp.findall(qn(tag)):
                sp.remove(el)
        if landscape:
            sz = sp.find(qn("w:pgSz"))
            sz.set(qn("w:w"), "16838")
            sz.set(qn("w:h"), "11906")
            sz.set(qn("w:orient"), "landscape")
            mar = sp.find(qn("w:pgMar"))
            for side, cm in (("top", 2.0), ("bottom", 2.0), ("left", 2.5), ("right", 2.5)):
                mar.set(qn(f"w:{side}"), str(int(cm * 567)))
        if host is None:
            p = OxmlElement("w:p")
            insert_before_sect(p)
            host = Paragraph(p, new)
        host._p.get_or_add_pPr().append(sp)

    def clone_para(paragraph):
        return deepcopy(paragraph._element)

    def add_page_break():
        p = OxmlElement("w:p")
        insert_before_sect(p)
        paragraph = Paragraph(p, new)
        paragraph.add_run().add_break(WD_BREAK.PAGE)
        return paragraph

    def add_styled(
        text: str,
        style: str,
        *,
        first_line_indent=True,
        italic=False,
        space_after=6,
        bookmark: str | None = None,
        line_spacing: float | None = None,
        justify: bool | None = None,
        center: bool = False,
        bold: bool | None = None,
        size_pt: float | None = None,
        space_before: float = 0,
    ):
        nonlocal bookmark_id
        p = OxmlElement("w:p")
        insert_before_sect(p)
        paragraph = Paragraph(p, new)
        try:
            paragraph.style = new.styles[style]
        except KeyError:
            paragraph.style = new.styles["Normal"]
        run = paragraph.add_run(text)
        run.italic = italic
        pf = paragraph.paragraph_format
        pf.space_after = Pt(space_after)
        pf.space_before = Pt(space_before)
        if style == "Heading 1":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_run_font(run, H1_PT, bold=True)
            pf.space_before = Pt(0)
            pf.space_after = Pt(18)
            pf.line_spacing = 1.0
            pf.first_line_indent = Cm(0)
        elif style in ("Heading 2", "Heading 3"):
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            set_run_font(run, H2_PT if style == "Heading 2" else H3_PT, bold=True)
            pf.space_before = Pt(12)
            pf.space_after = Pt(8)
            pf.line_spacing = 1.0
            pf.first_line_indent = Cm(0)
        else:
            if center:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                use_justify = True if justify is None else justify
                paragraph.alignment = (
                    WD_ALIGN_PARAGRAPH.JUSTIFY if use_justify else WD_ALIGN_PARAGRAPH.LEFT
                )
            use_bold = bold if bold is not None else False
            use_size = size_pt if size_pt is not None else BODY_PT
            set_run_font(run, use_size, bold=use_bold)
            pf.line_spacing = BODY_LINE if line_spacing is None else line_spacing
            pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
            pf.first_line_indent = Cm(FIRST_INDENT_CM) if first_line_indent else Cm(0)
        if bookmark:
            add_bookmark(paragraph, bookmark, bookmark_id)
            bookmark_id += 1
        return paragraph

    def add_list_item(raw: str):
        """Bullet (–) or numbered list item with a hanging indent; keeps the bold lead-in label."""
        m = re.match(r"^(- |\d+\. )(.*)$", raw)
        marker = "–" if m.group(1) == "- " else m.group(1).strip()
        body_text = m.group(2).replace("`", "")
        paragraph = add_styled("", "Normal", first_line_indent=False, space_after=3)
        pf = paragraph.paragraph_format
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-0.6)
        pf.tab_stops.add_tab_stop(Cm(1.0))
        run = paragraph.add_run(marker + "\t")
        set_run_font(run, BODY_PT)
        for k, seg in enumerate(body_text.split("**")):
            if seg:
                run = paragraph.add_run(seg.replace("*", ""))
                set_run_font(run, BODY_PT, bold=(k % 2 == 1))
        return paragraph

    def add_blank(n: int = 1):
        for _ in range(n):
            add_styled("", "Normal", first_line_indent=False, space_after=6, line_spacing=1.0)

    def add_cover_pages():
        """A single cover page (no near-duplicate second page)."""
        for line, sz, bold in [
            (MINISTRY_LINE, 13, True),
            (UNIVERSITY_LINE, 13, True),
            (SCHOOL_LINE, 12, False),
        ]:
            add_styled(
                line,
                "Normal",
                first_line_indent=False,
                center=True,
                bold=bold,
                size_pt=sz,
                space_after=4,
                line_spacing=1.15,
                justify=False,
            )
        add_blank(3)
        add_styled(
            "MASTER'S THESIS",
            "Normal",
            first_line_indent=False,
            center=True,
            bold=True,
            size_pt=16,
            space_after=16,
            line_spacing=1.15,
            justify=False,
        )
        add_styled(
            THESIS_TITLE,
            "Normal",
            first_line_indent=False,
            center=True,
            bold=True,
            size_pt=14,
            space_after=14,
            line_spacing=1.3,
            justify=False,
        )
        add_blank(2)
        add_styled(
            DEGREE_EN,
            "Normal",
            first_line_indent=False,
            center=True,
            size_pt=13,
            space_after=16,
            line_spacing=1.15,
            justify=False,
        )
        add_blank(1)
        add_styled(
            f"Student: {AUTHOR_NAME}",
            "Normal",
            first_line_indent=False,
            center=True,
            size_pt=13,
            space_after=10,
            line_spacing=1.15,
            justify=False,
        )
        add_styled(
            "Supervisor:" if len(SUPERVISORS) == 1 else "Supervisors:",
            "Normal",
            first_line_indent=False,
            center=True,
            bold=True,
            size_pt=13,
            space_after=6,
            line_spacing=1.15,
            justify=False,
        )
        for name in SUPERVISORS:
            add_styled(
                name,
                "Normal",
                first_line_indent=False,
                center=True,
                size_pt=13,
                space_after=4,
                line_spacing=1.15,
                justify=False,
            )
        add_blank(4)
        add_styled(
            PLACE_YEAR,
            "Normal",
            first_line_indent=False,
            center=True,
            bold=True,
            size_pt=13,
            space_after=6,
            line_spacing=1.15,
            justify=False,
        )

    def add_heading1_new_page(text: str, bookmark: str | None = None):
        add_page_break()
        return add_styled(text, "Heading 1", first_line_indent=False, bookmark=bookmark)

    def add_table_caption(text: str):
        p = add_styled(text, "Normal", first_line_indent=False, space_after=6, line_spacing=1.0)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # Keep the table caption with the table right after it (never stranded at the bottom of a page).
        p.paragraph_format.keep_with_next = True
        for run in p.runs:
            set_run_font(run, CAPTION_PT, bold=True)
        return p

    def add_figure_caption(text: str):
        p = add_styled(text, "Normal", first_line_indent=False, space_after=6, line_spacing=1.0)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # The figure caption sits below the figure: the figure keeps with the caption (keep_with_next on the
        # image paragraph), but the caption does not pull the next paragraph along, so the block is not pushed to a new page.
        p.paragraph_format.keep_with_next = False
        for run in p.runs:
            set_run_font(run, CAPTION_PT, bold=True)
        return p

    def add_figure_image(rel_path: str, width_cm: float = 14.0):
        img_path = ROOT / rel_path
        if not img_path.is_file():
            add_styled(
                f"(Missing figure file: {rel_path})",
                "Normal",
                first_line_indent=False,
                italic=True,
            )
            return None
        p = OxmlElement("w:p")
        insert_before_sect(p)
        paragraph = Paragraph(p, new)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run()
        run.add_picture(str(img_path), width=Cm(width_cm))
        pf = paragraph.paragraph_format
        pf.space_before = Pt(6)
        pf.space_after = Pt(6)
        # The caption sits below the figure: keep the figure on the same page as the caption.
        pf.keep_with_next = True
        return paragraph

    def add_figure_row(rel_paths: list[str], cell_w_cm: float = ROW_CELL_W_CM,
                       captions: list[str] | None = None, max_h_cm: float | None = None):
        """Lay out several images in one row with a borderless table, centered on the page.
        captions: short caption per cell (second table row), used for the Appendix C contact sheet."""
        n = len(rel_paths)
        if n == 0:
            return None
        rows = 2 if captions else 1
        table = new.add_table(rows=rows, cols=n)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        tbl = table._tbl
        body.remove(tbl)
        insert_before_sect(tbl)
        tblPr = tbl.tblPr
        for tag in ("w:tblW", "w:tblLayout", "w:tblBorders"):
            old = tblPr.find(qn(tag))
            if old is not None:
                tblPr.remove(old)
        col_w = cell_w_cm + 0.3
        tbl_w = OxmlElement("w:tblW")
        tbl_w.set(qn("w:w"), str(int(col_w * n * 567)))
        tbl_w.set(qn("w:type"), "dxa")
        tblPr.append(tbl_w)
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblPr.append(layout)
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "nil")
            borders.append(el)
        tblPr.append(borders)
        for gc in tbl.tblGrid.findall(qn("w:gridCol")):
            gc.set(qn("w:w"), str(int(col_w * 567)))
        for r in table.rows:
            trPr = r._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
        for c_idx, rel_path in enumerate(rel_paths):
            cell = table.cell(0, c_idx)
            cell.width = Cm(col_w)
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_before = Pt(2)
            para.paragraph_format.space_after = Pt(2)
            para.paragraph_format.keep_with_next = True
            img_path = ROOT / rel_path
            if not img_path.is_file():
                run = para.add_run(f"(Missing figure file: {rel_path})")
                set_run_font(run, CAPTION_PT)
                continue
            w = cell_w_cm
            if max_h_cm:
                w = min(w, figure_width_cm(img_path, max_w=cell_w_cm, max_h=max_h_cm))
            para.add_run().add_picture(str(img_path), width=Cm(w))
            if captions:
                cap_cell = table.cell(1, c_idx)
                cap_cell.width = Cm(col_w)
                cp = cap_cell.paragraphs[0]
                cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cp.paragraph_format.space_before = Pt(0)
                cp.paragraph_format.space_after = Pt(6)
                cp.paragraph_format.line_spacing = 1.0
                run = cp.add_run(captions[c_idx])
                set_run_font(run, 10.5, bold=True)
        # Thin empty paragraph after the table so the next caption/paragraph does not stick to the table.
        add_styled("", "Normal", first_line_indent=False, space_after=2, line_spacing=1.0)
        return table

    def set_cell_border(cell):
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        tcBorders = OxmlElement("w:tcBorders")
        for edge in ("top", "left", "bottom", "right"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "8")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
            tcBorders.append(el)
        old = tcPr.find(qn("w:tcBorders"))
        if old is not None:
            tcPr.remove(old)
        tcPr.append(tcBorders)

    def shade_cell(cell, fill="D9E2F3"):
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), fill)
        shd.set(qn("w:val"), "clear")
        old = tcPr.find(qn("w:shd"))
        if old is not None:
            tcPr.remove(old)
        tcPr.append(shd)

    def add_bordered_table(data_rows: list[list[str]]):
        cols = max(len(r) for r in data_rows)
        data_rows = [r + [""] * (cols - len(r)) for r in data_rows]
        usable_cm = 21.0 - MARGIN_LEFT_CM - MARGIN_RIGHT_CM
        widths, short = table_layout(data_rows, usable_cm)
        table = new.add_table(rows=len(data_rows), cols=cols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        tbl = table._tbl
        body.remove(tbl)
        insert_before_sect(tbl)
        tblPr = tbl.tblPr
        if tblPr is None:
            tblPr = OxmlElement("w:tblPr")
            tbl.insert(0, tblPr)
        for tag in ("w:tblW", "w:tblLayout", "w:tblCellMar"):
            old = tblPr.find(qn(tag))
            if old is not None:
                tblPr.remove(old)
        tbl_w = OxmlElement("w:tblW")
        tbl_w.set(qn("w:w"), str(int(sum(widths) * 567)))
        tbl_w.set(qn("w:type"), "dxa")
        tblPr.append(tbl_w)
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblPr.append(layout)
        cell_mar = OxmlElement("w:tblCellMar")
        for edge, val in (("top", 40), ("bottom", 40), ("left", 90), ("right", 90)):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:w"), str(val))
            el.set(qn("w:type"), "dxa")
            cell_mar.append(el)
        tblPr.append(cell_mar)
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "8")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
            borders.append(el)
        old = tblPr.find(qn("w:tblBorders"))
        if old is not None:
            tblPr.remove(old)
        tblPr.append(borders)
        grid = tbl.tblGrid
        for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(int(w * 567)))
        for r_idx, row in enumerate(data_rows):
            tr = table.rows[r_idx]._tr
            trPr = tr.get_or_add_trPr()
            # Never split a row across two pages.
            cant_split = OxmlElement("w:cantSplit")
            trPr.append(cant_split)
            if r_idx == 0:
                # Repeat the header row at the top of each page when a long table breaks across pages.
                tbl_header = OxmlElement("w:tblHeader")
                tbl_header.set(qn("w:val"), "true")
                trPr.append(tbl_header)
            for c_idx, val in enumerate(row):
                cell = table.cell(r_idx, c_idx)
                cell.width = Cm(widths[c_idx])
                cell.text = soft_breaks(val, widths[c_idx])
                set_cell_border(cell)
                tcPr = cell._tc.get_or_add_tcPr()
                v_align = OxmlElement("w:vAlign")
                v_align.set(qn("w:val"), "center")
                tcPr.append(v_align)
                if r_idx == 0:
                    shade_cell(cell)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    p.paragraph_format.line_spacing = REF_LINE
                    p.paragraph_format.first_line_indent = Cm(0)
                    p.alignment = (WD_ALIGN_PARAGRAPH.CENTER if (r_idx == 0 or short[c_idx])
                                   else WD_ALIGN_PARAGRAPH.LEFT)
                    if r_idx == 0:
                        p.paragraph_format.keep_with_next = True   # header row stays with the first row
                    for run in p.runs:
                        set_run_font(run, TABLE_PT, bold=(r_idx == 0))
                    if r_idx > 0 and re.fullmatch(r"https?://\S+", val.strip()):
                        wrap_runs_in_external_link(p, val.strip())
        return table

    def add_paragraph_with_cite_links(text: str):
        """Split text on known cite keys and hyperlink them to ref bookmarks."""
        p = OxmlElement("w:p")
        insert_before_sect(p)
        paragraph = Paragraph(p, new)
        paragraph.style = new.styles["Normal"]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = paragraph.paragraph_format
        pf.line_spacing = BODY_LINE
        pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        pf.space_after = Pt(6)
        pf.first_line_indent = Cm(FIRST_INDENT_CM)

        # Build segments by scanning for cite labels in parentheses
        cites = [(label, bookmark) for bookmark, _full, label in REFERENCES]
        cites.sort(key=lambda x: -len(x[0]))
        remaining = text
        while remaining:
            earliest = None
            earliest_label = None
            earliest_bm = None
            for label, bm in cites:
                needle = f"({label})"
                idx = remaining.find(needle)
                if idx >= 0 and (earliest is None or idx < earliest):
                    earliest = idx
                    earliest_label = label
                    earliest_bm = bm
            if earliest is None:
                run = paragraph.add_run(remaining)
                set_run_font(run, BODY_PT)
                break
            if earliest > 0:
                run = paragraph.add_run(remaining[:earliest])
                set_run_font(run, BODY_PT)
            # linked cite including parentheses
            add_internal_hyperlink(paragraph, earliest_bm, f"({earliest_label})")
            remaining = remaining[earliest + len(earliest_label) + 2 :]
        return paragraph

    add_cover_pages()

    add_heading1_new_page("Declaration", bookmark="loi_cam_doan")
    for para in DECLARATION_PARAS:
        add_styled(para, "Normal", first_line_indent=True)
    add_blank(2)
    add_styled(
        f"{PLACE_YEAR}",
        "Normal",
        first_line_indent=False,
        justify=False,
        space_after=4,
    )
    add_styled(
        f"Student",
        "Normal",
        first_line_indent=False,
        justify=False,
        space_after=4,
    )
    add_styled(
        AUTHOR_NAME,
        "Normal",
        first_line_indent=False,
        bold=True,
        justify=False,
        space_after=6,
    )

    add_heading1_new_page("Summary", bookmark="tom_tat")
    for para in SUMMARY_PARAS:
        add_styled(para, "Normal", first_line_indent=True)

    add_heading1_new_page("Abstract", bookmark="abstract")
    for para in ABSTRACT_EN_PARAS:
        add_styled(para, "Normal", first_line_indent=True)

    add_heading1_new_page("Acknowledgements", bookmark="loi_cam_on")
    for para in THANKS_PARAS:
        add_styled(para, "Normal", first_line_indent=True)

    def collect_captions(prefix: str) -> list[str]:
        """Captions in chapter order, read from the chapter drafts so the lists never drift."""
        found: list[str] = []
        for md in CHAPTER_MDS:
            for line in md.read_text(encoding="utf-8").splitlines():
                if line.startswith(CHAPTER_STOP_HEADINGS):
                    break
                t = line.strip()
                if is_caption(t, prefix):
                    found.append(clean_inline(t).strip().rstrip("."))
        return found

    APPENDIX_E_FIGURES = [
        ("../diagrams/H4_1_aws_architecture_driver.png", f"{FIGURE_LABEL} E.1. Behavioral flow model: driver functional group"),
        ("../diagrams/H4_1_aws_architecture_customer.png", f"{FIGURE_LABEL} E.2. Behavioral flow model: customer functional group"),
        ("../diagrams/H4_1_aws_architecture_dispatcher.png", f"{FIGURE_LABEL} E.3. Behavioral flow model: dispatcher functional group"),
        ("../diagrams/H4_1_aws_architecture_sysadmin.png", f"{FIGURE_LABEL} E.4. Behavioral flow model: system administrator functional group"),
    ]
    TABLE_A1_CAPTION = f"{TABLE_LABEL} A.1. Tools of the Vietnamese language pack by functional group (48 tools)"
    TABLE_D1_CAPTION = f"{TABLE_LABEL} D.1. English–Vietnamese glossary"
    TABLE_E1_CAPTION = f"{TABLE_LABEL} E.1. The 29 behavioral flows numbered in {FIGURE_LABEL}s E.1–E.4"

    add_heading1_new_page("List of Figures", bookmark="ds_hinh")
    for caption in collect_captions(FIGURE_LABEL) + [c for _p, c in APPENDIX_C_PHONE + APPENDIX_C_WEB] + [
        c for _p, c in APPENDIX_E_FIGURES
    ]:
        add_styled(caption, "Normal", first_line_indent=False)

    add_heading1_new_page("List of Tables", bookmark="ds_bang")
    for caption in collect_captions(TABLE_LABEL) + [TABLE_A1_CAPTION, TABLE_D1_CAPTION, TABLE_E1_CAPTION]:
        add_styled(caption, "Normal", first_line_indent=False)

    # List of abbreviations (after the List of Tables, before the Table of Contents) — per VN thesis guidelines (UEH/CTU/…)
    add_heading1_new_page("List of Abbreviations", bookmark="ds_viet_tat")
    add_styled(
        "Only terms that are used several times are abbreviated. At their first occurrence in the main body, "
        "these terms are written in full, followed by the abbreviation in parentheses. The table below is sorted alphabetically.",
        "Normal",
        first_line_indent=True,
    )
    _chapter_text = "\n".join(m.read_text(encoding="utf-8") for m in CHAPTER_MDS)
    _chapter_text = re.sub(r"`[^`]*`|https?://\S+", " ", _chapter_text)
    # Abbreviations used in Table E.1 (Protocol column), which is built here rather than read from the chapters.
    _APPENDIX_ABBR = {"HTTPS", "WSS", "TLS", "SDK"}
    _used_abbr = sorted(
        (
            (a, b, c) for a, b, c in ABBREVIATIONS_EN
            if a in _APPENDIX_ABBR
            or len(re.findall(r"(?<![A-Za-z0-9_])" + re.escape(a) + r"(?:s|\d+)?(?![A-Za-z0-9_])", _chapter_text)) >= 2
        ),
        key=lambda r: r[0].lower(),
    )
    add_bordered_table(
        [["Abbreviation", "Meaning"]]
        + [[a, f"{b} ({c})" if c else b] for a, b, c in _used_abbr]
    )

    # Auto TOC (clickable after Update Field in Word)
    add_heading1_new_page("Table of Contents", bookmark="muc_luc")
    toc_p = OxmlElement("w:p")
    insert_before_sect(toc_p)
    toc_para = Paragraph(toc_p, new)
    add_toc_field(toc_para)

    def load_chapter_body(md_path: Path) -> list[str]:
        md_lines = md_path.read_text(encoding="utf-8").splitlines()
        content_lines: list[str] = []
        for line in md_lines:
            if line.startswith(CHAPTER_STOP_HEADINGS):
                break
            if line.strip() == "---" and content_lines and any(
                h in x for x in content_lines[-20:] for h in CHAPTER_SUMMARY_HEADINGS
            ):
                break
            content_lines.append(line)
        return content_lines

    def render_chapter(md_path: Path, bookmark: str) -> None:
        nonlocal landscape_open
        content_lines = load_chapter_body(md_path)
        first_h1 = True
        i = 0
        while i < len(content_lines):
            s = content_lines[i].strip()
            i += 1
            if not s:
                continue
            if s.startswith(">"):
                s = s.lstrip(">").strip()
                if not s:
                    continue
            if s.startswith("|") and "|" in s[1:]:
                rows = [s]
                while i < len(content_lines) and content_lines[i].strip().startswith("|"):
                    rows.append(content_lines[i].strip())
                    i += 1
                data_rows = []
                for r in rows:
                    core = r.replace("|", "").replace("-", "").replace(":", "").replace(" ", "")
                    if core:
                        data_rows.append([clean_inline(c).strip() for c in r.strip("|").split("|")])
                if data_rows:
                    add_bordered_table(data_rows)
                    add_styled("", "Normal", first_line_indent=False, space_after=6)
                continue
            if is_caption(s, TABLE_LABEL):
                add_table_caption(clean_inline(s).strip())
                continue
            if is_caption(s, FIGURE_LABEL):
                cap = add_figure_caption(clean_inline(s).strip())
                if landscape_open:
                    section_break(landscape=True, host=cap)   # the landscape page ends at the caption
                    landscape_open = False
                continue
            if s.startswith("![") and "](" in s and s.endswith(")"):
                # ![alt](relative/path.png)
                # ![alt|h=9](path)            -> limit the figure height to 9 cm
                # ![alt|row=4.6](a.jpg;b.jpg;c.jpg) -> images laid out in one row, each cell 4.6 cm wide
                alt, path = s[2:].split("](", 1)
                path = path[:-1]
                opts: dict[str, str] = {}
                for tok in alt.split("|")[1:]:
                    k, _, v = tok.partition("=")
                    opts[k.strip()] = v.strip()
                if "row" in opts:
                    cell_w = float(opts["row"]) if opts["row"] else ROW_CELL_W_CM
                    add_figure_row([p.strip() for p in path.split(";") if p.strip()], cell_w_cm=cell_w)
                    continue
                if path.endswith("H4_1_aws_architecture.png"):
                    # Figure 4.1 is printed on its own landscape A4 page (figure area 24.7 × 14.5 cm).
                    section_break(landscape=False)
                    landscape_open = True
                    width = figure_width_cm(ROOT / path, max_w=24.7, max_h=14.5)
                elif "diagrams/H4_S" in path:
                    width = figure_width_cm(ROOT / path, max_h=float(opts.get("h", SEQ_MAX_H_CM)))
                else:
                    width = figure_width_cm(ROOT / path, max_h=float(opts.get("h", FIG_MAX_H_CM)))
                add_figure_image(path, width_cm=width)
                continue
            if s.startswith("# "):
                title = clean_inline(s[2:]).strip()
                if first_h1:
                    add_heading1_new_page(title, bookmark=bookmark)
                    first_h1 = False
                else:
                    add_styled(title, "Heading 1", first_line_indent=False)
                continue
            if s.startswith("## "):
                add_styled(clean_inline(s[3:]).strip(), "Heading 2", first_line_indent=False)
                continue
            if s.startswith("### "):
                add_styled(clean_inline(s[4:]).strip(), "Heading 3", first_line_indent=False)
                continue
            text = clean_inline(s)
            if any(f"({label})" in text for _, _, label in REFERENCES):
                add_paragraph_with_cite_links(text)
            elif re.match(r"^(- |\d+\. )", s):
                add_list_item(s)
            else:
                add_styled(text, "Normal", first_line_indent=True)

    for idx, md_path in enumerate(CHAPTER_MDS, start=1):
        render_chapter(md_path, bookmark=f"chuong_{idx}")

    add_heading1_new_page("Conclusion and Future Work", bookmark="ket_luan")
    for para in CONCLUSION_PARAS:
        if para.startswith("- "):
            add_list_item(para)
        else:
            add_styled(para, "Normal", first_line_indent=True)

    add_heading1_new_page("References", bookmark="tai_lieu_tham_khao")
    add_styled(
        "The list below contains the sources cited in this thesis, arranged alphabetically by author.",
        "Normal",
        first_line_indent=True,
    )
    def _ref_key(r):
        plain = r[1].replace("«", "").replace("»", "")
        return unicodedata.normalize("NFKD", plain).encode("ascii", "ignore").decode().lower()

    for bm, ref, _label in sorted(REFERENCES, key=_ref_key):
        # «…» marks italic text (book titles, journal name + volume, ...); split into runs.
        segments = re.split(r"«(.*?)»", ref)
        p = add_styled(
            segments[0],
            "Normal",
            first_line_indent=False,
            bookmark=bm,
            line_spacing=REF_LINE,
        )
        for k, seg in enumerate(segments[1:], start=1):
            if seg:
                run = p.add_run(seg)
                set_run_font(run, BODY_PT, bold=False)
                run.italic = k % 2 == 1
        # Keep bookmarkEnd at the end of the paragraph after adding runs.
        for end in p._p.findall(qn("w:bookmarkEnd")):
            p._p.append(end)
        pf = p.paragraph_format
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-1.0)

    add_heading1_new_page("Appendices", bookmark="phu_luc")
    add_styled(
        "The appendices comprise: A — tool catalog; B — sample dialogue scenarios; C — main user interface screenshots; "
        "D — English–Vietnamese glossary; E — behavioral flow models by user group. The environment configuration, "
        "the commands for reproducing the results and all user interface screenshots are in the docs/thesis/supplement folder of the source repository. The full requirements traceability matrix is not printed; traceability is shown through "
        "Table 4.11 (non-functional requirements – design), Table 5.6 (design – implementation) and Tables 6.1 and 6.15 (requirements – evaluation results).",
        "Normal",
        first_line_indent=True,
    )

    # ---- Appendix A: tool catalog ----
    add_styled("Appendix A. Tool Catalog of the Voice Assistant", "Heading 2", first_line_indent=False)
    add_styled(APPENDIX_A_INTRO, "Normal", first_line_indent=True)
    add_table_caption(TABLE_A1_CAPTION)
    add_bordered_table(
        [["Group", "Count", "Tool names"]]
        + [[g, str(len(ns)), ", ".join(ns)] for g, ns in APPENDIX_A_GROUPS]
    )
    add_styled(
        "In the calling and messaging groups, the tools prefixed with find_/select_/confirm_ implement the confirmation steps that precede "
        "placing a real call or sending a real message. The full description of each tool is given in the tool schema in the source code (Section 5.2).",
        "Normal", first_line_indent=True,
    )
    add_styled("", "Normal", first_line_indent=False, space_after=6)

    # ---- Appendix B: dialogue scenarios ----
    add_styled("Appendix B. Sample Dialogue Scenarios", "Heading 2", first_line_indent=False)
    add_styled(APPENDIX_B_INTRO, "Normal", first_line_indent=True)
    for title, turns in APPENDIX_B_DIALOGUES:
        add_styled(title, "Heading 3", first_line_indent=False)
        for turn in turns:
            add_styled(turn, "Normal", first_line_indent=False, space_after=2, line_spacing=1.15)
        add_styled("", "Normal", first_line_indent=False, space_after=6)

    # ---- Appendix C: UI screenshots ----
    add_styled("Appendix C. Screenshots of the App and the Admin Consoles", "Heading 2", first_line_indent=False)
    add_styled(
        "The images below illustrate the prototype's user interface at the time they were captured. All identifying information "
        "in the images (phone numbers, email addresses, license plates, etc.) belongs to internal test accounts.",
        "Normal",
        first_line_indent=True,
    )
    for i in range(0, len(APPENDIX_C_PHONE), 3):
        chunk = APPENDIX_C_PHONE[i:i + 3]
        add_figure_row([p for p, _ in chunk], cell_w_cm=ROW_CELL_W_CM, captions=[c for _, c in chunk])
    for i in range(0, len(APPENDIX_C_WEB), 2):
        chunk = APPENDIX_C_WEB[i:i + 2]
        add_figure_row([p for p, _ in chunk], cell_w_cm=7.2, captions=[c for _, c in chunk])
    add_styled(APPENDIX_C_BACKUP_LINK, "Normal", first_line_indent=True)

    # ---- Appendix D: glossary ----
    add_styled("Appendix D. English–Vietnamese Glossary", "Heading 2", first_line_indent=False)
    add_styled(
        "Table D.1 lists the technical terms that appear in the thesis together with their Vietnamese translations. The source "
        "of each definition is cited at its first use in the main body; there, the Vietnamese edition gives the Vietnamese term with the original term in parentheses.",
        "Normal",
        first_line_indent=True,
    )
    add_table_caption(TABLE_D1_CAPTION)
    # Keep only original (English) terms that actually appear in the main body: this table explains the original
    # terms given in parentheses at first use; terms that appear only in translation need no lookup.
    _lower_text = _chapter_text.lower()
    _used_terms = [
        r for r in APPENDIX_G_TERMS
        if r[0].split("(")[0].strip().lower() in _lower_text
    ]
    add_bordered_table([["English term", "Vietnamese term"]] + [[r[0], r[1]] for r in sorted(_used_terms, key=lambda r: r[0].lower())])

    # ---- Appendix E: behavioral flow models by user group (moved from Section 4.3.2) ----
    add_styled("Appendix E. Behavioral Flow Models by User Group", "Heading 2", first_line_indent=False)
    add_styled(
        "The four figures below show the behavioral flows of each user group overlaid on the overall architecture (Figure 4.1). "
        "The numbers on the arrows are the flow numbers listed in Table E.1, which follows the four figures; components that are not "
        "involved in a group's flows are dimmed.",
        "Normal",
        first_line_indent=True,
    )
    for _path, _cap in APPENDIX_E_FIGURES:
        add_figure_image(_path, width_cm=15.0)
        add_figure_caption(_cap)

    add_table_caption(TABLE_E1_CAPTION)
    add_bordered_table([
        ["No.", "From → To", "Protocol", "Purpose", "Figure", "Sequence diagram"],
        ["①", "Driver app → API Gateway → Identity", "HTTPS", "Log in and refresh the token", "E.1", "S1"],
        ["②", "Identity → DynamoDB (accounts, driver-settings)", "AWS SDK", "Read accounts and store refresh token hashes", "E.1, E.3, E.4", "S1"],
        ["③", "Driver app → API Gateway → Trip and Dispatch", "HTTPS", "Request a voice token and look up trips", "E.1", "S2"],
        ["④", "Trip and Dispatch → LiveKit Cloud", "HTTPS", "Create rooms, assign agents and place SIP calls", "E.1, E.2, E.3", "S2, S4, S5"],
        ["⑤", "Driver app ↔ LiveKit Cloud", "WebRTC", "Carry two-way audio", "E.1", "S2, S3"],
        ["⑥", "LiveKit Cloud ↔ conversational agent", "WebRTC, WebSocket", "Dispatch jobs to the agent and carry audio", "E.1, E.2", "S2, S3"],
        ["⑦", "Conversational agent → AI providers (primary, fallback)", "HTTPS, gRPC", "Recognize speech, generate responses and synthesize speech", "E.1, E.2", "S3"],
        ["⑧", "Conversational agent → API Gateway → Trip and Dispatch", "HTTPS", "Register the session, load context and call business tools", "E.1, E.2", "S2–S5"],
        ["⑨", "Trip and Dispatch → DynamoDB (trips, ws-connections)", "AWS SDK", "Read and write trips and WebSocket connections", "E.1, E.2, E.3", "S3, S4"],
        ["⑩", "Trip and Dispatch → API Gateway WebSocket → driver app", "WSS", "Push a notification when a trip changes", "E.1", "S4"],
        ["⑪", "LiveKit Cloud → Twilio (SIP trunk) → phone", "SIP, telephone network", "Place trip offer calls to drivers and calls to customers", "E.1, E.2, E.3", "S4, S5"],
        ["⑫", "Trip and Dispatch → Messaging → Twilio → customer's phone", "HTTPS, SMS", "Send SMS messages to customers", "E.1, E.2", "S5"],
        ["⑬", "Twilio → API Gateway → Messaging", "HTTPS (webhook)", "Report call status and SMS delivery status", "E.1, E.2", "S5"],
        ["⑭", "Conversational agent → API Gateway → Call Records", "HTTPS", "Write the transcript and summary when the session ends", "E.1, E.2", "S6"],
        ["⑮", "Trip and Dispatch → API Gateway → Call Records", "HTTPS", "Read the summary of the most recent call", "E.1", "S6"],
        ["⑯", "Call Records → DynamoDB (call-records)", "AWS SDK", "Store and read call records", "E.1–E.4", "S6"],
        ["⑰", "Admin console, monitoring console → API Gateway → services", "HTTPS", "Dispatch trips, manage accounts and view call logs; view service status, logs and reports", "E.3, E.4", "S7"],
        ["⑱", "All services and the agent → CloudWatch Logs", "AWS SDK", "Write logs tagged with the room ID (CON-04)", "E.1, E.2, E.4", "All diagrams"],
        ["⑲", "EventBridge Scheduler → Operations Monitoring", "Lambda invocation", "Trigger the daily report at 00:15", "E.4", "S7"],
        ["⑳", "Operations Monitoring → API Gateway → Call Records", "HTTPS", "Read one day's conversation transcripts", "E.4", "S7"],
        ["㉑", "Operations Monitoring → DynamoDB (daily-reports)", "AWS SDK", "Store the daily report", "E.4", "S7"],
        ["㉒", "Messaging → DynamoDB (channel-events)", "AWS SDK", "Store Twilio events and SMS sending results", "E.1, E.2", "S5"],
        ["㉓", "Trip and Dispatch → map service", "HTTPS", "Geocode addresses; retrieve directions, arrival times and the distance matrix (Section 5.4.4)", "E.1, E.3", "None"],
        ["㉔", "Trip and Dispatch → Redis (optional)", "TLS", "Cache open sessions, pending notifications and context between Lambda invocations", "E.1, E.3", "S2"],
        ["㉕", "Driver app → map service", "HTTPS", "Load base map tiles for display", "E.1", "None"],
        ["㉖", "Trip and Dispatch → API Gateway → Identity", "HTTPS, service JWT", "Read the driver's account and settings when loading context", "E.1, E.3", "S2"],
        ["㉗", "Operations Monitoring → API Gateway → services", "HTTPS", "Check the status of each service", "E.4", "None"],
        ["㉘", "Operations Monitoring → AI providers", "HTTPS", "Have a model score a sample of answers when building the daily report", "E.4", "S7"],
        ["㉙", "Operations Monitoring → CloudWatch Logs, Amazon ECS", "AWS SDK", "Read logs and the number of running agent tasks", "E.4", "None"],
    ])

    drop_orphan_images(new)
    new.save(str(OUT))
    return OUT


if __name__ == "__main__":
    out = build()
    print("Wrote", out)
