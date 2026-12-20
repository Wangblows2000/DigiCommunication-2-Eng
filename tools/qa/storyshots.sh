#!/bin/sh
# Story chapter shot run: cold boot -> progress.py story --chapter N, then N_TAPS x (wait, shot, tap A).
# Shot is taken just before each A, so a box has had GAP frames to finish typing.
# usage: tools/qa/storyshots.sh CHAPTER OUTDIR [TAPS=80] [GAP=100] [ROM=build/nyo_en.gba]
set -e
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
CH=$1; OUT=$2; TAPS=${3:-80}; GAP=${4:-100}; ROM=${5:-$ROOT/build/nyo_en.gba}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
i=1000
: > "$OUT/then.txt"
while [ $i -lt $((1000 + TAPS)) ]; do
  printf 'wait %s\nshot %s/s%s.png\ntap A 10\n' "$GAP" "$OUT" "$i" >> "$OUT/then.txt"
  i=$((i + 1))
done
python3 "$ROOT/tools/qa/progress.py" story --chapter "$CH" --rom "$ROM" --out "$OUT" --then "$OUT/then.txt"
