#!/bin/bash
# once on a new machine: packers for pictures and shapes, and the server
cd "$(dirname "$0")"; [ -d node_modules ] || npm i --no-save --silent basisu@1.16.3 meshoptimizer@0.25 2>&1 | tail -2
chmod +x node_modules/basisu/bin/linux/x64/basisu; python3 -c "import numpy,PIL" 2>/dev/null || pip install -q numpy pillow
curl -s -o /dev/null http://127.0.0.1:8134/world/index.html || (setsid nohup node serve.cjs 8134 > /dev/null 2>&1 &); sleep 1; curl -s -o /dev/null -w 'server %{http_code}\n' http://127.0.0.1:8134/world/index.html
