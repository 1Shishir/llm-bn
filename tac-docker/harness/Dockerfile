# Evaluation harness for TheAgentCompany: Python 3.12 + Poetry + OpenHands 0.42.0
# + Docker CLI/buildx/compose. It drives task containers through the host's
# Docker daemon (socket is mounted in), so nothing needs to be installed on Windows.
FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false

RUN apt-get update && apt-get install -y --no-install-recommends \
        bash ca-certificates curl git gnupg jq make procps iputils-ping \
    && install -m 0755 -d /etc/apt/keyrings \
    && curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc \
    && chmod a+r /etc/apt/keyrings/docker.asc \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian bookworm stable" \
        > /etc/apt/sources.list.d/docker.list \
    && apt-get update && apt-get install -y --no-install-recommends \
        docker-ce-cli docker-buildx-plugin docker-compose-plugin \
    && rm -rf /var/lib/apt/lists/*

# poetry.lock is lock-version 2.1, which needs Poetry >= 2.0
RUN pip install "poetry==2.1.3"

# Install the project's locked dependencies (openhands-ai 0.42.0, pyyaml, ...)
# straight into the system interpreter, so `poetry run` works from the mounted repo.
WORKDIR /opt/tac-deps
COPY --from=tac pyproject.toml poetry.lock ./
RUN poetry install --no-root \
    && python -c "import openhands, yaml; print('openhands', openhands.__version__ if hasattr(openhands, '__version__') else 'ok')"

# Commands run the scripts from the mounted tac-docker folder (/opt/tac-docker),
# so editing them on Windows takes effect without rebuilding this image.
RUN printf '#!/bin/sh\nexec python /opt/tac-docker/harness/preflight.py "$@"\n' > /usr/local/bin/tac-preflight \
    && printf '#!/bin/sh\nexec bash /opt/tac-docker/harness/run_eval_safe.sh "$@"\n' > /usr/local/bin/tac-run-eval \
    && printf '#!/bin/sh\nexec bash /opt/tac-docker/harness/smoke_test.sh "$@"\n' > /usr/local/bin/tac-smoke-test \
    && chmod +x /usr/local/bin/tac-preflight /usr/local/bin/tac-run-eval /usr/local/bin/tac-smoke-test

# Shared scratch dir: must be bind-mounted at the SAME path on the Docker host,
# because OpenHands asks the host daemon to mount it into task containers.
# tac-run-eval exports it as TMPDIR, which run_eval.py uses for trajectories.
ENV TAC_SHARED_DIR=/tmp/tac-shared

WORKDIR /tac/evaluation
CMD ["bash"]
