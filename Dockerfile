# syntax=docker/dockerfile:1.29.0@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
#
# SecureNotes container image — two stages:
#   builder : creates a virtualenv from the hash-pinned requirements (binary wheels only)
#   runtime : minimal Python image, the virtualenv + app code, non-root user 10001
# Base images are pinned by digest; Dependabot proposes updates (see .github/dependabot.yml).

# ---------------------------------------------------------------- builder
FROM python:3.15.3-slim-trixie@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build
COPY requirements.txt .

# --require-hashes: every package must match a hash in requirements.txt (tamper-proof).
# --only-binary=:all: never compile from source, so no compilers are needed anywhere.
# The venv has no pip of its own: nothing can `pip install` inside the running container.
RUN python -m venv --without-pip /opt/venv \
 && python -m pip --python /opt/venv/bin/python install --no-cache-dir --require-hashes \
      --only-binary=:all: -r requirements.txt

# ---------------------------------------------------------------- runtime
FROM python:3.15.3-slim-trixie@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d AS runtime

ARG VERSION=dev
ARG REVISION=unknown
LABEL org.opencontainers.image.title="SecureNotes" \
      org.opencontainers.image.description="Small Flask notes app delivered through a DevSecOps pipeline" \
      org.opencontainers.image.source="https://github.com/asimag-bot/securenotes-devsecops" \
      org.opencontainers.image.url="https://github.com/asimag-bot/securenotes-devsecops" \
      org.opencontainers.image.documentation="https://github.com/asimag-bot/securenotes-devsecops#readme" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.vendor="asimag-bot" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${REVISION}" \
      org.opencontainers.image.base.name="docker.io/library/python:3.15.3-slim-trixie"

ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    PORT=8080 \
    METRICS_PORT=9200 \
    PROMETHEUS_MULTIPROC_DIR=/run/metrics

# - remove pip from the runtime image (no package installs at runtime)
# - dedicated system user/group with fixed numeric IDs (compose's /run/metrics tmpfs uses
#   uid/gid 10001; Kubernetes runAsNonRoot can verify them in the planned deployment)
# - the metrics directory is the only app-owned writable path (plus /tmp, mounted at runtime)
# - strip setuid/setgid bits: no binary in the image can raise privileges
# (--no-log-init: a high UID would otherwise create a huge sparse /var/log/lastlog)
RUN python -m pip uninstall --yes --no-cache-dir --root-user-action=ignore pip \
 && groupadd --gid 10001 securenotes \
 && useradd --uid 10001 --gid 10001 --no-log-init --no-create-home --home-dir /nonexistent \
      --shell /usr/sbin/nologin securenotes \
 && install -d -o 10001 -g 10001 -m 0700 /run/metrics \
 && find / -xdev -perm /6000 -type f -exec chmod a-s {} +

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app
# Code is owned by root and only readable by the app user: it cannot modify itself.
COPY gunicorn.conf.py ./
COPY app ./app
RUN python -m compileall -q /app/app

USER 10001:10001
EXPOSE 8080 9200

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-m", "app.healthcheck"]

CMD ["gunicorn", "--config", "/app/gunicorn.conf.py"]
