"""Render a batch of group-chat clips.
Usage: python3 tools/make_batch.py batch.json
batch.json: list of {name, group, members, hook, msgs:[[sender,text],...], end1, end2, style (0-5)}
Writes clips/<name>.mp4 (1080x1920, 30fps, calm music + message pops)."""
import sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from chat import build, render
import audio3
ROOT = os.path.dirname(HERE)
for s in json.load(open(sys.argv[1])):
    s.setdefault('start', 0); s['msgs'] = [tuple(m) for m in s['msgs']]
    silent = f"/tmp/{s['name']}-v.mp4"; total = render(s, silent); msgs, tend = build(s)
    wav = f"/tmp/{s['name']}.wav"; audio3.make(wav, total, msgs, tend + 1.0, s.get('style', 0) % 6)
    out = os.path.join(ROOT, 'clips', s['name'] + '.mp4'); tmp = out + '.part.mp4'
    r = subprocess.run(['ffmpeg','-v','error','-y','-i',silent,'-i',wav,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',tmp])
    if r.returncode == 0: os.replace(tmp, out); print('ok', out)
    else: print('FAILED', s['name'])
