"""Render a batch of Roost clips.
Usage: python3 tools/make_batch.py batch.json [--still SECONDS]
batch.json: list of clips. Every clip has: name, format, hook, end1, end2, style (0-5 music).
  format "chat"   : group, members, msgs [[sender, text], ...]
  format "pov"    : lines [..4-6 short lines..], punch
  format "list"   : items [[title, sub], ...] (3-5), optional kicker, countdown (default true)
  format "debate" : scenario, a, b
  format "tips"   : tips [{title, text, rows: [[label, value], ...]}] (2-4), optional kicker
  format "demo"   : steps [{screen, caption}] (3-5); screen one of formats.SCREEN_NAMES
Writes clips/<name>.mp4 (1080x1920, 30fps, calm music). --still T writes /tmp/<name>-T.png instead.
"""
import sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cairocffi as cairo
from chat import build, render as render_chat, still as still_chat, W, H, FPS
from formats import FORMATS
import audio3
ROOT = os.path.dirname(HERE)


def render_fmt(draw, total, path):
    tmp = path + '.part.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    for f in range(int(total * FPS)):
        draw(c, f / FPS); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
    if p.returncode == 0: os.replace(tmp, path)


def main():
    clips = json.load(open(sys.argv[1]))
    still_t = float(sys.argv[sys.argv.index('--still') + 1]) if '--still' in sys.argv else None
    for s in clips:
        fmt = s.get('format', 'chat'); s.setdefault('start', 0)
        if fmt == 'chat':
            s['msgs'] = [tuple(m) for m in s['msgs']]
            if still_t is not None: still_chat(s, still_t, f"/tmp/{s['name']}-{still_t}.png"); continue
            silent = f"/tmp/{s['name']}-v.mp4"; total = render_chat(s, silent)
            msgs, tend = build(s); end_at = tend + 1.0
        else:
            draw, total, events, end_at = FORMATS[fmt](s)
            if still_t is not None:
                sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); draw(cairo.Context(sf), still_t); sf.write_to_png(f"/tmp/{s['name']}-{still_t}.png"); continue
            silent = f"/tmp/{s['name']}-v.mp4"; render_fmt(draw, total, silent)
            msgs = [{'t': e, 'mine': False} for e in events]
        wav = f"/tmp/{s['name']}.wav"; audio3.make(wav, total, msgs, end_at, s.get('style', 0) % 6)
        out = os.path.join(ROOT, 'clips', s['name'] + '.mp4'); tmp = out + '.part.mp4'
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', tmp])
        if r.returncode == 0: os.replace(tmp, out); print('ok', out, round(total, 1), 's')
        else: print('FAILED', s['name'])


if __name__ == '__main__':
    main()
