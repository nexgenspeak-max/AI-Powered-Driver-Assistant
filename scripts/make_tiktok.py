"""Vertical (1080x1920) short video introducing Hương, cut from recorded takes.

    uv run python scripts/make_tiktok.py data/video/tiktok.json      # -> recordings/hue_guide_tiktok.mp4

The spec lists the scenes: {"take", "start", "end"} in audio seconds of that take (see its
timeline.jsonl), plus "tag" (small pill), "title" and "subtitle" shown above the phone. Every take
folder needs screen.mp4, screen_start.txt, audio.wav and timeline.jsonl (from tourist.py). Pauses
longer than MAX_GAP are shortened; the captions under the phone come from the timeline.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H = 1080, 1920
PHONE_H = 1360
PHONE_W = int(1206 * PHONE_H / 2622) // 2 * 2
PHONE_Y = 250
CAP_Y = PHONE_Y + PHONE_H + 24
UNI = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
VIOLET, AMBER = (139, 92, 246), (245, 166, 35)
MAX_GAP, KEEP_GAP = 0.8, 0.4
TAG_RE = re.compile(r"\[\s*[A-Za-z][A-Za-z ]{0,30}?\s*\]\s*")


def cjk(text: str) -> bool:
    return any("一" <= c <= "鿿" for c in text)


def font(size: int, text: str = "", bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(BOLD if bold and not cjk(text) else UNI, size)


def wrap(d: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    char_wrap = sum("一" <= c <= "鿿" for c in text) > len(text) / 3
    tokens = list(text) if char_wrap else text.split()
    lines, cur = [], ""
    for tok in tokens:
        trial = (cur + ("" if char_wrap else " ") + tok) if cur else tok
        if d.textlength(trial, font=f) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = tok
    if cur:
        lines.append(cur)
    return lines


def header_png(path: Path, tag: str, title: str, subtitle: str) -> None:
    img = Image.new("RGBA", (W, PHONE_Y), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = 40
    if tag:
        f = font(30, tag, bold=True)
        tw = d.textlength(tag, font=f)
        d.rounded_rectangle(((W - tw) / 2 - 22, y, (W + tw) / 2 + 22, y + 48), radius=24, fill=VIOLET)
        d.text(((W - tw) / 2, y + 7), tag, font=f, fill="white")
        y += 66
    f = font(54, title, bold=True)
    for line in wrap(d, title, f, W - 80):
        x = (W - d.textlength(line, font=f)) / 2
        d.text((x + 2, y + 2), line, font=f, fill=(0, 0, 0, 160))
        d.text((x, y), line, font=f, fill="white")
        y += 64
    if subtitle:
        f = font(34, subtitle)
        for line in wrap(d, subtitle, f, W - 100):
            d.text(((W - d.textlength(line, font=f)) / 2, y + 6), line, font=f, fill=(220, 210, 255))
            y += 44
    img.save(path)


def caption_png(path: Path, who: str, text: str) -> None:
    img = Image.new("RGBA", (W, H - CAP_Y), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(36, text)
    lines = wrap(d, text, f, W - 170)
    if len(lines) > 3:  # keep the last three lines: the end of a long sentence is what is being heard
        lines = ["…" + lines[-3]] + lines[-2:]
    label = "Hương" if who == "guide" else "Khách"
    lf = font(28, label, bold=True)
    h = 66 + 48 * len(lines)
    d.rounded_rectangle((30, 0, W - 30, h), radius=28, fill=(20, 16, 32, 225))
    lw = d.textlength(label, font=lf)
    d.rounded_rectangle((56, 16, 56 + lw + 28, 54), radius=16, fill=VIOLET if who == "guide" else AMBER)
    d.text((70, 19), label, font=lf, fill="white")
    for i, line in enumerate(lines):
        d.text((60, 62 + i * 48), line, font=f, fill="white")
    img.save(path)


def card_png(path: Path, title: str, lines: list[str]) -> None:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(46 - 30 * k), int(30 - 18 * k), int(84 - 60 * k)))
    f = font(76, title, bold=True)
    y = 700
    for line in wrap(d, title, f, W - 120):
        d.text(((W - d.textlength(line, font=f)) / 2, y), line, font=f, fill="white")
        y += 92
    y += 30
    for text in lines:
        f = font(40, text)
        for line in wrap(d, text, f, W - 140):
            d.text(((W - d.textlength(line, font=f)) / 2, y), line, font=f, fill=(215, 205, 250))
            y += 56
        y += 14
    img.save(path)


def silences(wav: Path, a: float, b: float) -> list[tuple[float, float]]:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{a}", "-t", f"{b - a}", "-i", str(wav), "-af",
                        f"silencedetect=noise=-40dB:d={MAX_GAP}", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    st = [float(x) + a for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    en = [float(x) + a for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    if len(en) < len(st):  # silence running to the end of the scene
        en.append(b)
    return list(zip(st, en, strict=False))


def keep_pieces(a: float, b: float, gaps: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out, cur = [], a
    for s, e in gaps:
        lo, hi = max(s, a) + KEEP_GAP / 2, min(e, b) - KEEP_GAP / 2
        if hi - lo > 0.2:
            if lo > cur:
                out.append((cur, lo))
            cur = hi
    if b > cur:
        out.append((cur, b))
    return out


def squeeze(t: float, pieces: list[tuple[float, float]]) -> float:
    """time t (audio s) -> time in the shortened clip."""
    acc = 0.0
    for a, b in pieces:
        if t <= a:
            return acc
        if t < b:
            return acc + t - a
        acc += b - a
    return acc


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if r.returncode:
        sys.exit(f"ffmpeg failed:\n{r.stderr[-2000:]}")


def captions(take: Path, a: float, b: float) -> list[tuple[float, float, str, str]]:
    """(start, end, who, text) of final captions overlapping [a, b]; a caption is logged when it ends."""
    events = [json.loads(x) for x in (take / "timeline.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    caps = [e for e in events if e["type"] == "caption" and e.get("final") and e.get("text", "").strip()]
    out, prev_end = [], {"guide": 0.0, "tourist": 0.0}
    for e in caps:
        who = "guide" if e.get("who") == "guide" else "tourist"
        text = TAG_RE.sub("", e["text"]).strip()
        words = len(text) / (2.2 if cjk(text) else 5.5)  # rough speaking time at 2.6 words/s
        start = max(prev_end[who], e["t"] - max(words / 2.6, 1.5))
        prev_end[who] = e["t"]
        if e["t"] > a and start < b:
            out.append((max(start, a), min(e["t"] + 0.4, b), who, text))
    return out


def scene(spec: dict, i: int, tmp: Path) -> Path:
    take = (ROOT / spec["take"]).resolve()
    tl = take / "timeline.jsonl"
    pinned = take / "audio_start.txt"
    audio_start = float(pinned.read_text()) if pinned.exists() else os.stat(tl).st_birthtime
    offset = audio_start - float((take / "screen_start.txt").read_text())
    a, b = spec["start"], spec["end"]
    pieces = keep_pieces(a, b, silences(take / "audio.wav", a, b))
    rel = [(x - a, y - a) for x, y in pieces]
    sel = "+".join(f"between(t,{x:.3f},{y:.3f})" for x, y in rel)
    header_png(tmp / f"h{i}.png", spec.get("tag", ""), spec["title"], spec.get("subtitle", ""))
    inputs = ["-ss", f"{a + offset:.3f}", "-t", f"{b - a:.3f}", "-i", str(take / "screen.mp4"),
              "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(take / "audio.wav"),
              "-loop", "1", "-i", str(tmp / f"h{i}.png")]
    filt = [f"[0:v]fps=30,select='{sel}',setpts=N/FRAME_RATE/TB,split[s1][s2]",
            f"[s1]scale=270:480,boxblur=12:2,scale={W}:{H},eq=brightness=-0.25[bg]",
            f"[s2]scale={PHONE_W}:{PHONE_H}[ph]",
            f"[bg][ph]overlay=x={(W - PHONE_W) // 2}:y={PHONE_Y}[v0]",
            "[v0][2:v]overlay=0:0:shortest=1[v1]"]
    last, n = "v1", 3
    for j, (s, e, who, text) in enumerate(captions(take, a, b)):
        png = tmp / f"c{i}_{j}.png"
        caption_png(png, who, text)
        inputs += ["-loop", "1", "-i", str(png)]
        s2, e2 = squeeze(s, pieces), squeeze(e, pieces)
        filt.append(f"[{last}][{n}:v]overlay=0:{CAP_Y}:shortest=1:enable='between(t,{s2:.2f},{e2:.2f})'[v{n}]")
        last, n = f"v{n}", n + 1
    filt.append(f"[1:a]aselect='{sel}',asetpts=N/SR/TB,aresample=48000[a]")
    out = tmp / f"scene{i}.mp4"
    dur = sum(y - x for x, y in pieces)
    run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", f"[{last}]", "-map", "[a]",
         "-t", f"{dur:.3f}", "-r", "30", "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-ar", "48000", "-ac", "1", "-b:a", "192k", str(out)])
    print(f"  scene {i}: {spec['title'][:40]:<40} {b - a:5.1f} s -> {dur:5.1f} s")
    return out


def still(png: Path, secs: float, out: Path) -> Path:
    run(["ffmpeg", "-y", "-loop", "1", "-t", f"{secs}", "-i", str(png), "-f", "lavfi", "-t", f"{secs}",
         "-i", "anullsrc=r=48000:cl=mono", "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-ar", "48000", "-ac", "1", "-shortest", str(out)])
    return out


def main() -> None:
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="hue_tiktok_"))
    clips = []
    if spec.get("intro"):
        card_png(tmp / "intro.png", spec["intro"]["title"], spec["intro"]["lines"])
        clips.append(still(tmp / "intro.png", spec["intro"].get("seconds", 3), tmp / "intro.mp4"))
    for i, sc in enumerate(spec["scenes"]):
        clips.append(scene(sc, i, tmp))
    if spec.get("outro"):
        card_png(tmp / "outro.png", spec["outro"]["title"], spec["outro"]["lines"])
        clips.append(still(tmp / "outro.png", spec["outro"].get("seconds", 5), tmp / "outro.mp4"))
    out = ROOT / spec.get("out", "recordings/hue_guide_tiktok.mp4")
    ins = [x for c in clips for x in ("-i", str(c))]
    streams = "".join(f"[{k}:v][{k}:a]" for k in range(len(clips)))
    run(["ffmpeg", "-y", *ins, "-filter_complex",
         (f"{streams}concat=n={len(clips)}:v=1:a=1[v][a0];[a0]loudnorm=I=-14:TP=-1.5:LRA=11,"
         "aresample=44100,pan=stereo|c0=c0|c1=c0[a]"),
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)])
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                         capture_output=True, text=True, check=True).stdout.strip()
    print(f"{out}  {float(dur) / 60:.1f} min")


if __name__ == "__main__":
    main()
