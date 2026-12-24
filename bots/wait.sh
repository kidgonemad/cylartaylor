#!/bin/bash
# wait.sh <seconds> <name...>: until every out/<name>.log ends; prints them
cd /tmp/claude-0/s/374775380637/scratchpad/judge/repo/bots/out; T=$1; shift
for i in $(seq 1 $((T/2))); do ok=1; for n in "$@"; do grep -q "^ALL\|FAILED" $n.log || ok=0; done; [ $ok = 1 ] && break; sleep 2; done
for n in "$@"; do echo "== $n"; cut -c1-400 $n.log; done
