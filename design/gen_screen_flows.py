"""Generate the screen-flow diagrams in design/flows/ (draw.io + PNG).

Run:  python3 design/gen_screen_flows.py            # writes .drawio
      python3 design/gen_screen_flows.py --png      # also exports PNG via draw.io desktop

One diagram per actor:
  screen_flow_driver.drawio      Tài xế — src/frontend/driver-app (Expo Router)
  screen_flow_dispatcher.drawio  Điều phối viên — src/frontend/admin-panel (React Router)
  screen_flow_sysadmin.drawio    Quản trị viên hệ thống — src/frontend/super-admin-panel
  screen_flow_customer.drawio    Khách hàng — no app: phone call (SIP/Twilio) and SMS

Screen codes (D.., A.., S..) match design/README.md. Every edge comes from the
source: router.push/replace/navigate calls, <Link to>, tab layouts and the
guards in the route files (see the edge comments below).

Print size: each diagram is ≤ 1100 px wide so it can be placed 14.5 cm wide in
the thesis; box text 22 px (≈ 8.2 pt) and edge labels 20 px (≈ 7.5 pt) at that
size, the same rule as docs/diagrams (main text ≥ 8 pt, secondary ≥ 6.5 pt).
Edit this script and rerun; do not hand-edit the generated files.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

OUT = Path(__file__).resolve().parent / "flows"
DRAWIO = "/Applications/draw.io.app/Contents/MacOS/draw.io"

FONT = "fontFamily=Helvetica;"
INK = "#232F3E"
PURPLE = "#6B4BD8"
PURPLE_FILL = "#F1ECFF"
GREY = "#5F6B7A"
GREEN = "#2E8540"
RED = "#C0392B"

BOX_FS = 22
EDGE_FS = 20
FRAME_FS = 22
SUB_FS = 19  # second line inside a box (≈ 7.1 pt at 14.5 cm)


class Diagram:
    def __init__(self, name: str, width: int, height: int) -> None:
        self.name = name
        self.width = width
        self.height = height
        self.cells: list[str] = []
        self._n = 0

    def _id(self) -> str:
        self._n += 1
        return f"c{self._n}"

    def frame(self, x, y, w, h, title, *, dashed=True, fill="none") -> str:
        cid = self._id()
        style = (
            f"rounded=1;arcSize=3;whiteSpace=wrap;html=1;{FONT}fontSize={FRAME_FS};"
            f"fontStyle=1;fontColor={GREY};strokeColor={GREY};fillColor={fill};"
            f"verticalAlign=top;align=left;spacingLeft=12;spacingTop=4;"
            + ("dashed=1;dashPattern=8 6;" if dashed else "")
        )
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(escape(title))} style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
        )
        return cid

    def box(self, x, y, w, h, code, name, *, kind="screen", sub="") -> str:
        """kind: screen | overlay (sheet/panel above every tab) | dialog | state | ext."""
        cid = self._id()
        stroke, fill, extra = PURPLE, "#FFFFFF", ""
        if kind == "overlay":
            fill, extra = PURPLE_FILL, "dashed=1;dashPattern=6 4;"
        elif kind == "dialog":
            stroke, fill, extra = GREY, "#F7F8FA", "dashed=1;dashPattern=6 4;"
        elif kind == "state":
            fill = "#FFFFFF"
        elif kind == "ext":
            stroke, fill, extra = GREY, "#EEF0F3", "dashed=1;dashPattern=6 4;"
        elif kind == "ok":
            stroke, fill = GREEN, "#EAF6EC"
        elif kind == "fail":
            stroke, fill = RED, "#FCEDEB"
        label = f"<b>{escape(code)}</b><br>{escape(name)}" if code else name
        if sub:
            label += f'<br><font style="font-size:{SUB_FS}px" color="{GREY}">{escape(sub)}</font>'
        style = (
            f"rounded=1;arcSize=12;whiteSpace=wrap;html=1;{FONT}fontSize={BOX_FS};"
            f"fontColor={INK};strokeColor={stroke};strokeWidth=2;fillColor={fill};{extra}"
        )
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(label)} style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
        )
        return cid

    def note(self, x, y, w, h, text, *, size=EDGE_FS, align="left") -> str:
        cid = self._id()
        style = (
            f"text;html=1;whiteSpace=wrap;{FONT}fontSize={size};fontColor={GREY};"
            f"align={align};verticalAlign=top;"
        )
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(text)} style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
        )
        return cid

    def edge(self, src, tgt, label="", *, exit=None, entry=None, points=(), dashed=False,
             color=INK, label_pos=None, label_offset=None) -> str:
        cid = self._id()
        style = (
            f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;{FONT}fontSize={EDGE_FS};"
            f"fontColor={INK};strokeColor={color};strokeWidth=2;endArrow=block;endFill=1;"
            f"labelBackgroundColor=#FFFFFF;"
        )
        if dashed:
            style += "dashed=1;dashPattern=8 6;"
        if exit:
            style += f"exitX={exit[0]};exitY={exit[1]};exitDx=0;exitDy=0;"
        if entry:
            style += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
        pts = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points)
        geo_x = "" if label_pos is None else f' x="{label_pos}"'
        off = ""
        if label_offset is not None:
            off = f'<mxPoint x="{label_offset[0]}" y="{label_offset[1]}" as="offset"/>'
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(label)} style="{style}" edge="1" parent="1" '
            f'source="{src}" target="{tgt}"><mxGeometry relative="1"{geo_x} as="geometry">'
            + (f'<Array as="points">{pts}</Array>' if pts else "")
            + off
            + "</mxGeometry></mxCell>"
        )
        return cid

    def xml(self) -> str:
        body = "".join(self.cells)
        return (
            '<mxfile host="gen_screen_flows.py"><diagram name='
            + quoteattr(self.name)
            + f'><mxGraphModel dx="{self.width}" dy="{self.height}" grid="0" gridSize="10" '
            f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
            f'pageWidth="{self.width}" pageHeight="{self.height}" background="#FFFFFF" math="0" shadow="0">'
            '<root><mxCell id="0"/><mxCell id="1" parent="0"/>'
            + body
            + "</root></mxGraphModel></diagram></mxfile>"
        )


# ── Tài xế (driver-app) ──────────────────────────────────────────────────────
def driver() -> Diagram:
    d = Diagram("Screen flow — Tài xế", 1100, 1180)
    W, H = 230, 84

    # (auth) stack — app/(auth)/_layout.tsx; app/_layout.tsx guards it on !accessToken
    auth = d.frame(20, 20, 1060, 220, "Chưa đăng nhập — app/(auth)")
    d01 = d.box(40, 80, W, H, "D01", "Màn hình chào")
    d02 = d.box(420, 80, W, H, "D02", "Đăng nhập")
    d03 = d.box(830, 80, W, H, "D03", "Đăng ký tài xế")
    # LandingScreen.tsx: router.push('/login'), router.push('/register')
    d.edge(d01, d02, "Đăng nhập")
    d.edge(d01, d03, "Đăng ký", exit=(0.5, 1), entry=(0.5, 1),
           points=[(155, 205), (945, 205)], label_pos=0.0)
    # LoginForm.tsx href="/register"; RegisterForm.tsx href="/login"
    d.edge(d02, d03, "Chưa có tài khoản", exit=(1, 0.3), entry=(0, 0.3))
    d.edge(d03, d02, "Đã có tài khoản", exit=(0, 0.75), entry=(1, 0.75))

    # (app) tabs — app/(app)/_layout.tsx: index, dashboard, earnings, profile + Czen orb
    tabs = d.frame(20, 300, 1060, 150,
                   "Đã đăng nhập — 4 tab và nút Czen ở giữa (app/(app)/_layout.tsx)")
    d04 = d.box(40, 350, W, H, "D04", "Trang chủ (bản đồ)")
    d06 = d.box(310, 350, W, H, "D06", "Chuyến")
    d08 = d.box(580, 350, W, H, "D08", "Thu nhập")
    d09 = d.box(850, 350, W, H, "D09", "Cá nhân")
    # LoginForm.tsx / RegisterForm.tsx: router.replace('/(app)') → index (D04)
    d.edge(auth, tabs, "Đăng nhập / đăng ký thành công → D04", exit=(0.5, 1), entry=(0.5, 0))
    # Logout — profile.tsx logoutAndReset → router.replace('/(auth)')
    d.edge(d09, auth, "Đăng xuất", exit=(1, 0.5), entry=(1, 0.5),
           points=[(1094, 392), (1094, 130)], dashed=True, color=GREY,
           label_offset=(-50, 0))

    # Below the tabs
    d05 = d.box(40, 520, W, H, "D05", "Dẫn đường (HUD)")
    d07 = d.box(310, 520, W, H, "D07", "Thêm chuyến vãng lai")
    # DriverMapOverlays.tsx: NextStopCard "Chỉ đường" → NavigationHud
    d.edge(d04, d05, "Chỉ đường")
    # dashboard.tsx router.push('/add-trip'); add-trip.tsx router.replace('/dashboard')
    d.edge(d06, d07, "+ Thêm chuyến", exit=(0.3, 1), entry=(0.3, 0), label_offset=(-78, 0))
    d.edge(d07, d06, "Tạo xong", exit=(0.7, 0), entry=(0.7, 1), label_offset=(58, 0))

    # Profile sub-screens — profile.tsx router.push(...); Screen.tsx back → /profile
    prof = d.frame(560, 500, 520, 560, "Mục trong Cá nhân (quay lại → D09)")
    subs = [
        ("D10", "Cài đặt trợ lý"), ("D11", "Sửa hồ sơ"),
        ("D12", "Quản lý xe"), ("D13", "Tài khoản ngân hàng"),
        ("D14", "Giấy tờ xác minh"), ("D15", "Trung tâm an toàn"),
        ("D16", "Hỗ trợ"), ("D17", "Điều khoản, bảo mật"),
        ("D18", "Câu hỏi thường gặp"), ("D19", "Giới thiệu"),
    ]
    ids = {}
    for i, (code, name) in enumerate(subs):
        col, row = i % 2, i // 2
        ids[code] = d.box(580 + col * 250, 550 + row * 100, W, H, code, name)
    d.edge(d09, prof, "Chọn mục", exit=(0.5, 1), entry=(0.75, 0), label_offset=(55, 0))
    # support.tsx router.push('/faq')
    d.edge(ids["D16"], ids["D18"], "Xem FAQ", label_offset=(0, 0))

    # Overlays above every tab
    d.frame(20, 650, 520, 410, "Lớp phủ trên mọi tab")
    # useDispatchSocket (layout) → TripOfferSheet; accept/reject via tripsService
    d.box(40, 700, 480, 150, "D20", "Bảng mời nhận chuyến (đếm ngược)", kind="overlay",
          sub="Hiện khi có chuyến mới qua WebSocket. Nhận chuyến / Từ chối → bảng đóng, D06 cập nhật")
    # NavigationBar Czen orb; wake word (app/_layout.tsx); useAutoConnectOnNudge;
    # useReturnHomeOnVoiceEnd: router.replace('/(app)')
    d21 = d.box(40, 880, 480, 160, "D21", "Khung trợ lý Czen: kết nối, gợi ý, lời thoại",
                kind="overlay",
                sub="Mở khi chạm nút Czen, nói từ khóa đánh thức, nhắc chủ động hoặc có chuyến mới. "
                    "Kết thúc phiên → về D04")
    d.edge(d21, d04, "", exit=(0, 0.5), entry=(0, 0.5), points=[(8, 960), (8, 392)])

    d.note(20, 1075, 1060, 100,
           "<b>Ghi chú.</b> Mũi tên liền: thao tác của tài xế; nét đứt: thao tác phụ. Chuyển giữa "
           "4 tab bằng thanh điều hướng nên không vẽ mũi tên. Khi D21 mở, thanh tab ẩn; nút giọng "
           "nói trong khung đảm nhận kết nối và kết thúc phiên.")
    return d


# ── Điều phối viên (admin-panel) ─────────────────────────────────────────────
def dispatcher() -> Diagram:
    d = Diagram("Screen flow — Điều phối viên", 1100, 900)
    W, H = 220, 96
    # LoginPage.tsx navigate(ROUTES.TRIP_BOARD); SettingsSidebar.tsx logout → LOGIN
    a01 = d.box(20, 80, 260, 130, "A01", "Đăng nhập",
                sub="Thành công → A02. Đăng xuất ở thanh bên → A01")
    d.frame(320, 20, 760, 520, "Đã đăng nhập — chuyển trang bằng thanh bên (routes/index.tsx)")
    a02 = d.box(340, 80, W, H, "A02", "Bảng chuyến", sub="Chọn tài xế + gửi mời")
    a03 = d.box(590, 80, W, H, "A03", "Bản đồ trực tiếp")
    a04 = d.box(590, 240, W, H, "A04", "Tạo chuyến", sub="Tạo xong / Hủy → A02")
    a05 = d.box(840, 80, W, H, "A05", "Tài xế", sub="Khóa / mở khóa")
    a06 = d.box(840, 240, W, H, "A06", "Khách hàng", sub="Khóa / mở khóa")
    a07 = d.box(840, 400, W, H, "A07", "Nhật ký cuộc gọi")
    d.edge(a01, a02, "", exit=(1, 0.3), entry=(0, 0.4))
    # CreateTripPage.tsx onSuccess / cancel → navigate(ROUTES.TRIP_BOARD)
    d.edge(a04, a02, "", exit=(0, 0.5), entry=(1, 0.75), points=[(575, 288), (575, 152)])
    # TripBoardPage.tsx: TripDetailDrawer, CancelTrip dialog
    a02a = d.box(340, 240, W, H, "A02a", "Chi tiết chuyến (ngăn kéo)", kind="dialog")
    a02b = d.box(340, 400, W, H, "A02b", "Xác nhận hủy chuyến", kind="dialog")
    d.edge(a02, a02a, "Chọn dòng")
    d.edge(a02a, a02b, "Hủy chuyến")
    # CallLogsPage.tsx Dialog
    a07a = d.box(840, 600, W, H, "A07a", "Bản ghi và tóm tắt", kind="dialog")
    d.edge(a07, a07a, "Xem")

    # TripTable.tsx assign + send; CreateTripPage.tsx with a driver → offer (S4)
    ext = d.box(340, 600, 470, 96, "",
                "Ứng dụng tài xế: bảng mời D20, hoặc cuộc gọi mời nhận chuyến (S4)", kind="ext")
    d.edge(a02, ext, "", exit=(0, 0.6), entry=(0, 0.5), points=[(328, 138), (328, 648)],
           dashed=True)
    d.edge(a04, ext, "Tạo kèm tài xế", exit=(0.5, 1), entry=(0.77, 0), dashed=True)

    d.note(20, 730, 1060, 160,
           "<b>Ghi chú.</b> Khung nét đứt nền xám: hộp thoại hoặc ngăn kéo trên trang; hộp xám "
           "dưới cùng: kết quả ở ứng dụng tài xế. Mũi tên nét đứt: lời mời nhận chuyến gửi tới "
           "tài xế. Chưa đăng nhập thì mọi đường dẫn về A01 (ProtectedRoute). "
           "Nguồn: src/frontend/admin-panel/src (pages, routes, layouts).")
    return d


# ── Quản trị viên hệ thống (super-admin-panel) ───────────────────────────────
def sysadmin() -> Diagram:
    d = Diagram("Screen flow — Quản trị viên hệ thống", 1100, 960)
    W, H = 240, 84
    # LoginPage.tsx navigate(ROUTES.OVERVIEW); SettingsSidebar.tsx logout → LOGIN
    s01 = d.box(20, 95, 270, 130, "S01", "Đăng nhập",
                sub="Thành công → S02. Đăng xuất ở thanh bên → S01")
    d.frame(320, 20, 760, 730, "Đã đăng nhập — thanh bên theo nhóm (routes/index.tsx)")
    d.note(345, 62, 300, 30, "<b>Hệ thống</b>")
    s02 = d.box(345, 95, W, H, "S02", "Tổng quan")
    s06 = d.box(345, 205, W, H, "S06", "Báo cáo ngày")
    d.note(345, 320, 330, 30, "<b>Trợ lý thoại</b> (vn, en, dùng chung)")
    s03 = d.box(345, 355, W, H, "S03", "STT, LLM, TTS")
    s04 = d.box(345, 465, W, H, "S04", "Công cụ")
    s05 = d.box(345, 575, W, H, "S05", "Prompt")
    d.note(820, 62, 250, 30, "<b>Nhật ký</b>")
    s07 = d.box(820, 95, W, H, "S07", "Logs")
    s08 = d.box(820, 235, W, H, "S08", "Hội thoại và prompt")
    s09 = d.box(820, 375, W, H, "S09", "Cuộc gọi")
    d.note(820, 500, 250, 30, "<b>Truy cập</b>")
    s10 = d.box(820, 535, W, H, "S10", "Điều phối viên", sub="Khóa / mở khóa")
    d.edge(s01, s02, "", exit=(1, 0.3), entry=(0, 0.5))
    # CallsPage TranscriptDialog: Link to TRACES?room=… ; TraceDetail: Link to LOGS?room=…
    s09a = d.box(590, 375, 160, H, "S09a", "Bản ghi", kind="dialog", sub="cuộc gọi")
    d.edge(s09, s09a, "Xem")
    d.edge(s09a, s08, "Mở theo phòng", exit=(0.5, 0), entry=(0, 0.5),
           points=[(670, 277)], label_pos=-0.5, label_offset=(-10, 0))
    d.edge(s08, s07, "Logs của phòng", exit=(0.5, 0), entry=(0.5, 1))
    # DispatchersPage.tsx create dialog
    s10a = d.box(820, 655, W, 84, "S10a", "Tạo tài khoản điều phối", kind="dialog")
    d.edge(s10, s10a, "+ Tạo")

    d.note(20, 775, 1060, 180,
           "<b>Ghi chú.</b> Chuyển trang bằng thanh bên; nhóm «Trợ lý thoại» lặp lại S03–S05 cho "
           "từng gói ngôn ngữ (vn, en) và phần dùng chung. Tham số ?room=… nối một cuộc gọi với "
           "hội thoại, prompt và log của cùng phiên. Trang chỉ gọi ops-service, không đọc dữ liệu "
           "chuyến đi. Nguồn: src/frontend/super-admin-panel/src.")
    return d


# ── Khách hàng (gọi điện thoại và SMS, không có ứng dụng) ────────────────────
def customer() -> Diagram:
    d = Diagram("Luồng tương tác — Khách hàng", 1100, 1180)
    W = 300
    xs = [30, 400, 770]
    start = d.box(150, 20, 800, 80, "",
                  "Tài xế yêu cầu gọi khách (bằng lời hoặc nút gọi), theo một trong ba chế độ",
                  kind="ext")
    heads = [d.box(x, 150, W, 64, "", f"<b>{t}</b>", kind="state")
             for x, t in zip(xs, ["Tác nhân gọi thay", "Nói trực tiếp", "Gọi nền"])]
    for h in heads:
        d.edge(start, h, "", exit=(0.5, 1), entry=(0.5, 0))
    ring = [d.box(x, 260, W, 110, "C1", "Điện thoại khách đổ chuông (SIP qua Twilio, tối đa 20 giây)")
            for x in xs]
    for h, r in zip(heads, ring):
        d.edge(h, r, "")
    ans = [
        d.box(xs[0], 440, W, 110, "C2", "Tác nhân nói lời nhắn của tài xế, nghe khách trả lời", kind="ok"),
        d.box(xs[1], 440, W, 110, "C2", "Khách vào phòng của tài xế; tác nhân im lặng", kind="ok"),
        d.box(xs[2], 440, W, 110, "C2", "Tác nhân riêng (phòng custcall-…) trao đổi với khách", kind="ok"),
    ]
    for r, a in zip(ring, ans):
        d.edge(r, a, "Nghe máy")
    end = [
        d.box(xs[0], 610, W, 110, "C3", "Trao lại cho tài xế; cuộc gọi kết thúc"),
        d.box(xs[1], 610, W, 110, "C3", "Tài xế nói cụm từ kết thúc → trao lại cho tác nhân"),
        d.box(xs[2], 610, W, 110, "C3", "Kết thúc; tóm tắt gửi về phiên của tài xế"),
    ]
    for a, e in zip(ans, end):
        d.edge(a, e, "")

    noans = d.box(30, 780, 670, 90, "C4",
                  "Không nghe máy: tác nhân báo tài xế không liên lạc được", kind="fail")
    redial = d.box(770, 780, W, 130, "C5",
                   "Không nghe máy: gọi lại tối đa 2 lần, cách 60 giây; hết lượt thì báo tài xế",
                   kind="fail")
    # no-answer paths run down the gaps between columns (red dashed)
    d.edge(ring[0], noans, "", exit=(1, 0.5), entry=(0.5, 0), points=[(365, 315), (365, 760)],
           dashed=True, color=RED)
    d.edge(ring[1], noans, "", exit=(1, 0.5), entry=(1, 0.5), points=[(735, 315), (735, 825)],
           dashed=True, color=RED)
    d.edge(ring[2], redial, "", exit=(1, 0.5), entry=(1, 0.5), points=[(1088, 315), (1088, 845)],
           dashed=True, color=RED)

    d.box(30, 940, 1040, 64, "",
          "Mọi cuộc gọi: bản ghi và tóm tắt lưu ở Dịch vụ Nhật ký cuộc gọi (S6)", kind="ext")
    d.box(30, 1025, 1040, 90, "C6",
          "SMS: tài xế nhờ nhắn → (số ngoài chuyến phải xác nhận) → Dịch vụ Liên lạc bằng tin nhắn "
          "→ Twilio → khách nhận tin; trạng thái giao tin về qua webhook", kind="state")
    d.note(30, 1122, 1040, 56,
           "Nét đứt đỏ: khách không nghe máy. Nguồn: llm-orchestrator/app/voicebot/processors "
           "(customer_call, sip_call_watch, no_answer_retry, handback); Hình 4.6 (S5).")
    return d


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    diagrams = {
        "screen_flow_driver": driver(),
        "screen_flow_dispatcher": dispatcher(),
        "screen_flow_sysadmin": sysadmin(),
        "screen_flow_customer": customer(),
    }
    for name, dg in diagrams.items():
        path = OUT / f"{name}.drawio"
        path.write_text(dg.xml(), encoding="utf-8")
        print("wrote", path)
        if "--png" in sys.argv:
            png = OUT / f"{name}.png"
            subprocess.run(
                [DRAWIO, "--export", "--format", "png", "--scale", "2", "--border", "16",
                 "-o", str(png), str(path)],
                check=True, capture_output=True,
            )
            print("exported", png)


if __name__ == "__main__":
    main()
