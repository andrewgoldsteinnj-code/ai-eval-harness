# The harness itself, for running evals against the offline Ollama in compose.yml.
# Dependencies come from the pinned lock file. The build needs the internet once;
# the container it makes runs on the offline network.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN useradd --create-home --uid 10001 runner
WORKDIR /work
COPY requirements-lock.txt ./
# Behind a TLS-inspecting proxy, add: --secret id=ca,src=/path/to/ca-bundle.crt (and --build-arg HTTPS_PROXY=...).
RUN --mount=type=secret,id=ca,required=false \
    if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir -r requirements-lock.txt
COPY evalharness ./evalharness
COPY data ./data
COPY prices.json pyproject.toml ./
RUN mkdir -p /work/logs && chown runner /work/logs
USER runner
ENV INSPECT_LOG_DIR=/work/logs PYTHONDONTWRITEBYTECODE=1 XDG_DATA_HOME=/tmp/xdg-data XDG_CACHE_HOME=/tmp/xdg-cache
