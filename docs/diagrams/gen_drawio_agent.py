"""Generate the conversational-agent component diagram (Hình 4.10, mục 4.6.1).

Run:  python3 docs/diagrams/gen_drawio_agent.py
Output (same folder): H4_agent_components.drawio (Vietnamese) and
H4_agent_components_en.drawio (English). Export PNG with:

  /Applications/draw.io.app/Contents/MacOS/draw.io --export --format png --scale 2 \
      --border 16 -o H4_agent_components.png H4_agent_components.drawio

Grey boxes are reused off-the-shelf parts (LiveKit Agents framework); blue boxes
are written for this thesis (src/backend/llm-orchestrator/app); dashed grey boxes
are systems outside the agent. Every shape carries a `source` attribute pointing at
the code that implements it. Fonts are sized for print: the figure is placed
14.5 cm wide, so 22 px text prints at about 8 pt.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

OUT_DIR = Path(__file__).resolve().parent

FONT = "fontFamily=Helvetica;"
TEXT = "#232F3E"
OWN_FILL, OWN_STROKE = "#DAE8FC", "#2F5597"      # written for the thesis
REUSE_FILL, REUSE_STROKE = "#EDEDED", "#7F7F7F"  # off-the-shelf
EXT_FILL, EXT_STROKE = "#F7F7F7", "#8C8C8C"      # outside the agent

FS = 22       # body text
FS_TITLE = 24

# Labels: key -> (vietnamese, english). "\n" breaks a line; the first line is bold.
L = {
    "title": ("Tác nhân hội thoại (Python, luận văn tự phát triển)",
              "Conversational agent (Python, written for this thesis)"),
    "framework": ("Khung LiveKit Agents (có sẵn)\nAgentSession: VAD → STT → LLM → TTS\nworker nhận việc · ngắt lời · sinh trước\nkhai báo công cụ · FallbackAdapter",
                  "LiveKit Agents framework (reused)\nAgentSession: VAD → STT → LLM → TTS\nworker dispatch · interruptions · preemptive reply\ntool declaration · FallbackAdapter"),
    "router": ("① Định tuyến phiên\ntên phòng, metadata →\nloại phiên, ngôn ngữ",
               "① Session router\nroom name, metadata →\nsession type, language"),
    "agents": ("② Các tác nhân\ntài xế, gọi khách, lắng nghe\nlời nhắc + tập công cụ\nchuyển giao giữa tác nhân",
               "② Agents\ndriver, customer call, listener\nprompt + tool set\nhandoff between agents"),
    "turn": ("③ Kiểm soát lượt\ncâu đệm · xử lý im lặng\nxác nhận hai bước\nchặn gọi nhầm",
             "③ Turn control\nhold phrase · silence\ntwo-step confirm\ncall guard"),
    "tools": ("④ Công cụ\n42 công cụ của tài xế;\nđọc trạng thái trước",
              "④ Tools\n42 driver tools;\nread session state first"),
    "state": ("⑤ Trạng thái phiên\nngữ cảnh tải trước ·\nhành động chờ xác nhận",
              "⑤ Session state\nprefetched context ·\npending confirmations"),
    "api": ("⑥ Mô-đun gọi API\nthời gian chờ ·\ntoken dịch vụ · nhật ký",
            "⑥ API client\ntimeouts ·\nservice token · logging"),
    "speech": ("⑦ Chuẩn hóa văn bản đọc\nsố điện thoại · số tiền ·\nbiển số · từ viết tắt",
               "⑦ Spoken-text normaliser\nphone numbers · amounts ·\nplates · abbreviations"),
    "obs": ("⑧ Quan sát\nchỉ số phiên · bản ghi ·\nnhật ký gắn mã phòng",
            "⑧ Observability\nsession metrics · transcript ·\nroom-tagged logs"),
    "providers": ("⑨ Lớp nhà cung cấp AI\nkhởi tạo theo cấu hình · chuỗi dự phòng cho STT, LLM, TTS",
                  "⑨ AI provider layer\nconfig-driven factory · fallback chain for STT, LLM, TTS"),
    "livekit": ("LiveKit Cloud\nphòng hội thoại\n\nâm thanh\nWebRTC · SIP",
                "LiveKit Cloud\nconversation room\n\naudio\nWebRTC · SIP"),
    "gateway": ("API Gateway\nHTTPS + JWT\n\nDịch vụ nghiệp vụ;\nNhật ký cuộc gọi",
                "API Gateway\nHTTPS + JWT\n\nbusiness services;\ncall records"),
    "ai": ("Nhà cung cấp AI\nSTT · LLM · TTS", "AI providers\nSTT · LLM · TTS"),
    "audio": ("âm thanh", "audio"),
    "http": ("HTTPS + JWT", "HTTPS + JWT"),
    "legend_reuse": ("Có sẵn (dùng lại)", "Reused"),
    "legend_own": ("Luận văn tự phát triển", "Written for this thesis"),
    "legend_ext": ("Bên ngoài tác nhân", "Outside the agent"),
}

SOURCES = {
    "framework": "livekit-agents; app/main.py, app/agent/session.py (AgentSession)",
    "router": "app/agent/session.py::_parse_room, _is_telephony_room",
    "agents": "app/voicebot/locales/{vn,en}/agent.py; app/voicebot/customer_call_agent.py; processors/handback.py",
    "turn": "processors/turn_filler.py, pending_action.py, call_intent.py; services/silence_tracker.py",
    "tools": "app/voicebot/locales/{vn,en}/tools/, tools_definition.py",
    "state": "processors/context_store.py, prefetch.py",
    "api": "app/services/backend_api.py",
    "speech": "app/voicebot/speech_text_fix.py; locales/*/pronunciations.py",
    "obs": "app/agent/turn_metrics.py; services/conversation_service.py, session_metrics",
    "providers": "app/providers/{stt,llm,tts}/, providers/fallback.py",
}


def label_html(text: str) -> str:
    lines = text.split("\n")
    head = f"<b>{escape(lines[0])}</b>"
    rest = [escape(x) if x else "" for x in lines[1:]]
    return "<br>".join([head, *rest])


class Doc:
    def __init__(self) -> None:
        self.cells: list[str] = []
        self.n = 2

    def _id(self) -> str:
        self.n += 1
        return f"c{self.n}"

    def box(self, key: str | None, text: str, x, y, w, h, kind: str, *, fs=FS,
            align="center", bold_all=False) -> str:
        fill, stroke, dash = {
            "own": (OWN_FILL, OWN_STROKE, ""),
            "reuse": (REUSE_FILL, REUSE_STROKE, ""),
            "ext": (EXT_FILL, EXT_STROKE, "dashed=1;dashPattern=8 6;"),
            "frame": ("#FFFFFF", OWN_STROKE, ""),
            "plain": ("none", "none", ""),
        }[kind]
        value = f"<b>{escape(text)}</b>" if bold_all else label_html(text)
        valign = "top" if kind == "frame" else "middle"
        style = (f"rounded=1;arcSize=6;whiteSpace=wrap;html=1;{FONT}fontSize={fs};fontColor={TEXT};"
                 f"fillColor={fill};strokeColor={stroke};strokeWidth=2;{dash}align={align};"
                 f"verticalAlign={valign};spacing=8;")
        cid = self._id()
        src = SOURCES.get(key or "", "")
        self.cells.append(
            f'<object id="{cid}" label={quoteattr(value)} source={quoteattr(src)}>'
            f'<mxCell style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell></object>'
        )
        return cid

    def edge(self, a: str, b: str, text: str = "", *, both=False, exit_=None, entry=None) -> None:
        style = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;{FONT}fontSize={FS - 2};"
                 f"fontColor={TEXT};strokeColor={TEXT};strokeWidth=2;endArrow=block;endFill=1;"
                 f"labelBackgroundColor=#FFFFFF;")
        if both:
            style += "startArrow=block;startFill=1;"
        if exit_:
            style += f"exitX={exit_[0]};exitY={exit_[1]};exitDx=0;exitDy=0;"
        if entry:
            style += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
        cid = self._id()
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(escape(text))} style="{style}" edge="1" parent="1" '
            f'source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>'
        )

    def xml(self, name: str) -> str:
        return (
            '<mxfile host="gen_drawio_agent.py"><diagram name=' + quoteattr(name) + '>'
            '<mxGraphModel dx="1200" dy="900" grid="0" gridSize="10" guides="1" tooltips="1" '
            'connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="1100" '
            'pageHeight="1000" math="0" shadow="0"><root><mxCell id="0"/>'
            '<mxCell id="1" parent="0"/>' + "".join(self.cells) + '</root></mxGraphModel></diagram></mxfile>'
        )


def build(lang: int) -> str:
    t = {k: v[lang] for k, v in L.items()}
    d = Doc()
    d.box(None, t["title"], 215, 0, 655, 935, "frame", fs=FS_TITLE, bold_all=True)
    fw = d.box("framework", t["framework"], 235, 50, 615, 150, "reuse")

    lx, rx, bw, bh = 235, 555, 295, 120
    rows = [220, 360, 500, 640]
    router = d.box("router", t["router"], lx, rows[0], bw, bh, "own")
    agents = d.box("agents", t["agents"], rx, rows[0], bw, bh, "own")
    d.box("turn", t["turn"], lx, rows[1], bw, bh, "own")
    tools = d.box("tools", t["tools"], rx, rows[1], bw, bh, "own")
    state = d.box("state", t["state"], lx, rows[2], bw, bh, "own")
    api = d.box("api", t["api"], rx, rows[2], bw, bh, "own")
    d.box("speech", t["speech"], lx, rows[3], bw, bh, "own")
    obs = d.box("obs", t["obs"], rx, rows[3], bw, bh, "own")
    prov = d.box("providers", t["providers"], 235, 780, 615, 120, "own")

    livekit = d.box(None, t["livekit"], 0, 50, 185, 260, "ext")
    gateway = d.box(None, t["gateway"], 900, 500, 200, 260, "ext")
    ai = d.box(None, t["ai"], 900, 780, 200, 120, "ext")

    d.edge(livekit, fw, both=True, exit_=(1, 0.29), entry=(0, 0.5))
    d.edge(router, agents)
    d.edge(agents, tools)
    d.edge(tools, state, exit_=(0.15, 1), entry=(0.85, 0))
    d.edge(api, gateway, exit_=(1, 0.5), entry=(0, 0.23))
    d.edge(tools, api, exit_=(0.6, 1), entry=(0.6, 0))
    d.edge(obs, gateway, exit_=(1, 0.5), entry=(0, 0.77))
    d.edge(prov, ai, both=True)

    y = 960
    d.box(None, "", 215, y, 36, 26, "reuse")
    d.box(None, t["legend_reuse"], 257, y - 8, 230, 42, "plain", align="left")
    d.box(None, "", 495, y, 36, 26, "own")
    d.box(None, t["legend_own"], 537, y - 8, 290, 42, "plain", align="left")
    d.box(None, "", 835, y, 36, 26, "ext")
    d.box(None, t["legend_ext"], 877, y - 8, 230, 42, "plain", align="left")
    return d.xml("H4.10 Tác nhân hội thoại" if lang == 0 else "H4.10 Conversational agent")


def main() -> None:
    for lang, suffix in ((0, ""), (1, "_en")):
        out = OUT_DIR / f"H4_agent_components{suffix}.drawio"
        out.write_text(build(lang), encoding="utf-8")
        print("wrote", out)


if __name__ == "__main__":
    main()
