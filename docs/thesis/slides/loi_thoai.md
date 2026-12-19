# Lời thoại bảo vệ luận văn — Czen

Slide 1–31: trình bày chính. Slide 32–39: dự phòng khi Hội đồng hỏi. Lấy từ phần Notes của deck.

Demo: `bash run/demo.sh` để dựng; `bash run/demo.sh auto` để chạy tự động; `--cancel` cho kịch bản khách hủy chuyến.

### 1. Trang bìa


Kính thưa Hội đồng. Em là Trương Bá Chính, học viên chuyên ngành Kỹ thuật phần mềm. Hôm nay em xin trình bày luận văn "Phát triển trợ lý AI bằng giọng nói hỗ trợ tài xế xe công nghệ", thực hiện dưới sự hướng dẫn của TS. Lê Minh Đức. Phần trình bày khoảng 20 phút.

### 2. Nội dung trình bày


Phần trình bày gồm sáu phần, theo đúng cấu trúc luận văn: đặt vấn đề, cơ sở lý thuyết, yêu cầu và thiết kế, triển khai, thực nghiệm, và kết luận.

### 3. Tài xế phải thao tác điện thoại trong lúc lái
*01 · ĐẶT VẤN ĐỀ*

Động lực của đề tài là an toàn khi lái. Nghiên cứu SHRP 2 của Dingus và cộng sự phân tích hơn 900 vụ va chạm từ dữ liệu ghi trên xe của hơn 3.500 người lái: gần 90% có yếu tố người lái. IIHS tổng hợp rằng thao tác điện thoại làm nguy cơ va chạm tăng khoảng 2 đến 6 lần. Riêng nhóm tài xế làm qua nền tảng số, khảo sát IIHS 2022 cho thấy họ thường xuyên dùng ứng dụng khi lái nhiều gần gấp bốn lần những người lái khác. Trong quy trình gọi xe, tài xế là nhóm duy nhất phải thao tác trên hệ thống khi xe đang chạy, nên luận văn đặt tài xế làm người dùng ưu tiên.

### 4. Bài toán và bốn nhóm người sử dụng
*01 · ĐẶT VẤN ĐỀ*

Bài toán là thiết kế, triển khai và đánh giá một trợ lý giọng nói thực hiện nghiệp vụ thật qua gọi công cụ, ngoài việc trả lời bằng lời. Luận văn hướng tới mô hình hãng xe nhận đặt chuyến qua tổng đài điện thoại, có điều phối viên. Mô hình này có bốn nhóm người sử dụng; tài xế là nhóm ưu tiên vì là nhóm duy nhất thao tác khi lái. Ba nhóm còn lại cần thiết để trợ lý chạy được trong một quy trình thật. Hệ thống hoạt động trên hai kênh: trong ứng dụng qua WebRTC và qua cuộc gọi điện thoại thường qua SIP.

### 5. Mục tiêu và câu hỏi nghiên cứu
*01 · ĐẶT VẤN ĐỀ*

Luận văn trả lời bốn câu hỏi nghiên cứu. RQ1 hỏi về kiến trúc: microservices có đáp ứng khả năng mở rộng và phục hồi không. RQ2 hỏi về độ trễ phản hồi so với ngưỡng P95 không quá 2 giây, và chặng nào chi phối. RQ3 hỏi về tỷ lệ lỗi từ khi có nhiễu khoang xe. RQ4 hỏi về độ chính xác chọn công cụ và hoàn thành nghiệp vụ. Ngưỡng 2 giây là lựa chọn thiết kế của luận văn, không phải giá trị lấy trực tiếp từ tài liệu; cơ sở lựa chọn nằm ở mục 2.8.

### 6. Phương pháp: nghiên cứu khoa học thiết kế
*01 · ĐẶT VẤN ĐỀ*

Luận văn theo phương pháp nghiên cứu khoa học thiết kế: tạo tri thức bằng cách xây dựng một sản phẩm thiết kế rồi đánh giá nó. Sáu hoạt động theo Peffers và cộng sự được ánh xạ vào các chương. Chiến lược đánh giá chọn theo khung FEDS là "rủi ro kỹ thuật và hiệu quả", tức đánh giá trong điều kiện nhân tạo trước để phát hiện sớm rủi ro kỹ thuật. Em xin nói rõ: luận văn mới thực hiện giai đoạn này, cùng một số phiên hội thoại thật do em thực hiện; đánh giá với tài xế thật chưa có. Việc đánh giá kết hợp bốn cách như trên slide.

### 7. Chuỗi xử lý theo tầng và gọi công cụ
*02 · CƠ SỞ LÝ THUYẾT*

Trợ lý xử lý mỗi lượt qua ba khâu nối tiếp: nhận dạng giọng nói, mô hình ngôn ngữ kèm gọi công cụ, và tổng hợp giọng nói. Ưu điểm là thay được từng khâu độc lập; nhược điểm là độ trễ cộng dồn, trong khi hội thoại tự nhiên giữa người với người có khoảng lặng phổ biến chỉ 0 đến 200 mili-giây. Gọi công cụ còn chưa ổn định: trên τ-bench, ngay cả gpt-4o cũng hoàn thành dưới một nửa nhiệm vụ. Vì vậy luận văn dùng xác nhận hai bước cho thao tác rủi ro và đo hoàn thành theo trạng thái dữ liệu. Mô hình đầu cuối như Moshi nhanh hơn nhiều nhưng bản công bố chưa gọi được công cụ, nên luận văn giữ chuỗi theo tầng và bù bằng câu đệm. (khoảng 40 giây)

### 8. Khoảng trống nghiên cứu
*02 · CƠ SỞ LÝ THUYẾT*

Bảng này rút gọn từ Bảng 2.3 của luận văn. Các công trình gần nhất giải quyết từng phần: Strayer đo tải nhận thức khi dùng giọng nói trên xe; Gorilla và τ-bench nghiên cứu gọi công cụ nhưng trên văn bản; VoiceBench đánh giá trợ lý giọng nói; Moshi đạt độ trễ thấp nhưng không gọi công cụ; Lyu và cộng sự dùng LLM ở phía điều phối nền tảng. Luận văn nhắm vào chỗ giao nhau: trợ lý giọng nói thời gian thực thực hiện nghiệp vụ của tài xế qua gọi công cụ, chạy trên cả kênh điện thoại, và được đánh giá cả các thuộc tính chất lượng của hệ thống phân tán. Ô cuối ghi rõ phần đánh giá này mới làm trên môi trường mô phỏng. Hai dòng sản phẩm lấy từ mục 2.9.2: Grab đã có Driver AI Assistant cho tài xế, nói hoặc gõ để được tư vấn và soạn tin nhắn, nhưng bài công bố không nêu việc nhận chuyến hay cập nhật trạng thái chuyến; Green SM có Trợ lý Tài xế dạng gợi ý, cảnh báo trong ứng dụng, không nhắc tới giọng nói. Các sản phẩm này chạy với số lượng lớn tài xế, điều luận văn chưa có; khác biệt là luận văn dùng giọng nói để thực hiện nghiệp vụ chuyến đi qua công cụ, có cả kênh điện thoại cho hãng nhận chuyến qua tổng đài.

### 9. Vì sao các nền tảng lớn mới dừng ở trợ lý tư vấn?
*02 · CƠ SỞ LÝ THUYẾT*

Một câu hỏi tự nhiên là: nếu hữu ích như vậy, sao Grab hay Green SM chưa làm? Theo tài liệu công bố, các hãng đã có trợ lý cho tài xế nhưng dừng ở mức tư vấn và soạn tin nhắn. Các hãng không công bố lý do; đây là phân tích của em. Để giọng nói thực hiện nghiệp vụ thật thì phải vượt bốn rủi ro. Một, thao tác sai thì mất tiền: gọi công cụ của LLM chưa ổn định, nên luận văn có xác nhận hai bước và quy tắc 200 mét. Hai, độ trễ: người nói chuyện với nhau chỉ ngắt 0 đến 200 mili-giây, còn chuỗi STT, LLM, TTS cộng dồn hàng giây. Ba, tiếng Việt trong xe ồn làm sai đúng những chữ số và tên riêng mà nghiệp vụ cần. Bốn, chi phí: mỗi phiên tốn bộ nhớ và lượt gọi AI, nhân với hàng triệu tài xế. Bốn rủi ro này chính là bốn câu hỏi nghiên cứu của luận văn, và Chương 6 đo từng rủi ro trên nguyên mẫu. (khoảng 50 giây)

### 10. Phân tích yêu cầu
*03 · YÊU CẦU VÀ THIẾT KẾ*

Yêu cầu được xác định từ bốn chân dung người dùng, theo Wiegers và Cooper. Yêu cầu chức năng được tổ chức thành 18 use case, trong đó tài xế có 12. Năm yêu cầu phi chức năng được phân loại theo ISO/IEC 25010 bản 2023 và viết thành kịch bản thuộc tính chất lượng theo Bass, Clements và Kazman, mỗi kịch bản có thước đo cụ thể như trên bảng. 19 tiêu chí chấp nhận viết theo dạng Given – When – Then là căn cứ để Chương 6 kết luận đạt hay không đạt.

### 11. Lựa chọn kiểu kiến trúc (ADR-01)
*03 · YÊU CẦU VÀ THIẾT KẾ*

Hệ thống có hai loại tải khác nhau: tác nhân hội thoại chạy dài hạn, giữ kết nối âm thanh liên tục; còn API nghiệp vụ xử lý nhanh và không giữ trạng thái. Bốn phương án được so theo các yêu cầu phi chức năng. Thuần serverless không giữ được kết nối âm thanh dài nên không đáp ứng hiệu năng. Nguyên khối không mở rộng riêng được tác nhân và không cô lập lỗi. Microservices đáp ứng cả bốn yêu cầu, đổi lại độ phức tạp vận hành cao; luận văn giảm chi phí này bằng hạ tầng dạng mã, tải trước ngữ cảnh và nhật ký gắn mã phòng. Quyết định thứ hai, ADR-02, là đưa mọi câu qua LLM: nhánh rút gọn theo ý định từng được thử, nhanh hơn nhưng dễ chọn sai công cụ, nên đã bị loại.

### 12. Kiến trúc tổng thể trên AWS
*03 · YÊU CẦU VÀ THIẾT KẾ*

Đây là mô hình cấu trúc của hệ thống, đọc từ trái sang phải theo đường đi của một yêu cầu. Lớp máy khách gồm ứng dụng tài xế và hai trang web; khách hàng chỉ dùng điện thoại thường. Lớp truyền thông có LiveKit Cloud truyền âm thanh qua WebRTC và quay số qua SIP tới Twilio; Dịch vụ Liên lạc hội thoại thời gian thực chạy tác nhân trên ECS Fargate. Năm dịch vụ nghiệp vụ chạy trên Lambda sau API Gateway, mỗi dịch vụ một bảng DynamoDB riêng; dịch vụ này muốn đọc dữ liệu của dịch vụ khác phải gọi API. Luận văn còn có bốn mô hình luồng hành vi, mỗi mô hình cho một nhóm người dùng, và bảy sequence diagram. Em xin lưu ý: hạ tầng dạng mã đã hoàn chỉnh, nhưng trong thực nghiệm các dịch vụ chạy trên máy phát triển, chỉ dữ liệu nằm trên DynamoDB của AWS. Hình động trên slide lần lượt sáng bảy chặng mà một câu nói đi qua: ứng dụng, LiveKit, tác nhân trên Fargate, nhà cung cấp AI, API Gateway, Lambda và bảng trips; câu trả lời đi ngược lại theo đường đó.

### 13. Một lượt hội thoại đi qua hệ thống
*03 · YÊU CẦU VÀ THIẾT KẾ*

Để thấy các thành phần vừa rồi phối hợp thế nào, em minh họa một lượt hội thoại cụ thể: tài xế nói “gọi khách báo là mình tới trễ 5 phút”. Âm thanh đi qua LiveKit tới tác nhân; STT chuyển thành văn bản; LLM, với danh sách công cụ được phép trong phiên, chọn công cụ call_customer kèm nội dung cần báo. Công cụ gọi API nghiệp vụ để lấy số của khách trong chuyến, rồi LiveKit SIP quay số qua Twilio tới điện thoại khách. Câu trả lời được đọc bằng TTS, và trợ lý chỉ xác nhận khi API báo thành công. Thanh phía dưới là độ trễ: nếu tới 1,6 giây sau khi tài xế dứt lời mà LLM chưa sinh token nào, câu đệm “Đợi mình một chút” được phát; nhờ vậy P95 đo ở Chương 6 là 1,99 giây, sát ngưỡng 2 giây. Lát nữa trong phần demo, Hội đồng sẽ thấy đúng luồng này chạy thật. (khoảng 45 giây)

### 14. Thiết kế tác nhân hội thoại (mục 4.6.1)
*03 · YÊU CẦU VÀ THIẾT KẾ*

Thầy hướng dẫn đã đề nghị em nói rõ tác nhân là gì và có phải tự phát triển hay không. Tác nhân hội thoại là chương trình Python chạy trong Dịch vụ Liên lạc hội thoại thời gian thực; nó tham gia phòng LiveKit như một bên của cuộc hội thoại, nghe tài xế, quyết định việc cần làm, gọi công cụ và trả lời bằng giọng nói. Tác nhân do luận văn tự phát triển, không dùng sản phẩm trợ lý dựng sẵn. Phần dùng lại chỉ có hai nhóm: khung mã nguồn mở LiveKit Agents, cung cấp worker, AgentSession nối VAD, STT, LLM, TTS theo luồng, cơ chế ngắt lời và khai báo công cụ; và các mô hình STT, LLM, TTS của nhà cung cấp, gọi qua API, không huấn luyện lại. Chín thành phần còn lại trên hình là phần em thiết kế và hiện thực: định tuyến phiên, tác nhân theo loại phiên, kiểm soát lượt, bộ công cụ, trạng thái phiên, mô-đun gọi API, chuẩn hóa văn bản đọc, quan sát và lớp nhà cung cấp AI. Mỗi phiên chỉ có một tác nhân đang hoạt động, vì mỗi lần chuyển qua một tác nhân trung gian lại thêm một lần gọi LLM vào độ trễ; chuyển giao chỉ xảy ra khi tài xế gọi khách từ phòng của mình. Ở chế độ tác nhân gọi thay, phiên chuyển sang tác nhân gọi khách; ở chế độ nói trực tiếp, phiên chuyển sang tác nhân lắng nghe, chỉ chờ tài xế nói cụm từ kết thúc. Khi cuộc gọi xong, phiên trả lại tác nhân của tài xế kèm tóm tắt cuộc gọi. Hình động trên slide lần lượt sáng khung dùng lại rồi chín mô-đun tự phát triển, mỗi mô-đun một dòng chú thích.

### 15. Cơ chế xử lý lượt và phiên
*03 · YÊU CẦU VÀ THIẾT KẾ*

Mỗi phát ngôn đi qua chuỗi STT, LLM gọi công cụ và TTS. Bốn cơ chế giúp chuỗi này dùng được khi lái xe. Thứ nhất, câu đệm: nếu tới giây 1,6 kể từ lúc tài xế dứt lời mà LLM chưa sinh token nào, tác nhân mở đầu câu trả lời bằng "Đợi mình một chút" rồi nói tiếp nội dung khi có; mốc 1,6 giây được chọn để âm thanh câu đệm tới trước ngưỡng 2 giây. Câu đệm không chứa dữ liệu nghiệp vụ và được lọc khỏi lịch sử gửi cho LLM. Thứ hai, mỗi khâu có thể cấu hình nhà cung cấp dự phòng; STT và LLM chờ tối đa 5 giây mỗi lần thử. Trong các đợt đo hội thoại chỉ TTS có dự phòng là Google; dự phòng LLM được kiểm riêng bằng thí nghiệm RS-05. Thứ ba, tác nhân phân loại phiên theo tên phòng và metadata: phiên tài xế trong ứng dụng có 42 công cụ, còn cuộc gọi mời nhận chuyến chỉ có hai công cụ nhận và từ chối, để không thể chọn nhầm thao tác như hủy chuyến. Thứ tư, thao tác khó hoàn tác phải qua xác nhận hai bước, và công cụ gọi khách còn có một lớp chặn: chỉ chạy khi tài xế vừa nói rõ ý định gọi hoặc vừa đồng ý với hành động đang chờ. Hình động đi theo đúng thứ tự một lượt: STT, LLM, gọi API, ngữ cảnh, dịch vụ Chuyến đi, quay lại LLM, câu đệm và TTS.

### 16. Lõi thời gian thực: một câu nói đi qua tám khâu
*03 · YÊU CẦU VÀ THIẾT KẾ*

Đây là phần lõi khó nhất của trợ lý giọng nói thời gian thực: nối LiveKit, STT, LLM và TTS lại với nhau thì chưa thành một cuộc hội thoại tự nhiên. Một câu nói của tài xế đi qua tám khâu. Trên điện thoại, chế độ voiceChat của iOS khử tiếng vọng và tiếng ồn bằng WebRTC; bộ lọc BVCTelephony chỉ bật cho cuộc gọi điện thoại, vì trong ứng dụng nó cắt mất cả tiếng nói. Silero VAD tách đoạn có tiếng nói; im lặng từ 0,25 đến 0,55 giây thì coi là hết lượt. Mô hình nhận biết hết lượt của LiveKit chưa hỗ trợ tiếng Việt, nên em dựa vào VAD cùng điểm ngắt của Google STT. LLM bắt đầu sinh câu trả lời ngay khi có bản ghi cuối, gọi công cụ, và TTS phát ngay từ đoạn văn bản đầu tiên. Đường phía dưới là chen ngang: tài xế nói đè lên Czen từ 0,5 giây thì Czen dừng để nghe. Các tham số này em chỉnh theo số đo ở Chương 6: hết lượt P50 0,97 giây, token đầu của LLM P50 1,11 giây. (khoảng 60 giây)

### 17. Bốn tình huống khó của hội thoại giọng nói
*03 · YÊU CẦU VÀ THIẾT KẾ*

Slide này trả lời bốn câu hỏi mà trợ lý giọng nói nào cũng phải giải quyết. Thứ nhất, tiếng ồn: xử lý ngay trên điện thoại, thêm lọc ồn cho cuộc gọi và bỏ các bản ghi không phải lời nói; dù vậy tỷ lệ lỗi từ vẫn tăng từ 3,1 lên 7,3% khi có nhiễu khoang xe, em ghi nhận đây là hạn chế. Thứ hai, biết khi nào tài xế nói xong: VAD cộng điểm ngắt của STT với cửa sổ im lặng 0,25 đến 0,55 giây, đủ ngắn để kịp ngưỡng 2 giây. Thứ ba, nói ngập ngừng: cửa sổ ngắn dễ cắt câu sớm, nên LLM chỉ sinh trước; nếu tài xế nói tiếp thì bản nháp bị bỏ và câu được gộp lại. Đây là đánh đổi giữa độ trễ và cắt câu sớm; khi quay demo với giọng tự nhiên em nới cửa sổ lên 0,7 đến 1,4 giây. Thứ tư, chen ngang: ngưỡng 0,5 giây, vì ở 0,3 giây tiếng vọng từ loa và tiếng xe làm Czen tự ngắt bốn lần trong một câu dài; sau 0,5 giây không ra chữ thì Czen nói tiếp thay vì im 2 giây như mặc định. Riêng câu xác nhận chuyến và câu chào tạm biệt thì không cho ngắt. (khoảng 75 giây)

### 18. Giao diện và luồng màn hình theo nhóm người dùng
*03 · YÊU CẦU VÀ THIẾT KẾ*

Thầy hướng dẫn cũng đề nghị bổ sung bộ giao diện và luồng màn hình cho từng nhóm người sử dụng của hệ thống. Em đã tổ chức toàn bộ trong thư mục design của kho mã nguồn, kèm tệp README. Mỗi màn hình có một mã: ứng dụng tài xế có 21 màn hình, gồm hai lớp phủ là bảng mời nhận chuyến và khung trợ lý; trang quản trị của điều phối viên có 7 màn hình; trang giám sát của quản trị viên hệ thống có 10 màn hình. Khách hàng không dùng ứng dụng trong phạm vi luận văn mà tương tác qua cuộc gọi và SMS, nên luồng của khách được vẽ dưới dạng các trạng thái cuộc gọi. Với ba ứng dụng, các mũi tên trên sơ đồ được lấy từ các lệnh điều hướng trong mã nguồn chứ không vẽ theo trí nhớ. Hình bên trái là luồng của ứng dụng tài xế, cũng là Hình 4.13 trong luận văn; ảnh của từng màn hình nằm trong thư mục design. Hình động đi theo luồng chính của tài xế: đăng nhập, trang chủ, bảng mời nhận chuyến, khung trợ lý Czen, tab Chuyến, dẫn đường và Thu nhập.

### 19. Đánh giá kiến trúc theo ATAM rút gọn
*03 · YÊU CẦU VÀ THIẾT KẾ*

Trước khi đo, kiến trúc được phân tích theo ATAM ở dạng rút gọn, giữ ba sản phẩm chính: cây tiện ích, các điểm nhạy và điểm đánh đổi, và danh sách rủi ro. Phần lược bỏ là các buổi làm việc với nhiều bên liên quan, vì luận văn do một người thực hiện. Rủi ro lớn nhất là R-1: hai chặng đầu, tức chờ STT trả kết quả cuối của câu và chờ LLM sinh token đầu, cộng lại vượt ngân sách 2 giây. Lớp trừu tượng nhà cung cấp cho phép thay mô hình mà không ảnh hưởng dịch vụ khác, nhưng kiến trúc không tự rút ngắn được hai chặng này. Chương 6 xác nhận rủi ro đã xảy ra ở đợt đo đầu với P95 2,58 giây; sau khi sửa câu đệm, P95 tới âm thanh đầu là 1,99 giây, sát ngưỡng.

### 20. Nguyên mẫu: ứng dụng tài xế
*04 · TRIỂN KHAI*

Nguyên mẫu gồm ứng dụng tài xế viết bằng React Native, tác nhân hội thoại viết bằng Python trên LiveKit Agents, và năm dịch vụ Node.js. Trên ứng dụng, tài xế mở trợ lý bằng nút hoặc bằng từ khóa đánh thức; từ khóa được nhận dạng ngay trên điện thoại nên không gửi âm thanh liên tục lên máy chủ. Khi có chuyến mới, ứng dụng hiện bảng mời nhận chuyến với vòng đếm ngược 30 giây, đồng thời trợ lý đọc chuyến. Trạng thái đã đến, đã đón, hoàn thành chỉ ghi được khi xe ở trong bán kính 200 mét. Ở lần chạy ngày 15 tháng 11, tác nhân đạt 741 trên 741 ca kiểm thử đơn vị. Mã nguồn công khai trên GitHub, phiên bản ứng với luận văn được gắn thẻ thesis-final. Ba đoạn trên slide cắt từ video demo giọng thật: bản đồ, bảng mời nhận chuyến đếm ngược và một đoạn hỏi đáp tua nhanh ba lần.

### 21. Một lần chạy thật trên ứng dụng tài xế
*04 · TRIỂN KHAI*

Slide này cho thấy một lần chạy thật của luồng mời nhận chuyến, ghi lại khi em chụp bộ ảnh giao diện. Điều phối viên tạo chuyến trên trang quản trị; ứng dụng tài xế nhận lời mời qua WebSocket và hiện bảng mời với cước ước tính, quãng đường và đồng hồ đếm ngược. Đồng thời, trợ lý tự mở phiên và đọc chuyến: "Bạn có chuyến mới, bạn nhận chuyến này không?". Khi tài xế trả lời "Nhận chuyến này nhé", tác nhân gọi công cụ confirm_trip và chỉ xác nhận bằng lời sau khi API trả về thành công. Ảnh thứ ba minh họa quy tắc có mặt tại chỗ: khi tài xế báo đã đến điểm đón trong lúc vị trí GPS còn cách 1,9 km, hệ thống từ chối; khi vị trí được dời vào trong bán kính 200 mét thì trạng thái được cập nhật. Ảnh chụp trên bản dựng native chạy trong iPhone Simulator, nối với các dịch vụ và tác nhân thật.

### 22. Czen trong 60 giây
*04 · TRIỂN KHAI*

Trước khi demo trực tiếp, em xin chiếu một video ngắn 60 giây giới thiệu Czen, quay từ hệ thống thật: nhận chuyến bằng một câu nói, hỏi đường, nhờ Czen gọi khách thay và dẫn đường. Video làm theo dạng video ngắn để nắm ý tưởng trong một phút; bằng chứng kỹ thuật nằm ở phần demo trực tiếp ngay sau đây và ở Chương 6. [Bấm vào video để phát. Nếu thời gian gấp, bỏ qua slide này.]

### 23. Demo trực tiếp trên hệ thống đang chạy
*04 · TRIỂN KHAI*

Bây giờ em demo trực tiếp trên hệ thống đang chạy trên máy này: sáu dịch vụ backend, tác nhân hội thoại nối LiveKit Cloud, và ứng dụng tài xế trên iPhone Simulator. Kịch bản gồm sáu bước như trên slide. Ở bước 3, Czen sẽ gọi điện thoại thật tới số của em, em đóng vai khách hàng và nghe máy để Hội đồng nghe cả hai phía. Ở bước 4, em cố ý báo đã đón khách khi còn cách điểm đón khoảng 2 km để thấy quy tắc 200 mét chặn thao tác sai; sau đó em chuyển vị trí tới điểm đón và báo lại. [Nếu mạng hoặc nhà cung cấp AI gặp sự cố: bấm phát clip dự phòng 2 phút 32 giây bên phải, cắt từ video demo giọng thật; các lượt hỏi–đáp giữ nguyên độ trễ thật.] (5–6 phút)

### 24. Tổng hợp kết quả theo tiêu chí chấp nhận
*05 · THỰC NGHIỆM*

Bảng này tóm tắt Bảng 6.15 của luận văn; cả 19 tiêu chí chấp nhận đều đã được đánh giá. Về hiệu năng, độ trễ không đạt ở đợt đo đầu với P95 2,58 giây; sau khi sửa cơ chế câu đệm, P95 là 1,99 giây trên 200 lượt, đạt sát ngưỡng. Khả năng mở rộng đạt trong môi trường mô phỏng. Khả năng phục hồi đạt ở mức thành phần với 200 trên 200 lượt tiêm lỗi, nhưng khi dừng hẳn một bản sao tác nhân thì phiên đang chạy trên bản sao đó bị mất, nên chỉ đạt một phần. Tính khả dụng và bảo mật đều không đạt ở lần đánh giá đầu vì hai lỗi hiện thực, đã sửa và đạt khi kiểm tra lại. Tỷ lệ lỗi từ và độ chính xác gọi công cụ đã đo nhưng mẫu còn nhỏ. Các tiêu chí AC-09 đến AC-13 đạt ở mức kiểm thử; riêng SMS chưa giao được tới thuê bao Việt Nam vì cần đăng ký tên người gửi.

### 25. RQ2 — Độ trễ đạt sát ngưỡng nhờ câu đệm
*05 · THỰC NGHIỆM*

Với RQ2, độ trễ được đo hai đợt trong ngày 15 tháng 11 bằng một tài xế ảo phát giọng máy. Đợt đầu không đạt: P95 2,58 giây, vì câu đệm lúc đó được gửi bằng một lệnh nói riêng và bị xếp sau câu trả lời đang chờ, nên hầu như không được phát. Em chuyển câu đệm vào ngay luồng trả lời ở mốc 1,6 giây; đợt thứ hai trên 200 lượt cho P50 1,79 giây và P95 1,99 giây, 95% số lượt nằm trong ngưỡng. Em xin nói rõ ba điều. Một, kết quả đạt là nhờ câu đệm chứ không nhờ trả lời nhanh hơn: thời gian tới câu trả lời thật vẫn có P95 2,9 giây. Hai, biên an toàn rất mỏng, chỉ 0,01 giây. Ba, hai chặng chi phối gần ngang nhau, mỗi chặng khoảng 1 giây ở trung vị: chờ STT trả kết quả cuối của câu và chờ LLM sinh token đầu; cả hai thuộc nhà cung cấp AI bên ngoài, không phải do cách chia dịch vụ.

### 26. RQ1 — Khả năng mở rộng và phục hồi
*05 · THỰC NGHIỆM*

Với RQ1, câu trả lời là có nhưng có điều kiện. Về mở rộng: trong môi trường mô phỏng, P95 không tăng khi số phiên tăng từ 1 lên 40; thêm bản sao rút ngắn thời gian tác nhân vào phiên. Phát hiện quan trọng là bộ nhớ, thêm từ 150 đến 430 MB mỗi phiên tùy mức tải, mới là giới hạn; một tác vụ 2 GB chỉ chứa 2 đến 3 phiên, nên chính sách tự mở rộng nên dựa trên bộ nhớ hoặc số phiên, không chỉ CPU. Về phục hồi: 200 trên 200 lượt tiêm lỗi ở mức thành phần đều không làm hỏng hội thoại; tuy nhiên lỗi dạng treo làm tài xế chờ 6 đến 8 giây. Khi dừng hẳn một bản sao, phiên mới được bản sao khác phục vụ ngay nhưng phiên đang chạy bị mất. Các kết quả này đo trên một máy với nhà cung cấp AI giả lập, chưa phải năng lực tải trên AWS.

### 27. RQ3 nhận dạng giọng nói, RQ4 gọi công cụ
*05 · THỰC NGHIỆM*

Với RQ3, cùng một bộ 22 câu đọc trong hai điều kiện: tỷ lệ lỗi từ tăng từ 3,1% lên 7,3%, tức hơn gấp đôi. Lỗi tăng chủ yếu ở các từ mang nghĩa, ví dụ "thu nhập" bị nhận thành "phim Nhật", và chữ số trong địa chỉ. Kết quả dựa trên một người đọc nên chỉ cho thấy xu hướng. Với RQ4, em chấm thủ công 43 lượt trong 13 phiên: 37 lượt chọn đúng công cụ, tức 86%, và 32 lượt hoàn thành đúng ngay lần đầu, tức 74%. Khoảng tin cậy Wilson rộng vì mẫu nhỏ và chỉ một người chấm. Lỗi chọn sai thao tác phần lớn đến từ nhánh rút gọn theo ý định, nhánh này đã bị loại. Kết quả phù hợp với τ-bench: gọi công cụ còn thiếu ổn định, nên xác nhận hai bước là cần thiết.

### 28. Trả lời bốn câu hỏi nghiên cứu
*06 · KẾT LUẬN*

Tóm lại, câu trả lời cho bốn câu hỏi nghiên cứu như sau. RQ1: kiến trúc microservices đáp ứng khả năng phục hồi ở mức thành phần và khả năng mở rộng trong môi trường mô phỏng; giới hạn là phiên đang chạy bị mất khi bản sao dừng, và bộ nhớ, từ 150 đến 430 MB mỗi phiên, là tài nguyên giới hạn. RQ2: sau một vòng sửa, P95 độ trễ tới âm thanh đầu là 1,99 giây, đạt sát ngưỡng, nhưng đạt nhờ câu đệm; hai chặng thuộc nhà cung cấp AI chi phối. RQ3: tỷ lệ lỗi từ tăng hơn gấp đôi khi có nhiễu, từ 3,1% lên 7,3%. RQ4: 86% lượt chọn đúng công cụ và 74,4% hoàn thành ngay lần đầu, khoảng tin cậy còn rộng do mẫu nhỏ.

### 29. Đóng góp của luận văn
*06 · KẾT LUẬN*

Luận văn có bốn đóng góp. Thứ nhất, một kiến trúc microservices cho trợ lý giọng nói thực thi nghiệp vụ, lập luận từ năm yêu cầu phi chức năng qua các chiến thuật kiến trúc và phân tích ATAM. Thứ hai, một tác nhân hội thoại do em tự phát triển trên thư viện mã nguồn mở LiveKit Agents, với lời nhắc, 42 công cụ của tài xế, bộ kiểm soát lượt và cơ chế chuyển giao do em thiết kế, nằm trong một nguyên mẫu hoạt động đầu cuối, mã nguồn công khai, kèm bộ giao diện, screen flow cho từng nhóm người sử dụng và video minh họa. Thứ ba, một khung đánh giá gắn với 19 tiêu chí chấp nhận và ma trận truy vết từ yêu cầu đến kết quả. Thứ tư, bằng chứng thực nghiệm rằng, trong các phép đo của luận văn, độ trễ của chuỗi theo tầng bị chi phối bởi hai chặng thuộc nhà cung cấp AI, là chờ STT trả kết quả cuối của câu và chờ LLM sinh token đầu, còn phần kiến trúc gần như không thêm độ trễ khi số phiên tăng.

### 30. Hạn chế và hướng phát triển
*06 · KẾT LUẬN*

Mỗi hạn chế đi kèm một hướng phát triển cụ thể. Quan trọng nhất là độ trễ: kết quả chỉ đạt sát ngưỡng và đạt nhờ câu đệm, nên cần thử nhà cung cấp STT trả kết quả cuối nhanh hơn, mô hình ngôn ngữ nhanh hơn hoặc mô hình giọng nói đầu cuối, và đo lại với người nói thật cùng các lượt gọi điện, gửi SMS, đổi trạng thái chuyến. Khả năng mở rộng cần đo lại trên LiveKit Cloud và Fargate với nhà cung cấp AI thật. Để phiên không mất khi một bản sao dừng, cần giữ tối thiểu hai bản sao và cho ứng dụng tự xin lại token. Hệ thống cần được triển khai đầy đủ trên AWS để đo lại. Phép đánh giá cần mẫu lớn hơn với hai người chấm độc lập, và cuối cùng là thử nghiệm với tài xế thật trong kịch bản lái mô phỏng.

### 31. Em xin cảm ơn Hội đồng


Em xin cảm ơn Hội đồng đã lắng nghe. Em rất mong nhận được câu hỏi và góp ý của Quý Thầy Cô.

---

## Phần dự phòng (trả lời câu hỏi)

### 32. Video minh họa và tài liệu đi kèm
*04 · TRIỂN KHAI*

Nếu Hội đồng hỏi về tài liệu đi kèm: video demo giọng thật, video hướng dẫn sử dụng, bộ thiết kế giao diện và video cài đặt; đường dẫn ở trên slide.

### 33. Trang điều phối và trang giám sát
*04 · TRIỂN KHAI*

Hai trang web phục vụ hai nhóm còn lại. Điều phối viên dùng trang quản trị điều hành để xem bảng chuyến, tạo chuyến từ yêu cầu của khách, gán và mời tài xế, xem nhật ký cuộc gọi. Quản trị viên hệ thống dùng trang giám sát để xem tình trạng dịch vụ, cấu hình chuỗi STT – LLM – TTS, nhật ký và báo cáo vận hành ngày. Báo cáo được lập tự động lúc 00:15 theo giờ Việt Nam; một mô hình ngôn ngữ chấm riêng từng lượt trong một mẫu cố định theo ngày, nên lập lại báo cáo vẫn chấm đúng các lượt cũ. Trên dữ liệu ngày 18/10, báo cáo đã chỉ ra hai lỗi thật và cả hai đã được sửa.

### 34. Mối đe dọa đối với độ tin cậy của kết quả
*05 · THỰC NGHIỆM*

Em xin trình bày thẳng các giới hạn, phân loại theo Wohlin. Nội tại: số liệu lấy từ nhật ký phiên phát triển, và độ chính xác gọi công cụ do một người chấm, chính là em, nên có thể thiên lệch. Bên ngoài: thử tải và tiêm lỗi chạy trên một máy với AI giả lập; các dịch vụ chưa chạy trên kiến trúc AWS đầy đủ; SMS mới kiểm chứng tới ranh giới Twilio vì nhà mạng Việt Nam yêu cầu tên người gửi đã đăng ký. Cấu trúc: độ trễ đo trải nghiệm hội thoại, không đo an toàn giao thông, và chưa có nghiên cứu với tài xế thật. Kết luận: mẫu nhỏ, nên luận văn báo cáo khoảng tin cậy và ghi rõ "mẫu nhỏ" bên cạnh kết luận.

### 35. Vì sao chọn microservices cho một nhóm nhỏ?
*PHỤ LỤC · CÂU HỎI DỰ KIẾN*

Nếu Hội đồng hỏi vì sao một nhóm nhỏ lại chọn microservices: lý do nằm ở hai loại tải rất khác nhau. Tác nhân hội thoại chạy dài hạn, giữ kết nối âm thanh và dùng thư viện AI viết bằng Python, trong khi API nghiệp vụ nhanh và không trạng thái. Nguyên khối buộc phải nhân bản cả ứng dụng và một lỗi có thể dừng tất cả; thuần serverless lại không phù hợp với tác nhân chạy dài hạn. Em thừa nhận cái giá của microservices là độ phức tạp vận hành, độ trễ mạng và tính nhất quán dữ liệu, và đã giảm thiểu bằng hạ tầng dạng mã, tải trước ngữ cảnh, một dịch vụ giữ bản chính thức của dữ liệu chuyến và nhật ký gắn mã phòng. Thực nghiệm cho thấy lỗi phụ trợ không lan ra hội thoại và cách chia dịch vụ không làm tăng độ trễ khi số phiên tăng.

### 36. Vì sao không dùng mô hình giọng nói đầu cuối?
*PHỤ LỤC · CÂU HỎI DỰ KIẾN*

Mô hình giọng nói đầu cuối như Moshi đạt độ trễ khoảng 200 mili-giây, thấp hơn chuỗi theo tầng khoảng một bậc độ lớn. Tuy nhiên, ở thời điểm thiết kế, bản Moshi công bố không hỗ trợ gọi công cụ, trong khi trợ lý của luận văn phải thực hiện nghiệp vụ thật qua 42 công cụ. Chuỗi theo tầng cũng cho phép thay và dự phòng từng khâu, điều cần thiết cho yêu cầu phục hồi NFR-04. Em chưa kiểm chứng mô hình đầu cuối với tiếng Việt và bộ công cụ này, nên ADR-02 không chọn phương án này lúc này và ghi nó là hướng phát triển.

### 37. Lựa chọn mô hình và dự phòng nhà cung cấp
*PHỤ LỤC · CÂU HỎI DỰ KIẾN*

Về lựa chọn mô hình: cấu hình lúc đo là STT Google chirp_3 cho tiếng Việt, LLM gpt-5.6-luna và TTS ElevenLabs với Google làm dự phòng. Nhà cung cấp được khai báo bằng cấu hình qua một hàm khởi tạo chung, nên có thể đổi mô hình mà không sửa kiến trúc. Cơ chế dự phòng được kiểm bằng thí nghiệm RS-05 với nhà cung cấp giả lập: khi LLM chính lỗi ngay, cả 30 lượt chuyển sang dự phòng với token đầu khoảng 1,05 giây; khi LLM chính treo, cả 30 lượt vẫn có câu trả lời nhưng phải chờ 6 giây, vượt ngân sách 2 giây. Đây là điểm đánh đổi TP-3. Bài đánh giá chọn công cụ với mô hình thật đạt 276 trên 276 lượt, nhưng chỉ với câu đơn lẻ.

### 38. Bảo vệ dữ liệu cá nhân và bí mật
*PHỤ LỤC · CÂU HỎI DỰ KIẾN*

Về bảo mật và dữ liệu cá nhân, danh mục kiểm tra có sáu mục. Lần kiểm tra ngày 11 tháng 10 chỉ đạt 5 trên 6 vì nhật ký ghi số điện thoại đầy đủ, 2.352 lần trong nhật ký của tác nhân. Đây là lỗi hiện thực: chiến thuật giới hạn phơi lộ đã được chọn nhưng chưa được áp dụng cho nhật ký. Em đã thêm bước che số và kiểm tra lại đạt 6 trên 6. Hai điểm còn mở em xin nêu thẳng: các webhook nhận sự kiện từ Twilio chưa kiểm tra chữ ký, và các dịch vụ dùng chung một khóa bí mật JWT; hướng xử lý là kiểm tra chữ ký và chuyển sang khóa bất đối xứng.

### 39. Mức độ triển khai trên AWS
*PHỤ LỤC · CÂU HỎI DỰ KIẾN*

Em xin nói rõ mức độ triển khai: mã hạ tầng cho AWS đã viết hoàn chỉnh, nhưng nguyên mẫu thực nghiệm chưa chạy trên kiến trúc AWS đầy đủ. Lần kiểm tra tài khoản ngày 13 tháng 10 chỉ ghi nhận các bảng DynamoDB của môi trường phát triển, hai stack Lambda phiên bản cũ và chưa có cụm ECS nào. Khi thực nghiệm, các dịch vụ và tác nhân chạy trên máy phát triển, nối LiveKit Cloud và DynamoDB. Vì vậy, kết quả ở Chương 6 phản ánh kiến trúc và mã nguồn, chưa phản ánh khởi động nguội của Lambda, giới hạn của API Gateway hay việc tăng bản sao trên Fargate; đây là hạn chế đã ghi trong mục 6.13 và là việc đầu tiên trong hướng phát triển.
