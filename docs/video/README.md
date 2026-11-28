# Video minh hoạ

| # | Video | Nội dung | Thời lượng dự kiến | Link |
|---|---|---|---|---|
| 1 | Demo tương tác thực | Tài xế nói chuyện thật với trợ lý trên điện thoại; điều phối viên tạo chuyến; trang vận hành | 14–16 phút | Đã quay bản 8 phút, giọng tài xế là giọng thật của học viên: https://youtu.be/fMdNHyvYEnI (`czen_demo_giong_that.mp4`) |
| 2 | Cài đặt và thực thi | Dựng môi trường, chạy từng dịch vụ bằng lệnh, cơ sở dữ liệu, bảng giám sát, màn hình khởi động | 15–18 phút | Đã có bản 6 phút quay từ lệnh và màn hình thật, lời đọc bằng giọng ElevenLabs: https://youtu.be/asnaeHi93qI (`czen_cai_dat_va_chay.mp4`) |

Video 1 thay cho `czen_demo.mp4` cũ: mọi câu nói của tài xế là giọng thật của người quay, mọi phản hồi
là trợ lý trả lời trực tiếp, không lồng tiếng hay dựng lại. Video 2 quay theo
[`../SETUP_AND_RUN.md`](../SETUP_AND_RUN.md).

Các video hiện có (Bảng 5.7 của luận văn), đăng trên YouTube ở chế độ không công khai:

| Tệp trong thư mục này | Nội dung | Thời lượng | YouTube |
|---|---|---|---|
| `czen_demo.mp4` | Minh họa trọn một chuyến (câu hỏi gửi trợ lý được gõ) | 13 phút | https://youtu.be/icUE5bAgQas |
| `czen_huong_dan.mp4` | Hướng dẫn sử dụng cho tài xế | 10 phút | https://youtu.be/2lrMi-UO1QY |
| `czen_cai_dat_va_chay.mp4` | Cài đặt và chạy hệ thống theo `SETUP_AND_RUN.md` (lệnh và kết quả chạy thật, khoá đã che) | 6 phút | https://youtu.be/asnaeHi93qI |
| `czen_demo_giong_that.mp4` | Demo tương tác bằng giọng nói thật: học viên nói, Czen trả lời trực tiếp, gọi điện thoại thật cho khách | 8 phút | https://youtu.be/fMdNHyvYEnI |

### Cách quay và dựng `czen_demo_giong_that.mp4`

- Ứng dụng tài xế chạy trên iOS Simulator; màn hình điện thoại quay bằng `simctl io recordVideo`.
- Âm thanh lấy thẳng từ phòng LiveKit bằng một người tham gia ẩn chỉ nghe (giọng tài xế, giọng Czen, giọng khách qua SIP), nên tiếng của trợ lý rõ dù người quay đeo tai nghe. Đầu câu chào "Chào bạn, mình là Czen" ở mỗi phiên bị bỏ vì bộ ghi vào phòng chậm hơn câu chào khoảng 1 giây.
- Điểm cắt được dò trên sóng âm (không cắt khi đang có tiếng nói), mỗi điểm cắt có 30–40 ms nhỏ dần để tránh tiếng "bộp".
- Phụ đề lấy từ nhật ký hội thoại của `llm-orchestrator`; ảnh trang điều phối chụp ở độ phân giải đầy đủ, số điện thoại được làm mờ ngay trên trang trước khi chụp.
- Chỉ tua nhanh các đoạn xe chạy (GPS giả lập, ×8) và cắt khoảng chờ giữa các lượt; trong mỗi lượt hỏi–đáp độ trễ được giữ nguyên.
- Khi quay nên chạy launcher với `GOOGLE_STT_ENDPOINTING=short TURN_MIN_DELAY=0.7 TURN_MAX_DELAY=1.4` để một câu có chỗ ngắt hơi không bị tách làm hai; mặc định của hệ thống (đã đo ở Chương 6) không đổi.
- Cảnh "Czen gọi khách thay tài xế" được quay lại sau bản sửa `73e1e45` (giữ lời khách khi khách cúp máy trước).

## Chuẩn bị chung

- Thiết bị: máy Mac (quay màn hình bằng QuickTime hoặc OBS), iPhone/Android thật đã cài development build
  `driver-app`, một điện thoại thứ hai đóng vai khách (số đã xác minh trên Twilio).
- Hiện màn hình điện thoại lên máy Mac để quay cùng lúc: iPhone qua QuickTime → New Movie Recording →
  chọn iPhone; Android qua `scrcpy`. Ghi âm thanh của điện thoại (giọng trợ lý) và micro (giọng người
  nói). Có thể đặt thêm một camera quay tay cầm điện thoại để chứng minh tương tác thật.
- Tắt thông báo hệ thống (Focus/Không làm phiền) trên Mac và điện thoại.
- Chạy launcher với `IDLE_MINUTES=0` để hệ thống không tự tắt giữa chừng.
- Phóng to chữ terminal (≥ 16 pt) và trình duyệt (125%) để đọc được trên video.

## Danh sách kiểm tra quyền riêng tư (trước khi quay và trước khi tải lên)

- [ ] Không mở `.env`, `.env.local`, `envs/.env`, `config.local.toml`, `envs/credentials.json` trên màn hình;
      khi cần nói về biến môi trường, chỉ chiếu tệp `.env.example`.
- [ ] Không chạy `cat`/`printenv`/`env` hiển thị khoá; không mở trang API key của AWS, LiveKit, Twilio,
      OpenAI, Google, ElevenLabs, Goong.
- [ ] Che số điện thoại thật (tài xế, khách, số Twilio): dùng số đã che dạng `09xx xxx 123` trong dữ liệu
      mẫu, làm mờ khi số hiện trên app, admin-panel, log hoặc màn hình cuộc gọi.
- [ ] Che email, mật khẩu khi gõ đăng nhập (gõ trước khi bật quay, hoặc làm mờ).
- [ ] Che Account ID AWS và ARN trên AWS Console; che token JWT nếu `curl` in ra.
- [ ] Không quay vị trí GPS nhà riêng; chọn điểm đón/trả công cộng.
- [ ] Xem lại toàn bộ video trước khi tải lên; đặt chế độ "Không công khai" (unlisted).

---

## Video 1 — Demo tương tác thực

Luồng dựa trên `czen_demo_chapters.txt` và `chapters.txt`, nhưng mọi bước là thao tác thật: tài xế nói
vào điện thoại, điều phối viên thao tác trên admin-panel, khách nhận cuộc gọi/SMS thật.

Chuẩn bị riêng: toàn bộ dịch vụ đang chạy, Super Admin "Tổng quan" 6/6; tài khoản tài xế đã có ít nhất
một chuyến hoàn thành hôm nay (để có số thu nhập); trên `driver-app` bật "gọi nhắc khách khi đến gần"
trong cài đặt trợ lý; đứng (hoặc lái thật, có người phụ quay) gần điểm đón để thử quy tắc 200 m.

| Cảnh | Thời lượng | Trên màn hình | Nói / làm |
|---|---|---|---|
| 1. Mở đầu | 0:30 | Tiêu đề, tên đề tài, học viên | Giới thiệu ngắn: trợ lý giọng nói rảnh tay cho tài xế công nghệ; video quay tương tác thật, không dựng. |
| 2. Bối cảnh hệ thống | 0:45 | Hình kiến trúc (`docs/diagrams/H4_1_aws_architecture_en.png`), Super Admin "Tổng quan" 6/6 | Tóm tắt các thành phần; chỉ ra mọi dịch vụ đang "Hoạt động". |
| 3. Tài xế đăng nhập | 0:45 | Điện thoại: đăng nhập (đã che số), bảng điều khiển | Đăng nhập; giới thiệu bản đồ, nút trợ lý. |
| 4. Bật nhận chuyến bằng giọng nói | 0:45 | Điện thoại | Mở trợ lý, nói "Bật nhận chuyến"; trợ lý xác nhận, trạng thái chuyển trực tuyến. admin-panel "Tài xế" thấy trạng thái đổi. |
| 5. Điều phối viên tạo chuyến | 1:00 | Chia đôi: admin-panel "Tạo chuyến" / điện thoại | Nhập khách (số đã che), điểm đón, điểm trả; tạo; trên "Bảng chuyến" bấm "Điều phối" cho tài xế. |
| 6. Mời chuyến qua cuộc gọi | 1:15 | Điện thoại đổ chuông (LiveKit SIP qua Twilio) | Nghe máy; trợ lý đọc điểm đón, điểm trả, quãng đường, thời gian; tài xế nói "Nhận chuyến". admin-panel: trạng thái chuyển xác nhận. |
| 7. Hỏi đáp với trợ lý | 2:00 | Điện thoại, phụ đề câu hỏi | Hỏi thật, tự nhiên: "Chuyến tiếp theo đón ở đâu?", "Đường có kẹt không?", "Ứng dụng hỗ trợ những gì?" (FAQ), "Làm sao đổi biển số xe?". Để lộ độ trễ thật; nếu có câu đệm "chờ chút" thì giữ nguyên. |
| 8. Dẫn đường, quy tắc 200 m | 1:30 | Điện thoại: bản đồ, khoảng cách | Khi còn xa (> 200 m) nói "Tôi đến điểm đón rồi" → trợ lý từ chối vì còn xa. Đến gần (≤ 200 m) nói lại → được chấp nhận. Nói rõ ngưỡng 200 m bù sai số GPS. |
| 9. Gọi nhắc khách tự động | 1:00 | Điện thoại tài xế + điện thoại khách | Khi đến gần, trợ lý hỏi/gọi nhắc khách; điện thoại khách đổ chuông, khách nghe lời nhắc. |
| 10. Gọi khách và nhắn SMS | 2:00 | Điện thoại tài xế + khách | "Gọi cho khách" → chọn để trợ lý nói thay hoặc tài xế nói trực tiếp; sau đó "Nhắn khách là tôi tới trong 2 phút" → trợ lý đọc lại nội dung, tài xế xác nhận; điện thoại khách nhận SMS (che số người gửi nếu là số thật). |
| 11. Đón khách, trả khách, hoàn thành | 1:15 | Điện thoại; admin-panel "Bảng chuyến" | "Đã đón khách" → "Đã trả khách" (ở điểm trả, trong 200 m) → trợ lý xác nhận hoàn thành; trạng thái cập nhật trên admin-panel. |
| 12. Thu nhập | 0:45 | Điện thoại: tab thu nhập | Hỏi "Hôm nay tôi kiếm được bao nhiêu?" rồi "Tuần này thì sao?"; đối chiếu với màn hình thu nhập. |
| 13. Nhật ký và tóm tắt cuộc gọi | 1:00 | Điện thoại; admin-panel "Nhật ký cuộc gọi" | Hỏi "Tóm tắt cuộc gọi vừa rồi với khách"; mở bản ghi trên admin-panel xem lời thoại và tóm tắt. |
| 14. Trang vận hành (Super Admin) | 1:15 | super-admin-panel | "Cuộc gọi" (phiên vừa quay), "Logs" lọc theo phòng, "Báo cáo ngày" → bấm "Tạo lại báo cáo" cho hôm nay: số phiên, tài xế được phục vụ, công cụ thành công, phản hồi TB/P95, tỷ lệ lượt ≥ 2 giây, lỗi. |
| 15. Tổng kết | 0:30 | Slide tóm tắt | Nhắc lại các chức năng vừa thấy, giới hạn (Twilio trial, mạng), link Video 2. |

Mốc chương (điền sau khi dựng):

```text
00:00 Giới thiệu
0?:?? Bối cảnh hệ thống
0?:?? Bước 1 · Tài xế đăng nhập
0?:?? Bước 2 · Bật nhận chuyến bằng giọng nói
0?:?? Bước 3 · Điều phối viên tạo chuyến
0?:?? Bước 4 · Mời chuyến qua cuộc gọi, nhận bằng giọng nói
0?:?? Bước 5 · Hỏi đáp với trợ lý
0?:?? Bước 6 · Dẫn đường và quy tắc 200 m
0?:?? Bước 7 · Gọi nhắc khách tự động
0?:?? Bước 8 · Gọi khách và nhắn SMS
0?:?? Bước 9 · Đón khách, trả khách, hoàn thành
0?:?? Bước 10 · Thu nhập
0?:?? Bước 11 · Nhật ký và tóm tắt cuộc gọi
0?:?? Bước 12 · Trang vận hành và báo cáo ngày
0?:?? Tổng kết
```

Mẹo: quay liền một mạch từ cảnh 4 đến cảnh 13 nếu có thể; chỉ cắt khoảng chờ di chuyển (ghi chú "đã cắt
x phút di chuyển" trên hình). Không cắt bên trong một lượt hỏi–đáp để giữ độ trễ thật.

---

## Video 2 — Cài đặt và thực thi

Mỗi cảnh ứng với một mục của `SETUP_AND_RUN.md`. Có thể quay trên máy đã cài sẵn, nhưng phải chiếu lệnh
kiểm tra phiên bản và lệnh chạy thật. Lệnh tạo bảng có thể chiếu từ lần chạy thật hoặc chỉ chiếu kết quả
`list-tables`/`describe-table` nếu bảng đã có (nói rõ điều đó).

| Cảnh | Mục | Thời lượng | Trên màn hình | Nói / làm |
|---|---|---|---|---|
| 1. Mở đầu | — | 0:30 | Tiêu đề; mục lục `SETUP_AND_RUN.md` | Mục tiêu: dựng và chạy toàn bộ hệ thống trên macOS. |
| 2. Kiến trúc và cổng | §1 | 1:00 | Bảng dịch vụ–cổng | 6 dịch vụ backend, 2 trang web, app tài xế; ai gọi ai. |
| 3. Công cụ | §2.1 | 1:00 | Terminal | `node -v`, `npm -v`, `python3.12 --version`, `aws --version`, `xcodebuild -version`. |
| 4. Tài khoản ngoài | §2.2 | 0:45 | Bảng tài khoản (không mở console có khoá) | Kể tên dịch vụ ngoài và vai trò; nhắn khoá không công bố. |
| 5. Lấy mã và cài phụ thuộc | §3–4 | 1:30 | Terminal | `git clone`; vòng `npm install`; tạo `.venv`, `pip install -r requirements.txt`, `download-files`; tua nhanh phần chờ. |
| 6. Tệp môi trường | §5 | 1:30 | Editor mở **`.env.example`** và `config.example.toml` | Chạy các lệnh `cp`; giải thích `JWT_SECRET` dùng chung, `LIVEKIT_AGENT_NAME` = `agent_name`, IP LAN cho app. Không mở tệp đã điền khoá. |
| 7. Cơ sở dữ liệu | §6 | 2:00 | Terminal + AWS Console (che Account ID) | `aws sts get-caller-identity` (che ID); lệnh `create-table` hoặc `ensure-local-tables.sh`; `list-tables`; trên Console mở `local-driver-assistant-trips` → Indexes (4 GSI) → Explore items. |
| 8. Tài khoản thử | §7 | 1:00 | Terminal | `npm run create-super-admin` (mật khẩu đã gõ sẵn trong biến, không hiện); nói admin do Super Admin tạo, tài xế đăng ký trên app. |
| 9. Chỉ mục FAQ | §8 | 0:30 | Terminal | `ENV=local .venv/bin/python scripts/build_faq_index.py` → "up to date" hoặc dựng mới. |
| 10. Chạy từng dịch vụ | §10 | 3:00 | Terminal chia ô (mỗi dịch vụ một ô) | Lần lượt `npm run dev` cho identity (8003), call-records (8001), external-channel (8000), external-api (8002), ops (8004); `.venv/bin/python -m app.main dev` → dòng `registered worker`; `npm run dev` cho admin-panel (5173), super-admin-panel (5176). |
| 11. Kiểm tra sức khoẻ | §12 | 1:00 | Terminal | Vòng `curl …/health` → `{"status":"ok"}` ×5; `curl :8091/` → 200; đăng nhập lấy token (che token) rồi `GET /api/v1/trips` → 200. |
| 12. Chạy tất cả bằng launcher | §11 | 1:30 | Terminal | Ctrl+C các ô; `bash run/start-all-mac.sh --list`; chạy launcher với danh sách thuộc luận văn và `IDLE_MINUTES=0`; chỉ ra tiền tố `[tên-dịch-vụ]`. |
| 13. Bảng giám sát toàn hệ thống | §13 | 1:30 | super-admin-panel | Đăng nhập; "Tổng quan" 6/6 "Hoạt động" kèm độ trễ; lướt "STT, LLM, TTS", "Công cụ", "Logs" (log trực tiếp), "Báo cáo ngày". Thử tắt một dịch vụ (Ctrl+C call-records) → dòng chuyển "Ngừng", bật lại → "Hoạt động". |
| 14. Màn hình khởi động admin-panel | §13 | 0:45 | admin-panel | Đăng nhập điều phối viên; "Bảng chuyến", "Bản đồ trực tiếp", "Tài xế". |
| 15. driver-app | §14 | 1:30 | Terminal + màn hình điện thoại | `npx expo run:ios --device` (hoặc `npm start` nếu đã cài); app mở màn hình đăng nhập → đăng nhập → bảng điều khiển. |
| 16. Phiên giọng nói đầu tiên | §15 | 1:00 | Điện thoại + log `[llm-orchestrator]` | Mở trợ lý, hỏi "Hôm nay tôi kiếm được bao nhiêu?"; log hiện `received job request`; bản ghi mới xuất hiện ở "Cuộc gọi". |
| 17. Dừng hệ thống | §16 | 0:30 | Terminal | Ctrl+C launcher → "Da tat."; `lsof` không còn cổng nào. |
| 18. Sự cố thường gặp | §17 | 0:45 | Bảng sự cố | Lướt 3–4 lỗi hay gặp (JWT lệch, thiếu bảng, agent name lệch, IP LAN). |

Mốc chương (điền sau khi dựng):

```text
00:00 Giới thiệu
0?:?? Kiến trúc và cổng dịch vụ
0?:?? Cài công cụ
0?:?? Tài khoản dịch vụ ngoài
0?:?? Lấy mã nguồn và cài phụ thuộc
0?:?? Tệp môi trường
0?:?? Cơ sở dữ liệu DynamoDB
0?:?? Tạo tài khoản thử
0?:?? Chỉ mục FAQ
0?:?? Chạy từng dịch vụ
0?:?? Kiểm tra sức khoẻ
0?:?? Chạy tất cả bằng launcher
0?:?? Bảng giám sát Super Admin
0?:?? Màn hình admin-panel
0?:?? Khởi động driver-app
0?:?? Phiên giọng nói đầu tiên
0?:?? Dừng hệ thống
0?:?? Xử lý sự cố
```
