"""Animated figures for slides 10, 22 and 24 of the defense deck.

- arch_luong.gif  : slide 10, the path of one spoken request over Figure 4.1
- rq2_do_tre.gif  : slide 22, P50/P95 latency bars (experiments/latency_20261115/results.txt)
- rq3_wer.gif     : slide 24, WER quiet vs simulated cabin noise (gen_fig_6_2.py)

Numbers are the ones already in the thesis (gen_fig_6_1.py, gen_fig_6_2.py).
Run: docs/thesis/.venv-docx/bin/python docs/thesis/slides/gen_slide_gifs.py
"""
from __future__ import annotations

import io
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
OUT = HERE / "media"

NAVY = (20, 33, 61)
INK = (63, 74, 92)
MUTED = (90, 100, 117)
LINE = (201, 206, 214)
PAPER = (255, 254, 251)
SOFT = (176, 186, 204)
ACCENT = (180, 83, 15)
ACCENT_SOFT = (246, 226, 209)

FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def vn(v: float, d: int = 2) -> str:
    return f"{v:.{d}f}".replace(".", ",")


def ease(k: float) -> float:
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def save_gif(frames, path: Path, fps: int, colors: int = 64, hold_last: float = 2.5) -> None:
    frames = frames + [frames[-1]] * int(hold_last * fps)
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=colors) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=int(1000 / fps), loop=0, optimize=True)
    print(path.name, path.stat().st_size // 1024, "KB")


# ------------------------------------------------------------------ slide 10
ARCH_STEPS = [  # caption, box on the 4793x2868 Figure 4.1 (x0, y0, x1, y1)
    ("Tài xế nói vào ứng dụng", (170, 510, 640, 810)),
    ("LiveKit Cloud chuyển âm thanh (WebRTC)", (790, 540, 1255, 945)),
    ("Tác nhân hội thoại trên ECS Fargate", (1335, 700, 1935, 1240)),
    ("STT → LLM → TTS ở nhà cung cấp AI", (790, 1535, 1255, 1920)),
    ("Công cụ gọi API Gateway (HTTPS, JWT)", (2045, 580, 2570, 850)),
    ("Lambda external-api-service", (2935, 715, 3475, 975)),
    ("Đọc, ghi bảng trips trên DynamoDB", (3610, 770, 4210, 1045)),
]


def arch_gif(src: Image.Image) -> None:
    W, H = 1746, 600
    ih = H
    iw = int(src.width * ih / src.height)
    base = src.convert("RGB").resize((iw, ih), Image.LANCZOS)
    s = ih / src.height
    boxes = [(c, tuple(int(v * s) for v in b)) for c, b in ARCH_STEPS]
    faded = Image.blend(base, Image.new("RGB", (iw, ih), (255, 255, 255)), 0.72)
    px = iw + 28
    fps = 6
    frames = []
    total = len(boxes)
    centers = [((b[0] + b[2]) // 2, (b[1] + b[3]) // 2) for _, b in boxes]
    for step in range(total + 1):  # the last step lights everything and draws the whole path
        lit = range(step + 1) if step < total else range(total)
        canvas = faded.copy()
        for i in lit:
            b = boxes[i][1]
            canvas.paste(base.crop(b), b[:2])
        d = ImageDraw.Draw(canvas)
        upto = step if step < total else total - 1
        for i in range(upto):
            d.line([centers[i], centers[i + 1]], fill=ACCENT, width=4)
        for i in lit:
            b = boxes[i][1]
            d.rounded_rectangle(b, 10, outline=ACCENT, width=5 if i == step else 2)
            cx, cy = b[0] + 4, b[1] + 4
            d.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=ACCENT)
            d.text((cx, cy), str(i + 1), font=font(18, True), fill=PAPER, anchor="mm")
        im = Image.new("RGB", (W, H), PAPER)
        im.paste(canvas, (0, 0))
        dr = ImageDraw.Draw(im)
        dr.line([(iw + 8, 30), (iw + 8, H - 30)], fill=LINE, width=2)
        dr.text((px, 30), "Một câu nói đi qua hệ thống", font=font(30, True), fill=NAVY)
        y = 92
        for i, (cap, _) in enumerate(boxes):
            on = i == step
            done = i < step or step == total
            if on:
                dr.rounded_rectangle([px - 10, y - 8, W - 16, y + 50], 12, fill=ACCENT_SOFT)
            col = ACCENT if (on or done) else SOFT
            dr.ellipse([px, y + 4, px + 34, y + 38], fill=col)
            dr.text((px + 17, y + 21), str(i + 1), font=font(18, True), fill=PAPER, anchor="mm")
            dr.text((px + 48, y + 21), cap, font=font(21, on), fill=NAVY if (on or done) else MUTED, anchor="lm")
            y += 62
        if step == total:
            dr.text((px, y + 10), "Trả lời đi ngược lại: TTS → LiveKit → tài xế", font=font(21, True), fill=ACCENT)
        frames += [im] * int(fps * (1.4 if step < total else 2.0))
    save_gif(frames, OUT / "arch_luong.gif", fps, colors=128, hold_last=2.0)


# ------------------------------------------------------------------ slide 22
GROUPS = [  # label lines, P50, P95 — experiments/latency_20261115/results.txt
    (("A · âm thanh đầu", "trước khi sửa"), 1.83, 2.58),
    (("A · âm thanh đầu", "sau khi sửa"), 1.79, 1.99),
    (("B · câu trả lời", "thật"), 2.27, 2.90),
    (("C · phía", "tài xế"), 2.82, 3.36),
]


def rq2_gif() -> None:
    W, H = 1000, 600
    ML, MR, MT, MB = 74, 24, 70, 96
    PW, PH = W - ML - MR, H - MT - MB
    YMAX = 4.0
    fps = 12

    def y_of(v):
        return MT + PH - v / YMAX * PH

    gw = PW / len(GROUPS)
    bw = gw * 0.30
    frames = []
    for f in range(int(6.4 * fps)):
        t = f / fps
        im = Image.new("RGB", (W, H), PAPER)
        d = ImageDraw.Draw(im)
        for v in range(5):
            y = y_of(v)
            d.line([(ML, y), (W - MR, y)], fill=(236, 239, 243), width=2)
            d.text((ML - 12, y), f"{v} s", font=font(18), fill=MUTED, anchor="rm")
        kt = ease((t - 2.8) / 0.8)
        if kt > 0:
            y = y_of(2.0)
            xe = ML + (W - MR - ML) * kt
            for x in range(ML, int(xe), 18):
                d.line([(x, y), (min(x + 10, xe), y)], fill=ACCENT, width=4)
        for gi, (lab, p50, p95) in enumerate(GROUPS):
            k = ease((t - 0.3 - gi * 0.55) / 0.7)
            x0 = ML + gi * gw + gw / 2 - bw - 4
            for j, (v, col) in enumerate(((p50, SOFT), (p95, NAVY))):
                xx = x0 + j * (bw + 8)
                top = y_of(v * k)
                d.rectangle([xx, top, xx + bw, y_of(0)], fill=col)
                if k > 0.98:
                    d.text((xx + bw / 2, top - 6), vn(v), font=font(18, True), fill=NAVY, anchor="md",
                           stroke_width=5, stroke_fill=PAPER)
            cx = ML + gi * gw + gw / 2
            d.text((cx, y_of(0) + 14), lab[0], font=font(18, True), fill=INK, anchor="ma")
            d.text((cx, y_of(0) + 38), lab[1], font=font(18), fill=MUTED, anchor="ma")
        if t > 3.8:
            a = ML + gw / 2 + 4 + bw / 2
            b = ML + gw + gw / 2 + 4 + bw / 2
            ya, yb = y_of(2.58) - 34, y_of(1.99) - 34
            d.line([(a, ya), (b - 14, yb)], fill=ACCENT, width=4)
            d.polygon([(b, yb), (b - 18, yb - 10), (b - 14, yb + 8)], fill=ACCENT)
            d.rounded_rectangle([a - 10, ya - 52, a + 250, ya - 12], 10, fill=ACCENT)
            d.text((a + 120, ya - 32), "P95 2,58 → 1,99 s", font=font(20, True), fill=PAPER, anchor="mm")
        d.rectangle([ML, 22, ML + 22, 44], fill=SOFT)
        d.text((ML + 30, 33), "P50", font=font(18), fill=INK, anchor="lm")
        d.rectangle([ML + 100, 22, ML + 122, 44], fill=NAVY)
        d.text((ML + 130, 33), "P95", font=font(18), fill=INK, anchor="lm")
        for x in range(ML + 200, ML + 236, 14):
            d.line([(x, 33), (x + 8, 33)], fill=ACCENT, width=4)
        d.text((ML + 246, 33), "ngưỡng P95 ≤ 2 s", font=font(18, True), fill=ACCENT, anchor="lm")
        frames.append(im)
    save_gif(frames, OUT / "rq2_do_tre.gif", fps, hold_last=3.0)


# ------------------------------------------------------------------ slide 24
def rq3_gif() -> None:
    W, H = 840, 608
    ML, MR, MT, MB = 70, 30, 60, 90
    PW, PH = W - ML - MR, H - MT - MB
    YMAX = 8.0

    def y_of(v):
        return MT + PH - v / YMAX * PH

    bars = [("A · yên tĩnh", 3.1, SOFT), ("B · nhiễu khoang xe", 7.3, NAVY)]
    fps = 12
    frames = []
    bw = PW * 0.26
    for f in range(int(4.2 * fps)):
        t = f / fps
        im = Image.new("RGB", (W, H), PAPER)
        d = ImageDraw.Draw(im)
        for v in range(0, 9, 2):
            y = y_of(v)
            d.line([(ML, y), (W - MR, y)], fill=(236, 239, 243), width=2)
            d.text((ML - 12, y), f"{v}%", font=font(18), fill=MUTED, anchor="rm")
        tops = []
        for i, (lab, v, col) in enumerate(bars):
            k = ease((t - 0.3 - i * 0.7) / 0.9)
            cx = ML + PW * (0.27 + i * 0.46)
            top = y_of(v * k)
            tops.append((cx, y_of(v)))
            d.rectangle([cx - bw / 2, top, cx + bw / 2, y_of(0)], fill=col)
            if k > 0:
                d.text((cx, top - 8), vn(v * k, 1) + "%", font=font(26, True), fill=NAVY, anchor="md")
            d.text((cx, y_of(0) + 16), lab, font=font(20, True), fill=INK, anchor="ma")
        if t > 2.3:
            (xa, ya), (xb, yb) = tops
            x1, y1 = xa + bw / 2 + 12, ya - 30
            x2, y2 = xb - bw / 2 - 16, yb + 30
            d.line([(x1, y1), (x2, y2)], fill=ACCENT, width=4)
            d.polygon([(x2 + 6, y2 - 6), (x2 - 16, y2 - 2), (x2 - 4, y2 + 16)], fill=ACCENT)
            mx, my = xa, y_of(5.6)
            d.rounded_rectangle([mx - 115, my - 22, mx + 115, my + 22], 10, fill=ACCENT)
            d.text((mx, my), "hơn gấp đôi", font=font(20, True), fill=PAPER, anchor="mm")
        d.text((ML, 22), "Tỷ lệ lỗi từ (WER) · 22 câu, 192 từ", font=font(20, True), fill=INK)
        frames.append(im)
    save_gif(frames, OUT / "rq3_wer.gif", fps, hold_last=3.0)


def main() -> None:
    from pptx import Presentation  # Figure 4.1 is taken from the committed deck

    OUT.mkdir(exist_ok=True)
    repo = HERE.parents[2]
    blob = subprocess.run(["git", "-C", str(repo), "show", "d9f36f4:docs/thesis/slides/Czen_bao_ve_luan_van.pptx"],
                          check=True, capture_output=True).stdout
    pic = next(s for s in Presentation(io.BytesIO(blob)).slides[9].shapes if s.name == "Image 0")
    arch_gif(Image.open(io.BytesIO(pic.image.blob)))
    rq2_gif()
    rq3_gif()


if __name__ == "__main__":
    main()
