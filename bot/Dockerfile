# Собирать из корня репозитория: docker compose -f bot/docker-compose.yml up -d --build
FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg python3 python3-pip git curl ca-certificates ripgrep procps \
 && rm -rf /var/lib/apt/lists/* && npm install -g @anthropic-ai/claude-code \
 && useradd -m agent
WORKDIR /app
COPY . /app
RUN pip install --break-system-packages --no-cache-dir -e ".[whisper]" pillow numpy opencv-python-headless \
 && mkdir -p /app/projects/kz /app/work /data && chown -R agent:agent /app/projects /app/work && chmod 700 /data
ENV AGENT_USER=agent DATA_DIR=/data PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
CMD ["python3", "bot/bot.py"]
