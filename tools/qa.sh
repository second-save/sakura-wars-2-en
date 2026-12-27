#!/bin/sh
# qa.sh DISC MODE KEYS N SCENE..: warp to each scene (MODE: story|end|over), shoot N times after KEYS -> one row per scene in work/fc/shots/q.png (PRE="keys" first; battles need PRE="up a w9000" to leave the save menu)
cd "$(dirname "$0")/.."; D=$1; M=$2; K=$3; N=$4; shift 4; [ $M = story ] && M=; L=""
for s in $*; do tools/warp.sh $D $s $M; i=0; [ -n "$PRE" ] && osascript -l JavaScript tools/key.js $(cat work/fc/pid) $PRE >/dev/null
  while [ $i -lt $N ]; do i=$((i+1)); osascript -l JavaScript tools/key.js $(cat work/fc/pid) $K >/dev/null; rm -f work/fc/shots/q$s-$i.png; tools/shot.sh q$s-$i; L="$L work/fc/shots/q$s-$i.png"; done; done
work/venv/bin/python - $N $L <<'P'
import sys
from PIL import Image
n=int(sys.argv[1]); L=sys.argv[2:]; w=1500//n; h=w*3//4; s=Image.new('RGB',(w*n,h*((len(L)+n-1)//n)))
for i,f in enumerate(L):
    try: s.paste(Image.open(f).convert('RGB').resize((w-4,h-4)),(i%n*w,i//n*h))
    except OSError: print('no shot',f)
s.save('work/fc/shots/q.png')
P
