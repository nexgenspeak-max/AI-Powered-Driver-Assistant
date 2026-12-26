"""Cut a short highlight (about 5 min) out of an edited take.

    uv run python scripts/make_highlight.py recordings/take11      # -> recordings/take11/hue_guide_highlight.mp4

Input: hue_guide_demo.mp4 (from make_video.py) + audio.wav of the take. Keeps the windows in
WINDOWS (audio seconds, see timeline.jsonl), shortens every pause longer than MAX_GAP inside
them, keeps the intro and outro cards, and normalises the loudness (-16 LUFS, stereo).
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

INTRO, OUTRO = 4.0, 7.0  # seconds of the intro / outro cards in hue_guide_demo.mp4
LEAD = 1.0               # make_video.py starts the main part 1 s before audio t=0
MAX_GAP, KEEP_GAP = 0.9, 0.45

# take 11: (start, end, what)
WINDOWS = [
    (0.0, 106.0, "chào khách + câu hỏi tiếng Việt, hỏi thêm, hết câu hỏi"),
    (135.0, 189.5, "thuyết minh Việt → English → 中文"),
    (205.0, 241.5, "đi bộ theo GPS, tới điểm 2"),
    (343.0, 386.5, "câu hỏi tiếng Anh"),
    (581.0, 609.5, "câu hỏi tiếng Pháp"),
    (914.0, 972.0, "câu hỏi tiếng Trung, hết câu hỏi"),
    (1111.0, 1142.5, "hỏi lăng Gia Long"),
    (1314.0, 1350.0, "kết thúc tour"),
]


def silences(wav: Path) -> list[tuple[float, float]]:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af",
                        f"silencedetect=noise=-40dB:d={MAX_GAP}", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends, strict=False))


def pieces(gaps: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """the windows minus the middle of each long pause (KEEP_GAP of it stays)."""
    out = []
    for a, b, _ in WINDOWS:
        cur = a
        for s, e in gaps:
            if e <= a or s >= b:
                continue
            cut_from, cut_to = max(s, a) + KEEP_GAP / 2, min(e, b) - KEEP_GAP / 2
            if cut_to - cut_from > 0.2:
                if cut_from > cur:
                    out.append((cur, cut_from))
                cur = cut_to
        if b > cur:
            out.append((cur, b))
    return out


def main() -> None:
    take = Path(sys.argv[1]).resolve()
    src = take / "hue_guide_demo.mp4"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(src)], capture_output=True, text=True, check=True).stdout)
    shift = INTRO + LEAD  # video time of audio t
    spans = [(0.0, INTRO)] + [(a + shift, b + shift) for a, b in pieces(silences(take / "audio.wav"))]
    spans.append((dur - OUTRO, dur))
    expr = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in spans)
    filt = (f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB[v];"
            f"[0:a]aselect='{expr}',asetpts=N/SR/TB,loudnorm=I=-16:TP=-1.5:LRA=11,"
            f"aresample=44100,pan=stereo|c0=c0|c1=c0[a]")
    out = take / "hue_guide_highlight.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-filter_complex", filt,
                    "-map", "[v]", "-map", "[a]", "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "22",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)],
                   check=True)
    total = sum(b - a for a, b in spans)
    print(f"{out}  {total / 60:.1f} min from {len(spans)} pieces")


if __name__ == "__main__":
    main()
