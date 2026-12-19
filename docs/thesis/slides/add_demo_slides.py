"""Add the flow GIF, the 60-second video and the live-demo slide to the defense deck.

Reads the deck as committed in git (so reruns give the same result), adds three
slides with speaker notes, renumbers the main slides and writes the deck in place.
Media come from slides/media (see gen_flow_gif.py and README there).

Run: docs/thesis/.venv-docx/bin/python docs/thesis/slides/add_demo_slides.py
"""
from __future__ import annotations

import copy
import io
import re
import subprocess
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

HERE = Path(__file__).parent
REPO = HERE.parents[2]
DECK = HERE / "Czen_bao_ve_luan_van.pptx"
MEDIA = HERE / "media"
REL = DECK.relative_to(REPO).as_posix()
SOURCE_REV = "d9f36f4"  # last commit of the deck before these slides were added

SHAPE_TAGS = {"sp", "grpSp", "graphicFrame", "cxnSp"}  # pictures are re-added, not copied


def source_deck() -> Presentation:
    blob = subprocess.run(["git", "-C", str(REPO), "show", f"{SOURCE_REV}:{REL}"], check=True,
                          capture_output=True).stdout
    return Presentation(io.BytesIO(blob))


def shape(slide, name):
    return next(s for s in slide.shapes if s.name == name)


def set_text(shp, text: str) -> None:
    """Replace the text of a shape, keeping the first run's formatting."""
    paras = shp.text_frame.paragraphs
    first = paras[0]
    for p in paras[1:]:
        p._p.getparent().remove(p._p)
    runs = first.runs
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    runs[0].text = text


def clone_slide(prs, src, keep: set[str]):
    """New slide on the same layout with deep copies of the named shapes of `src`."""
    new = prs.slides.add_slide(src.slide_layout)
    for s in list(new.shapes):
        s._element.getparent().remove(s._element)
    src_bg = src._element.cSld.bg
    if src_bg is not None:
        new._element.cSld.insert(0, copy.deepcopy(src_bg))
    tree = new.shapes._spTree
    for s in src.shapes:
        tag = s._element.tag.split("}")[1]
        if tag in SHAPE_TAGS and s.name in keep:
            tree.append(copy.deepcopy(s._element))
    return new


def dup(slide, proto, left, top, width, height, text=None):
    el = copy.deepcopy(proto._element)
    slide.shapes._spTree.append(el)
    s = slide.shapes[-1]
    s.left, s.top, s.width, s.height = Inches(left), Inches(top), Inches(width), Inches(height)
    if text is not None:
        set_text(s, text)
    return s


def move(prs, slide, index: int) -> None:
    ids = prs.slides._sldIdLst
    el = next(e for e in ids if prs.part.related_part(e.rId) is slide.part)
    ids.remove(el)
    ids.insert(index, el)


def poster(video: Path, at: float, out: Path) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", str(video), "-frames:v", "1", str(out)],
                   check=True)
    return out


def notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


NOTES_FLOW = (
    "Để thấy các thành phần vừa rồi phối hợp thế nào, em minh họa một lượt hội thoại cụ thể: tài xế nói "
    "“gọi khách báo là mình tới trễ 5 phút”. Âm thanh đi qua LiveKit tới tác nhân; STT chuyển thành văn bản; "
    "LLM, với danh sách công cụ được phép trong phiên, chọn công cụ call_customer kèm nội dung cần báo. "
    "Công cụ gọi API nghiệp vụ để lấy số của khách trong chuyến, rồi LiveKit SIP quay số qua Twilio tới điện "
    "thoại khách. Câu trả lời được đọc bằng TTS, và trợ lý chỉ xác nhận khi API báo thành công. "
    "Thanh phía dưới là độ trễ: nếu tới 1,6 giây sau khi tài xế dứt lời mà LLM chưa sinh token nào, câu đệm "
    "“Đợi mình một chút” được phát; nhờ vậy P95 đo ở Chương 6 là 1,99 giây, sát ngưỡng 2 giây. "
    "Lát nữa trong phần demo, Hội đồng sẽ thấy đúng luồng này chạy thật. (khoảng 45 giây)"
)
NOTES_TEASER = (
    "Trước khi demo trực tiếp, em xin chiếu một video ngắn 60 giây giới thiệu Czen, quay từ hệ thống thật: "
    "nhận chuyến bằng một câu nói, hỏi đường, nhờ Czen gọi khách thay và dẫn đường. Video làm theo dạng video "
    "ngắn để nắm ý tưởng trong một phút; bằng chứng kỹ thuật nằm ở phần demo trực tiếp ngay sau đây và ở "
    "Chương 6. [Bấm vào video để phát. Nếu thời gian gấp, bỏ qua slide này.]"
)
NOTES_LIVE = (
    "Bây giờ em demo trực tiếp trên hệ thống đang chạy trên máy này: sáu dịch vụ backend, tác nhân hội thoại "
    "nối LiveKit Cloud, và ứng dụng tài xế trên iPhone Simulator. Kịch bản gồm sáu bước như trên slide. "
    "Ở bước 3, Czen sẽ gọi điện thoại thật tới số của em, em đóng vai khách hàng và nghe máy để Hội đồng nghe "
    "cả hai phía. Ở bước 4, em cố ý báo đã đón khách khi còn cách điểm đón khoảng 2 km để thấy quy tắc 200 mét "
    "chặn thao tác sai; sau đó em chuyển vị trí tới điểm đón và báo lại. "
    "[Nếu mạng hoặc nhà cung cấp AI gặp sự cố: bấm phát clip dự phòng 2 phút 32 giây bên phải, cắt từ video "
    "demo giọng thật; các lượt hỏi–đáp giữ nguyên độ trễ thật.] (5–6 phút)"
)
NOTES_LINKS = (
    "Toàn bộ tài liệu đi kèm luận văn được liệt kê ở đây: video demo giọng thật, video hướng dẫn sử dụng, "
    "bộ thiết kế giao diện và video cài đặt. Hội đồng có thể xem lại sau buổi bảo vệ qua các đường dẫn này. "
    "Tiếp theo em xin chiếu video 60 giây rồi demo trực tiếp. (khoảng 20 giây)"
)
STEPS = [
    ("Điều phối viên tạo chuyến", "Ứng dụng nhận lời mời qua WebSocket; Czen tự mở phiên và đọc chuyến"),
    ("“Nhận chuyến này nhé”", "Tác nhân gọi confirm_trip; trạng thái chuyển sang đã nhận"),
    ("“Gọi cho khách báo mình tới trễ 5 phút”", "Czen gọi điện thoại thật cho khách qua LiveKit SIP và Twilio"),
    ("“Mình đón khách rồi” khi còn cách 2 km", "Bị từ chối theo quy tắc 200 m; chuyển GPS tới điểm đón rồi báo lại"),
    ("“Tới nơi rồi, hoàn thành chuyến”", "Trạng thái chỉ đổi khi API trả về thành công"),
    ("“Hôm nay mình kiếm được bao nhiêu?”", "Trả lời từ dữ liệu thật; xem lời thoại trên trang giám sát"),
]


def main() -> None:
    prs = source_deck()
    s10, s17 = prs.slides[9], prs.slides[16]

    # --- A: animated flow, after the architecture slide (10) ---------------------
    a = clone_slide(prs, s10, {"Text 0", "Text 1", "Shape 2", "Text 3", "Text 4", "Text 5"})
    set_text(shape(a, "Text 1"), "Một lượt hội thoại đi qua hệ thống")
    frame = shape(a, "Shape 2")
    frame.top, frame.height = Inches(1.90), Inches(3.55)
    a.shapes.add_picture(str(MEDIA / "luong_mot_luot.gif"), Inches(1.01), Inches(1.99), width=Inches(11.32))
    cap = shape(a, "Text 3")
    cap.top = Inches(5.62)
    set_text(cap, "Ví dụ “gọi khách thay tài xế”: STT → LLM chọn công cụ → API nghiệp vụ → LiveKit SIP gọi khách → "
                  "TTS. Câu đệm ở mốc 1,6 s giữ P95 ở 1,99 s (Chương 6).")
    notes(a, NOTES_FLOW)
    move(prs, a, 10)

    # --- B: 60-second video --------------------------------------------------------
    card, head, body = shape(s17, "Shape 2"), shape(s17, "Text 3"), shape(s17, "Text 4")
    b = clone_slide(prs, s17, {"Text 0", "Text 1", "Text 19", "Text 20"})
    set_text(shape(b, "Text 1"), "Czen trong 60 giây")
    tik = MEDIA / "czen_tiktok_720.mp4"
    vh = 4.70
    vw = vh * 9 / 16
    b.shapes.add_movie(str(tik), Inches(0.89), Inches(1.99), Inches(vw), Inches(vh),
                       poster_frame_image=str(poster(tik, 2.0, MEDIA / "_poster_tiktok.png")), mime_type="video/mp4")
    x = 0.89 + vw + 0.30
    w = 12.44 - x
    items = [
        ("Video ngắn quay từ hệ thống thật", "Màn hình ứng dụng tài xế và giọng Czen ghi trực tiếp; phụ đề lấy từ nhật ký hội thoại."),
        ("Bốn việc trong một phút", "Nhận chuyến bằng một câu nói, hỏi đường tới điểm đón, nhờ Czen gọi khách thay, dẫn đường."),
        ("Ngay sau đây: demo trực tiếp", "Cùng các luồng đó, chạy trên hệ thống đang hoạt động trước Hội đồng."),
    ]
    y = 1.99
    for h, t in items:
        dup(b, card, x, y, w, 1.42)
        dup(b, head, x + 0.23, y + 0.23, w - 0.46, 0.29, h)
        dup(b, body, x + 0.23, y + 0.57, w - 0.46, 0.70, t)
        y += 1.42 + 0.22
    notes(b, NOTES_TEASER)
    move(prs, b, 18)  # after the old slide 17, which is now 18

    # --- C: live demo --------------------------------------------------------------
    c = clone_slide(prs, s17, {"Text 0", "Text 1", "Text 19", "Text 20"})
    set_text(shape(c, "Text 1"), "Demo trực tiếp trên hệ thống đang chạy")
    lw = 6.55
    y = 1.99
    for i, (h, t) in enumerate(STEPS, 1):
        dup(c, card, 0.89, y, lw, 0.66)
        dup(c, head, 1.05, y + 0.08, lw - 0.30, 0.27, f"{i}  {h}")
        dup(c, body, 1.05, y + 0.36, lw - 0.30, 0.26, t)
        y += 0.66 + 0.10
    bx = 0.89 + lw + 0.25
    bw = 12.44 - bx
    vw2 = bw - 0.24
    vh2 = vw2 * 9 / 16
    dup(c, card, bx, 1.99, bw, vh2 + 1.20)
    back = MEDIA / "czen_demo_du_phong.mp4"
    c.shapes.add_movie(str(back), Inches(bx + 0.12), Inches(2.11), Inches(vw2), Inches(vh2),
                       poster_frame_image=str(poster(back, 6.0, MEDIA / "_poster_backup.png")), mime_type="video/mp4")
    dup(c, head, bx + 0.23, 2.11 + vh2 + 0.15, bw - 0.46, 0.29, "Clip dự phòng · 2 phút 32 giây")
    dup(c, body, bx + 0.23, 2.11 + vh2 + 0.47, bw - 0.46, 0.50,
        "Chỉ chiếu nếu mạng hoặc nhà cung cấp AI gặp sự cố; cắt từ video demo giọng thật.")
    notes(c, NOTES_LIVE)
    move(prs, c, 19)

    for f in MEDIA.glob("_poster_*.png"):
        f.unlink()

    # --- agenda, notes of the links slide, page numbers ---------------------------
    for s in prs.slides[1].shapes:
        if s.has_text_frame and s.text_frame.text == "Nguyên mẫu, một lần chạy thật, video minh họa":
            set_text(s, "Nguyên mẫu, video 60 giây, demo trực tiếp")
    notes(prs.slides[17], NOTES_LINKS)

    pat = re.compile(r"^(\d+) / (\d+)$")
    totals = {int(pat.match(sh.text_frame.text.strip()).group(2))
              for s in prs.slides for sh in s.shapes if sh.has_text_frame and pat.match(sh.text_frame.text.strip())}
    main_total = max(totals) + 3
    n = 0
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if sh.has_text_frame and pat.match(sh.text_frame.text.strip()):
                set_text(sh, f"{i} / {main_total}")
                n += 1
    prs.save(DECK)
    print(f"{DECK.name}: {len(prs.slides)} slides, {n} footers renumbered to / {main_total}, "
          f"{DECK.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
