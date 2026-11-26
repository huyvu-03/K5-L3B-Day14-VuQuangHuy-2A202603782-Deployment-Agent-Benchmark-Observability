# Benchmark & Observability Report — Day 14

**Student:** Vũ Quang Huy  
**Run date:** 26 November 2026 (UTC+7)  
**Environment:** Ubuntu on WSL2, Python 3.14, local Uvicorn servers on ports 8001 and 8002.

## 1. Service objectives

| SLI | Objective | Rationale |
| --- | --- | --- |
| Successful `/ask` response latency (p95) | ≤ 500 ms | Tracks the latency experienced by most successful requests while still reacting to a slow tail. |
| `/ask` error rate | ≤ 2% | Bounds the share of requests that fail, using the load script’s default threshold. |
| Golden dataset accuracy | ≥ 85% in CI; 100% for the final CP7 gate | CI catches low scores before merge. The final CP7 run requires all 23 cases to pass and zero regressions against the v2 baseline. |

### Exercise 7.1 — Metrics

A v2 request about Prometheus succeeded. Its `/metrics` output exposed the following metric types:

| Type | Example | Meaning |
| --- | --- | --- |
| Counter | `http_requests_total` | Counts requests cumulatively by method, route, and status. |
| Gauge | `agent_in_flight_requests` | Rises when a request starts and falls when it finishes. |
| Histogram | `agent_question_length_chars` | Counts submitted question lengths in buckets. After one 40-character question, the exported count was `1.0` and sum was `40.0`. |

Using a raw path as a label could create a time series for each unique path a bot probes. The extra series increase Prometheus memory and storage use and make queries more expensive. Using the route template and a single `unmatched` label bounds path cardinality. The question-length histogram likewise uses fixed buckets. [Metric implementation](06-lab-complete/benchmark-observability/develop/app.py)

## 2. Performance benchmark — Exercise 7.2

### 2.1 Concurrency vs. latency (agent v2)

Each run sent 300 requests at `MOCK_SLOW_RATE=0.03` and `MOCK_ERROR_RATE=0.01`. Throughput and error rate count all requests. The latency percentiles use HTTP 200 responses.

| Concurrency | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error rate | SLO |
| --- | --- | --- | --- | --- | --- | --- |
| [1](06-lab-complete/benchmark-observability/develop/reports/load_v2_c1.json) | 4.32 | 186.8 | 219.3 | 1694.5 | 0.67% | PASS |
| [10](06-lab-complete/benchmark-observability/develop/reports/load_v2_c10.json) | 37.79 | 191.1 | 219.6 | 1694.7 | 2.00% | PASS |
| [50](06-lab-complete/benchmark-observability/develop/reports/load_v2_c50.json) | 106.24 | 194.6 | 233.5 | 1712.9 | 0.67% | PASS |
| [100](06-lab-complete/benchmark-observability/develop/reports/load_v2_c100.json) | 156.26 | 203.3 | 280.2 | 1741.8 | 0.67% | PASS |

Throughput rose from 4.32 to 156.26 RPS as concurrency increased from 1 to 100. Gains tapered as concurrency rose, while p95 increased from 219.3 to 280.2 ms. Concurrency overlaps time spent waiting for mock retrieval and generation. With only 300 requests, a few slow responses can keep the run open after most requests finish, especially at higher concurrency. These runs do not isolate a capacity bottleneck.

### 2.2 Tail latency

Each run sent 300 requests at concurrency 20 with `MOCK_ERROR_RATE=0.01`.

| `MOCK_SLOW_RATE` | Average (ms) | p95 (ms) | p99 (ms) | SLO |
| --- | --- | --- | --- | --- |
| [0](06-lab-complete/benchmark-observability/develop/reports/load_v2_slow_0.json) | 185.2 | 217.4 | 223.9 | PASS |
| [0.03](06-lab-complete/benchmark-observability/develop/reports/load_v2_slow_0.03.json) | 234.6 | 220.2 | 1700.0 | PASS |
| [0.1](06-lab-complete/benchmark-observability/develop/reports/load_v2_slow_0.1.json) | 340.5 | 1683.1 | 1709.7 | FAIL |

At the default 3% slow rate, p99 rose from 223.9 to 1700.0 ms while the average increased from 185.2 to 234.6 ms and p95 barely changed. The average diluted the effect of slow requests. At a 10% slow rate, p95 rose to 1683.1 ms and failed the 500 ms objective even though the average was 340.5 ms. Monitor p99 alongside p95 to see delays affecting a small fraction of requests.

## 3. Answer-quality benchmark — Exercise 7.3

All three runs used the same 23-question golden dataset with `MOCK_ERROR_RATE=0`. Costs are mock estimates.

| Metric | [Agent v1](06-lab-complete/benchmark-observability/develop/reports/eval_v1.json) | [Agent v2](06-lab-complete/benchmark-observability/develop/reports/eval_v2.json) | [Agent v2 after KB fixes](06-lab-complete/benchmark-observability/develop/reports/eval_v2_fixed.json) |
| --- | --- | --- | --- |
| Accuracy | 4.3% (1/23) | 91.3% (21/23) | 100.0% (23/23) |
| Average tokens per question | 56.6 | 109.1 | 114.2 |
| Total cost (USD) | 0.000397 | 0.000762 | 0.000795 |
| Cost per correct answer (USD) | 0.00039735 | 0.00003627 | 0.00003456 |
| p95 latency (ms) | 186.1 | 210.9 | 203.1 |
| Quality gate | FAIL (≥80%) | PASS (≥80%) | PASS (≥100%) |

| Initial v2 failure | Missing keywords | Knowledge-base change |
| --- | --- | --- |
| `security-02` | `token`, `hết hạn`, `chữ ký` | Added a JWT entry covering signatures, expiration, and the difference from API keys. |
| `scaling-03` | `cpu`, `memory`, `custom metrics` | Added a Kubernetes HPA entry describing the metrics it can use to scale pods. |

Retrieval increased token use and total estimated cost. It also improved accuracy from 1/23 to 21/23 and lowered cost per correct answer. After the knowledge-base fixes, both missing cases passed with **zero regressions** against the initial v2 run. The eval p95 values describe this small sample. The load runs provide the performance evidence. [Knowledge base](06-lab-complete/benchmark-observability/develop/utils/mock_llm.py)

### CI quality gate

Start the candidate v2 agent with `MOCK_ERROR_RATE=0` and wait for `/health` before running `python eval/run_eval.py --url http://localhost:8002 --min-accuracy 0.85`. Pass `--baseline` with an approved evaluation report when regression checks are required. The script exits with code 1 if accuracy is below the threshold or a previously correct answer fails against the supplied baseline. Let the command’s exit code fail the CI job and mark that job as a required status check on the target branch to block merging on failure.

## 4. Observability stack (production)

### 4.1 Screenshot

- [ ] Dashboard Grafana khi đang có tải (thấy rõ Golden Signals)
- [ ] Một trace chậm trong Jaeger (thấy span nào chiếm thời gian)
- [ ] Một trace lỗi trong Jaeger (có event `exception`)
- [ ] Trang Alerts của Prometheus với ít nhất 1 alert đang **firing**

### 4.2 Thí nghiệm "phá hệ thống"

| # | Thay đổi | Alert nào firing | Thời gian từ lúc đổi → firing | Panel nào phản ánh rõ nhất |
|---|---|---|---|---|
| A | `MOCK_ERROR_RATE=0.2` | | | |
| B | `MOCK_SLOW_RATE=0.3` | | | |
| C | `LLM_MODEL=mock-llm-large` | | | |
| D | `docker pause` 1 instance | | | |
| E | `AGENT_VERSION=v1` | | | |

**Thí nghiệm E không làm alert nào firing. Bạn sẽ phát hiện loại sự cố này trong production bằng cách nào?**

...

### 4.3 Debug bằng trace

Chọn 1 trace chậm nhất bạn tìm được:

- `trace_id`: ...
- Tổng thời gian: ... ms
- Span chiếm nhiều thời gian nhất: ... (... ms, ...%)
- Dòng log tương ứng (grep theo `trace_id`):

```json

```

---

## 5. Benchmark scaling (production, Locust headless, 100 users, 2 phút)

| Số instance | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Failures |
|---|---|---|---|---|---|
| 1 | | | | | |
| 3 | | | | | |

**Giải thích kết quả:** Scale có cải thiện p95 không? Nút thắt nằm ở đâu?

...

---

## 6. Kết luận

- 3 điều bạn học được về benchmark & observability:
  1. ...
  2. ...
  3. ...
- Nếu đưa agent này lên production thật, bạn sẽ thêm metric / alert nào nữa?

...
