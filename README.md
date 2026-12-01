# Minimal HTTP service

A small Python standard-library HTTP service for demonstrating health checks,
container restart behavior, and clean shutdown. The documented workflow
requires Docker, Docker Compose, and GNU Make (or a compatible `make` utility).

## Setup and operation

Run `make up` to build and start the service, then visit
`http://localhost:8080/healthz` or `http://localhost:8080/hello?name=Ada`.
Run `make logs` to follow container logs and `make down` to stop and remove the
Compose project.

The service binds to `0.0.0.0` and reads its listen port from `PORT` (default
8080). `/healthz` returns `{"status":"ok"}`. `/hello` returns a greeting and
uses `World` when `name` is missing or empty. Other paths return 404.

## Tests

Run `make test`. Compose builds and runs the standard-library unittest suite in
a disposable container with the crash endpoint disabled. Tests cover health,
URL-encoded and missing names, an unknown path, and `/crash` returning 404 when
disabled.

## Health and restart behavior

Compose checks `/healthz` every 10 seconds using Python `urllib`, with a
3-second timeout, 3 retries, and a 5-second start period. No `curl` or `wget`
is required. Compose restart policy `unless-stopped` restarts the container
when its main process exits unexpectedly. Compose does **not** restart a
container merely because its health status becomes `unhealthy`.

For the local assessment demonstration only, Compose sets `ENABLE_CRASH=1`,
which enables `POST /crash`. Calling it terminates the process immediately
with exit code 1 so that the restart policy can be observed. This is a
demonstration endpoint and is not suitable for production. To verify restart
behavior after `make up`, run:

```sh
docker compose ps
docker inspect "$(docker compose ps -q app)" --format 'restarts={{.RestartCount}} status={{.State.Status}}'
docker compose exec app python -c "from urllib.request import Request, urlopen; urlopen(Request('http://127.0.0.1:8080/crash', method='POST'))"
```

The request will fail because the service process exits. Re-run the inspect
command after a few seconds and confirm the restart count increased and the
container is running. This directly demonstrates a process crash; an unhealthy
health check alone does not cause the restart.

## Operational Runbook and Alerting

### Alert: Unexpected container restarts

Recommended alert rule: trigger an alert when the container restarts more than
3 times within 5 minutes. This is a recommended threshold only; no monitoring
or alerting infrastructure or alert rule is configured by this project.
Repeated restarts may indicate application crashes or other service
instability.

Investigate with Docker Compose:

```sh
docker compose ps
docker inspect "$(docker compose ps -q app)" --format 'restarts={{.RestartCount}} status={{.State.Status}}'
make logs
```

Review the logs around each restart and correlate them with the restart count
and container status to identify the cause.

### Runbook: Service unavailable

1. Check the container status with `docker compose ps`.
2. Inspect service output with `make logs`.
3. Check the health endpoint with `curl http://localhost:8080/healthz`.
4. If the container is stopped, start it with `make up`.
5. If it is repeatedly crashing, inspect the logs and investigate the
   underlying cause before attempting recovery.
6. After recovery, verify that `curl http://localhost:8080/healthz` returns
   HTTP 200.

## Shutdown and design

Run `docker compose stop` (or `make down`) to stop the service. Python receives
SIGTERM directly as PID 1 due to the exec-form Docker command. Its handler
starts `server.shutdown()` on a separate thread; after `serve_forever()` exits,
the main flow closes the server socket. This avoids calling `shutdown()` from
the serving thread and allows the container to stop promptly.

The image uses pinned `python:3.13.2-slim`, runs as UID 10001, and relies only
on the Python standard library.
