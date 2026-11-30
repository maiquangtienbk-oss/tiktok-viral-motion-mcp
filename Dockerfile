FROM python:3.12-slim

# Install system dependencies for FFmpeg and fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY core ./core
COPY marketplace_dist ./marketplace_dist

ENV PYTHONUNBUFFERED=1

CMD ["python", "marketplace_dist/mcp_viral_motion_server.py", "--test-tools"]
