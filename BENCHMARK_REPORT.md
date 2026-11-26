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

## 4. Production observability

### 4.1 Grafana under load (Exercise 7.4)

Locust ran 30 users with a ramp-up of 5 users per second. The Grafana capture shows 18.5 requests/sec, a 1.18% error rate, 5 in-flight requests, and 3 available replicas. The matching Prometheus panel queries returned these readings:

| Observation | Result |
| --- | --- |
| `POST /ask` p95 | 296.35 ms |
| `POST /ask` average | 246.38 ms |
| Requests/sec by replica | `172.18.0.6:8000` at 6.11, `172.18.0.9:8000` at 6.24, `172.18.0.8:8000` at 6.20 |
| Input / output tokens per second | 1342.3 / 716.2 |
| `GET http://localhost:8080/metrics` | HTTP 404 |

The average was about 50 ms below p95, while the p99 line shows a much slower tail. The three per-replica rates were close, consistent with Nginx spreading requests across all three. v2 adds retrieved context to its input, which helps explain why input token throughput was higher. The Tokens/s chart stacks output on top of input. Prometheus scrapes each replica directly. Nginx blocks public access to `/metrics`. [Grafana dashboard under load](screenshots/grafana-dashboard.png)

### 4.2 Alert experiments (Exercise 7.6)

The Prometheus rule tests completed with `SUCCESS` using `promtool` inside the Prometheus container. Both settings below were applied together while Locust kept sending traffic. Elapsed time starts when Compose was invoked to apply the settings. The Prometheus Alerts API was polled approximately every two seconds.

| Change | Alert | First observed firing | Value at first observation | Dashboard panel |
| --- | --- | --- | --- | --- |
| `MOCK_ERROR_RATE=0.2` | `AgentHighErrorRate` | 93 s | 17.32% 5xx | Error rate |
| `MOCK_SLOW_RATE=0.3` | `AgentHighLatencyP95` | 141 s | 1903 ms p95 | Latency p95 |

The error alert checks whether the one-minute `/ask` 5xx ratio stays above 5% for one minute. The latency alert checks whether the one-minute p95 stays above one second for two minutes. The measurement also includes container recreation, scrape timing, and the evaluation interval. [Both alerts firing](screenshots/prometheus-alert-firing.png) · [Alert rules](06-lab-complete/benchmark-observability/production/prometheus/alert_rules.yml)

Switching to v1 can lower answer quality while requests still return HTTP 200. Run the golden-dataset evaluation as a required CI check and re-evaluate a sample after deployment to catch regressions the infrastructure metrics do not measure.

### 4.3 Trace and log correlation (Exercise 7.5)

**Slow request.** Trace `c718e98d1bd93a94f39dc992193f871a` returned HTTP 200 in **1713.52 ms**. The `chat mock-llm-small` operation took **1692.18 ms**, or **98.8%** of the request. Retrieval took 19.33 ms. The enclosing `agent.run` and request spans include the same model call. [Slow trace](screenshots/jaeger-slow-trace.png)

```json
{"ts":"2026-11-26T15:38:12.975620+00:00","level":"INFO","service":"observable-agent","instance":"9c03c0d00d9a","event":"llm_call","trace_id":"c718e98d1bd93a94f39dc992193f871a","span_id":"382f54167c7f1c47","request_id":"524853e50403","model":"mock-llm-small","agent_version":"v2","input_tokens":95,"output_tokens":55,"cost_usd":0.000047,"llm_ms":1691.5}
```

**Failed request.** Trace `f418208b9b2b5040418e380d81cb6da5` returned HTTP 503 in **100.13 ms**. The `chat mock-llm-small` span lasted **75.23 ms** and recorded a `utils.mock_llm.LLMError` exception with the message `Upstream LLM error: 503 Service Unavailable (mock)`. [Failed trace with exception event](screenshots/jaeger-error-trace.png)

```json
{"ts":"2026-11-26T15:38:06.411713+00:00","level":"INFO","service":"observable-agent","instance":"9c03c0d00d9a","event":"llm_error","trace_id":"f418208b9b2b5040418e380d81cb6da5","span_id":"feffbaebb35d70e3","request_id":"80fb2f7023eb","error":"Upstream LLM error: 503 Service Unavailable (mock)"}
```

## 5. Scaling benchmark (Exercise 7.7)

Each headless Locust run used 100 users, a ramp-up of 10 users/sec, and a two-minute duration with the same mock settings. The table uses the `Aggregated` row, which includes both `/ask` and `/health`.

| Replicas | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Failures / requests |
| --- | --- | --- | --- | --- | --- |
| 1 | 65.94 | 190 | 270 | 1700 | 77 / 7828 |
| 3 | 66.11 | 190 | 220 | 1700 | 54 / 7908 |

With three replicas, p95 fell by 50 ms, about 18.5%, while p50 and p99 stayed the same and throughput stayed near 66 RPS. This workload did not establish the maximum capacity of either setup. Locust uses paced users, and adding replicas does not shorten the simulated slow model call that dominates the p99 tail. The mock injects upstream failures randomly, so the lower failure count in this run alone does not establish that scaling reduced the error rate. [One-replica CSV](benchmark-results/scale_1_stats.csv) · [Three-replica CSV](benchmark-results/scale_3_stats.csv)

## 6. Takeaways

1. p99 revealed slow model calls concealed by the average during the default load test.
2. Correlating a trace to a JSON log by `trace_id` identified the generation step as the source of both model delay and the simulated upstream failure.
3. The quality gate detected answer regressions that HTTP status and latency metrics cannot see.

For a production deployment, add a synthetic request from outside the service and alert on the proxy’s own 5xx rate. The first CP8 startup returned Nginx errors while the agent could not import Uvicorn. The observability Dockerfile now installs dependencies into a runtime path shared with its non-root user. The benchmark results above are from the subsequent healthy runs.
