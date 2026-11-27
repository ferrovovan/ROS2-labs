#!/usr/bin/env bash
# send.sh A|B|C "команда" — ввести команду в окно PR01 <буква> и нажать Enter
export DOCKER_HOST=unix:///run/docker.sock
title="PR01 $1"; cmd="$2"
addr=$(hyprctl clients -j | python3 -c "
import json,sys
for c in json.load(sys.stdin):
    if c.get('title')=='$title': print(c['address'])")
[ -z "$addr" ] && { echo "no window $title"; exit 1; }
for i in 1 2 3; do
  cur=$(hyprctl activewindow -j | python3 -c "import json,sys; print(json.load(sys.stdin).get('title'))")
  [ "$cur" = "$title" ] && break
  hyprctl dispatch "\"focuswindow\", \"address:$addr\"" >/dev/null; sleep 0.6
done
cur=$(hyprctl activewindow -j | python3 -c "import json,sys; print(json.load(sys.stdin).get('title'))")
[ "$cur" != "$title" ] && { echo "focus failed: active=$cur"; exit 1; }
docker exec -e DISPLAY=:0 pr01-humble xdotool type --clearmodifiers --delay 40 -- "$cmd"
docker exec -e DISPLAY=:0 pr01-humble xdotool key Return
echo "sent to $title: $cmd"
