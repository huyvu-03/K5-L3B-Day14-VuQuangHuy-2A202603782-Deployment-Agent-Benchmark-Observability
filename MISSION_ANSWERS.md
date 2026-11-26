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

### Bài 2.1 — Câu hỏi về Dockerfile

1. **Image nền.** `FROM python:3.11` chọn image có sẵn Python 3.11 và `pip`.
2. **Thư mục làm việc.** `WORKDIR /app` đặt thư mục làm việc trong container thành `/app`. Các lệnh `COPY ... .` chép tệp vào đó, và lệnh `python app.py` cũng chạy từ thư mục này.
3. **Sao chép `requirements.txt` trước mã ứng dụng.** Khi chỉ sửa `app.py`, Docker có thể dùng lại lớp đã cài thư viện. Khi `requirements.txt` thay đổi, lớp đó phải được tạo lại và Docker chạy lại `pip install`.
4. **Khác biệt giữa `CMD` và `ENTRYPOINT`.** `CMD` cung cấp lệnh hoặc đối số mặc định. Đối số sau tên image trong `docker run` thay thế `CMD`. `ENTRYPOINT` chỉ định chương trình chính. Với `ENTRYPOINT` dạng exec, các đối số sau tên image được truyền vào chương trình đó. Dockerfile này chỉ dùng `CMD ["python", "app.py"]`, nên mặc định container khởi động agent.

[Dockerfile bản develop](02-docker/develop/Dockerfile)

### Bài 2.2 — Build và chạy container

Gửi yêu cầu đến container đang chạy:

```bash
curl -i -X POST 'http://localhost:8000/ask?question=What%20is%20Docker%3F'
```

Phản hồi thực tế:

```http
HTTP/1.1 200 OK
content-type: application/json

{"answer":"Container là cách đóng gói app để chạy ở mọi nơi. Build once, run anywhere!"}
```

Lệnh `docker images my-agent:develop` hiển thị image ID `194755040f6c`, dung lượng đĩa (`DISK USAGE`) **1.67 GB** và kích thước nội dung (`CONTENT SIZE`) **426 MB**. Sau khi kiểm tra, lệnh `docker stop day14-cp2-develop` trả về tên container đã dừng.

### Bài 2.3 — So sánh kích thước image

Kết quả từ `docker images my-agent`:

| Image | ID | Dung lượng đĩa (DISK USAGE) | Kích thước nội dung (CONTENT SIZE) |
| --- | --- | --- | --- |
| `my-agent:develop` | `194755040f6c` | 1.67 GB (khoảng 1.670 MB) | 426 MB |
| `my-agent:advanced` | `0384e69c124c` | 240 MB | 57.4 MB |

So với bản develop, bản advanced giảm khoảng **85,6% dung lượng đĩa** theo phép tính `(1670 − 240) / 1670 × 100` và **86,5% kích thước nội dung** theo phép tính `(426 − 57.4) / 426 × 100`. Các tỷ lệ được tính từ số liệu đã làm tròn trong đầu ra.

- **Giai đoạn builder.** Dùng `python:3.11-slim`, cài `gcc` và `libpq-dev`, rồi cài thư viện Python vào `/root/.local`.
- **Giai đoạn runtime.** Bắt đầu từ một image `python:3.11-slim` mới, sao chép các thư viện Python đã cài cùng mã ứng dụng, rồi chạy Uvicorn bằng tài khoản `appuser`.
- **Lý do image nhỏ hơn.** Image nền `slim` nhỏ hơn image `python:3.11` của bản develop. Các công cụ chỉ dùng khi build nằm ở giai đoạn builder nên không chiếm chỗ trong image runtime.

[Dockerfile bản production](02-docker/production/Dockerfile)

### Bài 2.4 — Docker Compose và Nginx

```mermaid
flowchart LR
    Client["Máy khách (curl)"] -->|"HTTP cổng 80"| Nginx["nginx"]
    Nginx -->|"Chuyển tiếp đến agent:8000"| Agent["agent (FastAPI)"]
    Agent -.->|"REDIS_URL"| Redis["redis:6379"]
    Agent -.->|"QDRANT_URL"| Qdrant["qdrant:6333"]
```

Nginx nhận yêu cầu trên cổng 80 và chuyển tiếp đến agent qua mạng Compose `internal`. Agent được cấu hình địa chỉ Redis và Qdrant qua biến môi trường. Compose đợi hai dịch vụ này vượt qua kiểm tra tình trạng trước khi khởi động agent. Mũi tên nét đứt biểu thị cấu hình kết nối. [docker-compose.yml](02-docker/production/docker-compose.yml) · [nginx.conf](02-docker/production/nginx/nginx.conf)

```bash
curl -i http://localhost/health
curl -i -X POST http://localhost/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Explain microservices"}'
```

**`GET /health`**

```http
HTTP/1.1 200 OK
Server: nginx
Content-Type: application/json

{"status":"ok","uptime_seconds":32.9,"version":"2.0.0","timestamp":"2026-11-26T09:12:22.646300"}
```

**`POST /ask`**

```http
HTTP/1.1 200 OK
Server: nginx
Content-Type: application/json

{"answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé."}
```

Cả hai phản hồi đều trả về `200 OK` và có header `Server: nginx`. Kết quả xác nhận có thể kiểm tra `/health` và gửi câu hỏi dạng JSON tới `/ask` qua Nginx.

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

### Bài 4.1 — Xác thực bằng API key

Gửi hai yêu cầu `POST /ask` với nội dung JSON `{"question":"Hello"}` đến bản develop.

**Không gửi header `X-API-Key`:**

```http
HTTP/1.1 401 Unauthorized
date: Thu, 26 Nov 2026 09:23:15 GMT
server: uvicorn
content-length: 67
content-type: application/json

{"detail":"Missing API key. Include header: X-API-Key: <your-key>"}
```

**Gửi header `X-API-Key: [đã che]`:**

```http
HTTP/1.1 200 OK
date: Thu, 26 Nov 2026 09:23:20 GMT
server: uvicorn
content-length: 145
content-type: application/json

{"question":"Hello","answer":"Đây là câu trả lời từ AI agent (mock). Trong production, đây sẽ là response từ OpenAI/Anthropic."}
```

Ứng dụng từ chối yêu cầu thiếu khóa với mã `401`. Khi khóa trong header khớp với cấu hình, ứng dụng trả về `200` và câu trả lời từ mock LLM.

### Bài 4.2–4.3 — Xác thực JWT và giới hạn tần suất

**Bài 4.2.** Tài khoản `student` gọi `POST /auth/token` và nhận `200 OK`. JWT được dùng trong header `Authorization: Bearer [đã che]` khi gọi `POST /ask`.

**Bài 4.3.** Trong 12 yêu cầu `POST /ask`, 10 yêu cầu đầu trả về `200 OK`, còn yêu cầu thứ 11 và 12 trả về `429 Too Many Requests`. Kết quả khớp với giới hạn 10 yêu cầu/phút của tài khoản `student`.

Trích log Uvicorn:

```text
INFO:     127.0.0.1:50446 - "POST /auth/token HTTP/1.1" 200 OK
INFO:     127.0.0.1:58016 - "POST /ask HTTP/1.1" 200 OK
INFO:     127.0.0.1:58032 - "POST /ask HTTP/1.1" 429 Too Many Requests
INFO:     127.0.0.1:58042 - "POST /ask HTTP/1.1" 429 Too Many Requests
```

Phản hồi thực tế từ `curl -i` khi chạy lại vòng lặp:

```http
HTTP/1.1 429 Too Many Requests
date: Thu, 26 Nov 2026 09:26:54 GMT
server: uvicorn
x-ratelimit-limit: 10
x-ratelimit-remaining: 0
x-ratelimit-reset: 1795685275
retry-after: 59
content-length: 98
content-type: application/json
x-content-type-options: nosniff
x-frame-options: DENY
x-xss-protection: 1; mode=block
referrer-policy: strict-origin-when-cross-origin

{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":59}}
```

Phản hồi xác nhận đã dùng hết 10 lượt trong cửa sổ 60 giây. Máy chủ yêu cầu đợi 59 giây trước khi thử lại.

### Bài 4.4 — Kiểm soát chi phí

Trước khi gọi mock LLM, endpoint `POST /ask` gọi `check_budget()` để kiểm tra chi phí đã phát sinh. Nếu tổng chi phí của dịch vụ đã chạm ngưỡng **10 USD**, ứng dụng trả về `503 Service Unavailable`. Nếu người dùng đã chạm hạn mức **1 USD/ngày**, ứng dụng trả về `402 Payment Required`. Sau khi tạo câu trả lời, ứng dụng ước tính số token đầu vào và đầu ra, tính chi phí theo đơn giá tương ứng, rồi dùng `record_usage()` để cập nhật mức sử dụng của người dùng và tổng chi phí.

Rate limiter giới hạn **số yêu cầu trong một khoảng thời gian**, ví dụ 10 yêu cầu/phút đối với tài khoản `student`. Cost guard giới hạn **chi phí tích lũy**, vì các yêu cầu có độ dài khác nhau có thể tiêu tốn số token khác nhau. Bản demo lưu số liệu trong bộ nhớ và kiểm tra chi phí đã ghi nhận trước mỗi lần gọi, nên một yêu cầu được chấp nhận vẫn có thể đẩy tổng chi phí vượt ngưỡng.

[Kiểm tra ngân sách và ghi nhận mức sử dụng](04-api-gateway/production/cost_guard.py#L60-L110) · [Luồng xử lý của endpoint](04-api-gateway/production/app.py#L140-L153)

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
| Gợi ý và điền đáp án Bài 2.1 | Đọc Dockerfile bản develop và soạn bốn câu trả lời | Duyệt nội dung gợi ý trước khi điền | [Đối chiếu các lệnh với Dockerfile bản develop] |
| Ghi kết quả Bài 2.2 | Tóm tắt phản hồi HTTP và hai cột kích thước image | Chạy curl, kiểm tra image và dừng container | Phản hồi trả về `200 OK`. Số liệu lấy từ `docker images my-agent:develop`. |
| Ghi kết quả Bài 2.3 | Tính tỷ lệ giảm theo từng cột và giải thích hai giai đoạn build | Chạy `docker images my-agent` và cung cấp đầu ra | Số liệu lấy từ đầu ra thực tế. Mô tả hai giai đoạn dựa trên Dockerfile bản production. |
| Ghi kết quả Bài 2.4 | Vẽ sơ đồ từ cấu hình Compose và Nginx, ghi lại mã HTTP và nội dung hai phản hồi | Chạy hai lệnh curl qua Nginx và cung cấp đầu ra | Cả hai phản hồi thực tế có `200 OK` và `Server: nginx`. |
| Ghi kết quả Bài 4.1 | Ghi lại hai phản hồi HTTP và che giá trị API key | Gửi hai yêu cầu curl, một yêu cầu thiếu khóa và một yêu cầu có khóa hợp lệ | Đầu ra thực tế lần lượt là `401 Unauthorized` và `200 OK`. |
| Ghi kết quả Bài 4.2–4.3 | Tóm tắt kết quả xác thực và đếm mã trạng thái từ log Uvicorn | Chạy bản production, lấy JWT và gửi 12 yêu cầu | Log ghi `200 OK` cho yêu cầu lấy JWT, sau đó ghi 10 phản hồi `200` và 2 phản hồi `429` cho `/ask`. |
| Lấy phản hồi HTTP 429 cho Bài 4.3 | Gợi ý vòng lặp hiển thị phản hồi 429 đầu tiên và ghi lại kết quả | Chạy lại vòng lặp bằng `curl -i` | Phản hồi thực tế có mã `429`, số lượt còn lại bằng 0 và `retry-after: 59`. |
| Gợi ý và điền phần giải thích Bài 4.4 | Soạn phần giải thích cách kiểm tra ngân sách, ghi nhận chi phí và phân biệt với giới hạn tần suất | Đọc mã và duyệt nội dung gợi ý trước khi điền | Các ngưỡng và mã HTTP được đối chiếu với `cost_guard.py` và luồng xử lý trong `app.py`. |
