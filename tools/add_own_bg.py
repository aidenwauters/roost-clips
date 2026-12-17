"""Move clips from tools/bg/inbox into the background library (crop 9:16, 720x1280, 14s max, no audio)."""
import os, json, subprocess, re, time
HERE = os.path.dirname(os.path.abspath(__file__)); BG = os.path.join(HERE, 'bg'); INBOX = os.path.join(BG, 'inbox')
idx = json.load(open(os.path.join(BG, 'index.json')))
for f in sorted(os.listdir(INBOX)):
    if f.lower().endswith('.md'): continue
    src = os.path.join(INBOX, f); words = re.sub(r'[^a-z0-9]+', ' ', os.path.splitext(f)[0].lower()).strip()
    new_id = 'own' + str(int(time.time() * 1000))[-9:]; out = os.path.join(BG, new_id + '.mp4')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-t', '14', '-an', '-vf', 'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=30',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '28', '-pix_fmt', 'yuv420p', out])
    if r.returncode: print('could not convert', f); continue
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out]))
    idx.append({'id': new_id, 'term': 'own ' + words, 'tags': words.replace(' ', ', '), 'page': 'filmed by Aiden', 'file': new_id + '.mp4', 'duration': round(dur, 1), 'own': True})
    os.remove(src); print('added', f, '->', new_id)
json.dump(idx, open(os.path.join(BG, 'index.json'), 'w'), indent=1)
