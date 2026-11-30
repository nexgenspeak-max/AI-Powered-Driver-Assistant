# Chương 4. Thiết kế hệ thống

Chương này đi từ yêu cầu ở Chương 3 tới bản thiết kế, theo thứ tự: những yêu cầu chi phối kiến trúc (mục 4.1); hai quyết định kiến trúc chính, mỗi quyết định ghi kèm các phương án đã cân nhắc (mục 4.2); kiến trúc tổng thể và cách chia dịch vụ (mục 4.3, 4.4); bảy luồng chính dưới dạng biểu đồ tuần tự (mục 4.5); thiết kế chi tiết của dịch vụ hội thoại, gồm thiết kế tác nhân hội thoại và hai kênh kết nối WebRTC, SIP (mục 4.6); các cơ chế cho từng yêu cầu phi chức năng (mục 4.7, 4.8); và phần tự đánh giá kiến trúc (mục 4.9, 4.10). Mỗi quyết định kiến trúc được ghi thành một bản ghi quyết định kiến trúc (Architecture Decision Record, ADR) gồm bối cảnh, các phương án, quyết định và hệ quả.

## 4.1. Động lực kiến trúc

Động lực kiến trúc là tập yêu cầu và ràng buộc có ảnh hưởng quyết định đến cấu trúc hệ thống (Bass et al., 2021). Bảng 4.1 tổng hợp các động lực rút ra từ Chương 3; chiến thuật tương ứng với từng yêu cầu phi chức năng (Bảng 3.8) được ghi trong ngoặc đơn. Trong bảng và trong cả chương, “tác nhân” là tác nhân hội thoại do luận văn tự phát triển trên thư viện mã nguồn mở LiveKit Agents, không phải một sản phẩm trợ lý dựng sẵn; thiết kế của tác nhân được trình bày ở mục 4.6.1.

**Bảng 4.1.** Động lực kiến trúc

| Loại | Mã | Nội dung | Ảnh hưởng đến kiến trúc |
|---|---|---|---|
| Chức năng | FR-T, FR-C, FR-K | Thực hiện nghiệp vụ bằng lời gọi công cụ, trong ứng dụng và qua cuộc gọi điện thoại | Tách nghiệp vụ khỏi tác nhân hội thoại (mục 4.6.1); hai kênh dùng chung nghiệp vụ |
| Chức năng | FR-Q, FR-S, FR-O | Điều phối; giám sát, báo cáo ngày | Trang quản trị dùng chung API; dịch vụ giám sát riêng, chỉ đọc |
| Phi chức năng | NFR-02 | P95 độ trễ ≤ 2 giây | Tác nhân chạy dài hạn; tải trước ngữ cảnh (kiểm soát nhu cầu) |
| Phi chức năng | NFR-03 | Mở rộng theo số phiên | Tác nhân và API mở rộng độc lập (tăng tài nguyên, nhiều bản sao) |
| Phi chức năng | NFR-04 | Phiên không dừng khi phụ trợ hoặc AI lỗi | Cô lập lỗi (suy giảm có kiểm soát); dự phòng nhà cung cấp (dự phòng thay thế) |
| Phi chức năng | NFR-05 | Định danh tập trung, bảo vệ bí mật | Một dịch vụ định danh; quyền riêng cho từng dịch vụ (xác thực đối tượng truy cập) |
| Phi chức năng | NFR-01 | Xác nhận thao tác rủi ro; công cụ theo loại phiên | Phân loại và trạng thái phiên (mô hình tác vụ, mô hình hệ thống) |
| Ràng buộc | CON-01 đến CON-04 | Tác nhân chỉ gọi API; dữ liệu riêng; JWT do Định danh phát hành; nhật ký gắn mã phòng | Ranh giới dịch vụ bắt buộc |
| Môi trường | Bối cảnh dự án | STT, LLM, TTS, truyền thông bên ngoài; nhóm nhỏ, chi phí thấp | Dịch vụ đám mây quản lý, trả theo mức dùng |

## 4.2. Quyết định kiến trúc

### 4.2.1. Lựa chọn kiểu kiến trúc

Quyết định ở mục này được ký hiệu là ADR-01.

**Bối cảnh.** Hệ thống có hai loại tải: tác nhân hội thoại chạy dài hạn, giữ kết nối âm thanh và dùng các thư viện AI viết bằng Python; và các API nghiệp vụ nhanh, không trạng thái, do ứng dụng, trang quản trị và tác nhân cùng gọi.

**Các phương án.** (A) nguyên khối; (B) nguyên khối phân mô-đun; (C) microservices, trong đó tác nhân và mỗi năng lực nghiệp vụ là một dịch vụ riêng; (D) thuần serverless, tức mọi thành phần đều là hàm chạy theo yêu cầu (Function as a Service, FaaS). Bảng 4.2 đánh giá bốn phương án; bảng không xét NFR-01 vì chiến thuật của yêu cầu này nằm trong tác nhân, không phụ thuộc kiểu kiến trúc (mục 3.4.3).

**Bảng 4.2.** Đánh giá các phương án kiến trúc theo yêu cầu phi chức năng

| Yêu cầu | (A) Nguyên khối | (B) Phân mô-đun | (C) Microservices | (D) Thuần serverless |
|---|---|---|---|---|
| NFR-02 Hiệu năng | Một phần: tranh chấp tài nguyên | Một phần | Đáp ứng: tác nhân chạy trong container, API tách riêng | Không: giới hạn thời gian chạy, khởi động nguội |
| NFR-03 Mở rộng | Không: nhân bản cả ứng dụng | Không | Đáp ứng: nhân bản độc lập | Một phần: tác nhân chạy dài hạn không phù hợp với FaaS |
| NFR-04 Phục hồi | Không: một lỗi dừng tất cả | Một phần: cô lập mức mã | Đáp ứng: lỗi phụ trợ không lan | Một phần |
| NFR-05 Bảo mật | Một phần: dùng chung quyền | Một phần | Đáp ứng: quyền riêng | Đáp ứng |
| Độ phức tạp vận hành | Thấp | Thấp | Cao | Trung bình |

**Quyết định.** Chọn (C): API nghiệp vụ chạy trên AWS Lambda sau Amazon API Gateway; tác nhân chạy trong container trên Amazon ECS với AWS Fargate; mỗi dịch vụ có bảng riêng trên Amazon DynamoDB.

**Hệ quả và giảm thiểu.** Microservices làm tăng độ phức tạp vận hành và độ trễ mạng, đồng thời khiến việc bảo đảm tính nhất quán dữ liệu khó hơn (Soldani et al., 2018). Giảm thiểu: mỗi dịch vụ có hạ tầng dạng mã riêng (AWS SAM, CloudFormation) và kịch bản triển khai tự động; tải trước ngữ cảnh phiên, dùng lại kết nối HTTP; chỉ một dịch vụ giữ bản chính thức của dữ liệu chuyến đi; mọi dòng nhật ký gắn mã phòng.

### 4.2.2. Lựa chọn luồng xử lý lượt hội thoại

Quyết định ở mục này được ký hiệu là ADR-02.

**Bối cảnh.** Độ trễ một lượt gồm ba chặng: phát hiện tài xế đã nói xong, chờ LLM sinh token đầu, và chờ TTS phát âm thanh đầu. Hai chặng đầu chiếm gần hết thời gian, mỗi chặng khoảng 1 giây ở trung vị, còn TTS khoảng 0,2 giây (mục 6.4). Cách tổ chức một lượt hội thoại vì vậy quyết định việc có đạt ngưỡng 2 giây hay không. Bảng 4.3 so sánh bốn phương án.

**Bảng 4.3.** Các phương án luồng xử lý lượt hội thoại

| Phương án | Ưu điểm | Nhược điểm | Kết luận |
|---|---|---|---|
| (1) Mọi câu qua LLM, không câu đệm | Một luồng duy nhất | Tài xế nghe khoảng lặng trong lúc chờ | Không chọn |
| (2) Nhánh rút gọn theo ý định, kết hợp LLM | Câu khớp mẫu được trả lời ngay, không chờ LLM | Dễ chọn sai công cụ; khó bảo trì mẫu câu | Không chọn; đã dùng thử rồi loại bỏ (mục 5.3.2) |
| (3) Mô hình giọng nói đầu cuối (speech-to-speech), không tách STT, LLM, TTS | Độ trễ thấp hơn nhiều so với chuỗi theo tầng (mục 2.9.1) | Không thay được từng khâu, không có dự phòng riêng cho từng khâu; luận văn chưa kiểm chứng với tiếng Việt và 42 công cụ | Không chọn; hướng phát triển |
| (4) Chuỗi theo tầng, mọi câu qua LLM gọi công cụ; câu đệm trước mốc 2 giây; tải trước ngữ cảnh | Một luồng; chỉ trả lời khi có kết quả thật; thay và dự phòng được từng khâu | Độ trễ vẫn phụ thuộc hai chặng đầu | **Chọn** |

**Quyết định và hệ quả.** Chọn phương án (4) để trợ lý chỉ xác nhận khi có kết quả thật và để mỗi khâu AI có nhà cung cấp dự phòng (mục 4.7). Đổi lại, độ trễ không thấp hơn tổng thời gian của hai chặng đầu và chỉ được bù một phần bằng câu đệm (TP-1, mục 4.10); kết quả đo ở mục 6.4 cho thấy cái giá này là có thật: tiêu chí chỉ đạt sát ngưỡng và đạt nhờ câu đệm.

## 4.3. Kiến trúc tổng thể trên AWS

Theo cách Bass et al. (2021) phân biệt cấu trúc tĩnh với hành vi động, kiến trúc được trình bày bằng mô hình cấu trúc (Hình 4.1) và mô hình luồng hành vi (Bảng 4.4; hình vẽ ở Phụ lục E). Đây là kiến trúc đích; trạng thái triển khai thực tế nêu ở mục 5.6.1.

### 4.3.1. Kiến trúc tổng thể

Hình 4.1 được vẽ theo quy ước sơ đồ kiến trúc AWS: sáu lớp xếp thành sáu cột theo đường đi của yêu cầu, cột thứ bảy là các dịch vụ bên ngoài, thành phần dùng chung nằm ở dải Cross-cutting Concerns; nét đứt là kết nối phụ trợ, hộp xám viền nét đứt là hệ thống ngoài AWS.

![Hình 4.1](../diagrams/H4_1_aws_architecture.png)

**Hình 4.1.** Kiến trúc tổng thể của hệ thống trên AWS theo microservices

**Lớp máy khách** gồm ứng dụng tài xế, trang quản trị và trang giám sát (tệp tĩnh trên Amazon S3); khách hàng dùng điện thoại thường. **Lớp truyền thông thời gian thực** nằm ngoài AWS: LiveKit Cloud truyền âm thanh với ứng dụng (WebRTC) và nối cuộc gọi điện thoại qua Twilio (SIP), chi tiết ở Hình 4.9. Ở **lớp hội thoại AI**, Dịch vụ Liên lạc hội thoại thời gian thực chạy trên ECS Fargate và gọi STT, LLM, TTS của nhà cung cấp AI bên ngoài, mỗi khâu có thể khai báo nhà cung cấp chính và dự phòng. Ở **lớp cổng API**, API Gateway là cửa vào duy nhất, kèm cổng WebSocket để đẩy thông báo. **Lớp microservices** gồm năm dịch vụ nghiệp vụ chạy trên Lambda; tính cả dịch vụ hội thoại, hệ thống có sáu dịch vụ (Bảng 4.5). **Lớp dữ liệu** gồm bảng DynamoDB riêng của từng dịch vụ và Redis (tùy chọn) làm bộ nhớ đệm ngắn hạn của Dịch vụ Chuyến đi và Điều phối giữa các lần chạy Lambda (phiên đang mở, thông báo chờ phát, ngữ cảnh); trạng thái phiên của tác nhân (mục 4.6.3) không nằm ở Redis. Dải Cross-cutting Concerns gồm CloudWatch Logs, IAM và JWT, EventBridge Scheduler và CloudFormation.

**Giao thức kết nối.** Lời gọi giữa các dịch vụ cũng đi qua API Gateway kèm JWT dịch vụ và được xác thực giống như lời gọi từ người dùng. Tài nguyên AWS đặt tại vùng ap-southeast-1; tác nhân chỉ mở kết nối chiều ra. Vì Lambda không giữ trạng thái, bảng ws-connections lưu cặp mã kết nối WebSocket và định danh người dùng.

### 4.3.2. Mô hình luồng hành vi theo nhóm người sử dụng

Mô hình luồng hành vi cho biết mỗi nhóm người sử dụng đi qua những thành phần nào của Hình 4.1. Bảng 4.4 tóm tắt theo nhóm và dẫn tới biểu đồ tuần tự tương ứng ở mục 4.5. Hình vẽ từng nhóm trên nền kiến trúc tổng thể, cùng bảng 29 luồng được đánh số, nằm ở Phụ lục E (Hình E.1 đến Hình E.4, Bảng E.1).

**Bảng 4.4.** Các luồng hành vi chính theo nhóm người sử dụng

| Nhóm người dùng | Việc chính | Thành phần đi qua | Hình | Biểu đồ tuần tự |
|---|---|---|---|---|
| Tài xế | Đăng nhập; mở phiên trợ lý; hội thoại và thực hiện nghiệp vụ; gọi và nhắn tin cho khách; nghe tóm tắt cuộc gọi | Ứng dụng, cổng API, năm dịch vụ (trừ Giám sát vận hành), LiveKit, nhà cung cấp AI | E.1 | S1, S2, S3, S5, S6 |
| Khách hàng | Nghe cuộc gọi từ tài xế hoặc tác nhân; nhận tin nhắn SMS | Điện thoại thường, Twilio, LiveKit, tác nhân | E.2 | S5 |
| Điều phối viên | Quản lý tài khoản và chuyến; mời tài xế nhận chuyến; xem nhật ký cuộc gọi | Trang quản trị, cổng API, Định danh, Chuyến đi và Điều phối, Nhật ký cuộc gọi | E.3 | S4, S6 |
| Quản trị viên hệ thống | Xem tình trạng dịch vụ và nhật ký; xem báo cáo ngày | Trang giám sát, cổng API, Giám sát vận hành | E.4 | S7 |

**Luồng của tài xế.** Khi tài xế nói "nhận chuyến này", mô hình chọn công cụ, tác nhân gọi API, Dịch vụ Chuyến đi và Điều phối ghi trạng thái confirmed rồi đẩy thông báo tới ứng dụng; chỉ khi API thành công, tác nhân mới xác nhận bằng lời.

**Luồng của khách hàng.** Khách đặt xe qua tổng đài và điều phối viên tạo chuyến trên trang quản trị; sau đó, khách chỉ tương tác qua điện thoại thường; ở chế độ tác nhân gọi thay hoặc gọi nền, tác nhân trao đổi với khách qua Twilio và lưu bản ghi.

**Luồng của điều phối viên.** Mọi thao tác trên trang quản trị đi qua cổng API; thao tác mời tài xế nhận chuyến sẽ khởi tạo cuộc gọi hoặc gửi thông báo vào phiên đang mở (S4).

**Luồng của quản trị viên hệ thống.** Trang giám sát đọc tình trạng dịch vụ, cấu hình tác nhân, nhật ký và báo cáo ngày qua Dịch vụ Giám sát vận hành. Quản trị viên không tham gia hội thoại và không đọc trực tiếp dữ liệu chuyến đi.

## 4.4. Phân chia hệ thống thành các dịch vụ

Ranh giới dịch vụ được xác định theo năng lực nghiệp vụ (Newman, 2021): mỗi dịch vụ sở hữu một năng lực cùng dữ liệu tương ứng, dịch vụ khác chỉ truy cập qua API (Bảng 4.5). Dịch vụ Giám sát vận hành chỉ lưu báo cáo tổng hợp; dữ liệu nguồn thuộc Dịch vụ Nhật ký cuộc gọi.

**Bảng 4.5.** Phân chia dịch vụ

| Dịch vụ | Năng lực nghiệp vụ | Dữ liệu sở hữu | Nền tảng | Yêu cầu |
|---|---|---|---|---|
| Định danh | Tài khoản, đăng nhập, cài đặt, khóa tài khoản | accounts, driver-settings | Lambda | FR-Q03; NFR-05; CON-03 |
| Chuyến đi và Điều phối | Chuyến, ngữ cảnh, phiên, mời chuyến, cuộc gọi, nhắc việc, đẩy thông báo | trips, ws-connections; Redis | Lambda; API Gateway WebSocket | FR-T, FR-C, FR-W, FR-I, FR-E, FR-K, FR-Q01, FR-Q02, FR-Q04; NFR-02, NFR-03 |
| Liên lạc bằng tin nhắn | SMS; sự kiện nhà cung cấp thoại | channel-events | Lambda | FR-C03, FR-K03; NFR-04 |
| Nhật ký cuộc gọi | Bản ghi, tóm tắt, chỉ số phiên | call-records | Lambda | FR-C05, FR-Q05, FR-O01; NFR-04 |
| Giám sát vận hành | Tình trạng dịch vụ, cấu hình tác nhân, nhật ký, báo cáo ngày | daily-reports | Lambda; EventBridge Scheduler | FR-S01 đến FR-S03, FR-O01, FR-O02; CON-04 |
| Liên lạc hội thoại thời gian thực | STT – LLM gọi công cụ – TTS | Chỉ trạng thái phiên | ECS Fargate | FR-T, FR-C, FR-W, FR-I, FR-E, FR-F, FR-L, FR-K, FR-A02; NFR-01 đến NFR-04; CON-01 |

FR-A01 (từ khóa đánh thức) không thuộc dịch vụ nào: ứng dụng nhận dạng từ khóa ngay trên thiết bị rồi mở phiên như khi chạm nút Czen (mục 5.5).

## 4.5. Biểu đồ tuần tự cho các luồng chính

Bảy biểu đồ tuần tự (sequence diagram), ký hiệu S1 đến S7, lần lượt mô tả bảy luồng chính ở mục 4.5.1 đến 4.5.7; ký hiệu ghi ở chú thích hình. Dịch vụ chủ trì từng luồng là: Định danh (S1); Chuyến đi và Điều phối (S2, S4, S5, trong đó S5 có thêm Liên lạc bằng tin nhắn); Liên lạc hội thoại thời gian thực (S3); Nhật ký cuộc gọi (S6); Giám sát vận hành (S7). Mỗi biểu đồ thể hiện thông điệp, mã lỗi và thời gian chờ; vị trí hiện thực từng luồng nêu ở Bảng 5.6.

### 4.5.1. Đăng nhập

![Hình 4.2](../diagrams/H4_S1_identity_login.png)

**Hình 4.2.** Biểu đồ tuần tự S1: đăng nhập tài xế và phát hành JWT

Ứng dụng gửi vai trò, số điện thoại và mật khẩu; dịch vụ so khớp mật khẩu với giá trị băm bcrypt, ký access token (hạn 15 phút) và refresh token (hạn 30 ngày), lưu giá trị băm của refresh token để có thể thu hồi. Trường hợp sai mật khẩu và trường hợp tài khoản không tồn tại đều trả về cùng một lỗi để không tiết lộ tài khoản có tồn tại hay không.

### 4.5.2. Khởi tạo phiên trợ lý trong ứng dụng

![Hình 4.3](../diagrams/H4_S2_voice_session.png)

**Hình 4.3.** Biểu đồ tuần tự S2: khởi tạo phiên trợ lý trong ứng dụng

Khi ứng dụng yêu cầu token thoại, dịch vụ dùng lại phiên đang mở hoặc tạo phòng mới trên LiveKit Cloud, phân công tác nhân rồi ký token LiveKit. Tác nhân phân loại phiên (mục 4.6.4), chào tài xế ngay rồi tải chuyến đi, thu nhập và cài đặt vào trạng thái phiên; nếu tải lỗi, tác nhân vẫn trả lời và tải lại khi cần.

### 4.5.3. Xử lý một lượt hội thoại

![Hình 4.4](../diagrams/H4_S3_voice_turn.png)

**Hình 4.4.** Biểu đồ tuần tự S3: một lượt hội thoại có gọi công cụ, câu đệm và dự phòng

Khi tài xế báo đã đón khách, tác nhân gửi lịch sử hội thoại và danh sách công cụ tới LLM; nếu tới giây 1,6 LLM chưa sinh ra gì, tác nhân mở đầu câu trả lời bằng câu đệm (mục 4.6.2). Mô hình chọn công cụ update_trip_status; dịch vụ kiểm tra vị trí GPS của tài xế cách điểm đón không quá 200 m rồi mới ghi vào bảng trips; tác nhân chỉ xác nhận khi có kết quả thật. Nếu STT, LLM hoặc TTS lỗi, tác nhân chuyển sang nhà cung cấp dự phòng; nếu API lỗi, tác nhân báo không cập nhật được và phiên tiếp tục.

### 4.5.4. Mời nhận chuyến qua cuộc gọi điện thoại

![Hình 4.5](../diagrams/H4_S4_trip_offer.png)

**Hình 4.5.** Biểu đồ tuần tự S4: mời tài xế nhận chuyến qua cuộc gọi điện thoại

Khi điều phối viên giao chuyến cho tài xế đang có phiên mở, chuyến mới được báo vào phòng hiện có. Nếu không, dịch vụ tạo phòng mang metadata chuyến, phân công tác nhân và tạo người tham gia SIP để LiveKit quay số qua Twilio. Tác nhân đọc điểm đón và hỏi tài xế có nhận chuyến không. Phiên này chỉ có hai công cụ confirm_trip và reject_trip; kết quả được ghi vào chuyến và đẩy tới ứng dụng.

### 4.5.5. Gọi khách hàng và gửi tin nhắn

![Hình 4.6](../diagrams/H4_S5_customer_call.png)

**Hình 4.6.** Biểu đồ tuần tự S5: gọi khách hàng theo ba chế độ và gửi tin nhắn SMS

Ở hai chế độ *tác nhân gọi thay* và *nói trực tiếp*, khách được nối vào phòng của tài xế; ở chế độ *gọi nền*, cuộc gọi dùng phòng riêng và tóm tắt được gửi về khi kết thúc. Tin nhắn đi qua Dịch vụ Liên lạc bằng tin nhắn tới Twilio, trạng thái giao tin trả về qua webhook; số điện thoại ngoài chuyến phải được tài xế xác nhận trước. Khi gửi SMS thất bại, dịch vụ trả lỗi kèm mã Twilio (nếu có) và tác nhân báo không gửi được (Bảng 5.2 minh họa một lần trả về mã 503).

### 4.5.6. Ghi nhật ký và tóm tắt cuộc gọi

![Hình 4.7](../diagrams/H4_S6_call_records.png)

**Hình 4.7.** Biểu đồ tuần tự S6: lưu bản ghi hội thoại và tra cứu tóm tắt cuộc gọi

Khi phiên kết thúc, tác nhân gửi bản ghi, tóm tắt do LLM sinh và chỉ số phiên (mục 5.3.6) tới Dịch vụ Nhật ký cuộc gọi để lưu vào bảng call-records, với ngày ghi theo giờ Việt Nam. Truy vấn tóm tắt chỉ lấy bản ghi mới nhất của chính tài xế đó. Nếu dịch vụ lỗi, bản ghi được ghi vào nhật ký của tác nhân và phiên không bị ảnh hưởng.

### 4.5.7. Lập báo cáo vận hành ngày

![Hình 4.8](../diagrams/H4_S7_daily_report.png)

**Hình 4.8.** Biểu đồ tuần tự S7: lập báo cáo vận hành ngày từ bản ghi và chỉ số phiên

EventBridge Scheduler kích hoạt dịch vụ hằng ngày lúc 00:15 giờ Việt Nam (quản trị viên cũng có thể yêu cầu lập lại). Dịch vụ tổng hợp số phiên, độ trễ trung bình, P50, P95, tỷ lệ gọi công cụ thành công và lỗi theo loại; một mẫu các cặp câu hỏi – trả lời được mô hình chấm (LLM) gán nhãn correct, incorrect hoặc unclear. Báo cáo lưu theo khóa report_date; trang giám sát hiển thị báo cáo và xu hướng 7 ngày (Hình C.15, Hình C.16). Nếu thiếu khóa API của mô hình chấm thì phần chấm được bỏ qua và ghi chú trong báo cáo.

## 4.6. Thiết kế Dịch vụ Liên lạc hội thoại thời gian thực

Tài xế dùng trợ lý qua hai kênh, và hai kênh chỉ khác nhau ở lớp kết nối (Hình 4.9). Trong ứng dụng, âm thanh đi giữa điện thoại của tài xế và LiveKit Cloud bằng WebRTC. Với cuộc gọi điện thoại (gọi mời tài xế nhận chuyến ở S4, gọi khách hàng ở S5), LiveKit quay số qua SIP trunk của Twilio, và cuộc gọi được nối vào phòng bằng SIP. Cả hai đường đều dẫn vào một phòng LiveKit, nơi tác nhân hội thoại tham gia như một bên của phòng.

![Hình 4.9|h=6.5](../diagrams/H4_3_channels.png)

**Hình 4.9.** Hai kênh kết nối (WebRTC và SIP) cùng dẫn về một phòng LiveKit và một tác nhân hội thoại

WebRTC và SIP chỉ vận chuyển âm thanh. Việc gọi STT, LLM và TTS do tác nhân thực hiện qua API của nhà cung cấp AI; nghiệp vụ được thực hiện bằng lời gọi công cụ tới các dịch vụ nghiệp vụ qua API Gateway (CON-01). Nhờ vậy, chuỗi xử lý (mục 4.6.2), trạng thái phiên (mục 4.6.3) và các công cụ dùng chung cho cả hai kênh; điểm khác duy nhất là tập công cụ theo loại phiên (mục 4.6.4). Mục 4.6.1 trình bày cấu trúc bên trong của tác nhân.

### 4.6.1. Thiết kế tác nhân hội thoại

Tác nhân hội thoại (conversational agent), gọi tắt là tác nhân, là chương trình chạy trong Dịch vụ Liên lạc hội thoại thời gian thực. Tác nhân tham gia phòng LiveKit như một bên của cuộc hội thoại, nghe tài xế, quyết định việc cần làm, gọi công cụ và trả lời bằng giọng nói. Tác nhân do luận văn tự phát triển bằng Python, không dùng một sản phẩm trợ lý hay tác nhân dựng sẵn nào. Luận văn dùng lại hai nhóm thành phần có sẵn. Nhóm thứ nhất là thư viện mã nguồn mở LiveKit Agents (LiveKit Inc., n.d.), cung cấp khung chạy: tiến trình worker nhận việc khi có phòng mới, phiên AgentSession nối các khâu phát hiện giọng nói (VAD), STT, LLM, TTS theo luồng, cơ chế ngắt lời, cơ chế khai báo công cụ và bộ chuyển dự phòng FallbackAdapter. Nhóm thứ hai là các mô hình STT, LLM, TTS của nhà cung cấp (Bảng 6.2), được gọi qua API; luận văn không huấn luyện lại hay tinh chỉnh mô hình. Các thành phần còn lại, chuyên biệt hóa khung chạy thành trợ lý cho tài xế, do luận văn thiết kế và hiện thực (Bảng 4.6, Hình 4.10).

**Bảng 4.6.** Phân định thành phần có sẵn và thành phần luận văn tự phát triển trong tác nhân

| Thành phần | Trên Hình 4.10 | Có sẵn (dùng lại) | Luận văn tự phát triển |
|---|---|---|---|
| Khung chạy và chuỗi xử lý | Nền | LiveKit Agents: worker (tiến trình nhận việc), AgentSession, Silero VAD, ngắt lời, sinh trước câu trả lời | Cấu hình lượt hội thoại cho tiếng Việt (khoảng lặng chờ 0,25–0,55 giây, mục 4.10); nạp sẵn VAD và gói ngôn ngữ khi khởi động tiến trình |
| Định tuyến phiên | ① | – | Phân loại phiên theo tên phòng và metadata; chọn tác nhân, tập công cụ và ngôn ngữ (mục 4.6.4) |
| Các tác nhân | ② | Lớp Agent cơ sở | Ba tác nhân (tài xế, gọi khách, lắng nghe), mỗi tác nhân có lời nhắc tiếng Việt và tiếng Anh cùng tập công cụ riêng; chuyển giao giữa các tác nhân |
| Kiểm soát lượt | ③ | – | Câu đệm (mục 4.6.2); xác nhận hai bước, lớp chặn cuộc gọi nhầm (mục 5.3.2); xử lý im lặng (mục 5.3.5) |
| Công cụ | ④ | Cơ chế khai báo công cụ | 42 công cụ của tài xế (Phụ lục A) |
| Trạng thái phiên | ⑤ | Vùng dữ liệu của phiên | Nội dung, tải trước và làm mới (mục 4.6.3) |
| Mô-đun gọi API | ⑥ | – | Một mô-đun duy nhất gọi các dịch vụ nghiệp vụ qua API Gateway (mục 5.3.3) |
| Đầu ra giọng nói | ⑦ | TTS của nhà cung cấp | Chuẩn hóa văn bản thành dạng đọc: số điện thoại, số tiền, biển số, từ viết tắt (mục 5.3.4) |
| Quan sát | ⑧ | – | Chỉ số phiên, bản ghi, nhật ký gắn mã phòng (mục 5.3.6) |
| Lớp nhà cung cấp AI | ⑨ | STT, LLM, TTS của nhà cung cấp; FallbackAdapter | Hàm khởi tạo theo cấu hình; chuỗi dự phòng cho từng khâu (mục 5.3.4) |

![Hình 4.10|h=11](../diagrams/H4_agent_components.png)

**Hình 4.10.** Thành phần của tác nhân hội thoại: khung chạy có sẵn và chín thành phần do luận văn phát triển

Hình 4.10 chia tác nhân thành chín thành phần tự phát triển, đặt trên khung LiveKit Agents. Bộ định tuyến phiên (①) đọc tên phòng và metadata để xác định loại phiên và ngôn ngữ. Từ đó, tác nhân ứng với loại phiên (②) được khởi tạo, gồm lời nhắc hệ thống và tập công cụ được phép. Bộ công cụ (④) đọc trạng thái phiên (⑤) trước; khi thiếu dữ liệu hoặc khi cần ghi, công cụ gọi các dịch vụ nghiệp vụ qua mô-đun gọi API (⑥), nên tác nhân không truy cập cơ sở dữ liệu (CON-01). Bộ kiểm soát lượt (③) can thiệp vào từng lượt: chèn câu đệm vào luồng trả lời khi LLM chưa kịp sinh nội dung, chặn thao tác rủi ro chưa được xác nhận, và hỏi lại hoặc kết thúc phiên khi tài xế im lặng. Trước khi tới TTS, câu trả lời được chuẩn hóa thành dạng đọc (⑦). Lớp nhà cung cấp AI (⑨) tách tác nhân khỏi nhà cung cấp cụ thể, và bộ quan sát (⑧) ghi chỉ số, bản ghi để phục vụ báo cáo ngày.

Mỗi phiên có đúng một tác nhân đang hoạt động tại mỗi thời điểm. Tác nhân của tài xế dùng cho cả phiên trong ứng dụng và phiên mời nhận chuyến, hai phiên này khác nhau ở lời nhắc và tập công cụ. Luận văn không dùng mô hình nhiều tác nhân phối hợp, vì mỗi lần chuyển qua một tác nhân trung gian lại thêm một lần gọi LLM vào độ trễ của lượt (NFR-02). Chuyển giao (handoff) chỉ xảy ra khi tài xế gọi khách từ trong phòng của mình (mục 3.3.1, S5), với hai chế độ. Ở chế độ tác nhân gọi thay, phiên chuyển sang tác nhân gọi khách, có lời nhắc và công cụ riêng để trao đổi với khách. Ở chế độ nói trực tiếp, phiên chuyển sang tác nhân lắng nghe, tác nhân này im lặng khi tài xế và khách nói chuyện và chỉ có một công cụ để kết thúc cuộc gọi khi tài xế nói cụm từ kết thúc. Khi cuộc gọi kết thúc, phiên trả lại tác nhân của tài xế kèm tóm tắt cuộc gọi. Ở chế độ gọi nền, tác nhân gọi khách chạy trong một phòng riêng, tức một phiên khác, nên phiên của tài xế không chuyển giao.

Vòng đời một phiên gồm bốn bước. (1) Khi phòng được tạo, LiveKit giao việc cho một tiến trình worker; tiến trình này đã nạp sẵn VAD và gói ngôn ngữ. (2) Bộ định tuyến xác định loại phiên; tác nhân khởi tạo AgentSession với STT, LLM, TTS cùng chuỗi dự phòng, rồi tải trước ngữ cảnh vào trạng thái phiên (S2). (3) Ở mỗi lượt, lời tài xế đi qua STT; LLM nhận lịch sử hội thoại và tập công cụ, chọn công cụ hoặc trả lời trực tiếp; kết quả công cụ được đưa lại cho LLM để soạn câu trả lời, câu trả lời được chuẩn hóa rồi chuyển sang TTS (S3). (4) Khi phiên kết thúc, tác nhân gửi bản ghi, tóm tắt và chỉ số phiên tới Dịch vụ Nhật ký cuộc gọi (S6), rồi xóa trạng thái phiên. Mã nguồn của tác nhân nằm trong thư mục src/backend/llm-orchestrator của kho mã nguồn; vị trí của từng thành phần được ghi trong tệp nguồn của Hình 4.10 (docs/diagrams/gen_drawio_agent.py).

### 4.6.2. Chuỗi xử lý và câu đệm

Mỗi phát ngôn đi qua chuỗi STT, LLM kèm gọi công cụ và TTS (Hình 4.11). Nếu tới giây 1,6 kể từ lúc tài xế dứt lời mà LLM chưa sinh ra gì, tác nhân mở đầu câu trả lời bằng một câu đệm ngắn rồi nói tiếp nội dung khi có. Câu đệm được chọn ngẫu nhiên trong năm câu như "Đợi mình một chút", "Để mình xem nhé", "Mình kiểm tra ngay" và không lặp lại câu vừa dùng, để tài xế không nghe một câu đều đều ở mọi lượt chậm; nếu LLM kịp trả lời trước mốc này thì không có câu đệm. Câu đệm không chứa dữ liệu nghiệp vụ và được phát tối đa một lần mỗi lượt. Ngoài cơ chế chính này, mỗi lượt còn hẹn một câu đệm dự phòng ở mốc 1,8 giây, phát như một lời nói riêng; câu đệm dự phòng tự hủy khi câu đệm chính đã phát hoặc khi câu trả lời đã bắt đầu. Mốc 1,6 giây được chọn để âm thanh của câu đệm tới trước ngưỡng 2 giây của NFR-02 (mục 6.4). Ngữ cảnh phiên và gói ngôn ngữ được nạp sẵn để lượt đầu không bị chậm.

![Hình 4.11](../diagrams/H4_2_turn_pipeline.png)

**Hình 4.11.** Chuỗi xử lý một lượt: STT, LLM gọi công cụ, TTS, câu đệm, dự phòng

### 4.6.3. Trạng thái phiên hội thoại

Trạng thái phiên (session state) là dữ liệu tác nhân giữ trong bộ nhớ suốt phiên và xóa khi phiên kết thúc (Bảng 4.7); dữ liệu gốc nằm ở các dịch vụ nghiệp vụ. Công cụ tra cứu đọc trạng thái phiên trước và chỉ gọi API khi thiếu dữ liệu; công cụ ghi luôn gọi API. Tác nhân không tự tạo dữ liệu nghiệp vụ.

**Bảng 4.7.** Nội dung trạng thái phiên hội thoại

| Nhóm | Nội dung | Mục đích |
|---|---|---|
| Hồ sơ và cài đặt | Chế độ gọi mặc định, nhắc khách khi gần điểm đón | Cá nhân hóa |
| Chuyến đi | Chuyến sắp tới, hiện tại, lịch sử gần đây | Trả lời, cập nhật chuyến |
| Thu nhập | Trong ngày, theo kỳ | Trả lời về thu nhập |
| Cuộc gọi | Đang diễn ra, gần nhất | Tránh gọi chồng; đọc tóm tắt |
| Hành động chờ xác nhận | Hủy chuyến, số điện thoại chờ xác nhận | Xác nhận hai bước |

### 4.6.4. Phân loại phiên và tập công cụ

Tác nhân xác định loại phiên từ tên phòng và metadata; mỗi loại có tập công cụ riêng (Bảng 4.8). Cách làm này hiện thực FR-L03 và giảm rủi ro chọn nhầm công cụ, chẳng hạn phiên mời nhận chuyến không có công cụ hủy chuyến.

**Bảng 4.8.** Loại phiên và tập công cụ

| Loại phiên | Nhận biết | Tập công cụ |
|---|---|---|
| Tài xế trong ứng dụng | Phòng driver-… không có metadata chuyến | 42 công cụ của tài xế (Phụ lục A) |
| Mời nhận chuyến | Phòng driver-… có metadata chuyến (qua SIP kèm sip_identity) | confirm_trip, reject_trip |
| Gọi khách nền | Phòng custcall-… | Tác nhân riêng trao đổi với khách |
| Khách hàng tự đặt xe trên web (ngoài phạm vi) | Phòng customer-… | 7 công cụ; ngoài mô hình nghiệp vụ |

Trong ba chế độ gọi khách (mục 3.3.1, S5), chế độ nói trực tiếp khác hai chế độ còn lại ở chỗ tác nhân im lặng cho tới khi tài xế nói cụm từ kết thúc.

## 4.7. Thiết kế cho khả năng phục hồi, bảo mật và khả năng quan sát

Bảng 4.9 tổng hợp các cơ chế đáp ứng NFR-04, NFR-05, CON-03, CON-04, FR-L02, FR-O01 cùng chiến thuật tương ứng (Bảng 3.8).

**Bảng 4.9.** Cơ chế thiết kế cho khả năng phục hồi, bảo mật và khả năng quan sát

| Cơ chế | Mô tả | Chiến thuật | Yêu cầu |
|---|---|---|---|
| Thời gian chờ khi gọi API | 8 giây với phần lớn API chuyến đi, 25 giây với API khởi tạo cuộc gọi; lỗi được chuyển thành câu thông báo ngắn | Giới hạn thời gian thực thi | NFR-04 |
| Dự phòng nhà cung cấp AI | STT, LLM, TTS có chuỗi dự phòng; lỗi thì chuyển và ghi nhật ký | Dự phòng thay thế | NFR-04 |
| Cô lập dịch vụ phụ trợ | Lỗi bản ghi, tin nhắn, phân công tác nhân không dừng hội thoại | Suy giảm có kiểm soát | NFR-04 |
| Tự khôi phục bản sao tác nhân | ECS duy trì số bản sao; phòng mất tác nhân được phân công lại khi xin lại token (S2); chưa đo đầu cuối (mục 6.9) | Nhịp tim; dự phòng | NFR-04 |
| Xử lý im lặng | Sau 15 giây im lặng, tác nhân hỏi lại một lần; nếu vẫn im lặng thì kết thúc phiên | Giám sát phiên | FR-L02, NFR-04 |
| Định danh tập trung | Chỉ Định danh phát hành JWT đăng nhập; xác minh bằng khóa dùng chung; gọi nội bộ bằng token dịch vụ ngắn hạn | Xác thực, phân quyền đối tượng truy cập | NFR-05, CON-03 |
| Bảo vệ bí mật | Ẩn tham số bí mật trong hạ tầng dạng mã; IAM riêng từng dịch vụ | Giới hạn truy cập, giới hạn phơi lộ | NFR-05 |
| Nhật ký gắn mã phòng | Mọi dòng nhật ký gắn mã phòng; che dữ liệu cá nhân (mục 6.10) | Lưu vết để kiểm tra lại | CON-04, NFR-05 |
| Chỉ số phiên và báo cáo ngày | Chỉ số phiên gửi kèm bản ghi, tổng hợp theo ngày | Giám sát | NFR-04, FR-O01 |

## 4.8. Thiết kế cho tính khả dụng

Tính khả dụng (NFR-01) được thiết kế ở hai mức: mức kiến trúc dùng các chiến thuật khả dụng ở Bảng 3.8 (hủy bỏ, mô hình tác vụ, mô hình người dùng, mô hình hệ thống); mức tương tác được đối chiếu với 10 nguyên tắc của Nielsen (1994) và chủ yếu hiện thực bằng lời thoại (Bảng 4.10, Hình 4.12).

**Bảng 4.10.** Đối chiếu thiết kế trợ lý với 10 nguyên tắc khả dụng của Nielsen

| STT | Nguyên tắc | Thiết kế tương ứng |
|---|---|---|
| 1 | Hiển thị trạng thái hệ thống | Biểu tượng trạng thái (Hình 4.12a); câu đệm khi câu trả lời chưa sẵn sàng |
| 2 | Tương thích với thế giới thực | Dùng từ ngữ quen thuộc với tài xế; tiếng Việt hoặc tiếng Anh (Hình 4.12c) |
| 3 | Quyền kiểm soát và tự do | Có thể từ chối ở bước xác nhận; kết thúc phiên bằng lời; thoát nói trực tiếp bằng cụm từ kết thúc |
| 4 | Nhất quán và tuân theo chuẩn | Cùng nghiệp vụ trong ứng dụng, qua cuộc gọi điện thoại và ở hai ngôn ngữ; cùng mẫu xác nhận |
| 5 | Ngăn ngừa lỗi | Xác nhận hai bước khi hủy chuyến, báo khách vắng, liên lạc số ngoài chuyến; công cụ theo loại phiên |
| 6 | Nhận biết thay vì phải nhớ | Trạng thái phiên giữ sẵn chuyến, khách; hiện lời thoại (Hình 4.12b) |
| 7 | Linh hoạt và hiệu quả | Từ khóa đánh thức (Hình 4.12d); chế độ gọi mặc định (Hình 4.12c) |
| 8 | Thẩm mỹ và tối giản | Mỗi lượt một ý; khi tra lịch, chỉ nói số chuyến trước |
| 9 | Nhận biết, chẩn đoán, khôi phục lỗi | API lỗi thì thông báo ngắn; nghe không rõ thì hỏi lại |
| 10 | Trợ giúp và tài liệu | Hỏi cách dùng bằng lời; trả lời theo sổ tay |

![Hình 4.12|h=7](thesis_screenshots/H4_ux_usability.png)

**Hình 4.12.** Giao diện trợ lý: (a) trạng thái; (b) lời thoại; (c) cài đặt; (d) từ khóa đánh thức

Bộ giao diện đầy đủ và luồng màn hình (screen flow) cho từng nhóm người sử dụng (actor) của hệ thống được tổ chức trong thư mục design của kho mã nguồn (https://github.com/nexgenspeak-max/AI-Powered-Driver-Assistant/tree/master/design), kèm tệp README.md. Cùng bộ ảnh màn hình và bốn sơ đồ luồng này được xếp theo nhóm người sử dụng trên Figma (https://www.figma.com/design/LpzMSR0au7GgBAxSu5NkZ7) để xem trực tuyến. Mỗi màn hình có một mã: ứng dụng tài xế có 21 màn hình (D01–D21, gồm hai lớp phủ là bảng mời nhận chuyến và khung trợ lý), trang quản trị của điều phối viên có 7 màn hình (A01–A07), trang giám sát của quản trị viên hệ thống có 10 màn hình (S01–S10). Khách hàng không dùng ứng dụng trong phạm vi luận văn mà tương tác qua cuộc gọi điện thoại và SMS, nên luồng của khách hàng được vẽ dưới dạng các trạng thái của cuộc gọi (C1–C6). Trong sơ đồ của ba ứng dụng, mỗi mũi tên ứng với một lệnh điều hướng có trong mã nguồn; sơ đồ của khách hàng thể hiện các trạng thái của cuộc gọi, vì khách không dùng ứng dụng. Hình 4.13 là luồng màn hình của ứng dụng tài xế; sơ đồ của ba nhóm còn lại và ảnh của từng màn hình nằm trong thư mục design.

![Hình 4.13|h=17](../../design/flows/screen_flow_driver.png)

**Hình 4.13.** Luồng màn hình của ứng dụng tài xế (D01–D21)

## 4.9. Đối chiếu yêu cầu với thiết kế

Bảng 4.11 liên kết từng yêu cầu phi chức năng và FR-O01, FR-O02 với quyết định thiết kế và kịch bản đánh giá ở Chương 6.

**Bảng 4.11.** Đối chiếu yêu cầu phi chức năng với thiết kế

| Yêu cầu | Quyết định thiết kế | Thành phần / luồng | Kịch bản đánh giá |
|---|---|---|---|
| NFR-01 Tính khả dụng | Phân loại phiên; xác nhận hai bước; Nielsen (Bảng 4.10) | Tác nhân; ứng dụng | AC-14: danh mục kiểm tra khi lái (mục 6.7) |
| NFR-02 Hiệu năng | ADR-02; tải trước ngữ cảnh; tác nhân dài hạn trên Fargate | S2, S3 | AC-15: P50, P95 độ trễ (mục 6.4) |
| NFR-03 Khả năng mở rộng | ADR-01; nhân bản tác nhân; Lambda, DynamoDB tự mở rộng | ECS, Lambda | AC-16: SC-01 đến SC-03 (mục 6.8) |
| NFR-04 Khả năng phục hồi | Cô lập dịch vụ; dự phòng; thời gian chờ; tự khôi phục | S3, S6 | AC-17: RS-01 đến RS-05 (mục 6.9) |
| NFR-05 Bảo mật | Định danh tập trung; ẩn bí mật; IAM riêng | S1; Cross-cutting | AC-18: danh mục kiểm tra bảo mật (mục 6.10) |
| FR-O01, FR-O02 | Báo cáo ngày ở Giám sát vận hành; EventBridge | S7 | AC-13 (mục 6.11) |

## 4.10. Đánh giá kiến trúc và các điểm đánh đổi

Luận văn áp dụng ATAM (Architecture Tradeoff Analysis Method) ở dạng rút gọn (Kazman et al., 2000; Bass et al., 2021), gồm ba sản phẩm: cây tiện ích (utility tree) xếp hạng kịch bản theo mức quan trọng và mức khó đạt (C – cao, T – trung bình, Th – thấp); các điểm nhạy (sensitivity point) và điểm đánh đổi (tradeoff point); các rủi ro (risk) và không rủi ro (non-risk). Do không tổ chức các buổi làm việc với các bên liên quan, kịch bản và xếp hạng chỉ phản ánh đánh giá của tác giả. Bảng 4.12 trình bày kết quả; kịch bản và ngưỡng lấy từ Bảng 3.8. Mã ở cột đầu đọc như sau: U là kịch bản trong cây tiện ích, SP là điểm nhạy, TP là điểm đánh đổi, R là rủi ro, NR là không rủi ro.

**Bảng 4.12.** Cây tiện ích, điểm nhạy, điểm đánh đổi, rủi ro và không rủi ro

| Mã | Loại | Nội dung | Thuộc tính (quan trọng / khó) | Cách xử lý |
|---|---|---|---|---|
| U-1 | Kịch bản | NFR-02: P95 độ trễ ≤ 2 giây | Hiệu năng (C / C) | Đo P50, P95 theo chặng (mục 6.4) |
| U-2 | Kịch bản | NFR-04: LLM chính lỗi, dự phòng trả lời | Phục hồi (C / T) | RS-05 |
| U-3 | Kịch bản | NFR-04: API hoặc dịch vụ phụ trợ lỗi, phiên tiếp tục | Phục hồi (C / Th) | RS-01, RS-02, RS-04 |
| U-4 | Kịch bản | NFR-03: từ 1 lên 20 phiên, P95 tăng ≤ 20% | Mở rộng (T / T) | SC-01 đến SC-03 |
| U-5 | Kịch bản | NFR-05: chỉ Định danh phát hành JWT; nhật ký không có số điện thoại đầy đủ | Bảo mật (C / Th) | Kiểm tra bảo mật (mục 6.10) |
| U-6 | Kịch bản | NFR-01: 100% thao tác rủi ro có xác nhận | Khả dụng (C / Th) | Kiểm tra khi lái (mục 6.7) |
| SP-1 | Điểm nhạy | Thời gian LLM sinh token đầu | Hiệu năng | Đo riêng theo chặng (mục 6.4) |
| SP-2 | Điểm nhạy | Thời gian phát hiện kết thúc phát ngôn: khoảng lặng chờ (ngắn thì nhanh nhưng dễ ngắt lời tài xế) cộng thời gian STT trả kết quả cuối | Hiệu năng, khả dụng | Khoảng lặng chờ 0,25–0,55 giây; đo riêng theo chặng (mục 6.4) |
| TP-1 | Đánh đổi | Mọi lượt qua LLM (ADR-02) | Đúng chức năng ↔ hiệu năng | Bù bằng câu đệm: âm thanh đầu tới trong 2 giây, nội dung thì không (mục 6.4) |
| TP-2 | Đánh đổi | Thời gian chờ API (8–25 giây) | Phục hồi ↔ hiệu năng | Tránh báo lỗi giả khi mạng chậm |
| TP-3 | Đánh đổi | AI dự phòng (STT, LLM chờ tối đa 5 giây/lần thử) | Phục hồi ↔ chi phí, hiệu năng | Chấp nhận chi phí; đo RS-05 |
| TP-4 | Đánh đổi | API nghiệp vụ trên FaaS | Mở rộng ↔ khởi động nguội | Tải trước ngữ cảnh khi mở phiên |
| R-1 | Rủi ro | Hai chặng đầu (phát hiện kết thúc phát ngôn, token đầu của LLM) cộng lại vượt 2 giây | Hiệu năng | Đã xảy ra ở đợt đo đầu ngày 15/11/2026 (P95 2,58 giây); sau khi sửa câu đệm, P95 tới âm thanh đầu là 1,99 giây, sát ngưỡng (mục 6.4) |
| R-2 | Rủi ro | Một khóa bí mật JWT dùng chung | Bảo mật | Khóa bất đối xứng (hướng phát triển) |
| R-3 | Rủi ro | Một nhà cung cấp truyền thông | Phục hồi | Ngoài phạm vi nguyên mẫu |
| R-4 | Rủi ro | Chỉ một vùng AWS | Phục hồi | Chấp nhận ở nguyên mẫu |
| NR-1 | Không rủi ro | Dữ liệu riêng; tác nhân chỉ gọi API | Phục hồi, bảo trì | Lỗi không lan (RS-01, RS-02, RS-04) |
| NR-2 | Không rủi ro | Tác nhân chỉ kết nối chiều ra | Bảo mật | Không nhận kết nối vào |

Rủi ro lớn nhất là R-1, và nó đến từ hai chặng. Thời gian sinh token đầu của LLM (SP-1) thuộc về nhà cung cấp bên ngoài: lớp trừu tượng nhà cung cấp (mục 5.3.4) cho phép thay LLM mà không ảnh hưởng đến dịch vụ khác, nhưng kiến trúc không rút ngắn được thời gian này. Thời gian phát hiện kết thúc phát ngôn (SP-2) gồm hai phần: khoảng lặng chờ do hệ thống cấu hình (0,25–0,55 giây; rút ngắn nữa thì trợ lý dễ ngắt lời khi tài xế ngập ngừng) và thời gian nhà cung cấp STT trả kết quả cuối của câu, phần này chiếm gần hết chặng (mục 6.4) và cũng nằm ngoài hệ thống. Chương 6 kiểm chứng U-1 đến U-6, SP-1, SP-2, TP-1 đến TP-3, R-1 và NR-1; các mục còn lại (TP-4, R-2 đến R-4, NR-2) chưa được kiểm chứng riêng.

## Kết luận chương

Chương này đã chọn kiến trúc microservices dựa trên bốn yêu cầu phi chức năng NFR-02 đến NFR-05 (ADR-01; NFR-01 không phụ thuộc kiểu kiến trúc) và chọn chuỗi xử lý theo tầng, mọi lượt đi qua LLM gọi công cụ, kèm câu đệm phát trước mốc 2 giây (ADR-02). Hệ thống gồm sáu dịch vụ, mỗi dịch vụ sở hữu dữ liệu riêng; tài xế dùng trợ lý trong ứng dụng qua WebRTC và qua cuộc gọi điện thoại bằng SIP, cả hai kênh dùng chung một tác nhân và một bộ nghiệp vụ. Tác nhân do luận văn tự phát triển trên khung LiveKit Agents, gồm chín thành phần từ định tuyến phiên tới lớp nhà cung cấp AI; phần dùng lại chỉ là khung chạy và các mô hình STT, LLM, TTS. Đánh giá ATAM rút gọn cho thấy rủi ro lớn nhất là độ trễ (R-1), do thời gian phát hiện kết thúc phát ngôn và thời gian sinh token đầu của LLM cộng lại. Chương 5 trình bày phần hiện thực của thiết kế này; Chương 6 kiểm chứng nó bằng số đo.
