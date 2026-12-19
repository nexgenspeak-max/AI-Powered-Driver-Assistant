"""Turn the remaining static figures of the defense deck into step-by-step GIFs.

Slides 12, 13, 14: the thesis figure stays as is; each step dims the rest, outlines the
part being explained and shows a one-line caption under it. Slide 16: three short phone
clips cut from docs/video/czen_demo_giong_that.mp4 replace the three screenshots.

Run: docs/thesis/.venv-docx/bin/python docs/thesis/slides/gen_static_gifs.py
Box coordinates were measured on the original figures (pixel units of those images).
"""
import io
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation

HERE = Path(__file__).resolve().parent
MEDIA = HERE / "media"
VIDEO = HERE.parent.parent / "video" / "czen_demo_giong_that.mp4"
SOURCE_REV = "d9f36f4"

NAVY, ACCENT, WHITE = (20, 33, 61), (180, 83, 15), (255, 255, 255)
F = "/System/Library/Fonts/Supplemental/Arial.ttf"
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
_SRC = None


def figure(slide_no):
    """Original figure on slide `slide_no` of the final deck, read from the source revision."""
    global _SRC
    if _SRC is None:
        blob = subprocess.run(["git", "show", f"{SOURCE_REV}:docs/thesis/slides/Czen_bao_ve_luan_van.pptx"],
                              cwd=HERE, capture_output=True, check=True).stdout
        _SRC = Presentation(io.BytesIO(blob))
    # the source deck has no "one turn" slide 11 yet, so final slide n (n >= 12) is n - 1 there
    s = _SRC.slides[slide_no - 2]
    pic = next(sh for sh in s.shapes if sh.shape_type == 13)
    return Image.open(io.BytesIO(pic.image.blob)).convert("RGB")


def step_gif(img, steps, out, width, bar=112, hold=1900, final_caption=""):
    """steps: list of (boxes, caption); boxes in original-image pixels."""
    scale = width / img.width
    h = int(img.height * scale)
    base = img.resize((width, h), Image.LANCZOS)
    dim = Image.blend(base, Image.new("RGB", base.size, WHITE), 0.62)
    mid = Image.blend(base, Image.new("RGB", base.size, WHITE), 0.30)
    fcap = ImageFont.truetype(F, 38)
    fnum = ImageFont.truetype(FB, 28)

    def sc(b):
        return tuple(int(v * scale) for v in b)

    def canvas(lit, seen, caption, n):
        c = dim.copy()
        for b in seen:
            c.paste(mid.crop(sc(b)), sc(b)[:2])
        for b in lit:
            c.paste(base.crop(sc(b)), sc(b)[:2])
        d = ImageDraw.Draw(c)
        for b in lit:
            x0, y0, x1, y1 = sc(b)
            d.rounded_rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 6], 10, outline=ACCENT, width=5)
        full = Image.new("RGB", (width, h + bar), WHITE)
        full.paste(c, (0, 0))
        d = ImageDraw.Draw(full)
        d.rectangle([0, h, width, h + bar], fill=NAVY)
        x, cy = 24, h + bar / 2
        if n:
            d.ellipse([x, cy - 22, x + 44, cy + 22], fill=ACCENT)
            d.text((x + 22, cy), str(n), font=fnum, fill=WHITE, anchor="mm")
            x += 64
        d.text((x, cy), caption, font=fcap, fill=WHITE, anchor="lm")
        return full

    frames, durs, seen = [], [], []
    for i, (boxes, cap) in enumerate(steps, 1):
        frames.append(canvas(boxes, seen, cap, i)); durs.append(hold)
        seen += boxes
    full = Image.new("RGB", (width, h + bar), WHITE)
    full.paste(base, (0, 0))
    d = ImageDraw.Draw(full)
    d.rectangle([0, h, width, h + bar], fill=NAVY)
    d.text((24, h + bar / 2), final_caption, font=fcap, fill=WHITE, anchor="lm")
    frames.append(full); durs.append(hold + 1500)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
    print(out.name, frames[0].size, len(frames))


def agent_modules():
    M = [(507, 477, 1091, 711), (1147, 477, 1731, 711), (507, 757, 1091, 991), (1147, 757, 1731, 991),
         (507, 1037, 1091, 1271), (1147, 1037, 1731, 1271), (507, 1317, 1091, 1551),
         (1147, 1317, 1731, 1551), (507, 1597, 1731, 1831)]
    steps = [([(507, 137, 1731, 431)], "Dùng lại: khung LiveKit Agents (STT → LLM → TTS)"),
             ([M[0]], "Định tuyến phiên: tên phòng → loại phiên, ngôn ngữ"),
             ([M[1]], "Các tác nhân: tài xế, gọi khách, lắng nghe"),
             ([M[2]], "Kiểm soát lượt: câu đệm, xác nhận hai bước"),
             ([M[3]], "42 công cụ, đọc trạng thái trước khi làm"),
             ([M[4]], "Trạng thái phiên: ngữ cảnh tải trước"),
             ([M[5]], "Gọi API: thời gian chờ, token dịch vụ, nhật ký"),
             ([M[6]], "Chuẩn hóa văn bản đọc: số điện thoại, tiền"),
             ([M[7]], "Quan sát: chỉ số phiên, bản ghi, nhật ký"),
             ([M[8]], "Nhà cung cấp AI: chính → dự phòng")]
    step_gif(figure(12), steps, MEDIA / "tac_nhan_mo_dun.gif", 1000,
             final_caption="1 khung dùng lại + 9 mô-đun tự phát triển")


def turn_mechanism():
    STT, LLM, TTS = (192, 386, 588, 642), (812, 366, 1368, 662), (1592, 386, 1988, 642)
    API, FILL = (812, 896, 1368, 1132), (670, 34, 2070, 254)
    STATE, TRIP = (130, 1254, 790, 1494), (1130, 1254, 1790, 1494)
    steps = [([STT], "Tài xế nói → STT chính; lỗi thì chuyển sang dự phòng"),
             ([LLM], "LLM chọn công cụ trong lược đồ của loại phiên"),
             ([API], "Gọi API nghiệp vụ, thời gian chờ 8 s / 25 s"),
             ([STATE], "Ngữ cảnh đã tải trước khi mở phiên"),
             ([TRIP], "Thiếu dữ liệu: hỏi dịch vụ Chuyến đi"),
             ([LLM], "Kết quả quay về LLM → sinh câu trả lời"),
             ([FILL], "Chưa kịp có tiếng trả lời → phát một câu đệm"),
             ([TTS], "TTS đọc câu trả lời ra điện thoại tài xế")]
    step_gif(figure(13), steps, MEDIA / "co_che_luot.gif", 1100,
             final_caption="Mọi câu nói đều qua LLM gọi công cụ")


def screen_flow():
    D01, D02 = (115, 157, 569, 319), (875, 157, 1329, 319)
    D04, D06, D08 = (115, 697, 569, 859), (655, 697, 1109, 859), (1195, 697, 1649, 859)
    D05 = (115, 1037, 569, 1199)
    D20, D21 = (112, 1394, 1072, 1694), (112, 1754, 1072, 2074)
    steps = [([D01, D02], "Chưa đăng nhập: chào → đăng nhập"),
             ([D04], "Trang chủ: bản đồ, trạng thái nhận chuyến"),
             ([D20], "Chuyến mới: bảng mời đếm ngược"),
             ([D21], "Chạm Czen hoặc nói từ khóa: trợ lý mở"),
             ([D06], "Tab Chuyến: các chuyến đã nhận"),
             ([D05], "Chỉ đường: màn hình dẫn đường"),
             ([D08], "Tab Thu nhập: xem hoặc hỏi Czen")]
    step_gif(figure(14), steps, MEDIA / "luong_man_hinh.gif", 900, bar=104,
             final_caption="Mỗi mũi tên = một lệnh điều hướng trong mã")


def phone_clip(name, start, dur, speed):
    """Cut the phone area of the real-voice demo video into a looping GIF."""
    out = MEDIA / name
    vf = f"setpts=PTS/{speed},fps=8,crop=480:1024:60:28,scale=300:-1:flags=lanczos"
    with tempfile.TemporaryDirectory() as t:
        pal, raw = Path(t) / "p.png", Path(t) / "raw.gif"
        common = ["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(dur), "-i", str(VIDEO)]
        subprocess.run(common + ["-vf", vf + ",palettegen=max_colors=128", str(pal)], check=True)
        subprocess.run(common + ["-i", str(pal), "-lavfi", vf + "[x];[x][1:v]paletteuse=dither=none", str(raw)],
                       check=True)
        g = Image.open(raw)
        frames, durs = [], []
        try:
            while True:
                frames.append(g.copy()); durs.append(g.info.get("duration", 125)); g.seek(g.tell() + 1)
        except EOFError:
            pass
    durs[-1] = 1500  # rest on the last frame so the loop does not feel like a jump
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
    print(name, frames[0].size, len(frames))


def core_pipeline():
    """Slide "Lõi thời gian thực": one utterance through the eight stages, with the real settings."""
    W, H, BAR = 1600, 600, 150
    PAPER, GREY, MUTED = (247, 245, 240), (205, 208, 214), (120, 128, 140)
    stages = [
        ("Micro", "iOS voiceChat",
         "Ngay trên điện thoại: chế độ voiceChat của iOS bật khử vọng, khử ồn, tự cân âm lượng (WebRTC)"),
        ("Lọc ồn", "chỉ cuộc gọi SIP",
         "Cuộc gọi điện thoại: BVCTelephony. Trong ứng dụng tắt đi vì nó cắt mất cả tiếng nói từ mic điện thoại"),
        ("VAD", "Silero",
         "Silero VAD tách đoạn có tiếng nói khỏi tiếng động cơ, tiếng gió"),
        ("Hết lượt", "VAD + STT",
         "Im lặng 0,25–0,55 s là hết câu; mô hình nhận biết hết lượt của LiveKit chưa hỗ trợ tiếng Việt"),
        ("STT", "Google",
         "Bỏ các dòng không phải lời nói như “nhạc chuông”, “tút tút” trước khi tính là một lượt"),
        ("LLM", "+ 42 công cụ",
         "Sinh trả lời ngay khi có bản ghi cuối; tài xế nói tiếp thì bỏ bản nháp. Quá 1,6 s → câu đệm"),
        ("TTS", "ElevenLabs",
         "Phát âm thanh ngay từ đoạn văn bản đầu tiên, không chờ LLM sinh hết câu"),
        ("Chen ngang", "tài xế nói đè",
         "Nói đè ≥ 0,5 s thì Czen dừng; sau 0,5 s không ra chữ thì coi là ngắt giả và nói tiếp"),
    ]
    ft = ImageFont.truetype(FB, 34)
    fs = ImageFont.truetype(F, 24)
    fcap = ImageFont.truetype(F, 34)
    fnum = ImageFont.truetype(FB, 30)
    n = 7
    gap, x0, top, bh = 26, 40, 70, 170
    bw = (W - 2 * x0 - gap * (n - 1)) / n
    boxes = [(x0 + i * (bw + gap), top, x0 + i * (bw + gap) + bw, top + bh) for i in range(n)]
    loop_y = top + bh + 120  # barge-in path under the row, from TTS back to the mic

    def draw(lit, caption, num):
        im = Image.new("RGB", (W, H), PAPER)
        d = ImageDraw.Draw(im)
        for i, b in enumerate(boxes):
            on = i in lit
            d.rounded_rectangle(b, 16, fill=NAVY if on else WHITE, outline=ACCENT if on else GREY, width=4)
            cx = (b[0] + b[2]) / 2
            d.text((cx, b[1] + 62), stages[i][0], font=ft, fill=WHITE if on else NAVY, anchor="mm")
            d.text((cx, b[1] + 112), stages[i][1], font=fs, fill=(220, 226, 236) if on else MUTED, anchor="mm")
            if i < n - 1:
                ax = b[2] + 3
                d.line([ax, top + bh / 2, ax + gap - 6, top + bh / 2], fill=MUTED, width=4)
                d.polygon([(ax + gap - 4, top + bh / 2), (ax + gap - 14, top + bh / 2 - 8),
                           (ax + gap - 14, top + bh / 2 + 8)], fill=MUTED)
        on = 7 in lit
        col, w = (ACCENT, 6) if on else (GREY, 4)
        xa, xb = (boxes[0][0] + boxes[0][2]) / 2, (boxes[6][0] + boxes[6][2]) / 2
        d.line([xb, top + bh, xb, loop_y], fill=col, width=w)
        d.line([xb, loop_y, xa, loop_y], fill=col, width=w)
        d.line([xa, loop_y, xa, top + bh + 10], fill=col, width=w)
        d.polygon([(xa, top + bh + 4), (xa - 11, top + bh + 22), (xa + 11, top + bh + 22)], fill=col)
        lab = "Chen ngang: tài xế nói đè lên Czen"
        tw = d.textlength(lab, font=fs) + 30
        d.rounded_rectangle([(xa + xb) / 2 - tw / 2, loop_y - 22, (xa + xb) / 2 + tw / 2, loop_y + 22], 10,
                            fill=NAVY if on else PAPER, outline=col, width=3)
        d.text(((xa + xb) / 2, loop_y), lab, font=fs, fill=WHITE if on else MUTED, anchor="mm")
        d.rectangle([0, H - BAR, W, H], fill=NAVY)
        x = 36
        if num:
            d.ellipse([x, H - BAR / 2 - 24, x + 48, H - BAR / 2 + 24], fill=ACCENT)
            d.text((x + 24, H - BAR / 2), str(num), font=fnum, fill=WHITE, anchor="mm")
            x += 70
        # wrap the caption on two lines if needed
        words, lines, cur = caption.split(), [], ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if d.textlength(t, font=fcap) > W - x - 36 and cur:
                lines.append(cur); cur = wd
            else:
                cur = t
        lines.append(cur)
        y = H - BAR / 2 - (len(lines) - 1) * 22
        for ln in lines:
            d.text((x, y), ln, font=fcap, fill=WHITE, anchor="lm"); y += 44
        return im

    frames, durs = [], []
    frames.append(draw([], "Một câu nói của tài xế đi qua tám khâu, mỗi khâu một tham số đã chỉnh khi đo", 0))
    durs.append(2200)
    for i, st in enumerate(stages):
        frames.append(draw([i], st[2], i + 1)); durs.append(2600)
    frames.append(draw(list(range(8)), "Đo ở Chương 6: hết lượt P50 0,97 s · token đầu LLM P50 1,11 s · P95 cả lượt 1,99 s", 0))
    durs.append(4200)
    out = MEDIA / "loi_thoi_gian_thuc.gif"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
    print(out.name, frames[0].size, len(frames))


if __name__ == "__main__":
    core_pipeline()
    agent_modules()
    turn_mechanism()
    screen_flow()
    phone_clip("app_ban_do.gif", 74, 9, 1.0)       # home map, just before the offer
    phone_clip("app_moi_chuyen.gif", 84, 13, 1.0)  # trip offer countdown
    phone_clip("app_hoi_dap.gif", 104, 51, 3.0)    # voice Q&A, sped up 3x
