"""Animated figure for the defense deck: one spoken turn with a tool call.

Writes slides/media/luong_mot_luot.gif (and .mp4) in the deck's palette.
Run: docs/thesis/.venv-docx/bin/python docs/thesis/slides/gen_flow_gif.py
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "media"
W, H = 1600, 470
FPS = 12

NAVY = (20, 33, 61)
INK = (63, 74, 92)
MUTED = (90, 100, 117)
LINE = (201, 206, 214)
PAPER = (253, 252, 249)
CARD = (255, 254, 251)
ACCENT = (180, 83, 15)
ACCENT_SOFT = (246, 226, 209)
GREEN = (31, 122, 77)

FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(BOLD if bold else FONT, size)


# Nodes of the turn, left to right: (title, subtitle)
NODES = [
    ("Tài xế nói", "ứng dụng tài xế"),
    ("LiveKit", "WebRTC"),
    ("STT", "nhận dạng giọng nói"),
    ("LLM + công cụ", "42 công cụ"),
    ("API nghiệp vụ", "trips · DynamoDB"),
    ("TTS", "tổng hợp giọng nói"),
    ("Czen trả lời", "loa điện thoại"),
]
NODE_W, NODE_H, TOP = 186, 112, 76
GAP = (W - 80 - NODE_W * len(NODES)) / (len(NODES) - 1)
XS = [40 + i * (NODE_W + GAP) for i in range(len(NODES))]

# Story beats: (start_s, end_s, active node index, caption)
BEATS = [
    (0.0, 1.4, 0, "1|Tài xế nói: “Gọi khách báo là mình tới trễ 5 phút”"),
    (1.4, 2.6, 2, "2|LiveKit chuyển âm thanh tới tác nhân; STT nhận dạng thành văn bản"),
    (2.6, 4.2, 3, "3|LLM chọn công cụ call_customer, kèm nội dung cần báo"),
    (4.2, 5.8, 4, "4|Công cụ gọi API nghiệp vụ; LiveKit SIP → Twilio quay số khách"),
    (5.8, 7.4, 6, "5|TTS đọc kết quả; chỉ xác nhận khi API trả về thành công"),
]
TOTAL = 9.4  # seconds, last beat holds


def beat_at(t: float):
    for b in BEATS:
        if b[0] <= t < b[1]:
            return b
    return BEATS[-1]


def pulse_x(t: float) -> float | None:
    """Position of the travelling dot along the node row (None when hidden)."""
    path = [  # (time, node index as float)
        (0.9, 0.0), (1.4, 1.0), (2.0, 2.0), (2.6, 3.0), (4.2, 3.0), (4.8, 4.0),
        (5.8, 4.0), (6.4, 5.0), (7.0, 6.0),
    ]
    if t < path[0][0] or t > path[-1][0]:
        return None
    for (t0, n0), (t1, n1) in zip(path, path[1:]):
        if t0 <= t <= t1:
            k = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            k = k * k * (3 - 2 * k)
            n = n0 + (n1 - n0) * k
            i = int(n)
            frac = n - i
            x0 = XS[i] + NODE_W / 2
            x1 = XS[min(i + 1, len(XS) - 1)] + NODE_W / 2
            return x0 + (x1 - x0) * frac
    return None


def visited(t: float) -> int:
    """Highest node index the turn has reached so far."""
    marks = [(0.0, 0), (1.4, 1), (2.0, 2), (2.6, 3), (4.8, 4), (6.4, 5), (7.0, 6)]
    return max(i for tt, i in marks if t >= tt)


def draw_frame(t: float) -> Image.Image:
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)


    # connectors
    cy = TOP + NODE_H / 2
    for i in range(len(NODES) - 1):
        x0, x1 = XS[i] + NODE_W, XS[i + 1]
        col = ACCENT if visited(t) > i else LINE
        d.line([(x0 + 6, cy), (x1 - 10, cy)], fill=col, width=4)
        d.polygon([(x1 - 4, cy), (x1 - 16, cy - 8), (x1 - 16, cy + 8)], fill=col)

    # travelling dot (drawn under the nodes so it never covers their labels)
    px = pulse_x(t)
    if px is not None:
        d.ellipse([px - 11, cy - 11, px + 11, cy + 11], fill=ACCENT, outline=PAPER, width=3)

    active = beat_at(t)[2]
    seen = visited(t)
    for i, (title, sub) in enumerate(NODES):
        x = XS[i]
        on = i == active and t < TOTAL - 0.01
        done = i <= seen
        fill = ACCENT_SOFT if on else CARD
        border = ACCENT if (on or done) else LINE
        d.rounded_rectangle([x, TOP, x + NODE_W, TOP + NODE_H], 16, fill=fill, outline=border, width=4 if on else 2)
        d.text((x + NODE_W / 2, TOP + 42), title, font=font(25, True), fill=NAVY, anchor="mm")
        d.text((x + NODE_W / 2, TOP + 78), sub, font=font(17), fill=MUTED, anchor="mm")

    # sound waves on the driver while speaking
    if t < 1.4:
        for k in range(3):
            r = 18 + ((t * 40 + k * 14) % 42)
            a = max(0, 1 - r / 60)
            c = tuple(int(PAPER[j] + (ACCENT[j] - PAPER[j]) * a) for j in range(3))
            x = XS[0] + NODE_W / 2
            d.arc([x - r, TOP - 30 - r, x + r, TOP - 30 + r], 200, 340, fill=c, width=3)

    # tool chip under the LLM node
    if t >= 3.1:
        x = XS[3] + NODE_W / 2
        d.rounded_rectangle([x - 92, TOP + NODE_H + 18, x + 92, TOP + NODE_H + 56], 19, fill=NAVY)
        d.text((x, TOP + NODE_H + 37), "call_customer( )", font=font(19, True), fill=PAPER, anchor="mm")

    # filler line at 1.6 s (shown once the LLM is thinking)
    if t >= 3.4:
        x = XS[5] + NODE_W / 2
        d.rounded_rectangle([x - 150, TOP - 64, x + 150, TOP - 18], 22, fill=CARD, outline=ACCENT, width=2)
        d.text((x, TOP - 41), "“Đợi mình một chút…”", font=font(20, True), fill=ACCENT, anchor="mm")

    # phone ringing under the API node
    if t >= 5.0:
        x = XS[4] + NODE_W / 2
        ring = 0.5 + 0.5 * math.sin(t * 18)
        y = TOP + NODE_H + 18
        d.rounded_rectangle([x - 100, y, x + 100, y + 38], 19, fill=GREEN if t >= 5.6 else CARD,
                            outline=GREEN, width=2)
        label = "Khách nghe máy" if t >= 5.6 else "Đang đổ chuông…"
        d.text((x, y + 19), label, font=font(18, True), fill=PAPER if t >= 5.6 else GREEN, anchor="mm")
        if t < 5.6:
            for s in (-1, 1):
                d.arc([x + s * 110 - 10, y + 4, x + s * 110 + 10, y + 34], -60 if s > 0 else 120,
                      60 if s > 0 else 240, fill=GREEN, width=int(2 + 2 * ring))

    # caption
    cap = beat_at(t)[3]
    num, text = cap.split("|", 1)
    cy2 = 291
    d.rounded_rectangle([40, cy2 - 31, W - 40, cy2 + 31], 14, fill=CARD, outline=LINE, width=2)
    d.ellipse([58, cy2 - 18, 94, cy2 + 18], fill=ACCENT)
    d.text((76, cy2), num, font=font(22, True), fill=PAPER, anchor="mm")
    d.text((110, cy2), text, font=font(26, True), fill=NAVY, anchor="lm")

    # latency timeline: real seconds after the driver stops talking
    x0, x1, y = 120, W - 120, 405
    d.text((40, 345), "Độ trễ sau khi tài xế dứt lời (đo ở Chương 6)", font=font(19, True), fill=INK)
    d.line([(x0, y), (x1, y)], fill=LINE, width=8)
    real_max = 3.0
    progress = min(1.0, max(0.0, (t - 1.4) / (7.0 - 1.4)))
    d.line([(x0, y), (x0 + (x1 - x0) * progress * 1.99 / real_max, y)], fill=ACCENT, width=8)
    for sec, label, col in [(0.0, "0 s · dứt lời", MUTED), (1.6, "1,6 s · câu đệm", ACCENT),
                            (1.99, "P95 1,99 s", NAVY), (3.0, "3 s", MUTED)]:
        xx = x0 + (x1 - x0) * sec / real_max
        d.line([(xx, y - 14), (xx, y + 14)], fill=col, width=3)
        anchor = "lm" if sec == 0 else ("rm" if sec == 3.0 else "mm")
        dy = 32 if sec != 1.99 else -30
        d.text((xx, y + dy), label, font=font(18, sec in (1.6, 1.99)), fill=col, anchor=anchor)
    xx2 = x0 + (x1 - x0) * 2.0 / real_max
    d.text((xx2 + 8, y + 32), "ngưỡng 2 s", font=font(18), fill=MUTED, anchor="lm")
    return im


def main() -> None:
    OUT.mkdir(exist_ok=True)
    n = int(TOTAL * FPS)
    frames = [draw_frame(i / FPS) for i in range(n)]
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=64) for f in frames]
    gif = OUT / "luong_mot_luot.gif"
    pal[0].save(gif, save_all=True, append_images=pal[1:], duration=int(1000 / FPS), loop=0,
                optimize=True, disposal=1)
    frames[-1].save(OUT / "luong_mot_luot_poster.png")
    tmp = OUT / "_frames"
    tmp.mkdir(exist_ok=True)
    for i, f in enumerate(frames):
        f.save(tmp / f"{i:04d}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(tmp / "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(OUT / "luong_mot_luot.mp4")],
                   check=True)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    print(gif, gif.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
