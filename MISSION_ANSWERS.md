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

## Phần 3 — Triển khai lên cloud

### Bài 3.1 — Triển khai agent Part 6 trên Railway

- Nền tảng triển khai — Railway, với agent từ thư mục `06-lab-complete/` và Redis trong cùng dự án.
- URL công khai — [Agent trên Railway](https://agent-production-31b4ea34.up.railway.app)
- Lệnh kiểm tra và ảnh chụp — [DEPLOYMENT.md](DEPLOYMENT.md)

| Yêu cầu | Mã HTTP thực tế |
| --- | --- |
| `GET /health` | `200` |
| `GET /ready` | `200` |
| `POST /ask` thiếu API key | `401` |
| `POST /ask` có API key hợp lệ | `200` |

Kết quả cho thấy agent truy cập được Redis và yêu cầu gọi `/ask` phải có khóa hợp lệ. [Ảnh kết quả kiểm tra](screenshots/test.png)

### So sánh cấu hình Railway và Render

- Railway dùng `railway.toml` để chọn Dockerfile làm nguồn build và đặt đường dẫn kiểm tra `/health`. Cổng lắng nghe lấy từ biến `PORT`. Redis được tạo riêng trong dự án, sau đó agent tham chiếu URL kết nối qua biến môi trường. [Cấu hình Railway](06-lab-complete/railway.toml) · [Dockerfile](06-lab-complete/Dockerfile)
- Render Blueprint dùng `render.yaml` để khai báo tài nguyên và biến môi trường. Bản mẫu Part 3 khai báo cả web service chạy Python lẫn Redis. Mẫu dành cho agent Part 6 dùng `runtime: docker` để chạy cùng Dockerfile, đặt `healthCheckPath: /health` và dùng `generateValue` hoặc `sync: false` để quản lý khóa ngoài mã nguồn. [Blueprint mẫu Part 3](03-cloud-deployment/render/render.yaml) · [Khung cấu hình Part 6](06-lab-complete/render.yaml)

### Bài 3.3 — Pipeline Cloud Run

1. `cloudbuild.yaml` cài thư viện và chạy `pytest` trước bước build.
2. Docker build image, gắn tag theo `COMMIT_SHA` và `latest`, rồi đẩy cả hai tag lên registry.
3. Cloud Build chạy `gcloud run deploy` với image theo `COMMIT_SHA` tại `asia-southeast1`.
4. `service.yaml` là mẫu cấu hình dịch vụ riêng, khai báo tài nguyên, giới hạn số instance, các probe và biến lấy từ Secret Manager.

[cloudbuild.yaml](03-cloud-deployment/production-cloud-run/cloudbuild.yaml) · [service.yaml](03-cloud-deployment/production-cloud-run/service.yaml)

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

### Bài 5.1 — Kiểm tra tình trạng và mức độ sẵn sàng

**`curl -i http://localhost:8000/health`**

```http
HTTP/1.1 200 OK
server: uvicorn
content-type: application/json

{"status":"ok","uptime_seconds":7.7,"version":"1.0.0","environment":"development","timestamp":"2026-11-26T09:33:14.021661+00:00","checks":{"memory":{"status":"ok","used_percent":14.3}}}
```

**`curl -i http://localhost:8000/ready`**

```http
HTTP/1.1 200 OK
server: uvicorn
content-type: application/json

{"ready":true,"in_flight_requests":1}
```

`/health` dùng để kiểm tra tiến trình còn phản hồi hay không. Kết quả ghi nhận trạng thái `ok`, thời gian chạy 7,7 giây và mức sử dụng bộ nhớ 14,3%. `/ready` dùng để quyết định có nên chuyển yêu cầu đến agent. Trong lần kiểm tra này, `ready: true` cho biết agent đã sẵn sàng. Bộ đếm `in_flight_requests` là 1 tại thời điểm tạo phản hồi.

### Bài 5.2 — Dừng ứng dụng có kiểm soát

Sau khi kiểm tra `/health` và `/ready`, nhấn Ctrl+C để gửi `SIGINT` (tín hiệu số 2). Uvicorn chờ ứng dụng hoàn tất bước shutdown trong trình xử lý vòng đời trước khi kết thúc tiến trình.

```text
INFO:     Shutting down
INFO:     Waiting for application shutdown.
2026-11-26 16:34:16,065 INFO 🔄 Graceful shutdown initiated...
2026-11-26 16:34:16,065 INFO ✅ Shutdown complete
INFO:     Application shutdown complete.
INFO:     Finished server process [15352]
2026-11-26 16:34:16,065 INFO Received signal 2 — uvicorn will handle graceful shutdown
```

Log xác nhận bước shutdown đã hoàn tất sau Ctrl+C.

**Kiểm tra với `SIGTERM`.** Chạy `curl -i -X POST 'http://localhost:8000/ask?question=Long%20task'` ở chế độ nền, đợi 0,05 giây rồi gửi `kill -TERM "$SERVER_PID"` đến tiến trình Uvicorn (PID 16181).

```text
INFO:     Shutting down
INFO:     127.0.0.1:54058 - "POST /ask?question=Long%20task HTTP/1.1" 200 OK
HTTP/1.1 200 OK
{"answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận."}
INFO:     Waiting for application shutdown.
2026-11-26 16:52:28,056 INFO 🔄 Graceful shutdown initiated...
2026-11-26 16:52:28,056 INFO ✅ Shutdown complete
INFO:     Application shutdown complete.
INFO:     Finished server process [16181]
2026-11-26 16:52:28,056 INFO Received signal 15 — uvicorn will handle graceful shutdown
```

Yêu cầu đang xử lý vẫn nhận được `200 OK` sau khi Uvicorn bắt đầu dừng. Sau đó ứng dụng hoàn tất bước shutdown và tiến trình kết thúc. Tín hiệu số 15 xác nhận lần thử này dùng `SIGTERM`.

### Bài 5.3 — Thiết kế stateless

Nếu lưu lịch sử hội thoại trong RAM, mỗi replica giữ dữ liệu riêng. Ví dụ, Nginx chuyển câu hỏi đầu tiên đến replica A và câu hỏi tiếp theo đến replica B. Replica B sẽ thiếu lịch sử đã lưu ở A. Khi replica A khởi động lại, lịch sử trong RAM của nó cũng mất.

Bản production lưu phiên dưới khóa `session:{session_id}` trong Redis. Khi máy khách gửi lại cùng `session_id` qua `POST /chat`, replica nhận yêu cầu có thể đọc lịch sử từ Redis rồi lưu thêm câu hỏi và câu trả lời vào cùng phiên. Mỗi lần lưu đặt lại thời hạn của phiên thành 3.600 giây. Nhờ dùng chung Redis, các replica có thể phục vụ cùng một phiên mà không cần Nginx chuyển mọi yêu cầu của phiên đó đến cùng một replica. Nếu ứng dụng dùng chế độ lưu dự phòng trong RAM, dữ liệu chỉ có trong tiến trình đã lưu nó. [Hàm lưu và đọc phiên](05-scaling-reliability/production/app.py#L59-L89) · [Xử lý yêu cầu chat](05-scaling-reliability/production/app.py#L129-L157)

### Bài 5.4 — Cân bằng tải

Kiểm tra trạng thái stack bằng `docker compose -p k5-day14-scaling ps`:

| Container | Trạng thái | Cổng |
| --- | --- | --- |
| `k5-day14-scaling-agent-1` | Đang chạy, healthy | `8000/tcp` nội bộ |
| `k5-day14-scaling-agent-2` | Đang chạy, healthy | `8000/tcp` nội bộ |
| `k5-day14-scaling-agent-3` | Đang chạy, healthy | `8000/tcp` nội bộ |
| `k5-day14-scaling-nginx-1` | Đang chạy | Cổng `8080` của máy chủ ánh xạ đến cổng `80` của Nginx |
| `k5-day14-scaling-redis-1` | Đang chạy, healthy | `6379/tcp` nội bộ |

Kết quả xác nhận cả ba replica đều đang chạy và vượt qua kiểm tra tình trạng. Có thể gửi yêu cầu đến Nginx qua `http://localhost:8080`. Bài 5.5 dùng trường `served_by` trong phản hồi để kiểm tra yêu cầu thực tế được chuyển đến các replica nào.

### Bài 5.5 — Kiểm tra phiên dùng chung giữa các replica

Chạy `python test_stateless.py`. Cả năm yêu cầu dùng cùng một phiên.

```text
Session ID: d358eadd-73d9-481c-a1ee-3632d60b9168
Request 1: [instance-3bb924]
Request 2: [instance-88c33e]
Request 3: [instance-1254b9]
Request 4: [instance-3bb924]
Request 5: [instance-88c33e]
Total requests: 5
Instances used: {'instance-1254b9', 'instance-88c33e', 'instance-3bb924'}
✅ All requests served despite different instances!

--- Conversation History ---
Total messages: 10
✅ Session history preserved across all instances via Redis!
```

Nginx phân phối năm yêu cầu cho cả ba replica. Khi đọc lại phiên, lịch sử có đủ 10 tin nhắn, gồm năm câu hỏi và năm câu trả lời. Kết quả cho thấy mỗi replica có thể xử lý yêu cầu của cùng một phiên và truy cập lịch sử dùng chung qua Redis.

## Part 6: Kiểm tra mức độ sẵn sàng triển khai

Chạy đầy đủ `python check_production_ready.py` trong `06-lab-complete/` bằng Ubuntu trên WSL2 với Docker.

```text
  📋 Checklist Deliverable
     ✅ Dockerfile (multi-stage, < 500 MB)
     ✅ docker-compose.yml (agent + redis)
     ✅ .dockerignore
     ✅ Health check endpoint (GET /health)
     ✅ Readiness endpoint (GET /ready)
     ✅ API Key authentication
     ✅ Rate limiting
     ✅ Cost guard
     ✅ Config từ environment variables
     ✅ Structured logging
     ✅ Graceful shutdown
     ✅ Public URL ready (Railway / Render config)
----------------------------------------------------------------
  Result: 12/12 tiêu chí đạt · 41/41 checks passed
  🎉 PASS 12/12 — PRODUCTION READY! Deploy nào!
```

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
| Ghi kết quả Bài 5.1 | Ghi mã HTTP, nội dung JSON và giải thích vai trò của hai endpoint | Chạy `curl -i` cho `/health` và `/ready` | Cả hai phản hồi thực tế có mã `200 OK`. |
| Ghi kết quả Ctrl+C cho Bài 5.2 | Trích log và giải thích tín hiệu `SIGINT` | Nhấn Ctrl+C để dừng bản develop | Log ghi `Application shutdown complete.` và tín hiệu số 2. |
| Ghi kết quả SIGTERM cho Bài 5.2 | Trích phản hồi curl và log shutdown | Gửi yêu cầu POST rồi gửi `SIGTERM` đến tiến trình máy chủ | Yêu cầu trả về `200 OK` sau khi bắt đầu shutdown. Log ghi nhận hoàn tất shutdown và tín hiệu số 15. |
| Soạn phần giải thích Bài 5.3 | Đọc mã lưu phiên và giải thích cách các replica dùng chung lịch sử qua Redis | Đọc lại và duyệt bản nháp | Đã đọc soát nội dung Bài 5.3. |
| Ghi kết quả Bài 5.4 | Tóm tắt trạng thái các container và ánh xạ cổng | Chạy `docker compose -p k5-day14-scaling ps` | Đầu ra hiển thị ba replica và Redis ở trạng thái `healthy`. Nginx ánh xạ cổng `8080` đến cổng `80`. |
| Ghi kết quả Bài 5.5 | Trích đầu ra và giải thích kết quả kiểm tra lịch sử dùng chung | Chạy `python test_stateless.py` | Đầu ra ghi nhận năm yêu cầu do ba replica xử lý và 10 tin nhắn trong lịch sử phiên. |
| Triển khai các yêu cầu CP5 trong mã nguồn | Hoàn thiện agent, các cơ chế dùng Redis, cấu hình Docker và Railway, rồi chạy trình chấm | Xem lại kết quả và tự chạy lại trình chấm | Trợ lý chạy trình chấm đầy đủ trên WSL2 với Docker, đạt `PASS 12/12` và 41/41 kiểm tra. Đã tự chạy lại `python check_production_ready.py` và xác nhận kết quả. |
| Hoàn thiện tài liệu CP6 từ ảnh chụp | Soạn tài liệu triển khai, so sánh Railway với Render và tóm tắt pipeline Cloud Run | Triển khai agent và Redis trên Railway, chạy bốn lệnh kiểm tra và lưu ảnh | Ảnh chụp ghi nhận triển khai thành công, trạng thái sẵn sàng và bốn mã HTTP `200`, `200`, `401`, `200`. |
| Hoàn thành benchmark và eval cho CP7 | Thêm histogram độ dài câu hỏi, chạy benchmark và eval trên WSL2, bổ sung hai mục kiến thức còn thiếu và điền báo cáo | Đọc lại và kiểm tra kết quả CP7 | Trợ lý kiểm tra histogram qua `/metrics` và lưu 10 tệp JSON từ các lần chạy thật. Bản v2 sau khi sửa đạt 23/23 và không có regression. Đã tự kiểm tra lại kết quả CP7. [Báo cáo benchmark](BENCHMARK_REPORT.md) |
| Hoàn thành các bài observability và scaling của CP8 | Sửa đường dẫn cài thư viện trong Dockerfile, chạy Locust và promtool, chụp bốn ảnh, đối chiếu trace với log và điền báo cáo | Đọc lại và tự kiểm tra kết quả CP8 | Trợ lý kiểm tra số liệu trong CSV, đối chiếu hai `trace_id` và xác nhận hai cảnh báo cùng ở trạng thái `firing`. Đã tự kiểm tra lại phần việc CP8. [Báo cáo benchmark](BENCHMARK_REPORT.md) |
