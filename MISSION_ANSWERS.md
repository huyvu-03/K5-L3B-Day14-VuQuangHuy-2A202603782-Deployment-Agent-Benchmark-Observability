# Day 14 Lab - Mission Answers

## Part 1: Localhost vs Production

### Bài 1.1 — Các vấn đề phát hiện

1. **Ghi cứng thông tin xác thực trong mã nguồn.** API key và URL kết nối cơ sở dữ liệu được khai báo trực tiếp trong mã. Nếu dùng thông tin thật, người có quyền đọc kho mã có thể thấy chúng, và mỗi lần thay khóa hoặc mật khẩu đều phải sửa mã. [develop/app.py, dòng 17–18](01-localhost-vs-production/develop/app.py#L17-L18)
2. **Ghi dữ liệu nhạy cảm vào log.** Hàm xử lý in câu hỏi, API key và câu trả lời bằng `print()`. Người có quyền xem log có thể đọc được khóa và dữ liệu của người dùng. [develop/app.py, dòng 32–38](01-localhost-vs-production/develop/app.py#L32-L38)
3. **Cố định địa chỉ và cổng.** Máy chủ lắng nghe tại `localhost:8000`, nên chỉ nhận kết nối từ bên trong container. Cổng cố định cũng có thể khác cổng mà nền tảng triển khai cấp qua biến môi trường `PORT`. [develop/app.py, dòng 49–52](01-localhost-vs-production/develop/app.py#L49-L52)
4. **Bật chế độ tự tải lại khi mã thay đổi.** Với `reload=True`, máy chủ có thể khởi động lại khi tệp thay đổi, làm gián đoạn các yêu cầu đang được xử lý. [develop/app.py, dòng 53](01-localhost-vs-production/develop/app.py#L53)
5. **Thiếu endpoint kiểm tra tình trạng và mức độ sẵn sàng.** Ứng dụng chỉ định nghĩa `/` và `/ask`. Phản hồi từ `/` cho thấy tiến trình vẫn trả lời được, nhưng nền tảng triển khai chưa có điểm kiểm tra riêng để xác định agent đã sẵn sàng nhận yêu cầu hay chưa. [develop/app.py, dòng 25–39](01-localhost-vs-production/develop/app.py#L25-L39)
6. **Thiếu bước dọn dẹp khi ứng dụng dừng.** Uvicorn xử lý việc dừng máy chủ. Ứng dụng FastAPI chưa đăng ký hàm xử lý vòng đời để đóng kết nối hoặc giải phóng tài nguyên do ứng dụng quản lý khi dừng. [develop/app.py, dòng 13](01-localhost-vs-production/develop/app.py#L13)

### Bài 1.2 — Chạy phiên bản develop

Lệnh đã chạy:

```bash
curl -X POST 'http://localhost:8000/ask' \
  -H 'Content-Type: application/json' \
  -d '{"question": "Hello"}'
```

Phản hồi thực tế:

```json
{"detail":[{"type":"missing","loc":["query","question"],"msg":"Field required","input":null}]}
```

Phản hồi cho thấy yêu cầu đã tới ứng dụng. FastAPI báo thiếu trường `question` trong query string vì lệnh gửi trường này trong phần thân JSON. Hàm `ask_agent(question: str)` nhận `question` qua URL. [develop/app.py, dòng 29–31](01-localhost-vs-production/develop/app.py#L29-L31)

Lệnh kiểm tra lại:

```bash
curl -i -X POST 'http://localhost:8000/ask?question=Hello'
```

Phản hồi thực tế khi gửi `question` qua URL:

```http
HTTP/1.1 200 OK
date: Thu, 26 Nov 2026 08:14:10 GMT
server: uvicorn
content-length: 126
content-type: application/json

{"answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic."}
```

Mã `200 OK` và trường `answer` xác nhận bản develop nhận tham số `question` qua URL và trả về câu trả lời từ mock LLM.

### Bài 1.3 — So sánh bản develop và production

| Tính năng | Develop | Production | Vì sao quan trọng? |
| --- | --- | --- | --- |
| Cấu hình và thông tin xác thực | Ghi trực tiếp API key, URL cơ sở dữ liệu và cổng trong mã. | Đọc các giá trị như `HOST`, `PORT`, `DEBUG` và API key từ biến môi trường. | Có thể đổi cấu hình theo môi trường triển khai và thay khóa mà không cần sửa mã. |
| Kiểm tra tình trạng | Có route chào `/`, thiếu endpoint kiểm tra riêng. | Có `/health` để kiểm tra tiến trình và `/ready` để kiểm tra khả năng nhận yêu cầu. | Nền tảng triển khai có thể kiểm tra tình trạng tiến trình và quyết định khi nào chuyển lưu lượng đến ứng dụng. |
| Ghi log | Dùng `print()` để in câu hỏi, câu trả lời và API key mẫu. | Cấu hình định dạng JSON cho log ứng dụng và ghi thông tin yêu cầu mà không in API key. | Log có cấu trúc dễ lọc và tìm kiếm. Việc bỏ API key khỏi log giúp giảm nguy cơ lộ khóa. |
| Dừng có kiểm soát | Dựa vào cơ chế dừng của Uvicorn. | Đăng ký trình xử lý vòng đời FastAPI với bước chạy khi ứng dụng dừng. | Có chỗ để đóng kết nối và giải phóng tài nguyên khi dừng ứng dụng. |

Ví dụ, bản develop cố định cổng `8000`. Bản production truyền `settings.port` vào Uvicorn, lấy giá trị từ biến môi trường `PORT`. [develop/app.py, dòng 52](01-localhost-vs-production/develop/app.py#L52) · [production/app.py, dòng 197](01-localhost-vs-production/production/app.py#L197) · [production/config.py, dòng 18](01-localhost-vs-production/production/config.py#L18)

#### Kết quả kiểm tra thực tế

- `python app.py` khởi động Uvicorn tại `0.0.0.0:8000`. Ứng dụng báo chưa đặt `OPENAI_API_KEY` và dùng mock LLM.
- `curl -i http://localhost:8000/health` trả về `200 OK` với nội dung:

  ```json
  {"status":"ok","uptime_seconds":11.4,"version":"1.0.0","environment":"development","timestamp":"2026-11-26T08:25:52.861946+00:00"}
  ```

- `curl -i http://localhost:8000/ready` trả về `200 OK`. Bản ghi đã lưu đến phần header HTTP.
- Sau khi nhấn Ctrl+C, Uvicorn ghi `Application shutdown complete.` và `Finished server process [13241]`. Sau các dòng này, terminal in traceback kết thúc bằng `KeyboardInterrupt`. Log xác nhận ứng dụng đã hoàn thành bước shutdown trước khi traceback xuất hiện.

## Part 2: Docker

### Exercise 2.1: Dockerfile questions

1. Base image: [Your answer]
2. Working directory: [Your answer]
3. Why copy requirements.txt before application code? [Your answer]
4. How do CMD and ENTRYPOINT differ? [Your answer]

### Exercise 2.2: Build and run

[Paste the build and run commands and the response from the container.]

### Exercise 2.3: Image size comparison

- Develop: [X] MB
- Production: [Y] MB
- Difference relative to the develop image: [Z]%
- Multi-stage build explanation: [Your answer]

### Exercise 2.4: Docker Compose stack

[Draw the service diagram and paste the result of a request through Nginx.]

## Part 3: Cloud Deployment

### Exercise 3.1 or 3.2: Deploy the Part 6 agent

- Platform: [Railway or Render]
- Public URL: [Your deployed URL]
- Deployment details and screenshots: [DEPLOYMENT.md](DEPLOYMENT.md)
- CP6 endpoint checks: [Record the HTTP statuses for health, readiness, and POST /ask with and without a key.]

### Railway and Render comparison

[Compare railway.toml and render.yaml and explain the differences, or link evidence from a deployment on the second platform.]

### Exercise 3.3: Cloud Run pipeline

[Describe the CI/CD pipeline in 3–5 lines based on cloudbuild.yaml and service.yaml.]

## Part 4: API Security

### Exercise 4.1–4.3: Test results

Paste your curl -i outputs with keys and tokens redacted.

- Unauthorized request (401): [Output]
- Authorized request (200): [Output]
- Rate-limit loop (429): [Output]

### Exercise 4.4: Cost guard implementation

[Explain how the budget is checked, how usage is recorded, and how a cost guard differs from a rate limiter.]

## Part 5: Scaling & Reliability

### Exercise 5.1: Health checks

[Explain liveness versus readiness and record the observed responses.]

### Exercise 5.2: Graceful shutdown

[Describe the shutdown behavior and record what you observed.]

### Exercise 5.3: Stateless design

[Explain what happens when session state lives in process memory and how Redis shares it across replicas.]

### Exercise 5.4: Load balancing

[Record how you started three agent replicas and verified the stack through Nginx.]

### Exercise 5.5: Test statelessness

[Paste the output of test_stateless.py and explain what it demonstrates.]

## Part 6: Production-readiness check

[From 06-lab-complete/, run the full check_production_ready.py with Docker. Paste its “📋 Checklist Deliverable” section and the PASS 12/12 result here.]

## AI log

| What I asked | What AI provided | What I changed | How I verified it |
| --- | --- | --- | --- |
| Create the mission answers file from the delivery checklist | A Markdown template with sections for Parts 1–6 | [Record any edits] | [Record your verification] |
| Điền Bài 1.1 bằng tiếng Việt | Đọc mã bản develop và soạn sáu nhận xét kèm dòng mã tham chiếu | [Ghi phần tự chỉnh sửa] | [Đối chiếu từng nhận xét với develop/app.py] |
| Ghi lại kết quả Bài 1.2 | Chép hai phản hồi thực tế và giải thích cách truyền `question` | Chạy lại lệnh với `?question=Hello` | Kết quả thực tế trả về `200 OK` và trường `answer` |
| Điền Bài 1.3 từ mã nguồn và kết quả đã chạy | Soạn bảng so sánh và tóm tắt kết quả kiểm tra | Chạy bản production, gọi hai endpoint và nhấn Ctrl+C | Cả hai endpoint trả về `200 OK`. Log ghi nhận hoàn tất shutdown trước traceback `KeyboardInterrupt`. |
