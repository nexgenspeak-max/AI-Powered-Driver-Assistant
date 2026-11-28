# Cài đặt và chạy hệ thống trên macOS

Tài liệu này hướng dẫn dựng lại toàn bộ hệ thống trợ lý giọng nói cho tài xế trên một máy macOS sạch,
từ cài công cụ tới phiên hội thoại đầu tiên. Video "Cài đặt và chạy hệ thống"
(https://youtu.be/asnaeHi93qI, tệp `video/czen_cai_dat_va_chay.mp4`, xem [`video/README.md`](video/README.md))
quay theo đúng thứ tự các mục dưới đây.

Phạm vi: 6 dịch vụ backend, `admin-panel` (điều phối viên), `super-admin-panel` (vận hành) và
`driver-app` (ứng dụng tài xế). `customer-app`, `customer-web`, `driver-web`, `agents-playground` không
thuộc phạm vi luận văn; launcher vẫn chạy chúng nếu không lọc, có thể bỏ qua.

Mọi lệnh chạy từ gốc repo (`AI-Powered-Driver-Assistant/`) trừ khi ghi khác. Chỗ nào chưa kiểm chứng
được trên máy sạch thì ghi rõ "(chưa kiểm chứng)".

---

## 1. Tổng quan dịch vụ và cổng

| Thành phần | Thư mục | Lệnh chạy | Cổng | Kiểm tra sống |
|---|---|---|---|---|
| identity-service | `src/backend/identity-service` | `npm run dev` | 8003 | `GET /health` |
| external-api-service | `src/backend/external-api-service` | `npm run dev` | 8002 (HTTP + WebSocket) | `GET /health` |
| external-channel-service | `src/backend/external-channel-service` | `npm run dev` | 8000 | `GET /health` |
| call-records-service | `src/backend/call-records-service` | `npm run dev` | 8001 | `GET /health` |
| ops-service | `src/backend/ops-service` | `npm run dev` | 8004 | `GET /health` |
| llm-orchestrator (Python) | `src/backend/llm-orchestrator` | `.venv/bin/python -m app.main dev` | 8091 (health của worker, biến `AGENT_HEALTH_PORT`) | `GET http://localhost:8091/` |
| admin-panel | `src/frontend/admin-panel` | `npm run dev` | 5173 (mặc định Vite) | mở trình duyệt |
| super-admin-panel | `src/frontend/super-admin-panel` | `npm run dev` | 5176 | mở trình duyệt |
| driver-app (Expo) | `src/frontend/driver-app` | `npm start` (Metro) | 8081 | ứng dụng trên điện thoại |

Mỗi dịch vụ Node đọc `envs/.env.${ENV}` (mặc định `ENV=local` → `envs/.env.local`). Các dịch vụ
`/api/v1/*` (trừ `/api/v1/auth/*` của identity-service) yêu cầu JWT do identity-service cấp; mọi dịch vụ
xác thực bằng cùng một `JWT_SECRET`.

---

## 2. Yêu cầu trước khi cài

### 2.1. Công cụ

| Công cụ | Phiên bản | Căn cứ |
|---|---|---|
| macOS + Homebrew | macOS 14 trở lên khuyến nghị | — |
| Node.js + npm | 22 LTS (tối thiểu 20.19) | Repo không khai `engines`; Lambda dùng `nodejs20.x` (`infra/*/sam.yaml`); Vite 8 và Expo SDK 54 cần Node ≥ 20.19 |
| Python | 3.11 hoặc 3.12 | `pyproject.toml`: `requires-python = ">=3.11"`; `Dockerfile`: `python:3.11-slim`. Chưa thử 3.13+ (phiên bản mới có thể thiếu wheel của livekit-agents) |
| AWS CLI v2 | bất kỳ v2 | Tạo bảng DynamoDB |
| Git | bất kỳ | — |
| Xcode + CocoaPods | Xcode 16 trở lên (yêu cầu của React Native 0.81 / Expo 54, chưa kiểm chứng trên máy sạch) | Build `driver-app` cho iPhone |
| Android Studio + JDK 17 | (tuỳ chọn) | Build `driver-app` cho Android |
| ngrok | (tuỳ chọn) | Chỉ khi cần Twilio gọi webhook về máy (trạng thái cuộc gọi, SMS) |
| Redis | (tuỳ chọn) | `REDIS_URL` trống → external-api-service dùng cache trong bộ nhớ |

```bash
brew install node@22 python@3.12 awscli git
brew install cocoapods            # nếu build iOS
brew install ngrok                # tuỳ chọn
node -v && python3.12 --version && aws --version
```

### 2.2. Tài khoản dịch vụ ngoài

| Dịch vụ | Dùng cho | Thông tin cần |
|---|---|---|
| AWS (tài khoản dev, vùng `ap-southeast-1`) | DynamoDB | Một AWS profile có quyền DynamoDB (`aws configure --profile <tên>`) |
| LiveKit Cloud | Phòng âm thanh thời gian thực, SIP | `LIVEKIT_URL` (wss://…), API key, API secret; một outbound SIP trunk (`SIP_TRUNK_ID`) |
| Twilio | SIP trunk tới số điện thoại, SMS | Account SID, Auth Token, số Twilio; tài khoản trial chỉ gọi/nhắn được số đã xác minh |
| OpenAI (hoặc nhà cung cấp tương thích OpenAI) | LLM, embedding cho chỉ mục FAQ, chấm báo cáo ngày | API key |
| Google Cloud | STT `chirp_3`, TTS dự phòng | Service account JSON (đặt ở `envs/credentials.json`) |
| ElevenLabs | TTS chính | API key |
| Goong (hoặc Google Maps) | Định tuyến, bản đồ | Goong API key (backend) và Maptiles key (frontend) |

Luận văn không công bố khoá nào. Không đưa giá trị khoá vào tài liệu, ảnh chụp hay video.

---

## 3. Lấy mã nguồn

```bash
mkdir -p ~/Code && cd ~/Code
git clone https://github.com/nexgenspeak-max/AI-Powered-Driver-Assistant.git
cd AI-Powered-Driver-Assistant
```

(URL lấy từ `git remote -v` của repo; nếu repo riêng tư, người chấm cần được cấp quyền.)

---

## 4. Cài phụ thuộc

### 4.1. Dịch vụ Node (5 dịch vụ)

```bash
for s in identity-service external-api-service external-channel-service call-records-service ops-service; do
  (cd src/backend/$s && npm install)
done
```

### 4.2. llm-orchestrator (Python)

```bash
cd src/backend/llm-orchestrator
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m app.main download-files   # tải mô hình Silero VAD + turn detector (~50 MB), một lần
cd -
```

Cách thay thế bằng [uv](https://docs.astral.sh/uv/) (dùng `uv.lock` có sẵn, cài nhanh hơn; máy quay
video 3 dùng cách này). Venv tạo bằng uv không có `pip`, nên kiểm tra gói bằng `uv pip show`:

```bash
cd src/backend/llm-orchestrator
uv venv --python 3.12 .venv && uv pip install -r requirements.txt
uv pip show livekit-agents | head -2
.venv/bin/python -m app.main download-files
cd -
```

Launcher `run/start-all-mac.sh` tìm đúng `src/backend/llm-orchestrator/.venv/bin/python`; thiếu `.venv`
thì worker bị bỏ qua.

### 4.3. Frontend

```bash
(cd src/frontend/admin-panel && npm install)
(cd src/frontend/super-admin-panel && npm install)
(cd src/frontend/driver-app && npm install)      # chạy postinstall: patch-package
```

---

## 5. Tệp môi trường

Các tệp `.env*` (trừ `.env.example`) và `envs/credentials.json` bị `.gitignore` chặn: chúng chỉ tồn tại
trên máy, phải tự tạo, **không commit, không chiếu lên màn hình khi quay**. Tạo từ tệp mẫu:

```bash
for s in identity-service external-api-service external-channel-service call-records-service ops-service llm-orchestrator; do
  cp -n src/backend/$s/envs/.env.example src/backend/$s/envs/.env.local
done
cp -n src/backend/llm-orchestrator/envs/config.example.toml src/backend/llm-orchestrator/envs/config.local.toml
cp -n src/frontend/admin-panel/envs/.env.example src/frontend/admin-panel/.env.local   # admin-panel đọc .env.local ở gốc thư mục
cp -n src/frontend/super-admin-panel/envs/.env.example src/frontend/super-admin-panel/envs/.env   # vite envDir = envs
cp -n src/frontend/driver-app/envs/.env.example src/frontend/driver-app/envs/.env              # app.config.js đọc envs/.env
```

Sau đó điền các biến dưới đây (chỉ liệt kê tên; giá trị mẫu không bí mật lấy từ `.env.example`).

### 5.1. Biến dùng chung

- `JWT_SECRET` phải **giống hệt nhau** ở identity-service, external-api-service, external-channel-service,
  call-records-service, ops-service và llm-orchestrator. Để trống ở môi trường `local` thì mọi dịch vụ
  cùng dùng mặc định `dev-secret-change-me` (vẫn khớp nhau), nhưng nên đặt một giá trị riêng.
- `AWS_REGION=ap-southeast-1`. Thông tin AWS lấy từ chuỗi credential mặc định của AWS SDK: đặt
  `AWS_PROFILE=<profile>` trong từng `.env.local` hoặc `export AWS_PROFILE=<profile>` trước khi chạy.
- `LOG_DIR`, `SERVICE_NAME`: ghi log ra tệp để Super Admin xem log trực tiếp (mẫu: `LOG_DIR=../../../logs`).

### 5.2. Theo từng dịch vụ

| Tệp | Bắt buộc | Tuỳ chọn |
|---|---|---|
| `identity-service/envs/.env.local` | `ENV=local`, `PORT=8003`, `JWT_SECRET`, `DYNAMODB_TABLE=local-driver-assistant-accounts`, `DYNAMODB_SETTINGS_TABLE=local-driver-assistant-driver-settings`, `AWS_REGION` | `JWT_ACCESS_EXPIRES_IN` (15m), `JWT_REFRESH_EXPIRES_IN` (30d), `LOG_DIR`, `SERVICE_NAME` |
| `external-api-service/envs/.env.local` | `ENV`, `PORT=8002`, `DYNAMODB_TABLE=local-driver-assistant-trips`, `JWT_SECRET`, `IDENTITY_SERVICE_URL=http://localhost:8003`, `CALL_RECORDS_SERVICE_URL=http://localhost:8001`, `EXTERNAL_CHANNEL_SERVICE_URL=http://localhost:8000`, `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `LIVEKIT_AGENT_NAME`, `SIP_TRUNK_ID`, `MAPS_PROVIDER` (`goong`/`google`), `MAPS_API_KEY` | `REDIS_URL`, `CACHE_TTL_SECONDS`, `DEFAULT_DRIVER_PHONE`, `TWILIO_VERIFIED_TO`, `CALL_FORCE_VERIFIED_TO`, `SMS_SENDER_LABEL`, `ARRIVAL_RADIUS_METERS` (mặc định 200), `PROXIMITY_ALERT_METERS` (1000), `NEXT_STOP_ANNOUNCE_METERS` (200), `ENABLE_PROXIMITY_ASK`, `ENABLE_NEXT_STOP_NUDGE`; nhóm `ZALO_*` ngoài phạm vi luận văn, để trống |
| `external-channel-service/envs/.env.local` | `ENV`, `PORT=8000`, `JWT_SECRET`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` | `TWILIO_SMS_FROM` (Sender ID chữ, cần cho nhà mạng Việt Nam), `BASE_URL` (URL ngrok cho webhook), `EVENTS_TABLE` (trống → ghi `data/twilio_events.jsonl`) |
| `call-records-service/envs/.env.local` | `ENV`, `PORT=8001`, `JWT_SECRET`, `DYNAMODB_TABLE=local-driver-assistant-call-records`, `AWS_REGION` | `LOG_DIR`, `SERVICE_NAME` |
| `ops-service/envs/.env.local` | `ENV`, `PORT=8004`, `JWT_SECRET` | `IDENTITY_HEALTH_URL`, `EXTERNAL_API_HEALTH_URL`, `EXTERNAL_CHANNEL_HEALTH_URL`, `CALL_RECORDS_HEALTH_URL`, `OPS_HEALTH_URL` (mặc định đều là `http://localhost:<cổng>/health`), `CALL_RECORDS_SERVICE_URL`, `LLM_ORCHESTRATOR_ROOT`, `LLM_ORCHESTRATOR_LOG_DIR`, `LOG_FRESHNESS_MS`, `REPORTS_TABLE` (trống → `data/reports/*.json`), `OPENAI_API_KEY` + `REPORT_JUDGE_MODEL` + `REPORT_JUDGE_SAMPLE` (chấm "tỷ lệ trả lời đúng"), `REPORT_SCHEDULER` (`off` để tắt lịch 00:15) |
| `llm-orchestrator/envs/.env.local` (bí mật) | `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `JWT_SECRET`, khoá của nhà cung cấp đã chọn: `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`, `GOOGLE_API_KEY` | `ANTHROPIC_API_KEY`, `KIMI_API_KEY`, `DEEPGRAM_API_KEY`, `CARTESIA_API_KEY`, `GOOGLE_CREDENTIALS_JSON` (thay cho tệp), `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` |
| `llm-orchestrator/envs/config.local.toml` (không bí mật) | `livekit_url`, `agent_name`, `stt_provider`, `llm_provider`, `tts_provider`, `trip_service_url = "http://localhost:8002"`, `call_logger_url = "http://localhost:8001"` | `stt_model`, `google_stt_model` (`chirp_3`), `stt_language` (`vi-VN`), `llm_model`, `*_fallback`, `google_credentials_file = "./envs/credentials.json"`, `google_tts_voice`, `elevenlabs_voice_id`, `elevenlabs_model`, `faq_*`, `silence_*` |
| `admin-panel/.env.local` | — (mặc định trỏ `localhost`) | `VITE_TRIP_SERVICE_URL=http://localhost:8002`, `VITE_CALL_LOGGER_URL=http://localhost:8001`, `VITE_AUTH_SERVICE_URL=http://localhost:8003/api/v1`, `VITE_GOONG_MAPS_KEY` (thiếu thì trang "Bản đồ trực tiếp" không hiện bản đồ) |
| `super-admin-panel/envs/.env` | — | `VITE_AUTH_SERVICE_URL=http://localhost:8003/api/v1`, `VITE_OPS_SERVICE_URL=http://localhost:8004` |
| `driver-app/envs/.env` | `EXPO_PUBLIC_TRIP_SERVICE_URL=http://<IP-LAN>:8002/api/v1`, `EXPO_PUBLIC_AUTH_SERVICE_URL=http://<IP-LAN>:8003/api/v1` | `EXPO_PUBLIC_GOONG_MAPS_KEY`, `EXPO_PUBLIC_TRIP_SERVICE_WS_URL` (mặc định suy ra từ URL REST) |

Lưu ý:

- **`LIVEKIT_AGENT_NAME` (external-api-service) phải trùng `agent_name` (llm-orchestrator).** Hai tệp mẫu
  đang khác nhau (`driver-assistant-local` và `driver-assistant`); nếu không sửa cho trùng, worker không
  nhận được phiên.
- Điện thoại thật không hiểu `localhost`: dùng IP LAN của máy Mac (`ipconfig getifaddr en0`); điện thoại
  và máy phải cùng mạng Wi-Fi. Android emulator dùng `10.0.2.2`.
- Nhà cung cấp mặc định trong `config.example.toml` là STT `openai`, LLM `openai`, TTS `elevenlabs`. Cấu
  hình dùng trong luận văn là STT `google` (`chirp_3`, cần `envs/credentials.json`), LLM `openai`, TTS
  `elevenlabs` với `tts_fallback = "google"` (xem `docs/thesis/supplement/cau_hinh_va_tai_lap.md`).
- Tên biến cũ vẫn được chấp nhận: `AUTH_SERVICE_URL`, `TRIP_SERVICE_URL`, `CALL_LOGGER_URL`,
  `CALL_CENTER_URL`.

---

## 6. Cơ sở dữ liệu (DynamoDB)

Mã nguồn tạo `DynamoDBClient({ region })`, không có cấu hình endpoint riêng, nên khi chạy cục bộ các
dịch vụ dùng **DynamoDB thật trên tài khoản AWS dev** (vùng `ap-southeast-1`), với các bảng có tiền tố
`local-`. DynamoDB Local chưa được cấu hình và chưa kiểm chứng.

```bash
export AWS_PROFILE=<profile> AWS_REGION=ap-southeast-1
aws sts get-caller-identity      # kiểm tra credential
```

### 6.1. Bảng bắt buộc

```bash
# identity-service: tài khoản
aws dynamodb create-table --table-name local-driver-assistant-accounts \
  --attribute-definitions AttributeName=id,AttributeType=S AttributeName=phone,AttributeType=S \
    AttributeName=email,AttributeType=S AttributeName=role,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH --billing-mode PAY_PER_REQUEST \
  --global-secondary-indexes '[
    {"IndexName":"phone-index","KeySchema":[{"AttributeName":"phone","KeyType":"HASH"}],"Projection":{"ProjectionType":"ALL"}},
    {"IndexName":"email-index","KeySchema":[{"AttributeName":"email","KeyType":"HASH"}],"Projection":{"ProjectionType":"ALL"}},
    {"IndexName":"role-index","KeySchema":[{"AttributeName":"role","KeyType":"HASH"}],"Projection":{"ProjectionType":"ALL"}}]'

# identity-service: cài đặt tài xế
aws dynamodb create-table --table-name local-driver-assistant-driver-settings \
  --attribute-definitions AttributeName=id_account,AttributeType=S \
  --key-schema AttributeName=id_account,KeyType=HASH --billing-mode PAY_PER_REQUEST

# external-api-service: chuyến đi (GSI giống infra/external-api-service/sam.yaml)
aws dynamodb create-table --table-name local-driver-assistant-trips \
  --attribute-definitions AttributeName=trip_id,AttributeType=S AttributeName=status,AttributeType=S \
    AttributeName=driver_phone,AttributeType=S AttributeName=customer_phone,AttributeType=S \
    AttributeName=id_account,AttributeType=S AttributeName=created_at,AttributeType=S \
  --key-schema AttributeName=trip_id,KeyType=HASH --billing-mode PAY_PER_REQUEST \
  --global-secondary-indexes '[
    {"IndexName":"status-created_at-index","KeySchema":[{"AttributeName":"status","KeyType":"HASH"},{"AttributeName":"created_at","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}},
    {"IndexName":"driver_phone-created_at-index","KeySchema":[{"AttributeName":"driver_phone","KeyType":"HASH"},{"AttributeName":"created_at","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}},
    {"IndexName":"customer_phone-created_at-index","KeySchema":[{"AttributeName":"customer_phone","KeyType":"HASH"},{"AttributeName":"created_at","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}},
    {"IndexName":"id_account-created_at-index","KeySchema":[{"AttributeName":"id_account","KeyType":"HASH"},{"AttributeName":"created_at","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}}]'

# call-records-service: nhật ký cuộc gọi
aws dynamodb create-table --table-name local-driver-assistant-call-records \
  --attribute-definitions AttributeName=call_id,AttributeType=S AttributeName=caller,AttributeType=S \
    AttributeName=started_at,AttributeType=S \
  --key-schema AttributeName=call_id,KeyType=HASH --billing-mode PAY_PER_REQUEST \
  --global-secondary-indexes '[{"IndexName":"caller-started_at-index","KeySchema":[{"AttributeName":"caller","KeyType":"HASH"},{"AttributeName":"started_at","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}}]'
```

README của external-api-service chỉ tạo hai GSI cho bảng `trips`; mã nguồn còn truy vấn
`id_account-created_at-index`, nên lệnh trên tạo đủ bốn GSI như template triển khai.

### 6.2. Chỉ mục báo cáo ngày và bảng tuỳ chọn

```bash
bash infra/local/ensure-local-tables.sh                  # thêm GSI record_date-started_at-index cho call-records
bash infra/local/ensure-local-tables.sh --with-optional  # thêm local-driver-assistant-channel-events và local-driver-assistant-ops-daily-reports
```

Script dùng `AWS_PROFILE`/`AWS_REGION` đang export. Bảng tuỳ chọn chỉ được dùng khi đặt
`EVENTS_TABLE=local-driver-assistant-channel-events` (external-channel-service) và
`REPORTS_TABLE=local-driver-assistant-ops-daily-reports` (ops-service); để trống thì hai dịch vụ ghi tệp
cục bộ.

### 6.3. Kiểm tra

```bash
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'local-driver-assistant')]"
aws dynamodb describe-table --table-name local-driver-assistant-trips --query "Table.[TableStatus,GlobalSecondaryIndexes[].IndexName]"
```

Trên AWS Console: DynamoDB → Tables → lọc `local-driver-assistant` → mở bảng → "Explore table items".

---

## 7. Tạo tài khoản thử

Chạy identity-service trước (`cd src/backend/identity-service && npm run dev`).

1. **Super Admin** (không có API đăng ký cho vai trò này; mật khẩu ≥ 10 ký tự):

   ```bash
   cd src/backend/identity-service
   SUPER_ADMIN_EMAIL=ops@example.com SUPER_ADMIN_PASSWORD='<mật-khẩu>' SUPER_ADMIN_NAME='Ops' \
     npm run create-super-admin
   ```

2. **Điều phối viên (admin)**: chỉ Super Admin tạo được. Đăng nhập `super-admin-panel` → trang
   "Điều phối viên" → tạo tài khoản; hoặc bằng API:

   ```bash
   SA=$(curl -s -X POST http://localhost:8003/api/v1/auth/login -H 'Content-Type: application/json' \
     -d '{"role":"super_admin","email":"ops@example.com","password":"<mật-khẩu>"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
   curl -X POST http://localhost:8003/api/v1/auth/register -H "Authorization: Bearer $SA" -H 'Content-Type: application/json' \
     -d '{"role":"admin","name":"Dispatcher","email":"dispatch@example.com","password":"<mật-khẩu>"}'
   ```

3. **Tài xế**: đăng ký ngay trong `driver-app` (màn hình đăng nhập/đăng ký), hoặc:

   ```bash
   curl -X POST http://localhost:8003/api/v1/auth/register -H 'Content-Type: application/json' -d '{
     "role":"driver","name":"Tài xế thử","phone":"+849xxxxxxxx","email":"driver@example.com",
     "password":"<mật-khẩu>","vehicle_type":"Xe máy","vehicle_plate":"59-X1 123.45","vehicle_name":"Honda Wave"}'
   ```

   Với Twilio trial, số tài xế (nhận cuộc gọi mời chuyến) và số khách phải nằm trong "Verified Caller IDs".

4. `npm run backfill-settings` (identity-service) tạo dòng `driver-settings` cho tài khoản cũ chưa có (chỉ
   cần khi dùng lại dữ liệu cũ).

---

## 8. Chỉ mục FAQ (RAG)

Chỉ mục `data/faq_index/{vi,en}` không nằm trong git; dựng một lần (cần `OPENAI_API_KEY`, mô hình
embedding `text-embedding-3-small`):

```bash
cd src/backend/llm-orchestrator
ENV=local .venv/bin/python scripts/build_faq_index.py            # vi + en
ENV=local .venv/bin/python scripts/build_faq_index.py --rebuild  # dựng lại sau khi sửa requirements/knowledge/
```

Thiếu chỉ mục thì công cụ `answer_app_faq` không tra được tài liệu hướng dẫn (hành vi dự phòng cụ thể
chưa kiểm chứng).

---

## 9. LiveKit SIP (một lần)

Mời chuyến bằng cuộc gọi điện thoại và gọi khách cần một outbound SIP trunk trên LiveKit nối tới Twilio
Elastic SIP Trunk; ghi ID trunk vào `SIP_TRUNK_ID`. `scripts/setup_sip.py` tạo inbound trunk và dispatch
rule (cho cuộc gọi đến số Twilio):

```bash
cd src/backend/llm-orchestrator && .venv/bin/python scripts/setup_sip.py
```

Cách tạo outbound trunk không có script trong repo (tạo trên LiveKit Cloud Console → Telephony → SIP
trunks); chưa kiểm chứng lại trên tài khoản mới.

---

## 10. Chạy từng dịch vụ

Mỗi lệnh một cửa sổ terminal, theo thứ tự phụ thuộc:

```bash
cd src/backend/identity-service        && npm run dev    # :8003
cd src/backend/call-records-service    && npm run dev    # :8001
cd src/backend/external-channel-service && npm run dev   # :8000
cd src/backend/external-api-service    && npm run dev    # :8002
cd src/backend/ops-service             && npm run dev    # :8004
cd src/backend/llm-orchestrator        && .venv/bin/python -m app.main dev   # worker LiveKit, health :8091
cd src/frontend/admin-panel            && npm run dev    # http://localhost:5173
cd src/frontend/super-admin-panel      && npm run dev    # http://localhost:5176
```

Dấu hiệu sẵn sàng: dịch vụ Node in dòng log `listening` kèm `port`; worker in
`registered worker {"agent_name": "...", "id": "AW_..."}`.

Twilio webhook (tuỳ chọn): `ngrok http 8000`, chép URL https vào `BASE_URL` của external-channel-service
rồi khởi động lại dịch vụ đó.

## 11. Chạy tất cả bằng launcher

```bash
bash run/start-all-mac.sh --list   # danh sách dịch vụ, cổng, lệnh
# Chỉ các thành phần thuộc luận văn:
bash run/start-all-mac.sh identity-service external-channel-service call-records-service \
  external-api-service ops-service llm-orchestrator admin-panel super-admin-panel
```

- Không truyền tên → chạy 6 backend + 5 web frontend (gồm cả `customer-web`, `driver-web`,
  `agents-playground` ngoài phạm vi). `driver-app` chỉ chạy khi gọi tên (`bash run/start-all-mac.sh driver-app`).
- Log gộp một terminal, mỗi dòng có tiền tố `[tên-dịch-vụ]`. **Ctrl+C tắt tất cả.**
- Dịch vụ bị bỏ qua kèm `[WARN]` nếu chưa `npm install`, thiếu `.venv`, hoặc cổng đang bận.
- Tự tắt sau `IDLE_MINUTES` phút không dùng (mặc định 10). Khi quay video nên tắt: `IDLE_MINUTES=0 bash run/start-all-mac.sh ...`.

---

## 12. Kiểm tra sức khoẻ

```bash
for p in 8003 8002 8000 8001 8004; do printf "%s " $p; curl -s http://localhost:$p/health; echo; done
# mỗi dòng: {"status":"ok"}
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8091/   # worker LiveKit: 200 (nội dung phản hồi chưa kiểm chứng)
```

Kiểm tra JWT xuyên dịch vụ (đăng nhập tài xế rồi gọi external-api-service):

```bash
TOKEN=$(curl -s -X POST http://localhost:8003/api/v1/auth/login -H 'Content-Type: application/json' \
  -d '{"role":"driver","phone":"+849xxxxxxxx","password":"<mật-khẩu>"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -s http://localhost:8002/api/v1/trips -H "Authorization: Bearer $TOKEN"   # 200 + mảng JSON; 401 = JWT_SECRET lệch
```

Trạng thái tổng hợp do ops-service thu thập (cần token Super Admin `$SA` ở mục 7):

```bash
curl -s http://localhost:8004/api/v1/status -H "Authorization: Bearer $SA"
# {"services":[ identity-service, external-api-service, external-channel-service, call-records-service, ops-service, llm-orchestrator ]}
```

---

## 13. Màn hình web khi hệ thống khởi động

**super-admin-panel** — http://localhost:5176, đăng nhập bằng tài khoản Super Admin. Trang "Tổng quan"
(`/`) hiển thị sức khoẻ 6 thành phần: identity-service, external-api-service, external-channel-service,
call-records-service, ops-service và llm-orchestrator. Khi tất cả chạy: mỗi dòng "Hoạt động" kèm độ
trễ (ms), ô "Dịch vụ chạy" = 6/6, cùng số ngôn ngữ (locale), số công cụ, số tệp prompt và dung lượng
đĩa/log. llm-orchestrator được coi là sống nếu cổng 8091 trả lời hoặc log của worker còn mới (30 giây).
Các trang khác: "STT, LLM, TTS", "Công cụ", "Prompt", "Logs" (log trực tiếp), "Hội thoại & Prompt", "Cuộc gọi",
"Báo cáo ngày", "Điều phối viên".

**admin-panel** — http://localhost:5173, đăng nhập bằng tài khoản điều phối viên. Menu: "Bảng chuyến",
"Bản đồ trực tiếp", "Tạo chuyến", "Tài xế", "Khách hàng", "Nhật ký cuộc gọi". Bảng chuyến tự làm mới
mỗi 5 giây.

---

## 14. Chạy driver-app (Expo)

`driver-app` dùng mô-đun native (LiveKit WebRTC, MapLibre, Skia, foreground service) nên **không chạy
được trong Expo Go**; cần bản development build.

```bash
cd src/frontend/driver-app
# iPhone thật (cáp hoặc cùng Wi-Fi, đã bật Developer Mode, Xcode đăng nhập Apple ID để ký):
npx expo run:ios --device
# hoặc script có sẵn: npm run ios:device -- <UDID>   (mặc định trong script là UDID máy của tác giả)
# iOS Simulator:  npm run ios
# Android (máy thật bật USB debugging, hoặc emulator): npm run android
# Lần sau, khi app đã cài, chỉ cần Metro:
npm start            # prestart giải phóng cổng 8081 rồi chạy expo start
```

Trước khi build, đặt `EXPO_PUBLIC_*_URL` trong `envs/.env` thành IP LAN (mục 5.2). Cấp quyền micro,
vị trí và thông báo khi app hỏi. Màn hình đầu tiên: đăng nhập/đăng ký tài xế; sau khi đăng nhập là
bảng điều khiển (bản đồ, trạng thái nhận chuyến, nút trợ lý giọng nói), các tab thu nhập, hồ sơ, cài
đặt trợ lý.

---

## 15. Kiểm thử khói phiên giọng nói đầu tiên

1. Backend + worker đang chạy; Super Admin "Tổng quan" 6/6 "Hoạt động".
2. Trên điện thoại: đăng nhập tài xế → bật nhận chuyến → mở trợ lý. App gọi `POST /api/v1/voice/token`
   (external-api-service), vào phòng LiveKit; worker in `received job request` và chào trước.
3. Hỏi: "Hôm nay tôi kiếm được bao nhiêu?" → trợ lý trả lời bằng giọng nói (công cụ
   `get_today_earnings`).
4. Kết thúc phiên → kiểm tra bản ghi: admin-panel "Nhật ký cuộc gọi" hoặc super-admin "Cuộc gọi" có
   phiên mới kèm tóm tắt; log chi tiết ở `src/backend/llm-orchestrator/logs/`.

## 16. Dừng hệ thống

- Launcher: **Ctrl+C** trong terminal của `start-all-mac.sh` (tắt toàn bộ cây tiến trình).
- Chạy riêng lẻ: Ctrl+C từng terminal. Kiểm tra cổng còn bận:
  `lsof -nP -iTCP -sTCP:LISTEN | grep -E ':(800[0-4]|8081|8091|517[36])'`.
- Bảng DynamoDB `PAY_PER_REQUEST` không tốn phí khi không có truy vấn; xoá nếu không dùng nữa:
  `aws dynamodb delete-table --table-name <tên>`.

---

## 17. Xử lý sự cố thường gặp

| Triệu chứng | Nguyên nhân / cách xử lý |
|---|---|
| `[WARN] [x] Bo qua - chua 'npm install'` | Chạy `npm install` trong thư mục dịch vụ. |
| `[WARN] [llm-orchestrator] Bo qua - chua co .venv` | Tạo `.venv` theo mục 4.2 (đúng đường dẫn `.venv/bin/python`). |
| `[WARN] [x] Bo qua - cong N dang duoc dung` | Tiến trình cũ còn giữ cổng: `lsof -nP -iTCP:N -sTCP:LISTEN` rồi `kill <PID>`. |
| Launcher tự tắt, có dòng `[idle-watchdog]` | Hết `IDLE_MINUTES`; chạy lại với `IDLE_MINUTES=0`. |
| `401 Invalid or expired token` giữa các dịch vụ | `JWT_SECRET` không giống nhau ở mọi tệp `.env.local`; access token chỉ sống 15 phút. |
| `ResourceNotFoundException` / `Requested resource not found` | Thiếu bảng hoặc GSI, sai vùng, hoặc sai `AWS_PROFILE`; xem mục 6. |
| `CredentialsProviderError` / `ExpiredToken` | Chưa `aws configure`/`aws sso login` hoặc profile chưa export. |
| `JWT_SECRET is required when ENV is not local` | `ENV` khác `local` mà thiếu `JWT_SECRET`. |
| Worker chạy nhưng app mở trợ lý không có ai trả lời | `LIVEKIT_AGENT_NAME` ≠ `agent_name`, hoặc `livekit_url`/khoá LiveKit sai giữa hai bên. |
| Lần chạy đầu worker lỗi thiếu mô hình | Chưa chạy `python -m app.main download-files`. |
| Không nhận dạng tiếng nói (STT google) | Thiếu/sai `envs/credentials.json` hoặc chưa bật Speech-to-Text API trên Google Cloud. |
| `LIVEKIT_API_KEY must be set to dispatch calls` | Thiếu khoá LiveKit ở external-api-service. |
| Gọi/nhắn khách thất bại trên Twilio trial | Số đích chưa xác minh; đặt `TWILIO_VERIFIED_TO` và `CALL_FORCE_VERIFIED_TO=true`, hoặc nâng cấp tài khoản. SMS về Việt Nam cần `TWILIO_SMS_FROM` (Sender ID đã đăng ký). |
| Trạng thái cuộc gọi/SMS không cập nhật | Twilio không gọi được webhook: chạy ngrok, cập nhật `BASE_URL`, khởi động lại external-channel-service. |
| "Đã đến điểm đón" bị từ chối | Quy tắc 200 m: GPS báo về phải cách điểm đón/trả ≤ `ARRIVAL_RADIUS_METERS` (200 m). |
| App trên điện thoại báo lỗi mạng | `EXPO_PUBLIC_*` vẫn là `localhost`; dùng IP LAN, cùng Wi-Fi, build/khởi động lại Metro sau khi đổi `.env`. |
| `Metro`/cổng 8081 bận | `npm start` đã tự `kill-port 8081`; nếu vẫn lỗi, tắt tiến trình Expo cũ. |
| admin-panel không hiện bản đồ | Thiếu `VITE_GOONG_MAPS_KEY` trong `admin-panel/.env.local`. |
| Super Admin "Báo cáo ngày" trống | Báo cáo tự tạo lúc 00:15 (giờ Việt Nam) cho ngày trước; bấm "Tạo lại báo cáo" để dựng từ bản ghi cuộc gọi (hôm nay cũng được). |
| Trợ lý không trả lời câu hỏi hướng dẫn | Chưa dựng chỉ mục FAQ (mục 8). |
