# Thiết kế giao diện và luồng màn hình (screen flow)

Thư mục này gom toàn bộ giao diện của hệ thống theo từng nhóm người sử dụng (actor) trong luận văn
"Phát triển trợ lý AI bằng giọng nói hỗ trợ tài xế xe công nghệ": danh mục màn hình, ảnh chụp
thật của nguyên mẫu, và sơ đồ luồng màn hình vẽ từ mã nguồn. Tài liệu bổ sung cho Chương 4
(mục 4.3.2, Bảng 4.4 — các luồng hành vi theo nhóm người sử dụng; mục 4.8, Hình 4.12 — giao diện
trợ lý, Hình 4.13 — luồng màn hình tài xế) và Phụ lục C (ảnh giao diện chính).

**Xem trên Figma:** https://www.figma.com/design/LpzMSR0au7GgBAxSu5NkZ7 — cùng bộ ảnh màn hình và
bốn sơ đồ luồng, xếp theo nhóm người sử dụng và gắn mã màn hình (D, A, S). Ảnh trong Figma là ảnh
chụp nguyên mẫu, không phải lớp thiết kế chỉnh sửa được; nguồn gốc vẫn là các tệp trong thư mục này.

```
design/
├── README.md                 tệp này
├── gen_screen_flows.py       sinh sơ đồ luồng màn hình (draw.io → PNG)
├── flows/                    screen_flow_<nhóm>.drawio và .png
└── screens/
    ├── driver/               Dxx_*.jpg — ứng dụng tài xế
    ├── dispatcher/           Axx_*.jpg — trang quản trị (điều phối viên)
    └── sysadmin/             Sxx_*.jpg — trang giám sát (quản trị viên hệ thống)
```

## Nhóm người sử dụng và giao diện

| Nhóm người sử dụng | Giao diện | Mã nguồn | Mã màn hình |
|---|---|---|---|
| Tài xế | Ứng dụng di động (React Native, Expo Router) và giọng nói | `src/frontend/driver-app` | D01–D21 |
| Điều phối viên | Trang quản trị web (React, Vite) | `src/frontend/admin-panel` | A01–A07 |
| Quản trị viên hệ thống | Trang giám sát web (React, Vite) | `src/frontend/super-admin-panel` | S01–S10 |
| Khách hàng | Không có ứng dụng: cuộc gọi điện thoại thường (SIP qua Twilio) và SMS | `src/backend/llm-orchestrator`, `src/backend/external-channel-service` | C1–C6 |

Khách hàng đặt xe qua tổng đài; điều phối viên tạo chuyến trên trang quản trị. Sau đó khách
chỉ tương tác qua điện thoại thường, nên "giao diện" của khách là luồng cuộc gọi và tin nhắn
(mục 4 bên dưới). Kho mã còn có `customer-app` và `customer-web` (khách tự đặt xe, phòng
`customer-…`, Bảng 4.8); hai ứng dụng này nằm ngoài phạm vi luận văn nên không được liệt kê.
Các màn hình chỉ dùng khi phát triển (`dev-login`, `dev-say`, `map-preview`, `tabbar-preview`)
cũng không được liệt kê.

Quy ước mã: chữ cái là nhóm người sử dụng (D tài xế, A điều phối viên, S quản trị viên hệ thống, C khách
hàng); hậu tố `b`, `c` là ảnh thứ hai của cùng màn hình; hậu tố `a`, `b` sau mã ở cột "Hộp thoại"
là hộp thoại hoặc ngăn kéo trên trang đó. Thông tin định danh trong ảnh thuộc tài khoản thử
nghiệm nội bộ; số điện thoại của khách đã được làm mờ.

## 1. Tài xế — ứng dụng `driver-app`

![Screen flow tài xế](flows/screen_flow_driver.png)

**Luồng.** Khi chưa đăng nhập, ứng dụng chỉ mở nhóm `(auth)`: màn hình chào (D01) dẫn tới đăng
nhập (D02) hoặc đăng ký tài xế (D03). Đăng nhập hay đăng ký thành công đều vào Trang chủ (D04).
Sau khi đăng nhập, thanh điều hướng dưới cùng có bốn tab (Trang chủ, Chuyến, Thu nhập, Cá nhân)
và nút Czen ở giữa. Từ Trang chủ, tài xế mở dẫn đường (D05) bằng nút "Chỉ đường" trên thẻ điểm
dừng kế tiếp; từ tab Chuyến, nút "+ Thêm chuyến (vãng lai)" mở D07, tạo xong thì quay về D06. Tab
Cá nhân dẫn tới mười màn hình con (D10–D19), mỗi màn hình có nút quay lại D09; Đăng xuất đưa về
D01. Hai lớp phủ nằm trên mọi tab: bảng mời nhận chuyến (D20) hiện khi Dịch vụ Chuyến đi và Điều
phối đẩy chuyến mới qua WebSocket, và khung trợ lý (D21) mở khi tài xế chạm nút Czen, nói từ khóa
đánh thức, khi có nhắc chủ động hoặc chuyến mới; kết thúc phiên thoại thì ứng dụng về Trang chủ.

| Mã | Màn hình | Tệp nguồn (`src/frontend/driver-app/`) | Mục đích | Ảnh |
|---|---|---|---|---|
| D01 | Màn hình chào | `app/(auth)/index.tsx` | Giới thiệu trợ lý, chọn Đăng nhập hoặc Đăng ký | [D01](screens/driver/D01_landing.jpg) |
| D02 | Đăng nhập | `app/(auth)/login.tsx` | Đăng nhập bằng số điện thoại và mật khẩu (S1) | [D02](screens/driver/D02_login.jpg) |
| D03 | Đăng ký tài xế | `app/(auth)/register.tsx` | Tạo tài khoản kèm loại xe, biển số, tên xe | [D03](screens/driver/D03_register.jpg) |
| D04 | Trang chủ (bản đồ) | `app/(app)/index.tsx` | Bản đồ vị trí, trạng thái trực tuyến, thẻ điểm dừng kế tiếp | [D04](screens/driver/D04_home_map.jpg) |
| D05 | Dẫn đường | `src/features/home/components/NavigationHud.tsx` | Chỉ đường từng bước tới điểm đón, điểm trả | [D05](screens/driver/D05_home_navigation.jpg) |
| D06 | Chuyến | `app/(app)/dashboard.tsx` | Lộ trình tối ưu; chuyến chờ, đang chạy, đã xong; cập nhật trạng thái | [D06](screens/driver/D06_trips.jpg) |
| D07 | Thêm chuyến vãng lai | `app/(app)/add-trip.tsx` | Tài xế tự tạo chuyến cho khách vẫy dọc đường | [D07](screens/driver/D07_add_trip.jpg) |
| D08 | Thu nhập | `app/(app)/earnings.tsx` | Thu nhập hôm nay, 7 ngày, 30 ngày; lịch sử chuyến | [D08](screens/driver/D08_earnings.jpg) |
| D09 | Cá nhân | `app/(app)/profile.tsx` | Hồ sơ, chỉ số vận hành, danh mục cài đặt, đăng xuất | [D09](screens/driver/D09_profile.jpg) |
| D10 | Cài đặt trợ lý | `app/(app)/assistant-settings.tsx` | Ngôn ngữ, chế độ gọi khách mặc định, rảnh tay, nhắc khách khi gần điểm đón | [D10](screens/driver/D10_assistant_settings.jpg) |
| D11 | Sửa hồ sơ | `app/(app)/edit-profile.tsx` | Sửa tên hiển thị, số điện thoại, email | [D11](screens/driver/D11_edit_profile.jpg) |
| D12 | Quản lý xe | `app/(app)/vehicle.tsx` | Sửa tên xe, biển số | [D12](screens/driver/D12_vehicle.jpg) |
| D13 | Tài khoản ngân hàng | `app/(app)/bank-info.tsx` | Liên kết tài khoản nhận thu nhập (trạng thái chưa liên kết) | [D13](screens/driver/D13_bank_info.jpg) |
| D14 | Giấy tờ xác minh | `app/(app)/documents.tsx` | Bằng lái, đăng ký xe, bảo hiểm xe; tải lên chưa khả dụng ("Sắp ra mắt") | [D14](screens/driver/D14_documents.jpg) |
| D15 | Trung tâm an toàn | `app/(app)/safety.tsx` | Số khẩn cấp (cấp cứu, cứu hỏa) và lời khuyên an toàn khi lái | [D15](screens/driver/D15_safety.jpg) |
| D16 | Hỗ trợ | `app/(app)/support.tsx` | Hotline, email hỗ trợ; dẫn tới FAQ | [D16](screens/driver/D16_support.jpg) |
| D17 | Điều khoản và chính sách bảo mật | `app/(app)/terms.tsx` | Điều khoản sử dụng và chính sách bảo mật | [D17](screens/driver/D17_terms.jpg) |
| D18 | Câu hỏi thường gặp | `app/(app)/faq.tsx` | Hỏi đáp cách dùng (cùng nội dung sổ tay mà trợ lý dùng để trả lời) | [D18](screens/driver/D18_faq.jpg) |
| D19 | Giới thiệu | `app/(app)/about.tsx` | Thông tin về ứng dụng và trợ lý Czen | [D19](screens/driver/D19_about.jpg) |
| D20 | Bảng mời nhận chuyến | `src/features/dashboard/components/TripOfferSheet.tsx` | Cước, lộ trình, đếm ngược; Nhận chuyến hoặc Từ chối (S4) | [D20](screens/driver/D20_trip_offer_sheet.jpg) |
| D21 | Khung trợ lý Czen | `src/features/home/components/AssistantChatPanel.tsx` | Trạng thái kết nối, câu gợi ý nhanh, lời thoại hai chiều, nhập văn bản (S2, S3) | [D21](screens/driver/D21_accept_trip_by_voice.jpg), [D21b](screens/driver/D21b_qa_and_status.jpg), [D21c](screens/driver/D21c_rule_200m.jpg), [D21d](screens/driver/D21d_arrived_after_moving.jpg) |

## 2. Điều phối viên — trang quản trị `admin-panel`

![Screen flow điều phối viên](flows/screen_flow_dispatcher.png)

**Luồng.** Đăng nhập (A01) đưa điều phối viên tới Bảng chuyến (A02). Thanh bên chia ba nhóm:
Vận hành (Bảng chuyến, Bản đồ trực tiếp, Tạo chuyến), Người dùng (Tài xế, Khách hàng), Hệ thống
(Nhật ký cuộc gọi). Trên A02, chọn một dòng mở ngăn kéo chi tiết chuyến (A02a), từ đó có thể hủy
chuyến (A02b); chọn tài xế cho chuyến chờ và gửi sẽ mời tài xế nhận chuyến — bằng bảng mời D20
nếu tài xế đang mở phiên, hoặc bằng cuộc gọi điện thoại (biểu đồ tuần tự S4). Tạo chuyến (A04)
xong hoặc hủy đều quay về A02. Chưa đăng nhập thì mọi đường dẫn đều về A01.

| Mã | Trang | Tệp nguồn (`src/frontend/admin-panel/src/`) | Đường dẫn | Mục đích | Ảnh |
|---|---|---|---|---|---|
| A01 | Đăng nhập | `pages/LoginPage.tsx` | `/login` | Đăng nhập bằng email và mật khẩu | [A01](screens/dispatcher/A01_login.jpg) |
| A02 | Bảng chuyến | `pages/TripBoardPage.tsx` | `/` | Thống kê, lọc chuyến theo trạng thái, gán tài xế và gửi mời; hộp thoại A02a chi tiết chuyến, A02b hủy chuyến | [A02](screens/dispatcher/A02_trip_board.jpg) |
| A03 | Bản đồ trực tiếp | `pages/LiveMapPage.tsx` | `/map` | Vị trí tài xế trực tuyến và chuyến đang chạy | [A03](screens/dispatcher/A03_live_map.jpg) |
| A04 | Tạo chuyến | `pages/CreateTripPage.tsx` | `/create` | Tạo chuyến từ yêu cầu của khách qua tổng đài, có thể gán tài xế ngay | [A04](screens/dispatcher/A04_create_trip.jpg) |
| A05 | Tài xế | `pages/DriversPage.tsx` | `/drivers` | Danh sách tài xế, trạng thái trực tuyến, khóa tài khoản | [A05](screens/dispatcher/A05_drivers.jpg) |
| A06 | Khách hàng | `pages/CustomerPage.tsx` | `/customers` | Danh sách khách hàng, khóa tài khoản | [A06](screens/dispatcher/A06_customers.jpg) |
| A07 | Nhật ký cuộc gọi | `pages/CallLogsPage.tsx` | `/call-logs` | Danh sách cuộc gọi kèm tóm tắt; hộp thoại A07a xem bản ghi (S6) | [A07](screens/dispatcher/A07_call_logs.jpg), [A07a](screens/dispatcher/A07a_call_detail.jpg) |

## 3. Quản trị viên hệ thống — trang giám sát `super-admin-panel`

![Screen flow quản trị viên hệ thống](flows/screen_flow_sysadmin.png)

**Luồng.** Đăng nhập (S01) đưa quản trị viên tới Tổng quan (S02). Thanh bên chia bốn nhóm: Hệ
thống (Tổng quan, Báo cáo ngày), Trợ lý thoại (STT, LLM, TTS; Công cụ; Prompt — lặp lại cho gói
ngôn ngữ vn, en và phần dùng chung), Nhật ký (Logs, Hội thoại và prompt, Cuộc gọi), Truy cập
(Điều phối viên). Ba trang nhật ký liên kết với nhau theo mã phòng: từ một cuộc gọi (S09) mở bản
ghi (S09a), rồi mở hội thoại và prompt của phiên đó (S08, `?room=…`), rồi xem log của cùng phòng
(S07). Trang giám sát chỉ gọi Dịch vụ Giám sát vận hành (`ops-service`); quản trị viên không tham
gia hội thoại và không đọc trực tiếp dữ liệu chuyến đi.

| Mã | Trang | Tệp nguồn (`src/frontend/super-admin-panel/src/`) | Đường dẫn | Mục đích | Ảnh |
|---|---|---|---|---|---|
| S01 | Đăng nhập | `pages/LoginPage.tsx` | `/login` | Đăng nhập tài khoản quản trị viên hệ thống | [S01](screens/sysadmin/S01_login.jpg) |
| S02 | Tổng quan | `pages/OverviewPage.tsx` | `/` | Tình trạng sáu dịch vụ, số gói ngôn ngữ, công cụ, prompt (FR-S01) | [S02](screens/sysadmin/S02_overview.jpg) |
| S03 | STT, LLM, TTS | `pages/AgentPage.tsx` | `/agent` | Nhà cung cấp, mô hình và giọng đang cấu hình cho tác nhân (FR-S02) | [S03](screens/sysadmin/S03_agent_stt_llm_tts.jpg) |
| S04 | Công cụ | `pages/ToolsPage.tsx` | `/tools` | Danh mục công cụ của tác nhân (phiên tài xế, phiên khách) kèm lược đồ tham số; tìm kiếm (Phụ lục A) | [S04](screens/sysadmin/S04_tools.jpg) |
| S05 | Prompt | `pages/PromptsPage.tsx` | `/prompts` | Nội dung các tệp prompt hệ thống theo gói ngôn ngữ | [S05](screens/sysadmin/S05_prompts.jpg) |
| S06 | Báo cáo ngày | `pages/ReportsPage.tsx` | `/reports` | Báo cáo vận hành ngày và xu hướng 7 ngày (FR-O01, FR-O02; S7) | [S06](screens/sysadmin/S06_daily_report.jpg) |
| S07 | Logs | `pages/LogsPage.tsx` | `/logs` | Đọc log trực tiếp, lọc theo dịch vụ, phòng, hội thoại (FR-S03) | [S07](screens/sysadmin/S07_logs.jpg) |
| S08 | Hội thoại và prompt | `pages/TracesPage.tsx` | `/traces` | Từng lượt của một phiên: lời nói, yêu cầu gửi LLM, công cụ, độ trễ theo chặng | [S08](screens/sysadmin/S08_traces.jpg) |
| S09 | Cuộc gọi | `pages/CallsPage.tsx` | `/calls` | Danh sách cuộc gọi kèm tóm tắt; hộp thoại S09a xem bản ghi | [S09](screens/sysadmin/S09_calls.jpg) |
| S10 | Điều phối viên | `pages/DispatchersPage.tsx` | `/dispatchers` | Tạo tài khoản điều phối viên (hộp thoại S10a), khóa, mở khóa | [S10](screens/sysadmin/S10_dispatchers.jpg), [S10a](screens/sysadmin/S10a_add_dispatcher.jpg) |

## 4. Khách hàng — cuộc gọi điện thoại và SMS

![Luồng tương tác khách hàng](flows/screen_flow_customer.png)

Khách hàng không cài ứng dụng. Mọi tương tác do tài xế khởi tạo, qua trợ lý hoặc nút gọi, theo
ba chế độ gọi khách (mục 3.3.1, biểu đồ tuần tự S5):

| Mã | Trạng thái | Tác nhân gọi thay | Nói trực tiếp | Gọi nền |
|---|---|---|---|---|
| C1 | Đổ chuông | LiveKit quay số qua SIP trunk của Twilio; chờ nghe máy tối đa 20 giây | như trên | như trên, trong phòng riêng `custcall-…` |
| C2 | Đã nghe máy | Tác nhân nói lời nhắn của tài xế và nghe khách trả lời | Khách được nối vào phòng của tài xế; tác nhân im lặng | Tác nhân riêng trao đổi với khách |
| C3 | Kết thúc | Trao lại cho tài xế | Tài xế nói cụm từ kết thúc, tác nhân tiếp tục phiên | Tóm tắt được gửi về phiên của tài xế |
| C4, C5 | Không nghe máy | Báo tài xế không liên lạc được (C4) | như trên (C4) | Gọi lại tối đa 2 lần, cách nhau 60 giây; hết lượt thì báo tài xế (C5) |
| C6 | SMS | Tài xế nhờ nhắn tin; số ngoài chuyến phải được tài xế xác nhận; Dịch vụ Liên lạc bằng tin nhắn gửi qua Twilio; trạng thái giao tin về qua webhook | | |

Mọi cuộc gọi đều được lưu bản ghi và tóm tắt ở Dịch vụ Nhật ký cuộc gọi (S6). Hằng số lấy từ mã
nguồn: thời gian đổ chuông `DEFAULT_RING_TIMEOUT_SECONDS` (`sip_call_watch.py`), số lần gọi lại
`MAX_REDIALS` và khoảng cách `REDIAL_DELAY_SECONDS` (`no_answer_retry.py`), trong
`src/backend/llm-orchestrator/app/voicebot/processors/`.

## Nguồn gốc ảnh

Toàn bộ ảnh được chụp lại ngày 28/11/2026 trên nguyên mẫu đang chạy thật, nối với các dịch vụ backend và tác nhân hội thoại (LiveKit Cloud, nhà cung cấp AI thật), bằng các tài khoản thử nghiệm nội bộ:

- **Ứng dụng tài xế (D01–D04, D06–D21):** bản dựng native (dev build) trên iPhone 17 Pro Simulator, iOS 26.1. D05 (dẫn đường) là ảnh chụp trên điện thoại thật từ đợt thực nghiệm trước.
- **Trang quản trị (A01–A07) và trang giám sát (S01–S10):** Chrome, cửa sổ rộng 1440 px.
- Số điện thoại và email của người dùng thật được che ngay trên trang trước khi chụp (ví dụ `0867 347 ***`); tài khoản `*@example.test` và số `09000001xx` là dữ liệu thử nghiệm.

Ảnh D20–D21 ghi lại một lần chạy luồng thật: điều phối viên tạo chuyến (A04), ứng dụng hiện bảng mời nhận chuyến (D20), trợ lý đọc chuyến và tài xế nhận bằng lời (D21), hỏi số chuyến, thu nhập, cách dùng ứng dụng (D21b). Khi tài xế báo đã đến điểm đón lúc còn cách 1,9 km, hệ thống từ chối theo quy tắc 200 m (D21c); sau khi vị trí GPS được dời tới điểm đón, trạng thái được cập nhật (D21d).

## Sinh lại sơ đồ

```bash
python3 design/gen_screen_flows.py --png   # cần draw.io desktop tại /Applications/draw.io.app
```

Sửa nội dung trong `gen_screen_flows.py` rồi chạy lại; không sửa tay tệp `.drawio`. Mỗi mũi tên
có chú thích trỏ tới lời gọi điều hướng trong mã nguồn (`router.push`, `router.replace`,
`navigate`, `<Link to>`, bố cục tab). Sơ đồ rộng tối đa 1100 px để in rộng 14,5 cm mà chữ vẫn
≥ 7 pt, theo cùng quy ước với `docs/diagrams/README.md`.
