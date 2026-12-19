# Media of the defense deck

| File | Used on | Made by |
|---|---|---|
| `luong_mot_luot.gif` (+ `.mp4`, `_poster.png`) | Slide 11, one spoken turn with a tool call | `../gen_flow_gif.py` |
| `arch_luong.gif` | Slide 10, seven hops of one spoken request over Figure 4.1 | `../gen_slide_gifs.py` |
| `app_that.gif` | Slide 17, real recording: offer → accept by voice → 200 m rule | `docs/video/czen_demo_giong_that.mp4`, 1:26–1:44 and 4:09–4:23 at 1.5× |
| `rq2_do_tre.gif` | Slide 22, P50/P95 latency bars | `../gen_slide_gifs.py` (results.txt of 15/11/2026) |
| `rq3_wer.gif` | Slide 24, WER quiet vs cabin noise | `../gen_slide_gifs.py` |
| `czen_tiktok_720.mp4` | Slide 19, "Czen trong 60 giây" | `docs/video/czen_tiktok.mp4` scaled to 720×1280 |
| `czen_demo_du_phong.mp4` | Slide 20, backup clip if the live demo fails | `docs/video/czen_demo_giong_that.mp4`, parts 1:12–1:44, 4:01–6:01 |

The deck itself is rebuilt with `../add_demo_slides.py` (reads the deck at commit d9f36f4); it also adds a
fade-in entrance, block by block, to every slide without a video.
The live demo is started with `bash run/demo.sh`; the step-by-step script is `../demo_runbook.html`.
