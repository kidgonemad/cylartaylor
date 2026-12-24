#!/bin/bash
# the whole check of the working tree, two pages at a time: bash bots/check.sh > bots/out/check.log 2>&1   (about 15 minutes; ends with CHECK DONE)
cd "$(dirname "$0")/.."; curl -s -o /dev/null http://127.0.0.1:8134/world/index.html || (setsid nohup node bots/serve.cjs 8134 > /dev/null 2>&1 &); sleep 1
A(){ W=640 H=360 EV=bots/units.js node bots/shot.cjs c 2=home:2 3=home:3 4=home:4 5=home:5 6=home:6; SHAPE=phone DPR=1 EV=bots/units.js node bots/shot.cjs cp 2=home:2 3=home:3 4=home:4 5=home:5 6=home:6 7=home:7 8=home:8 9=home:9 10=home:10 11=home:11; node bots/walk.cjs; node bots/still.cjs; }
B(){ W=640 H=360 node bots/shot.cjs c 7=home:7 8=home:8 9=home:9 10=home:10 11=home:11; node bots/covers.cjs; node bots/cost.cjs; node bots/music.cjs; node bots/start.cjs; }
A > bots/out/a.log 2>&1 & B > bots/out/b.log 2>&1 & wait; cat bots/out/a.log bots/out/b.log; echo CHECK DONE
