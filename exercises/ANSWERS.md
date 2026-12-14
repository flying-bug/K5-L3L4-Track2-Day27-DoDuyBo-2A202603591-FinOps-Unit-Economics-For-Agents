# Bài làm Ngày 27 · FinOps

Họ tên: Đỗ Duy Bộ
Mã sinh viên: 2A202603591

> Trả lời ngắn gọn, dẫn số liệu bạn chạy được. Câu hỏi đầy đủ nằm trong README của từng bài.

Kết quả chạy đính kèm: `cost_ledger.txt` (bài 1), `showback.md` (bài 2), `pareto.csv` và `pareto.png` (bài 3), `llama_prefix_results.txt` (bài 4 câu 4), `embedding_results.txt` (bài 5 câu 4), `gate_results.txt` (bài 7).

## Bài 1 · Unit economics

1. Per call, B rẻ hơn A **20 lần** ($0.0005 so với $0.0100). Per resolved ticket, B đắt hơn A **3.9 lần** ($0.6486 so với $0.1652). Phần lớn cost của B là human escalation: 30 ticket × $1.50 = $45.00 trên tổng $45.40, tức 99%. Token chỉ tốn $0.20.
2. Gọi h là chi phí mỗi lần escalate. Trên 100 ticket, A tốn 3.2 + 8h và giải quyết 92; B tốn 0.4 + 30h và giải quyết 70. Cho (3.2 + 8h)/92 = (0.4 + 30h)/70 thì **h ≈ $0.085**, khi đó cả hai đều là $0.0422/resolved ticket. Escalation rẻ hơn mức này thì B có lợi, đắt hơn thì A có lợi. Một lượt nhân viên xử lý gần như chắc chắn tốn hơn $0.085, nên A là lựa chọn hợp lý.
3. Hai số đó không có mẫu số là kết quả. "Requests served" tăng cả khi agent retry nhiều hơn (B gọi 4 call/ticket, A gọi 3), nên nhìn như năng suất cao. "Per token" chỉ thấy B rẻ hơn 20 lần mà không thấy $45 escalation. Tối ưu theo hai số này sẽ chọn B, tức là làm tổng cost từ $15.2 lên $45.4 cho cùng 100 ticket.

## Bài 2 · Visibility & attribution

1. **acme**, $0.1320, 40.8% spend prod; kế đến là lawfirm $0.1160 (35.8%). Tuy vậy kết luận chưa chắc: nhóm `(untagged)` là $0.0270 (8.3%), lớn hơn khoảng cách acme–lawfirm ($0.0160). Nếu phần này là của lawfirm thì lawfirm ($0.1430) mới đứng đầu. Toàn bộ nhóm này là một request, `req-012`, nên cần truy `u_007` thuộc tenant nào trước khi trả lời CFO. Report cũng chỉ tính prod: `internal` tốn $0.15 ở dev, nhiều hơn mọi tenant prod.
2. Gateway tự điền những gì nó đã biết, chỉ chặn phần còn thiếu:
   - Cấp virtual key theo từng service, gắn sẵn `tenant`, `feature`, `env`. Request thiếu tag thì lấy từ key; `user_id` lấy từ token đăng nhập, job nền dùng `svc:<tên job>`.
   - Chạy chế độ cảnh báo 1–2 tuần, báo cho chủ key các call còn thiếu tag, rồi mới trả 400 kèm tên tag bị thiếu.
   - Nên thêm `tenant` vào danh sách bắt buộc. Hiện `untagged_share` là 5.8% (`req-007`, `req-008`) nhưng bảng theo tenant có 8.3% không rõ chủ, vì `req-012` đủ 3 tag bắt buộc mà vẫn thiếu tenant.
3. Bắt đầu bằng **showback**. Với 8.3% spend chưa rõ tenant, xuất hoá đơn lúc này sẽ gây tranh cãi. Rủi ro là showback không có ràng buộc tài chính nên tenant có thể xem rồi bỏ qua. Cách giảm: đặt budget alert theo tenant và chốt điều kiện chuyển sang chargeback, ví dụ phần không rõ chủ dưới 1% trong hai tháng liên tiếp.

## Bài 3 · Routing & cascade theo Pareto

![Đường Pareto của cascade](pareto.png)

1. Ngưỡng **0.6**: resolution 90.5%, $0.00199/resolved so với $0.00819 của Sonnet, tiết kiệm **75.7%**. Đổi lại resolution giảm 7.8 điểm (98.3% → 90.5%).
2. Ngưỡng tối ưu nhảy từ 0.6 lên **1.0** ($0.0345/resolved; ngưỡng 0.6 thành $0.1595). Mỗi ticket hỏng giờ tốn $1.50, trong khi một call Sonnet chỉ khoảng $0.008, nên giảm số ticket hỏng quan trọng hơn giảm token. Lúc này gọi thẳng Sonnet còn rẻ hơn cascade: $0.03413. Quét mịn bước 0.01 thì cascade tốt nhất (0.92) là $0.03415, vẫn không thắng. Với giả định này, cascade không đáng làm.
3. Không tính chi phí người: trong các ngưỡng đã quét chỉ có **1.0** đắt hơn ($0.00860 so với $0.00819); quét bước 0.01 thì bắt đầu từ 0.98. Haiku có giá bằng 5% Sonnet và mọi ticket đều trả khoản này. Nếu tỉ lệ escalate là e thì cost token = 5% + e so với Sonnet, nên cascade lỗ khi **e > 95%**. Ở 0.98, e = 96%. Nếu tính thêm $1.50 cho mỗi ticket hỏng thì mọi ngưỡng đều đắt hơn gọi thẳng Sonnet (câu 2).
4. Cần kiểm thêm:
   - **Độ ổn định của ngưỡng.** 90.5% chỉ hơn gate 0.5 điểm. Tôi sinh lại tập eval với 200 seed khác: ngưỡng 0.6 chỉ qua gate **62/200 lần** (resolution từ 87.1% đến 92.0%). Vậy 0.6 qua gate ở seed 42 phần nhiều do may. Nên lấy 0.7 (93.8%, $0.00249, vẫn tiết kiệm khoảng 70%, qua gate 200/200 seed) hoặc yêu cầu cận dưới khoảng tin cậy ≥ 90%.
   - **Confidence thật.** Đo calibration trên ticket thật đã gắn nhãn; chọn ngưỡng trên một tập và kiểm trên tập khác.
   - **Phân bố thật.** Tỉ lệ 70/30 dễ/khó, kết quả theo từng loại ticket, latency của ticket phải gọi hai model. Sau đó chạy shadow hoặc canary trước khi mở 100%.

## Bài 4 · Prompt caching

1. Với Sonnet: **20.8%** (TTL 5 phút) và **51.3%** (TTL 1 giờ). TTL 1 giờ đáng trả khi các request dùng chung prefix thường cách nhau 5–60 phút, làm cache 5 phút hết hạn trước khi được đọc lại. So cost hai bên: 1 giờ có lợi khi h₁ₕ > 0.385 + 0.615 × h₅ₘ, và h₁ₕ phải trên 51.3%. Ví dụ TTL 5 phút đã đạt 80% thì TTL 1 giờ phải đạt gần 88% mới đáng.
2. Cache so khớp từ token đầu tiên. Order ID đứng đầu và khác nhau giữa các đơn, nên hai prompt chung **0 token** dù 8.000 token sau giống hệt. Mỗi đơn mới thành một khoá mới: miss, và miss thì phải ghi cache với giá 1.25×. Mô phỏng 10 request: 2 hit / 8 miss so với 9 hit / 1 miss; 2 hit đó chỉ do đơn A1, B2 lặp lại. Không có đơn lặp thì cost là $0.0254/request, **đắt hơn không cache 19%** ($0.0214).
3. Khoảng **50%**: $0.0050 trên $0.01004 (trước khi cache là 23%). Đòn bẩy tiếp theo là giảm output: giới hạn độ dài, trả lời theo schema ngắn, giảm reasoning token. Sau đó là route ticket dễ sang Haiku, và Batch (−50%) cho việc không cần trả lời ngay.
4. (tuỳ chọn) Đo bằng `llama_prefix.py`: llama-server, Qwen3-0.6B Q4_K_M, 1 slot, prompt khoảng 2.445 token, cùng 10 đơn như câu 2.

   | Layout | Token lấy từ cache | TTFT trung vị |
   |---|---:|---:|
   | Prefix ổn định trước | 89.5% | 34 ms |
   | Order ID lên đầu | 20.0% | 409 ms |

   Đặt order ID lên đầu làm TTFT chậm khoảng **12 lần**. Hit rate khớp mô phỏng ở câu 2 (9/10 và 2/10 request): mỗi đơn mới chỉ dùng lại được 4 token đầu rồi phải tính lại khoảng 2.440 token, chỉ A1 và B2 lặp lại là hit. Tôi chạy ba lần: hit rate không đổi, TTFT trung vị 33–34 ms và 405–445 ms. Giới hạn: model nhỏ, chạy local, từng request một; con số 12 lần không áp thẳng cho API, và llama.cpp không tính write premium.

## Bài 5 · Semantic-cache trap

1. **88%**: 7 trong 8 hit là sai. Khách hỏi đơn #48291 nhưng nhận trạng thái của đơn #48213: thông tin sai, có thể lộ dữ liệu của khách khác, và với câu "hoàn tiền xong chưa" thì dẫn tới khiếu nại. Lỗi này cũng khó phát hiện vì hệ thống vẫn báo cache hit thành công.
2. Ở 0.95 không còn false hit nhưng cũng **không còn hit nào** (0/16), nên cache vô dụng mà vẫn tốn embedding. Không có ngưỡng nào tách được hai nhóm: near-miss cao nhất đạt 0.930, cao hơn paraphrase cao nhất 0.924, còn paraphrase thấp nhất chỉ 0.509. Similarity đo độ giống về chữ, không đo việc hai câu có cùng đáp án.
3. Guard chỉ nhìn từ có chữ số, nên bỏ sót khác biệt viết bằng chữ. Tôi thử ba cặp, guard đều cho qua: "nội thành"/"ngoại thành" (0.886, thành false hit ngay ở ngưỡng 0.85), "có"/"không có bảo hành" (0.844), "thứ hai"/"thứ ba" (0.837). Guard cũng chặn nhầm: "1 món" và "một món" cùng nghĩa nhưng khác entity. Ngoài guard, nên giới hạn khoá cache theo tenant/user và không cache câu hỏi về trạng thái đơn.
4. (tuỳ chọn) Đo bằng `real_embedding.py` với `gemini-embedding-001` (model trong `semantic_cache.py`) và `embeddinggemma` chạy local.

   | | Trigram | embeddinggemma | Gemini |
   |---|---:|---:|---:|
   | Similarity trung bình, paraphrase | 0.747 | 0.866 | 0.963 |
   | Similarity trung bình, near-miss | 0.898 | 0.881 | 0.908 |
   | Ở 0.85: hit đúng / false hit | 1 / 7 (88% sai) | 4 / 7 (64% sai) | 8 / 8 (50% sai) |
   | Ở 0.95: hit đúng / false hit | 0 / 0 | 1 / 0 | 5 / 0 |
   | Ở 0.85 có entity guard | 1 / 0 | 4 / 0 | 8 / 0 |

   **Nhẹ đi về tỉ lệ, nặng thêm về số lượng.** Với Gemini ở 0.85, tỉ lệ sai giảm còn 50% vì mọi paraphrase đều hit, nhưng cả 8/8 near-miss cũng lọt, nhiều hơn trigram (7/8). Vậy ngưỡng 0.85 trong `semantic_cache.py` không chặn được cặp nào trong tập này. Nâng lên 0.95 thì hết false hit và còn 5/8 paraphrase, tốt hơn nhiều so với trigram ở câu 2; nhưng near-miss cao nhất đã ở 0.950, sát ngay ngưỡng, nên không an toàn. Entity guard ở 0.85 cho kết quả tốt nhất: 8 hit đúng, 0 false hit. Tập chỉ có 16 cặp nên các tỉ lệ chỉ mang tính tham khảo.

## Bài 6 · Log sampling

1. **5.9 lần** (50.000 → 8.538 log), giữ đủ 98/98 ERROR. Lý do thấp hơn 10×: 567 trace (11.3%) thuộc diện phải giữ 100%, chiếm 5.670 log, tức 66% số log còn lại. Riêng phần này đã giới hạn mức giảm ở 8.8×, dù bỏ hết trace bình thường. Trace bình thường thì giảm 15.5×, đúng trong khoảng của slide. Muốn đạt 10–100× thì tỉ lệ trace lỗi/chậm phải thấp hơn nhiều, hoặc phải có nhiều DEBUG hơn.
2. Để giữ hoặc bỏ nhất quán theo trace. Với bucket chung, trace được chọn có đủ mọi log INFO, nên đọc được toàn bộ các bước của agent. Tung đồng xu riêng ở mức 10% thì xác suất giữ đủ 6 log INFO của một trace là 0.1⁶, gần như mọi trace đều thủng. Bucket là hash của `trace_id` nên các service khác nhau cũng ra cùng quyết định mà không cần trao đổi.
3. Head sampling quyết định lúc request bắt đầu, khi chưa biết latency, cost hay lỗi. Trong dữ liệu có 198 trace chỉ bị giữ vì chậm hoặc đắt (không có ERROR/WARN); head sampling 10% theo cùng bucket sẽ bỏ **181/198**. Tính cả trace lỗi là 514/567. Đây đúng là các trace cần nhất khi điều tra loop chạy lâu hay cost tăng vọt.
4. Giữ nguyên luật 100% và nới nhẹ phần trace bình thường. Nâng DEBUG từ 1% lên 5% cho 5% trace đầy đủ mọi log, vì bucket lồng nhau: mức giảm còn 5.4×, cost từ $0.36 lên $0.39/ngày ở 1M log/ngày. Nâng INFO lên 20% đắt hơn: 4.6×, $0.46/ngày. Tôi chọn phương án DEBUG 5%, bật có thời hạn cho đúng feature đang debug. Pattern tổng thể (số bước, latency, tỉ lệ tool call) thì lấy từ metrics, không cần giữ log.

## Bài 7 · Cut-validation gate

| Ứng viên | Eval | p95 latency | p95 TTFT | Cost | Kết quả |
|---|---:|---:|---:|---:|---|
| Cascade 0.6 | 0.905 | 3900 ms | 700 ms | −76% | **PASS** |
| 100% Haiku | 0.818 | 1900 ms | 300 ms | −94% | FAIL: `eval_below_min`, `eval_regression` |
| Scale-to-zero | 0.920 | 9400 ms | 8900 ms | −17% | FAIL: `latency_p95`, `ttft_p95` |
| Order ID lên đầu | 0.920 | 3350 ms | 560 ms | +11% | FAIL: `no_savings` |

1. **100% Haiku**, $0.00049/resolved (−94%). Bị loại vì eval 0.818 dưới mức tối thiểu 0.90, và giảm 0.102 so với baseline trong khi chỉ cho phép 0.02. Con số −94% cũng chưa tính chi phí người xử lý ticket hỏng; bài 1 cho thấy tính vào thì Haiku đắt hơn. Cascade 0.6 tuy PASS nhưng sát vạch: eval hơn 0.005, p95 latency còn 100 ms. Kết hợp với bài 3 câu 4, tôi sẽ đưa ngưỡng 0.7 qua gate trước khi ship. Ngoài ra, file baseline ghi eval 0.920 còn bài 3 đo Sonnet được 98.3%; nếu dùng số của bài 3 thì cascade 0.6 giảm 7.8 điểm và sẽ FAIL `eval_regression`, nên phải đo baseline và ứng viên trên cùng một tập eval.
2. Giữ **một replica ấm** ban đêm (scale-to-one) và chỉ tắt các replica còn lại; chỉ replica cuối cùng gây cold start khi có request đến. Nếu một GPU rảnh vẫn quá đắt thì chuyển request ban đêm sang API trong lúc GPU khởi động. Cách nào cũng phải đo lại và chạy qua gate, vì khoản tiết kiệm sẽ nhỏ hơn 17%.
3. Vì mục đích của thay đổi là giảm cost. Ứng viên này giữ nguyên eval và latency, nên nếu chỉ kiểm chất lượng thì sẽ PASS dù cost **tăng 11%**. Cost không giảm là dấu hiệu cấu hình sai (ở đây là thứ tự prefix), và ship vào chỉ thêm rủi ro mà không được gì. Cost bằng nhau cũng FAIL vì lý do đó.
4. Hai chỗ: (a) **CI bắt buộc** trên PR sửa prompt, model, ngưỡng router, cấu hình cache hoặc autoscaling, dùng exit code 1 để chặn merge; (b) chạy lại trên **số liệu canary** trước khi mở 100% traffic, vì latency và hit rate chỉ đúng với traffic thật. Quyền override: chủ sản phẩm cùng on-call SRE, cần cả hai, ghi lý do, có hạn (ví dụ 7 ngày) và kế hoạch rollback. Người đề xuất cắt cost không được tự duyệt.
