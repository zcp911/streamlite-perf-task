FROM python:3.11-slim

WORKDIR /app/repo
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir pytest==8.3.4 ruff==0.8.4 mypy==1.13.0

COPY repo/ /app/repo/
RUN cd /app/repo && git init -q && git add -A && git -c user.email=b6@local -c user.name=b6 commit -qm "initial repo"
