#!/usr/bin/env bash
# Installs whatever is missing. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")"

command -v node >/dev/null || { echo "Install Node.js 22.19 or newer first: https://nodejs.org"; exit 1; }
if ! command -v ffmpeg >/dev/null; then
  if command -v apt-get >/dev/null; then
    SUDO=$([ "$(id -u)" = 0 ] || echo sudo)
    $SUDO apt-get update && $SUDO apt-get install -y ffmpeg
  elif command -v brew >/dev/null; then brew install ffmpeg
  else echo "Install FFmpeg first: https://ffmpeg.org/download.html"; exit 1; fi
fi

if [ ! -x .venv/bin/whisper ] || [ ! -x .venv/bin/yt-dlp ]; then
  [ -d .venv ] || python3 -m venv .venv
  if command -v uv >/dev/null; then
    uv pip install --python .venv/bin/python "yt-dlp[default]" openai-whisper
  else
    .venv/bin/python -m pip install "yt-dlp[default]" openai-whisper
  fi
fi
for d in remotion hyperframes; do
  [ -d "$d/node_modules" ] || (cd "$d" && npm ci)
done
echo "Installed. Now run: bash tools/check.sh"
