"""Fetch a modest library of vertical background clips from Pixabay (run by GitHub Actions).
Pixabay rules: cache results, no systematic mass downloads. So: few queries, 3 clips each, skip ones we have."""
import os, json, subprocess, time, urllib.request, urllib.parse, urllib.error
UA = {'User-Agent': 'Mozilla/5.0 (roost-clips background fetcher; +https://roostsplit.com)'}
def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60)
KEY = os.environ['PIXABAY_API_KEY']
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = os.path.join(ROOT, 'tools', 'bg'); os.makedirs(BG, exist_ok=True)
IDX = os.path.join(BG, 'index.json')
idx = json.load(open(IDX)) if os.path.exists(IDX) else []
have = {e['id'] for e in idx}
block = set(json.load(open(os.path.join(BG, 'blocklist.json')))) if os.path.exists(os.path.join(BG, 'blocklist.json')) else set()
PER = int(os.environ.get('PER_TERM', '3'))
for term in [t.strip() for t in open(os.path.join(ROOT, 'tools', 'bg_terms.txt')) if t.strip()]:
    q = urllib.parse.urlencode({'key': KEY, 'q': term, 'safesearch': 'true', 'per_page': 20, 'video_type': 'film'})
    try:
        data = json.load(get('https://pixabay.com/api/videos/?' + q))
    except urllib.error.HTTPError as e:
        print('search failed', term, e.code, e.read()[:200]); continue
    except Exception as e:
        print('search failed', term, e); continue
    got = sum(1 for e in idx if e['term'] == term)
    for h in data.get('hits', []):
        if got >= PER: break
        if h['id'] in have or h['id'] in block or h.get('duration', 0) < 6: continue
        v = h['videos'].get('medium') or h['videos'].get('small')
        if not v or not v.get('url'): continue
        raw = f'/tmp/{h["id"]}.mp4'; out = os.path.join(BG, f'{h["id"]}.mp4')
        try:
            open(raw, 'wb').write(get(v['url']).read())
            # crop to 9:16, 720x1280, 30fps, max 14s, no audio, small file
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-t', '14', '-an', '-vf',
                            'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=30',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '28', '-pix_fmt', 'yuv420p', out], check=True)
        except Exception as e:
            print('skip', h['id'], e); continue
        idx.append({'id': h['id'], 'term': term, 'tags': h.get('tags', ''), 'page': h.get('pageURL', ''), 'file': f'{h["id"]}.mp4', 'duration': min(14, h.get('duration', 14))})
        have.add(h['id']); got += 1
        print('added', h['id'], term)
    time.sleep(1.5)
json.dump(idx, open(IDX, 'w'), indent=1)
print('library size', len(idx))
