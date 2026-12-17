"""Render a batch of Roost clips.
Usage: python3 tools/make_batch.py batch.json [--still SECONDS]
batch.json: list of clips. Every clip has: name, format, hook, end1, end2, style (0-5 music).
  format "chat"   : group, members, msgs [[sender, text], ...]
  format "pov"    : lines [..4-6 short lines..], punch
  format "list"   : items [[title, sub], ...] (3-5), optional kicker, countdown (default true)
  format "debate" : scenario, a, b
  format "tips"   : tips [{title, text, rows: [[label, value], ...]}] (2-4), optional kicker
  format "demo"   : steps [{screen, caption}] (3-5); screen one of formats.SCREEN_NAMES
pov/list/debate/tips also take bg_terms ["dishes","kitchen",...] (words matched against tools/bg/index.json)
  or bg (a file in tools/bg) or bg "none". Faces-free footage only; add bad ids to tools/bg/blocklist.json.
Writes clips/<name>.mp4 (1080x1920, 30fps, calm music). --still T writes /tmp/<name>-T.png instead.
"""
import sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cairocffi as cairo
from chat import build, render as render_chat, still as still_chat, W, H, FPS
from formats import FORMATS
import audio3
ROOT = os.path.dirname(HERE)


BGDIR = os.path.join(HERE, 'bg')


def pick_bg(s):
    """Choose a background clip for formats that use one: explicit s['bg'] file, else best match on s['bg_terms'],
    preferring the least-used clip. Returns (path, start_seconds) or None."""
    idx_p = os.path.join(BGDIR, 'index.json')
    if s.get('bg') == 'none' or not os.path.exists(idx_p): return None
    idx = json.load(open(idx_p))
    block = set(json.load(open(os.path.join(BGDIR, 'blocklist.json')))) if os.path.exists(os.path.join(BGDIR, 'blocklist.json')) else set()
    idx = [e for e in idx if e['id'] not in block and os.path.exists(os.path.join(BGDIR, e['file']))]
    if not idx: return None
    use_p = os.path.join(BGDIR, 'usage.json'); use = json.load(open(use_p)) if os.path.exists(use_p) else {}
    if s.get('bg'):
        e = next((x for x in idx if x['file'] == s['bg'] or str(x['id']) == str(s['bg'])), None)
    else:
        words = set(' '.join(s.get('bg_terms', [])).lower().split())
        score = lambda x: (-len(words & set((x['term'] + ' ' + x['tags']).lower().replace(',', ' ').split())), use.get(x['file'], 0), x['id'])
        e = sorted(idx, key=score)[0]
    if not e: return None
    use[e['file']] = use.get(e['file'], 0) + 1; json.dump(use, open(use_p, 'w'), indent=1)
    start = (use[e['file']] * 3.7) % max(1, e.get('duration', 10) - 4)
    return os.path.join(BGDIR, e['file']), start


def render_fmt(draw, total, path, bgclip=None):
    import formats
    tmp = path + '.part.mp4'
    reader = None
    if bgclip:
        src, start = bgclip
        # loop the clip (forwards then backwards so the loop is seamless), scale to full size, slight blur
        reader = subprocess.Popen(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-ss', f'{start:.2f}', '-i', src, '-vf',
                                   f'scale={W}:{H},gblur=sigma=1.2,fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-'], stdout=subprocess.PIPE)
        buf = bytearray(W * H * 4)
        formats.BGFRAME['surf'] = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, W, H)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    for f in range(int(total * FPS)):
        if reader:
            data = reader.stdout.read(W * H * 4)
            if len(data) == W * H * 4: buf[:] = data; formats.BGFRAME['surf'].mark_dirty()
        draw(c, f / FPS); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
    if reader: reader.kill(); formats.BGFRAME['surf'] = None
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
            silent = f"/tmp/{s['name']}-v.mp4"
            render_fmt(draw, total, silent, pick_bg(s) if fmt in ('pov', 'list', 'debate', 'tips') else None)
            msgs = [{'t': e, 'mine': False} for e in events]
        wav = f"/tmp/{s['name']}.wav"; audio3.make(wav, total, msgs, end_at, s.get('style', 0) % 6)
        out = os.path.join(ROOT, 'clips', s['name'] + '.mp4'); tmp = out + '.part.mp4'
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', tmp])
        if r.returncode == 0: os.replace(tmp, out); print('ok', out, round(total, 1), 's')
        else: print('FAILED', s['name'])


if __name__ == '__main__':
    main()
