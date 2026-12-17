# roost-clips
Short videos for Roost's TikTok and Instagram (roostsplit.com).
- `clips/` finished videos, served publicly via https://cdn.jsdelivr.net/gh/aidenwauters/roost-clips@main/clips/<file>.mp4
- `tools/` the renderer (`make_batch.py`); formats: chat, pov, list, debate, tips, demo (see make_batch.py docstring)
- `tools/screens/` real Roost app screenshots used by demo videos (re-capture when the app changes)
- `posted.json` log of what has been queued in Buffer. RULE: every clip is posted ONCE, to ONE platform only. Never reuse a clip or a scenario.
