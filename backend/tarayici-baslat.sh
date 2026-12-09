#!/bin/sh
# Sanal ekran, canlı görünüm (yalnızca konteyner içinden VNC; dışarıya noVNC 6080) ve işçi.
set -e
rm -f /tmp/.X99-lock /tmp/.X11-unix/X99
Xvfb :99 -screen 0 1366x900x24 -nolisten tcp &
sleep 1
x11vnc -display :99 -forever -shared -nopw -localhost -quiet -bg -o /tmp/x11vnc.log
websockify --web /usr/share/novnc 6080 localhost:5900 >/tmp/websockify.log 2>&1 &
exec python -m app.tarama
