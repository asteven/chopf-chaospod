# Build the operator image:
#
#   podman build -t ghcr.io/asteven/chopf-chaospod:latest -f Containerfile .
#   podman push ghcr.io/asteven/chopf-chaospod:latest
#
# Reference it at deploy time via kustomize in config/kustomization.yaml:
#
#   images:
#     - name: ghcr.io/asteven/chopf-chaospod
#       newTag: latest
#
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

WORKDIR /app

# Install dependencies first for better layer caching.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY src ./src

ENTRYPOINT ["uv", "run", "--no-sync", "chopf", "run", "src/main.py"]
