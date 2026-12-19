#!/usr/bin/env bash
# One command to bring the whole demo up for the thesis defense (macOS).
#
#   bash run/demo.sh            # check -> start everything -> wait healthy -> open simulator + panels
#   bash run/demo.sh check      # only the pre-flight checks (nothing is started)
#   bash run/demo.sh status     # health of every service
#   bash run/demo.sh logs       # follow the combined log
#   bash run/demo.sh reset      # close leftover open trips of the demo driver (done automatically on start)
#   bash run/demo.sh cancel     # the customer cancels the accepted demo trip; Czen tells the driver
#   bash run/demo.sh trip       # dispatcher creates the demo trip (customer = DEMO_CUSTOMER_PHONE from run/demo.local.env)
#   bash run/demo.sh gps <place>  # move the simulator: pickup | dropoff | far | "lat,lon"
#   bash run/demo.sh auto [--step] [--no-call]  # play the six demo steps by itself; presenter only answers the phone
#   bash run/demo.sh stop       # stop everything
#
# Options (environment):
#   DEMO_PHONE=1      point the app at this Mac's LAN IP (real iPhone on the same Wi-Fi)
#                     default: 127.0.0.1, which keeps the simulator working even if Wi-Fi changes
#   DEMO_SIM=<udid>   simulator to use (default: the one that already has the app installed)
#   DEMO_NO_OPEN=1    do not open the simulator or browser tabs
#   AWS_PROFILE       default david
#
# Compatible with the bash 3.2 that ships with macOS.

set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE="$REPO/logs/demo"
LOG="$STATE/launcher.log"
PIDFILE="$STATE/launcher.pid"
APP_ENV="$REPO/src/frontend/driver-app/.env"
APP_BUILD="$REPO/src/frontend/driver-app/ios/build/Build/Products/Debug-iphonesimulator/driverapp.app"
BUNDLE_ID="com.david.thesis.driverapp"
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
export AWS_PROFILE="${AWS_PROFILE:-david}"
export AWS_REGION="${AWS_REGION:-ap-southeast-1}"
# Personal settings (customer phone for the live call) stay out of git.
if [ -f "$REPO/run/demo.local.env" ]; then set -a; . "$REPO/run/demo.local.env"; set +a; fi

SERVICES="identity-service external-channel-service call-records-service external-api-service ops-service llm-orchestrator admin-panel super-admin-panel driver-app"
# name|url that must answer
HEALTH="identity-service|http://127.0.0.1:8003/health
external-api-service|http://127.0.0.1:8002/health
external-channel-service|http://127.0.0.1:8000/health
call-records-service|http://127.0.0.1:8001/health
ops-service|http://127.0.0.1:8004/health
llm-orchestrator|http://127.0.0.1:8091/
admin-panel|http://localhost:5173/
super-admin-panel|http://localhost:5176/
driver-app (Metro)|http://127.0.0.1:8081/status"
PORTS="8000 8001 8002 8003 8004 8091 5173 5176 8081"

# Same points as run/demo-trip.mjs: Ben Thanh market -> Notre-Dame Cathedral (District 1).
GPS_PICKUP="10.7725,106.6980"
GPS_DROPOFF="10.7798,106.6990"
GPS_FAR="10.7880,106.6850"   # about 2 km away: "da don khach" is refused by the 200 m rule

if [ -t 1 ]; then G=$'\033[32m'; R=$'\033[31m'; Y=$'\033[33m'; B=$'\033[1m'; N=$'\033[0m'; else G= R= Y= B= N=; fi
ok()   { printf '  %s✔%s %s\n' "$G" "$N" "$*"; }
bad()  { printf '  %s✘%s %s\n' "$R" "$N" "$*"; FAILS=$((FAILS + 1)); }
warn() { printf '  %s!%s %s\n' "$Y" "$N" "$*"; }
step() { printf '\n%s%s%s\n' "$B" "$*" "$N"; }
FAILS=0

http_ok() { curl -s -o /dev/null -m 3 -w '%{http_code}' "$1" 2>/dev/null | grep -qE '^[23]'; }

# ---------------------------------------------------------------- checks
preflight() {
    step "1/5 Kiểm tra công cụ và mã nguồn"
    command -v node >/dev/null && ok "node $(node -v)" || bad "Thiếu node (brew install node@22)"
    command -v aws >/dev/null && ok "aws CLI" || bad "Thiếu aws CLI (brew install awscli)"
    [ -d "$DEVELOPER_DIR" ] && ok "Xcode" || bad "Không thấy Xcode tại $DEVELOPER_DIR"
    [ -x "$REPO/src/backend/llm-orchestrator/.venv/bin/python" ] && ok "llm-orchestrator .venv" \
        || bad "Thiếu .venv của llm-orchestrator (cd src/backend/llm-orchestrator && uv venv --python 3.12 .venv && uv pip install -e .)"
    local s
    for s in identity-service external-channel-service call-records-service external-api-service ops-service; do
        ensure_node_modules "src/backend/$s"
    done
    for s in admin-panel super-admin-panel driver-app; do ensure_node_modules "src/frontend/$s"; done
    [ -d "$APP_BUILD" ] && ok "Bản dựng driver-app cho Simulator" \
        || bad "Thiếu bản dựng Simulator (cd src/frontend/driver-app && npm run ios:sim:build)"

    step "2/5 Kiểm tra file cấu hình (không in giá trị khoá)"
    local f
    for f in src/backend/identity-service/envs/.env.local src/backend/external-api-service/envs/.env.local \
             src/backend/external-channel-service/envs/.env.local src/backend/call-records-service/envs/.env.local \
             src/backend/ops-service/envs/.env.local src/backend/llm-orchestrator/envs/.env.local \
             src/backend/llm-orchestrator/envs/config.local.toml src/backend/llm-orchestrator/envs/credentials.json \
             src/frontend/admin-panel/.env.local src/frontend/driver-app/.env; do
        [ -s "$REPO/$f" ] && ok "$f" || bad "Thiếu $f (chép từ AVDA-migration-bundle/secrets bằng copy_secrets.sh)"
    done
    local k
    for k in LIVEKIT_API_KEY OPENAI_API_KEY ELEVENLABS_API_KEY; do
        grep -qE "^$k=.+" "$REPO/src/backend/llm-orchestrator/envs/.env.local" 2>/dev/null \
            && ok "$k có giá trị" || bad "$k trống trong llm-orchestrator/envs/.env.local"
    done

    step "3/5 Kiểm tra mạng và tài khoản đám mây"
    if curl -s -o /dev/null -m 5 https://www.google.com; then ok "Có Internet"; else bad "Không có Internet: hệ thống cần mạng (LiveKit, OpenAI, DynamoDB). Bật 4G hotspot"; fi
    if aws sts get-caller-identity >/dev/null 2>&1; then ok "AWS credential (profile $AWS_PROFILE)"; else bad "AWS credential lỗi: aws configure --profile $AWS_PROFILE"; fi
    if aws dynamodb describe-table --table-name local-driver-assistant-trips >/dev/null 2>&1; then
        ok "DynamoDB bảng local-driver-assistant-trips"
    else bad "Không đọc được bảng DynamoDB local-driver-assistant-trips"; fi
    local code
    code=$(curl -s -o /dev/null -m 6 -w '%{http_code}' https://api.openai.com/v1/models)
    case "$code" in 2*|401) ok "Kết nối được OpenAI";; *) bad "Không tới được api.openai.com (HTTP $code)";; esac
    code=$(curl -s -o /dev/null -m 6 -w '%{http_code}' https://api.elevenlabs.io/v1/voices)
    case "$code" in 000) warn "Không tới được ElevenLabs; TTS sẽ dùng Google dự phòng";; *) ok "Kết nối được ElevenLabs";; esac
}

ensure_node_modules() {
    local d="$REPO/$1"
    if [ -d "$d/node_modules" ]; then ok "$1 đã cài"; return; fi
    warn "$1 chưa cài, chạy npm ci..."
    if (cd "$d" && npm ci --no-audit --no-fund >/dev/null 2>&1); then ok "$1 cài xong"; else bad "npm ci lỗi ở $1"; fi
}

# ---------------------------------------------------------------- app host
point_app_at_backend() {
    local host=127.0.0.1
    if [ -n "${DEMO_PHONE:-}" ]; then
        host=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)
        [ -n "$host" ] || { warn "Không có IP LAN, dùng 127.0.0.1 (chỉ Simulator)"; host=127.0.0.1; }
    fi
    local current
    current=$(sed -nE 's#^EXPO_PUBLIC_TRIP_SERVICE_URL=https?://([^:/]+).*#\1#p' "$APP_ENV")
    if [ "$current" = "$host" ]; then
        ok "driver-app trỏ tới $host"
        return
    fi
    cp "$APP_ENV" "$STATE/driver-app.env.bak"
    sed -i '' -E "s#^(EXPO_PUBLIC_(TRIP|AUTH)_SERVICE_URL=https?://)[^:/]+#\1$host#" "$APP_ENV"
    # Expo inlines EXPO_PUBLIC_* at bundle time: drop the Metro cache so the new host is used.
    rm -rf "${TMPDIR:-/tmp}"/metro-* "${TMPDIR:-/tmp}"/haste-map-* 2>/dev/null
    ok "driver-app: $current -> $host (bản cũ: logs/demo/driver-app.env.bak)"
}

# ---------------------------------------------------------------- ports
free_ports() {
    local p pid cmd
    for p in $PORTS; do
        for pid in $(lsof -nP -t -iTCP:"$p" -sTCP:LISTEN 2>/dev/null); do
            cmd=$(ps -o comm= -p "$pid" 2>/dev/null)
            case "$cmd" in
                *node*|*ython*) kill "$pid" 2>/dev/null && warn "Tắt tiến trình cũ trên cổng $p ($cmd, pid $pid)";;
                *) bad "Cổng $p đang bị '$cmd' (pid $pid) chiếm; hãy tắt nó rồi chạy lại";;
            esac
        done
    done
    sleep 1
}

# ---------------------------------------------------------------- status
status() {
    local line name url all=0
    while IFS= read -r line; do
        name=${line%%|*}; url=${line#*|}
        if http_ok "$url"; then ok "$name"; else bad "$name ($url)"; all=1; fi
    done <<EOF
$HEALTH
EOF
    return $all
}

wait_healthy() {
    local deadline=$(( $(date +%s) + ${DEMO_TIMEOUT:-240} )) line name url pending
    while :; do
        pending=""
        while IFS= read -r line; do
            name=${line%%|*}; url=${line#*|}
            http_ok "$url" || pending="$pending $name;"
        done <<EOF
$HEALTH
EOF
        [ -z "$pending" ] && return 0
        if ! kill -0 "$(cat "$PIDFILE" 2>/dev/null)" 2>/dev/null; then
            printf '\n'; bad "Launcher đã dừng. Xem: tail -50 $LOG"; return 1
        fi
        if [ "$(date +%s)" -ge "$deadline" ]; then
            printf '\n'; bad "Quá thời gian chờ, còn thiếu:$pending"; return 1
        fi
        printf '\r  … đang chờ:%-90s' "$pending"
        sleep 3
    done
}

# ---------------------------------------------------------------- simulator
pick_sim() {
    if [ -n "${DEMO_SIM:-}" ]; then echo "$DEMO_SIM"; return; fi
    local udid
    for udid in $(xcrun simctl list devices available | grep -E 'iPhone' | grep -oE '[A-F0-9-]{36}'); do
        if ls -d "$HOME/Library/Developer/CoreSimulator/Devices/$udid"/data/Containers/Bundle/Application/*/driverapp.app >/dev/null 2>&1; then
            echo "$udid"; return
        fi
    done
    xcrun simctl list devices available | grep -E 'iPhone 17 Pro \(' | head -1 | grep -oE '[A-F0-9-]{36}'
}

# Xcode 27 replaced Simulator.app with DeviceHub.app; older Xcode still has Simulator.app.
open_sim_window() {
    local app
    for app in "$DEVELOPER_DIR/../Applications/DeviceHub.app" "$DEVELOPER_DIR/Applications/Simulator.app"; do
        if [ -d "$app" ]; then open -a "$app"; return; fi
    done
    warn "Không thấy DeviceHub/Simulator; mở Xcode → Window → Devices"
}

open_simulator() {
    local sim; sim=$(pick_sim)
    [ -n "$sim" ] || { bad "Không tìm thấy iPhone Simulator"; return; }
    xcrun simctl boot "$sim" 2>/dev/null || true
    xcrun simctl bootstatus "$sim" -b >/dev/null 2>&1
    open_sim_window "$sim"
    if ! xcrun simctl get_app_container "$sim" "$BUNDLE_ID" >/dev/null 2>&1; then
        xcrun simctl install "$sim" "$APP_BUILD" && ok "Đã cài driver-app vào Simulator"
    fi
    xcrun simctl privacy "$sim" grant microphone "$BUNDLE_ID" 2>/dev/null
    xcrun simctl privacy "$sim" grant location-always "$BUNDLE_ID" 2>/dev/null
    xcrun simctl privacy "$sim" grant contacts "$BUNDLE_ID" 2>/dev/null
    xcrun simctl location "$sim" set "$GPS_FAR" 2>/dev/null
    xcrun simctl terminate "$sim" "$BUNDLE_ID" 2>/dev/null
    echo "$sim" > "$STATE/sim.udid"
    local try
    for try in 1 2 3; do
        xcrun simctl launch "$sim" "$BUNDLE_ID" >/dev/null 2>&1
        sleep 10
        if xcrun simctl spawn "$sim" launchctl list 2>/dev/null | grep -q "$BUNDLE_ID"; then break; fi
        warn "driver-app chưa lên, mở lại ($try)"
    done
    ok "Simulator $(sim_name "$sim") đã mở driver-app"
}

sim_name() { xcrun simctl list devices | grep "$1" | sed -E 's/^ *([^(]+) \(.*/\1/' | head -1; }

gps() {
    local sim; sim=$(cat "$STATE/sim.udid" 2>/dev/null || echo booted)
    local where
    case "${1:-}" in
        pickup|dropoff)
            # Use the open trip's own coordinates (works for trips typed in the admin panel too).
            where=$(node "$REPO/run/demo-trip.mjs" where "$1" 2>/dev/null) || where=""
            if [ -z "$where" ]; then
                [ "$1" = pickup ] && where=$GPS_PICKUP || where=$GPS_DROPOFF
                echo "(không thấy chuyến đang mở, dùng toạ độ mặc định)"
            fi;;
        far) where=$GPS_FAR;;
        *,*) where=$1;;
        *) echo "Dùng: bash run/demo.sh gps pickup|dropoff|far|lat,lon"; exit 1;;
    esac
    xcrun simctl location "$sim" set "$where" && echo "GPS Simulator -> $where"
}

open_panels() {
    open "http://localhost:5173" 2>/dev/null
    open "http://localhost:5176" 2>/dev/null
    ok "Đã mở admin-panel (5173) và super-admin-panel (5176) trên trình duyệt"
}

stop() {
    local pid; pid=$(cat "$PIDFILE" 2>/dev/null || true)
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
        kill -TERM "$pid"; sleep 3
        kill -0 "$pid" 2>/dev/null && kill -KILL "$pid" 2>/dev/null
        echo "Đã tắt launcher (pid $pid)."
    fi
    rm -f "$PIDFILE"
    FAILS=0; free_ports >/dev/null
    echo "Đã giải phóng các cổng."
}

# ---------------------------------------------------------------- main
mkdir -p "$STATE"
case "${1:-up}" in
    check) preflight; echo; [ "$FAILS" -eq 0 ] && echo "${G}Sẵn sàng.${N}" || echo "${R}$FAILS lỗi cần sửa.${N}"; exit "$FAILS";;
    status) status; exit $?;;
    logs) exec tail -f "$LOG";;
    gps) gps "${2:-}"; exit;;
    trip) node "$REPO/run/demo-trip.mjs"; exit;;
    reset) node "$REPO/run/demo-trip.mjs" reset; exit;;
    cancel) node "$REPO/run/demo-trip.mjs" cancel; exit;;
    auto) shift; exec node "$REPO/run/demo-auto.mjs" "$@";;
    stop) stop; exit;;
    up) ;;
    *) sed -n 2,19p "$0"; exit 1;;
esac

START=$(date +%s)
printf '%sCzen — chuẩn bị demo%s  (%s)\n' "$B" "$N" "$(date '+%H:%M %d/%m/%Y')"
preflight
if [ "$FAILS" -gt 0 ]; then
    printf '\n%s%d lỗi ở bước kiểm tra — sửa theo gợi ý rồi chạy lại.%s\n' "$R" "$FAILS" "$N"; exit 1
fi

step "4/5 Khởi động dịch vụ"
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    warn "Launcher cũ đang chạy, tắt trước..."; stop >/dev/null
fi
free_ports
[ "$FAILS" -gt 0 ] && exit 1
point_app_at_backend
: > "$LOG"
# Recording-friendly turn settings from docs/video/README.md (the measured defaults stay unchanged in code).
( cd "$REPO" && IDLE_MINUTES=0 EXPO_PUBLIC_HIDE_LOGBOX=1 GOOGLE_STT_ENDPOINTING="${GOOGLE_STT_ENDPOINTING:-short}" \
    TURN_MIN_DELAY="${TURN_MIN_DELAY:-0.7}" TURN_MAX_DELAY="${TURN_MAX_DELAY:-1.4}" \
    nohup bash run/start-all-mac.sh $SERVICES >>"$LOG" 2>&1 & echo $! > "$PIDFILE" )
ok "Launcher pid $(cat "$PIDFILE"), log: logs/demo/launcher.log"
wait_healthy || exit 1
printf '\r%-100s\r' ''
status >/dev/null && ok "Cả 9 thành phần đã sẵn sàng"
grep -q "registered worker" "$LOG" || sleep 5
grep -q "registered worker" "$LOG" && ok "Voice worker đã đăng ký với LiveKit" \
    || warn "Chưa thấy 'registered worker' trong log; kiểm tra: grep llm-orchestrator $LOG | tail"

step "5/5 Mở giao diện demo"
if out=$(node "$REPO/run/demo-trip.mjs" reset 2>&1); then ok "$out"; else warn "$out"; fi
if [ -z "${DEMO_NO_OPEN:-}" ]; then
    open_simulator
    open_panels
fi

printf '\n%sXong sau %ss.%s Mọi thứ đang chạy nền.\n' "$G" "$(( $(date +%s) - START ))" "$N"
cat <<EOF
  Trạng thái:  bash run/demo.sh status
  Xem log:     bash run/demo.sh logs
  Tạo chuyến:  bash run/demo.sh trip   (khách = ${DEMO_CUSTOMER_PHONE:-chưa đặt, xem run/demo.local.env})
  Đổi GPS:     bash run/demo.sh gps pickup | dropoff | far
  Tắt:         bash run/demo.sh stop
EOF
