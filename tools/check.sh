#!/usr/bin/env bash
# Runs a real test of every tool and prints a checklist.
cd "$(dirname "$0")" || exit 1
OUT=$PWD/test-output; rm -rf "$OUT"; mkdir -p "$OUT"
BIN=$PWD/.venv/bin
CHROME=${CHROME_PATH:-$(ls /opt/pw-browsers/chromium_headless_shell-*/*/*headless* 2>/dev/null | grep -E 'headless[_-]shell$' | head -1)}
isvideo() { ffprobe -v error -select_streams v -show_entries stream=codec_type -of csv=p=0 "$1" | grep -q video; }

t_ffmpeg() { ffmpeg -v error -y -f lavfi -i testsrc=d=1 -f lavfi -i sine=d=1 -c:v libx264 -c:a aac "$OUT/ffmpeg.mp4" && isvideo "$OUT/ffmpeg.mp4"; }
t_ytdlp() { "$BIN/yt-dlp" -o "$OUT/direct.%(ext)s" https://raw.githubusercontent.com/openai/whisper/main/tests/jfk.flac && ls "$OUT"/direct.*; }
t_youtube() { "$BIN/yt-dlp" --config-locations yt-dlp.conf --retries 1 -f "wv*+wa/w" -o "$OUT/ytdlp.%(ext)s" "https://www.youtube.com/watch?v=jNQXAC9IVRw" && ls "$OUT"/ytdlp.*; }
t_whisper() {
  curl -fsSL -o "$OUT/speech.flac" https://raw.githubusercontent.com/openai/whisper/main/tests/jfk.flac &&
  "$BIN/whisper" "$OUT/speech.flac" --model "${WHISPER_MODEL:-base}" --fp16 False --output_format srt --output_dir "$OUT" &&
  grep -qi "your country" "$OUT/speech.srt"
}
t_remotion() { (cd remotion && npx remotion render MyComp "$OUT/remotion.mp4" ${CHROME:+--browser-executable="$CHROME"}) && isvideo "$OUT/remotion.mp4"; }
t_hyperframes() { (cd hyperframes && npx hyperframes render -o "$OUT/hyperframes.mp4") && isvideo "$OUT/hyperframes.mp4"; }
t_openverse_sfx() { python3 media.py search sfx whoosh --source openverse --limit 3 | tee /dev/stderr | grep -q '^[0-9a-f-]\{36\}'; }
t_openverse_music() { python3 media.py search music piano --source openverse --limit 3 | tee /dev/stderr | grep -q '^[0-9a-f-]\{36\}'; }
t_commons_sfx() { python3 media.py search sfx bell --source commons --limit 5 | tee /dev/stderr | grep -q '^[0-9]'; }
t_commons_music() { python3 media.py search music piano --source commons --limit 5 | tee /dev/stderr | grep -q '^[0-9]'; }
t_freesound() {
  python3 media.py search sfx whoosh --limit 3 && python3 media.py search music piano --limit 3 | tee "$OUT/fs.txt" &&
  id=$(awk 'NR==1{print $1}' "$OUT/fs.txt") && MEDIA_ASSETS="$OUT/assets" python3 media.py get music "$id" &&
  ffprobe -v error "$OUT"/assets/music/*
}

TESTS="ffmpeg ytdlp youtube whisper remotion hyperframes commons_sfx commons_music openverse_sfx openverse_music freesound"
for t in $TESTS; do
  ( if "t_$t" >"$OUT/$t.log" 2>&1; then echo PASS; else echo FAIL; fi >"$OUT/$t.result" ) &
done
wait
rc=0
for t in $TESTS; do
  r=$(cat "$OUT/$t.result"); echo "[$r] $t"
  [ "$r" = PASS ] || { rc=1; grep -v '^\s*$' "$OUT/$t.log" | tail -2 | cut -c1-250 | sed 's/^/       /'; }
done
exit $rc
