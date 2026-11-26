# Deployment Information

## Public URL

[Railway agent](https://agent-production-31b4ea34.up.railway.app)

## Platform

Railway deploys the Part 6 Dockerfile from `/06-lab-complete` on the GitHub fork’s `main` branch. The agent connects to Redis in the same Railway project.

## Test Commands

Run in Bash. Enter the deployed agent’s API key at the hidden prompt.

```bash
BASE='https://agent-production-31b4ea34.up.railway.app'
read -rsp 'Agent API key: ' AGENT_API_KEY
printf '\n'

curl -sS -o /dev/null -w 'health: %{http_code}\n' "$BASE/health"
curl -sS -o /dev/null -w 'ready: %{http_code}\n' "$BASE/ready"
curl -sS -o /dev/null -w 'ask without key: %{http_code}\n' \
  -X POST "$BASE/ask" -H 'Content-Type: application/json' \
  -d '{"question":"Hello"}'
curl -sS -o /dev/null -w 'ask with key: %{http_code}\n' \
  -X POST "$BASE/ask" -H 'Content-Type: application/json' \
  -H "X-API-Key: $AGENT_API_KEY" -d '{"question":"Hello"}'

unset AGENT_API_KEY
```

The CP6 test returned:

```text
health: 200
ready: 200
ask without key: 401
ask with key: 200
```

## Environment Variables

| Variable | Configuration |
| --- | --- |
| `PORT` | Provided by Railway. |
| `ENVIRONMENT` | `production` |
| `AGENT_API_KEY` | Secret set on the agent service. |
| `REDIS_URL` | Private connection URL referenced from the Redis service. |

## Screenshots

- [Railway dashboard with the agent and Redis online](screenshots/dashboard.png)
- [Public readiness endpoint](screenshots/running.png)
- [Four CP6 HTTP checks](screenshots/test.png)
