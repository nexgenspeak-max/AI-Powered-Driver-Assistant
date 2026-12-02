"""Generate thesis-English draw.io sources from docs/diagrams/gen_drawio.py, using the thesis glossary."""
import sys, importlib.util, re
from pathlib import Path
src, out = sys.argv[1], Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("g", src); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
g.OUT_DIR = out; g.LANG = "en"
O = {
 # actors / clients
 "Tài xế": "Driver", "Khách hàng": "Customer", "Điều phối viên": "Dispatcher", "Quản trị viên\nhệ thống": "System\nadministrator",
 "Ứng dụng tài xế": "Driver app", "điện thoại thường": "ordinary phone", "gọi điện": "phone call", "Redis (tùy chọn)": "Redis (optional)",
 "Trang quản trị điều hành": "Admin console", "Trang giám sát hệ thống": "Monitoring console",
 # services (thesis names)
 "Định danh": "Identity", "Chuyến đi và\nĐiều phối": "Trip and\nDispatch", "Liên lạc\nbằng tin nhắn": "Messaging",
 "Nhật ký\ncuộc gọi": "Call\nRecords", "Giám sát\nvận hành": "Operations\nMonitoring",
 "Liên lạc\nhội thoại\nthời gian thực": "Real-time\nConversational\nCommunication", "Liên lạc hội thoại thời gian thực": "Real-time Conversational Communication",
 "Dịch vụ Định danh": "Identity Service", "Dịch vụ Chuyến đi và Điều phối": "Trip and Dispatch Service", "Dịch vụ Chuyến đi\nvà Điều phối": "Trip and Dispatch\nService",
 "Dịch vụ Liên lạc bằng tin nhắn": "Messaging Service", "Dịch vụ Nhật ký cuộc gọi": "Call Records Service", "Dịch vụ Giám sát vận hành": "Operations Monitoring Service",
 # infrastructure
 "Cổng API REST": "REST API Gateway", "Kênh thông báo\nthời gian thực": "Real-time\nnotification channel", "Kênh thông báo WebSocket": "WebSocket notification channel",
 "Nền tảng\ntruyền thông\nthời gian thực": "Real-time\ncommunication\nplatform", "Nền tảng truyền thông": "Real-time communication platform",
 "Nhà cung cấp\ndịch vụ thoại": "Telephony\nprovider", "Nhà cung cấp thoại": "Telephony provider",
 "Nhà cung cấp\nmô hình AI": "AI model\nproviders", "STT · LLM · TTS\nchính và dự phòng": "STT · LLM · TTS\nprimary and fallback",
 "Cụm ECS": "ECS cluster", "Kho image": "Image\nregistry", "Lưu trữ web tĩnh": "Static web hosting", "Bộ nhớ đệm\nphiên": "Session\ncache",
 "Nhật ký tập trung": "Central logging", "Quyền truy cập": "Access control", "Lịch báo cáo ngày": "Report schedule", "Hạ tầng dạng mã": "Infra as code",
 "Dịch vụ\nbản đồ": "Map\nservice",
 # pipeline
 "Câu đệm": "Filler phrase", "câu đệm": "filler phrase", "Nhận dạng\ngiọng nói": "Speech\nrecognition", "Tổng hợp\ngiọng nói": "Speech\nsynthesis",
 "Trạng thái phiên\nhội thoại": "Conversation\nsession state", "Gọi API nghiệp vụ": "Business API calls", "Mô hình chấm": "Judge model",
 "LLM chính → dự phòng\nlược đồ công cụ\ntheo loại phiên": "primary LLM → fallback\ntool schemas\nby session type",
 "turn_filler: tới 1,6 s mà LLM chưa có token thì mở đầu\ncâu trả lời bằng câu đệm; mỗi lượt tối đa một lần":
   "turn_filler: if the LLM has no token after 1.6 s, the answer\nopens with a filler phrase; at most once per turn",
 "Phát\ntrả lời": "Plays\nthe answer", "Tài xế\nnói": "Driver\nspeaks",
 # sequences
 "⑪ gọi khách": "⑪ call customer", "⑤ câu trả lời": "⑤ answer", "đếm 1,6 s": "start 1.6 s timer",
 "S5 Gọi khách và SMS": "S5 Calling the customer and sending SMS",
 # page names
 "H3.1 Use case: Tài xế": "H3.1 Use cases: driver", "H3.2 Use case: Khách hàng, Điều phối viên, Quản trị viên hệ thống": "H3.2 Use cases: other personas",
 "H4.1 Kiến trúc tổng thể": "H4.1 Overall architecture", "H4.2 Luồng hành vi: Tài xế": "E.1 Driver flows", "H4.3 Luồng hành vi: Khách hàng": "E.2 Customer flows",
 "H4.4 Luồng hành vi: Điều phối viên": "E.3 Dispatcher flows", "H4.5 Luồng hành vi: Quản trị viên hệ thống": "E.4 System administrator flows",
 # use cases (Table 3.6 wording)
 "Hệ thống trợ lý giọng nói hỗ trợ tài xế": "AI voice assistant for ride-hailing drivers",
 "Xem lịch chuyến": "View the trip schedule", "Nhận hoặc từ chối chuyến khi được gọi mời": "Accept or decline an offered trip",
 "Cập nhật tiến độ chuyến": "Update trip progress", "Hủy chuyến hai bước": "Cancel a trip in two steps", "Tạo chuyến vãng lai, hỏi lộ trình": "Create a walk-up trip, ask the route",
 "Liên lạc với khách hàng": "Communicate with the customer", "Chờ đón khách": "Wait for the customer at pickup", "Báo khách vắng mặt hoặc sự cố": "Report a no-show or an incident",
 "Xem thu nhập, bật/tắt nhận chuyến": "View earnings, toggle trip acceptance", "Hỏi cách sử dụng": "Ask how to use the app",
 "Mở trợ lý bằng từ khóa đánh thức": "Open the assistant with a wake word", "Kết thúc phiên trợ lý": "End the assistant session",
 "Nhận cuộc gọi từ trợ lý hoặc tài xế": "Receive a call from assistant or driver", "Nhận tin nhắn xác nhận chuyến": "Receive a trip confirmation message",
 "Tạo chuyến và mời tài xế": "Create a trip and offer it to a driver", "Quản lý tài xế, khách hàng, cuộc gọi": "Manage drivers, customers and calls",
 "Giám sát dịch vụ, cấu hình, nhật ký": "Monitor services, configuration and logs", "Xem báo cáo vận hành ngày": "View the daily operations report",
 "Hệ thống thoại\n(LiveKit, Twilio)": "Telephony system\n(LiveKit, Twilio)", "Bộ hẹn giờ\n(EventBridge)": "Timer\n(EventBridge)",
}
g.EN.update(O)
# Glossary alignment for existing EN strings that use README wording
for k, v in list(g.EN.items()):
    v2 = v.replace("hold phrase", "filler phrase").replace("Hold phrase", "Filler phrase").replace(" rider", " customer")
    g.EN[k] = v2
VN = re.compile(r"[À-ỹđĐ]")
miss = set()
orig = g.tr
def tr(t):
    r = orig(t)
    if VN.search(r): miss.add(t)
    return r
g.tr = tr
# translate use-case pages (their labels bypass tr)
def deep(x):
    if isinstance(x, str): return tr(x)
    if isinstance(x, tuple): return tuple(deep(i) for i in x)
    if isinstance(x, list): return [deep(i) for i in x]
    return x
_uc = g._uc_page
g._uc_page = lambda *a, **k: _uc(*deep(a), **k)
g.write(out / "H4_1_aws_architecture_en.drawio", [g.architecture(v) for v in g.ARCH_VIEWS])
g.write(out / "H4_sequences_en.drawio", g.sequences())
g.write(out / "H4_2_turn_pipeline_en.drawio", [g.pipeline()])
g.write(out / "H3_usecases_en.drawio", g.usecases())
leftover = []
for f in out.glob("*_en.drawio"):
    t = f.read_text(encoding="utf-8")
    leftover += [(f.name, m) for m in re.findall(r'(?:value|label)="([^"]*[À-ỹđĐ][^"]*)"', t)]
print("untranslated via tr:", sorted(miss)); print("leftover in XML:", leftover[:20])
