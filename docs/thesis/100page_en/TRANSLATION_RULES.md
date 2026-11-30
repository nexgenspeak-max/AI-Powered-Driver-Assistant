# Translation rules (Vietnamese → English) for the thesis

Goal: an English version that is a faithful, sentence-by-sentence translation of the Vietnamese thesis.
It is a translation, not a rewrite.

## Fidelity
- Translate every sentence. Do not add, drop, merge, summarise, reorder or "improve" content.
- Keep the same paragraphs, the same sentence order and the same list items. One Vietnamese
  paragraph becomes one English paragraph.
- Keep every number, unit, citation `(Author, year)`, `(… , n.d.)`, URL, file path, code identifier,
  tool name (`call_customer`), environment variable, service name in code form (`identity-service`),
  requirement ID (FR-T01, NFR-02, CON-01, UC01, S1–S7, RQ1, TP-1, AC-13…), screen code (D01, A02, S08)
  exactly as written.
- Number format: Vietnamese decimal comma becomes a decimal point in prose numbers
  (`1,9 km` → `1.9 km`, `0,25–0,55 giây` → `0.25–0.55 s`). Vietnamese thousands separator dot becomes a comma
  (`139.800 ₫` → `139,800 ₫`). Never change numbers inside code, URLs, versions (`1.9`, `3.12`) or IDs.
- Quoted Vietnamese UI labels and spoken utterances (button names, what the driver or the assistant says)
  stay in Vietnamese in quotes, followed by an English translation in parentheses:
  `"Nhận chuyến"` → `"Nhận chuyến" (Accept trip)`. The screenshots are Vietnamese, so readers need both.
- Academic register, plain and precise. American spelling.

## Markdown structure (the build script parses it — keep it exact)
- Headings keep their level and numbering: `# Chương 4. Thiết kế hệ thống` → `# Chapter 4. System Design`;
  `## 4.2. …` stays `## 4.2. …`; `## Kết luận chương` → `## Chapter Summary`.
- Image lines: keep the path and the `|…` options; only the label word changes:
  `![Hình 4.1|h=6.5](../diagrams/x.png)` → `![Figure 4.1|h=6.5](../diagrams/x.png)`.
  Keep image paths byte-for-byte (the English files live in a sibling folder at the same depth,
  so the same relative paths work).
- Captions: `**Hình 4.1.** text` → `**Figure 4.1.** text`; `**Bảng 4.6.** text` → `**Table 4.6.** text`.
- Tables: same number of rows and columns, same order; translate cell text.
- Cross-references: `mục 4.2` → `Section 4.2`; `Chương 3` → `Chapter 3`; `Hình 4.1` → `Figure 4.1`;
  `Bảng 5.7` → `Table 5.7`; `Phụ lục C` → `Appendix C`; `Hình C.9` → `Figure C.9`; `(Hình 5.2a)` → `(Figure 5.2a)`.
- Keep any other markdown (bold, italics, code spans, block quotes, list markers) as it is.

## Glossary (use consistently)
| Vietnamese | English |
|---|---|
| luận văn | thesis |
| trợ lý AI bằng giọng nói / trợ lý giọng nói | AI voice assistant / voice assistant |
| tài xế (xe công nghệ) | (ride-hailing) driver |
| khách hàng / khách | customer |
| điều phối viên | dispatcher |
| quản trị viên hệ thống | system administrator |
| nhóm người sử dụng | user group (actor) |
| chuyến, chuyến đi | trip |
| nhận chuyến / từ chối chuyến | accept a trip / decline a trip |
| mời nhận chuyến | trip offer |
| bảng mời nhận chuyến | trip offer sheet |
| chuyến vãng lai | walk-up trip |
| điểm đón / điểm trả (điểm đến) | pickup point / drop-off point (destination) |
| quy tắc 200 m | 200 m rule |
| tác nhân hội thoại (tác nhân) | conversational agent (agent) |
| phiên (hội thoại) | (conversation) session |
| lượt (hội thoại) | (conversation) turn |
| câu đệm | filler phrase |
| công cụ / gọi công cụ | tool / tool call |
| lời nhắc (hệ thống) | (system) prompt |
| nhận dạng giọng nói (STT) | speech recognition (STT) |
| tổng hợp giọng nói (TTS) | speech synthesis (TTS) |
| mô hình ngôn ngữ lớn (LLM) | large language model (LLM) |
| độ trễ | latency |
| nhà cung cấp (AI) | (AI) provider |
| chuỗi dự phòng | fallback chain |
| từ khóa đánh thức | wake word |
| ngắt lời | interruption (barge-in) |
| chuyển giao | handoff |
| chế độ tác nhân gọi thay / chế độ nói trực tiếp | agent-call mode / direct-talk (bridge) mode |
| gọi nhắc khách | customer reminder call |
| trạng thái phiên | session state |
| Dịch vụ Liên lạc hội thoại thời gian thực | Real-time Conversational Communication Service |
| Dịch vụ Chuyến đi và Điều phối | Trip and Dispatch Service |
| Dịch vụ Định danh | Identity Service |
| Dịch vụ Liên lạc bằng tin nhắn | Messaging Service |
| Dịch vụ Nhật ký cuộc gọi | Call Records Service |
| Dịch vụ Giám sát vận hành | Operations Monitoring Service |
| ứng dụng tài xế | driver app |
| trang quản trị / trang điều phối | admin console / dispatcher console |
| trang giám sát | monitoring console |
| luồng màn hình | screen flow |
| biểu đồ tuần tự | sequence diagram |
| kiến trúc tổng thể | overall architecture |
| yêu cầu chức năng / phi chức năng | functional / non-functional requirement |
| ràng buộc | constraint |
| tiêu chí chấp nhận | acceptance criterion |
| câu hỏi nghiên cứu | research question |
| kịch bản (kiểm thử) | (test) scenario |
| thực nghiệm | experiment |
| kiểm thử khói | smoke test |
| khả năng phục hồi / bảo mật / khả năng quan sát | resilience / security / observability |
| tính khả dụng | usability |
| đánh đổi | trade-off |
| nguyên mẫu | prototype |
| học viên | the student / the author |
| giảng viên hướng dẫn | supervisor |
| Hội đồng | the Committee |
| Kết luận chương | Chapter Summary |
| Kết luận và hướng phát triển | Conclusion and Future Work |
| Tài liệu tham khảo | References |
| Phụ lục | Appendix / Appendices |
| Lời cam đoan / Tóm tắt / Lời cảm ơn | Declaration / Summary / Acknowledgements |
| Danh sách hình ảnh / Danh sách bảng / Danh mục từ viết tắt / Mục lục | List of Figures / List of Tables / List of Abbreviations / Table of Contents |
