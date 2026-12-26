"""Edit a recorded take into the demo video (1920x1080).

    uv run python scripts/make_video.py recordings/take2        # -> recordings/take2/hue_guide_demo.mp4

Inputs in the take folder (written by tourist.py and `simctl io recordVideo`):
  screen.mp4         simulator screen of the Czen app (Thuyết minh Huế screen)
  screen_start.txt   epoch seconds when the screen recording started
  audio.wav          room audio (Hương + AI tourist), t=0 at tourist.py start
  timeline.jsonl     {"t", "type": "question" | "caption" | "walk" | "state", ...}
The audio start time is the creation time of timeline.jsonl (tourist.py opens it at t=0).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from guide.agent import detect_lang

W, H = 1920, 1080
FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
VIOLET = (139, 92, 246)
LANG_BADGE = {"vi": "Tiếng Việt", "en": "English", "fr": "Français", "zh": "中文"}


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    # character wrapping only for mostly-Chinese text; a few 中文 in a Vietnamese line keep word wrapping
    cjk = sum("一" <= c <= "鿿" for c in text) > len(text) / 3
    tokens = list(text) if cjk else text.split()
    lines, cur = [], ""
    for tok in tokens:
        trial = (cur + ("" if cjk else " ") + tok) if cur else tok
        if draw.textlength(trial, font=f) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = tok
    if cur:
        lines.append(cur)
    return lines


def gradient(w: int, h: int) -> Image.Image:
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    top, bottom = (27, 21, 48), (14, 12, 20)
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3)))
    return img


def background(path: Path) -> None:
    img = gradient(W, H)
    d = ImageDraw.Draw(img)
    x = 90
    d.text((x, 150), "Hương", font=font(76), fill="white")
    d.text((x, 245), "Hướng dẫn viên AI giọng nói", font=font(34), fill=(185, 168, 245))
    d.text((x, 292), "Lăng Tự Đức · Huế", font=font(34), fill=(185, 168, 245))
    items = [
        "Thuyết minh 3 thứ tiếng, một giọng Huế: Việt → English → 中文",
        "Khách hỏi bất cứ lúc nào: Hương dừng lại, chuyển sang trò chuyện",
        "Hỏi qua hỏi lại, đáp đúng ngôn ngữ khách hỏi (Việt, English, Français, 中文)",
        "Khách hết câu hỏi: kể tiếp đúng câu bị ngắt",
        "Định vị GPS: tới điểm nào kể điểm đó",
        "Dữ liệu: 55 bài Wikipedia, bảng dữ kiện đã đối chiếu",
    ]
    y = 400
    for it in items:
        lines = wrap(d, it, font(28), 520)
        d.ellipse((x, y + 14, x + 14, y + 28), fill=VIOLET)
        for i, line in enumerate(lines):
            d.text((x + 34, y + i * 38), line, font=font(28), fill=(225, 220, 240))
        y += 38 * len(lines) + 26
    d.text((x, H - 90), "Khách du lịch trong video do AI đóng vai · chạy trên app Czen", font=font(22), fill=(140, 132, 166))
    img.save(path)


def question_card(path: Path, lang: str, text: str, label: str = "Khách hỏi") -> None:
    img = Image.new("RGBA", (560, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lines = wrap(d, text, font(32), 500)
    h = 110 + 44 * len(lines)
    badge = LANG_BADGE[lang]
    bw = d.textlength(badge, font=font(24))
    d.rounded_rectangle((0, 0, 559, h), radius=28, fill=(42, 36, 56, 240))
    d.rounded_rectangle((28, 26, 28 + bw + 32, 64), radius=14, fill=VIOLET)
    d.text((44, 29), badge, font=font(24), fill="white")
    d.text((28 + bw + 48, 29), label, font=font(24), fill=(185, 168, 245))
    for i, line in enumerate(lines):
        d.text((30, 86 + i * 44), line, font=font(32), fill="white")
    img.save(path)


def card(path: Path, title: str, lines: list[str], small: bool = False) -> None:
    img = gradient(W, H)
    d = ImageDraw.Draw(img)
    tf = font(46 if small else 64)
    d.text(((W - d.textlength(title, font=tf)) / 2, 120 if small else 330), title, font=tf, fill="white")
    y = 220 if small else 460
    f = font(22 if small else 34)
    for line in lines:
        d.text(((W - d.textlength(line, font=f)) / 2, y), line, font=f, fill=(200, 190, 235))
        y += 34 if small else 56
    img.save(path)


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, check=False)
    if r.returncode:
        sys.exit(f"ffmpeg failed:\n{r.stderr[-1500:]}")


def main() -> None:
    take = Path(sys.argv[1]).resolve()
    tl_path = take / "timeline.jsonl"
    events = [json.loads(line) for line in tl_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    screen_start = float((take / "screen_start.txt").read_text().strip())
    # audio_start.txt pins the value when the take folder has been copied (a copy resets the birthtime)
    pinned = take / "audio_start.txt"
    audio_start = float(pinned.read_text().strip()) if pinned.exists() else os.stat(tl_path).st_birthtime
    offset = audio_start - screen_start  # audio t=0 is this many seconds into the screen recording
    questions = [dict(e, label="Khách hỏi") for e in events if e["type"] == "question"]
    # follow-up questions asked in conversation mode (the visitor's replies that are questions)
    questions += [dict(e, lang=detect_lang(e["text"]), label="Khách hỏi thêm") for e in events
                  if e["type"] == "smalltalk" and e.get("text", "").rstrip().endswith(("?", "？"))]
    questions.sort(key=lambda e: e["t"])
    answers = [e for e in events if e["type"] == "caption" and e.get("who") == "guide" and e.get("final")]
    end_t = max(e["t"] for e in events) + 4
    if len(sys.argv) > 2:  # quick test render: only the first N seconds
        end_t = min(end_t, float(sys.argv[2]))

    tmp = Path(tempfile.mkdtemp(prefix="hue_video_"))
    background(tmp / "bg.png")
    overlays = []
    for i, q in enumerate(questions):
        # visible from the question until Hương's answer has been spoken (first guide caption after it + 2 s)
        after = [a["t"] for a in answers if a["t"] > q["t"] + 2]
        until = (after[0] + 2) if after else q["t"] + 15
        question_card(tmp / f"q{i}.png", q["lang"], q["text"], q["label"])
        overlays.append((tmp / f"q{i}.png", q["t"] + offset, until + offset))

    credits = json.loads((ROOT / "data" / "photos" / "credits.json").read_text(encoding="utf-8"))
    def author(a: str) -> str:  # Commons sometimes repeats the name ("Unknown authorUnknown author")
        half = len(a) // 2
        return a[:half] if len(a) % 2 == 0 and a[:half] == a[half:] else a

    tour_credits = [f"{c['title'][5:60]} — {author(c['author'])[:45]} ({c['license']})"
                    for c in credits if c["tour"] == "lang_tu_duc"]
    card(tmp / "intro.png", "Hương — hướng dẫn viên AI tại Huế",
         ["Demo: đoàn khách tham quan lăng vua Tự Đức",
          "Thuyết minh 3 thứ tiếng · khách hỏi bằng 4 ngôn ngữ, Hương trò chuyện rồi kể tiếp"])
    card(tmp / "outro.png", "Nguồn tư liệu và hình ảnh",
         ["Nội dung thuyết minh và hỏi đáp: Wikipedia tiếng Việt và tiếng Anh (CC BY-SA 4.0)",
          "Ảnh: Wikimedia Commons", *tour_credits,
          "Giọng nói: ElevenLabs · Nhận dạng giọng nói: OpenAI · LiveKit Agents · Bản đồ: Goong"], small=True)

    # main part: background + phone screen + question cards + room audio
    phone_h = 1000
    phone_w = int(1206 * phone_h / 2622) // 2 * 2
    px, py = (W - phone_w) // 2 + 60, 40
    start = max(offset - 1.0, 0)  # begin just before the tourist joins
    inputs = ["-loop", "1", "-i", str(tmp / "bg.png"), "-i", str(take / "screen.mp4"),
              "-itsoffset", f"{offset:.3f}", "-i", str(take / "audio.wav")]
    filt = [f"[1:v]scale={phone_w}:{phone_h}[ph]", f"[0:v][ph]overlay=x={px}:y={py}:shortest=1[v0]"]
    last = "v0"
    for i, (png, a, b) in enumerate(overlays):
        inputs += ["-loop", "1", "-i", str(png)]
        filt.append(f"[{last}][{3 + i}:v]overlay=x={px + phone_w + 60}:y=300:shortest=1:"
                    f"enable='between(t,{a:.2f},{b:.2f})'[v{i + 1}]")
        last = f"v{i + 1}"
    main_mp4 = tmp / "main.mp4"
    run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", f"[{last}]", "-map", "2:a",
         "-ss", f"{start:.2f}", "-t", f"{end_t + offset - start:.2f}", "-r", "30", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-ar", "48000", "-ac", "1",
         "-b:a", "160k", str(main_mp4)])

    def still(png: Path, secs: float, out: Path) -> None:
        run(["ffmpeg", "-y", "-loop", "1", "-t", str(secs), "-i", str(png), "-f", "lavfi", "-t", str(secs),
             "-i", "anullsrc=r=48000:cl=mono", "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)])

    still(tmp / "intro.png", 4, tmp / "intro.mp4")
    still(tmp / "outro.png", 7, tmp / "outro.mp4")
    out = take / "hue_guide_demo.mp4"
    run(["ffmpeg", "-y", "-i", str(tmp / "intro.mp4"), "-i", str(main_mp4), "-i", str(tmp / "outro.mp4"),
         "-filter_complex", "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)])
    print(f"{out}  (audio offset {offset:.2f} s, {len(questions)} questions)")


if __name__ == "__main__":
    main()
