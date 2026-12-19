# Cách chạy toàn bộ service (`run/start-all.ps1` hoặc `run/start-all.sh`)

## Demo bảo vệ luận văn (macOS): `run/demo.sh`

Một lệnh kiểm tra công cụ, khoá, AWS và mạng; trỏ driver-app về `127.0.0.1` (`DEMO_PHONE=1` để dùng IP LAN cho iPhone thật);
chạy launcher bên dưới ở chế độ nền (`IDLE_MINUTES=0`), chờ 9 thành phần trả lời health check, đóng chuyến thử cũ,
mở Simulator và hai trang web. Số điện thoại nghe máy ở cảnh "Czen gọi khách" đặt trong `run/demo.local.env`
(gitignored, `DEMO_CUSTOMER_PHONE=...`). Kịch bản từng bước: `docs/thesis/slides/demo_runbook.html`.

```bash
bash run/demo.sh                 # dựng tất cả (26–64 s)
bash run/demo.sh trip            # điều phối viên tạo chuyến demo
bash run/demo.sh gps pickup      # GPS Simulator tới điểm đón của chuyến đang mở (dropoff | far)
bash run/demo.sh status | logs | reset | stop
bash run/demo.sh auto            # tự chạy 6 bước demo (~2 phút); người trình bày chỉ nghe máy khi Czen gọi
bash run/demo.sh auto --step     # dừng chờ Enter trước mỗi bước; --no-call: bỏ bước gọi điện khi tập
bash run/demo.sh auto --cancel   # kịch bản khách hủy chuyến khi tài xế đang tới; Czen báo bằng giọng nói
bash run/demo.sh cancel          # đóng vai khách hủy chuyến đã nhận

```

## macOS / Linux: `run/start-all-mac.sh`

Hai script bên dưới chỉ chạy trên Windows. Trên macOS/Linux dùng:

```bash
bash run/start-all-mac.sh                              # 6 backend + 5 web frontend
bash run/start-all-mac.sh ops-service super-admin-panel  # chỉ các service được liệt kê
bash run/start-all-mac.sh driver-app                   # app Expo chỉ chạy khi gọi tên
bash run/start-all-mac.sh --list                       # danh sách service, cổng, lệnh
```

Tất cả chạy trong một terminal, mỗi dòng log có tiền tố `[tên-service]`; **Ctrl+C tắt tất cả**.
Service bị bỏ qua (kèm cảnh báo) nếu chưa `npm install`, chưa có `.venv` (llm-orchestrator), hoặc
cổng đang bị chiếm. Danh sách này có thêm `ops-service` (8004) và `super-admin-panel` (5176) mà
bản Windows chưa có.

**Tự tắt khi rảnh:** sau `IDLE_MINUTES` phút (mặc định 10) không ai dùng, launcher tự tắt tất cả.
"Đang dùng" nghĩa là có client kết nối tới cổng backend (8000–8004) hoặc Metro (8081/8083) — điện
thoại, trình duyệt, curl — hoặc llm-orchestrator vừa ghi log trong 1 phút (đang có phiên gọi). Kết nối
giữa các service với nhau và websocket HMR của Vite/Next không tính. Một phút trước khi tắt sẽ có
dòng cảnh báo `[idle-watchdog]`.

```bash
IDLE_MINUTES=30 bash run/start-all-mac.sh   # đổi thời gian chờ
IDLE_MINUTES=0 bash run/start-all-mac.sh    # tắt tính năng tự tắt
```

## Khuyến nghị: dùng `run/start-all.ps1`

Sau khi vật lộn với `run/start-all.sh` bị lỗi WSL/Git Bash tuỳ máy (chi tiết bên dưới), kết
luận: **bản `.ps1` mới là cách chạy portable, "pull về máy nào cũng chạy được"** — vì nó dùng
`Start-Process powershell.exe` thuần Windows, không đụng tới `bash`, không phụ thuộc Git cài ở
ổ nào hay PATH hệ thống sắp xếp ra sao. Bản `.sh` phụ thuộc vào thứ tự PATH của từng máy Windows
cụ thể (xem phần "Vì sao `.sh` không portable" bên dưới) nên **không đảm bảo chạy được ngay trên
máy khác** — mỗi máy có thể cần chỉnh khác nhau.

**Chạy (PowerShell, terminal mặc định của VSCode) — đứng ở đâu cũng được, dùng đường dẫn đầy đủ:**

```powershell
powershell -ExecutionPolicy Bypass -File E:\Czen\run\start-all.ps1
```

Hoặc nếu đã đứng sẵn ở gốc repo (`cd E:\Czen`):

```powershell
powershell -ExecutionPolicy Bypass -File run\start-all.ps1
```

Không cần Git Bash, không cần biết Git cài ở đâu, không dính lỗi WSL.

## Yêu cầu trước khi chạy (áp dụng cho cả 2 bản)

- Mỗi service Node cần đã `npm install` (có `node_modules`) — nếu thiếu, script vẫn cố khởi
  động nhưng in cảnh báo `Chua thay node_modules`.
- `llm-orchestrator` (Python) cần đã tạo `.venv` + cài `requirements.txt` tại
  `src/backend/llm-orchestrator/.venv`. Nếu thiếu `.venv/Scripts/python.exe`, script sẽ **bỏ qua**
  service này (không tự tạo venv giúp bạn).

## Nó làm gì
Với mỗi service, script:
1. Kiểm tra thư mục service có tồn tại không — không có thì bỏ qua kèm cảnh báo.
2. Mở 1 cửa sổ console mới chạy lệnh dev tương ứng (PowerShell với bản `.ps1`, Git Bash với
   bản `.sh`).
3. Nghỉ 0.8s giữa các lần mở để tránh dồn CPU/disk khi nhiều `npm`/`node` khởi động cùng lúc.

Danh sách service & lệnh chạy:

| Service | Thư mục | Lệnh |
|---|---|---|
| identity-service | `src/backend/identity-service` | `npm run dev` |
| external-channel-service | `src/backend/external-channel-service` | `npm run dev` |
| call-records-service | `src/backend/call-records-service` | `npm run dev` |
| external-api-service | `src/backend/external-api-service` | `npm run dev` |
| llm-orchestrator | `src/backend/llm-orchestrator` | `.venv/Scripts/python.exe -m app.main dev` |
| admin-panel | `src/frontend/admin-panel` | `npm run dev` |
| customer-web | `src/frontend/customer-web` | `npm run dev` |
| driver-web | `src/frontend/driver-web` | `npm run dev` |
| agents-playground | `src/frontend/agents-playground` | `npm run dev` |
| driver-app | `src/frontend/driver-app` | `npx expo run:android` |
| customer-app | `src/frontend/customer-app` | `npm run web` |

## Dừng lại
Đóng cửa sổ console của service nào là tắt service đó — không có lệnh "stop all" chung.

## Cổng tham khảo
`identity-service:8003` · `external-channel-service:8000` · `call-records-service:8001` · `external-api-service:8002` ·
`admin-panel:5173` · `customer-web:5174` · `driver-web:5175` · `agents-playground:3000` ·
`driver-app(Expo):8081` · `customer-app(Expo):8083`

## `driver-app` cần thiết bị Android

`driver-app` dùng `npx expo run:android` — cần máy ảo/thiết bị Android đã kết nối, nếu không
lệnh sẽ treo/lỗi riêng trong cửa sổ của nó (không ảnh hưởng các service khác).

---

## Vì sao `run/start-all.sh` không portable — chỉ dùng nếu quen Git Bash

Bản `.sh` yêu cầu chạy bằng **Git Bash thật sự** (không phải gõ `bash ...` từ PowerShell/cmd
mặc định), vì lý do sau:

**Gốc rễ vấn đề:** trên nhiều máy Windows, `C:\WINDOWS\system32` (chứa `bash.exe` — launcher
của WSL) đứng **trước** thư mục cài Git trong PATH hệ thống. Nếu gõ `bash run/start-all.sh` từ
PowerShell/cmd, Windows phân giải `bash` sang launcher WSL đó thay vì Git Bash → máy nào không
có distro WSL sẽ báo lỗi `WSL ... execvpe(/bin/bash) failed`. Đây **không phải lỗi trong code**,
mà là do thứ tự PATH — thay đổi tuỳ máy, tuỳ cài Git ở ổ nào, tuỳ có bật WSL hay không. Không
sửa được 1 lần cho mọi máy trong tương lai.

Script đã được vá để tự dò đường dẫn `bash.exe` thật (qua `cygpath`/`$BASH`) khi mở các cửa sổ
con, và dừng sớm với thông báo lỗi rõ ràng nếu không dò được — nhưng vẫn **không giải quyết
được** việc lệnh gốc `bash ...` gõ từ PowerShell bị Windows hiểu nhầm. Nếu vẫn muốn dùng bản
`.sh`:

**Cách 1 — từ PowerShell, gọi thẳng đường dẫn Git Bash (thay path cho đúng máy bạn):**

```powershell
cd E:\Czen
& "D:\Git\Setup\Git\bin\bash.exe" run\start-all.sh
```

⚠️ Đường dẫn `run\start-all.sh` là *tương đối theo thư mục PowerShell đang đứng* — luôn `cd` về
gốc repo trước, hoặc bỏ tiền tố `run\` nếu đã đứng sẵn trong `run/`.

**Cách 2 — mở cửa sổ Git Bash thật** (chuột phải vào thư mục repo → "Git Bash Here", hoặc mở
app "Git Bash" từ Start Menu), rồi chạy:

```bash
bash run/start-all.sh
```

Vì mỗi máy có Git cài ở vị trí khác nhau, **không thể copy nguyên văn lệnh Cách 1 giữa các máy**
— phải tự tìm `bash.exe` (thường ở `<nơi cài Git>\bin\bash.exe`, kiểm tra bằng lệnh PowerShell
`Get-Command git | Select-Object Source` để suy ra thư mục Git rồi thêm `bin\bash.exe`). Đây
chính là lý do bản `.ps1` được khuyến nghị làm mặc định.
