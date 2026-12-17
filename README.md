# roost-clips
Short videos for Roost's TikTok and Instagram (roostsplit.com).
- `clips/` finished videos, served publicly via https://cdn.jsdelivr.net/gh/aidenwauters/roost-clips@main/clips/<file>.mp4
- `tools/` the renderer (`make_batch.py`); formats: chat, pov, list, debate, tips, demo (see make_batch.py docstring)
- `tools/screens/` real Roost app screenshots used by demo videos (re-capture when the app changes)
- `posted.json` log of what has been queued in Buffer. RULE: every clip is posted ONCE, to ONE platform only. Never reuse a clip or a scenario.

## Backgrounds
- `tools/bg/` ~70 faces-free Pixabay clips (GitHub Action `Fetch background footage` refreshes monthly; edit `tools/bg_terms.txt` to change what it looks for).
- `tools/bg/blocklist.json` ids never to use (faces, off-topic).
- `tools/bg/inbox/` Aiden's own phone clips; `python3 tools/add_own_bg.py` adds them to the library. Prefer own clips when they fit.
