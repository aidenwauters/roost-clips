"""Extra video formats beyond group chats. Each returns (draw(c, t), total_seconds, events)
where events is a list of times for soft 'pop' sounds and end_at is where the end card starts.
Formats: pov, list, debate, tips, demo. All 1080x1920, safe areas kept clear for TikTok/IG UI."""
import cairocffi as cairo, math, os
from chat import W, H, BLUE, CORAL, INK, SOFT, font, wrap, rr, ease, draw_end

HERE = os.path.dirname(os.path.abspath(__file__))
SCREENS = os.path.join(HERE, 'screens')
DARK = (0.043, 0.051, 0.078)
CARD = (0.09, 0.10, 0.14)
GOOD = (0.24, 0.81, 0.56)
BAD = (1, 0.42, 0.36)
END_LEN = 3.2


BGFRAME = {'surf': None}   # set by make_batch when a background video is playing


def bg(c, t, base=DARK, glow=BLUE):
    if BGFRAME['surf'] is not None:
        c.set_source_surface(BGFRAME['surf'], 0, 0); c.paint()
        # darken so white text always reads, heavier at top and bottom where text sits
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgba(0, 0, 0, 0, .72); g.add_color_stop_rgba(.45, 0, 0, 0, .52); g.add_color_stop_rgba(1, 0, 0, 0, .75)
        c.set_source(g); c.paint()
        return
    c.set_source_rgb(*base); c.paint()
    for i, (cx, cy, r) in enumerate(((300, 500, 700), (850, 1400, 800))):
        x = cx + 60 * math.sin(t * .4 + i * 2); y = cy + 50 * math.cos(t * .33 + i)
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, *glow, .28 if i == 0 else .18); g.add_color_stop_rgba(1, *glow, 0)
        c.set_source(g); c.paint()


def ctext(c, txt, y, size, bold=True, col=INK, a=1, maxw=900, lh=None, align='center', x0=90):
    font(c, size, bold)
    lines = wrap(c, txt, maxw); lh = lh or size * 1.22
    for i, l in enumerate(lines):
        w = c.text_extents(l)[4]
        x = (W - w) / 2 if align == 'center' else x0
        c.move_to(x, y + i * lh); c.set_source_rgba(*col, a); c.show_text(l)
    return y + len(lines) * lh


def outline_text(c, txt, y, size, a=1, maxw=920):
    font(c, size, True)
    for i, l in enumerate(wrap(c, txt, maxw)):
        w = c.text_extents(l)[4]; c.move_to((W - w) / 2, y + i * size * 1.25); c.text_path(l)
        c.set_source_rgba(0, 0, 0, a); c.set_line_width(12); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
        c.set_source_rgba(1, 1, 1, a); c.fill()


def pill(c, txt, cx, y, size, fill, col, a=1):
    font(c, size, True); w = c.text_extents(txt)[4] + size * 1.2; h = size * 1.7
    c.set_source_rgba(*fill, a); rr(c, cx - w / 2, y, w, h, h / 2); c.fill()
    c.move_to(cx - w / 2 + size * .6, y + h * .68); c.set_source_rgba(*col, a); c.show_text(txt)
    return y + h


def progress(c, t, total):
    c.set_source_rgba(1, 1, 1, .15); rr(c, 90, 150, W - 270, 10, 5); c.fill()
    c.set_source_rgba(*CORAL, 1); rr(c, 90, 150, max(10, (W - 270) * min(1, t / total)), 10, 5); c.fill()


# ---------- POV / text story: lines appear one by one, punchline in coral
def pov(s):
    lines = s['lines']; per = [1.1 + .035 * len(l) for l in lines]
    starts = [.9]
    for p in per[:-1]: starts.append(starts[-1] + p)
    punch_t = starts[-1] + per[-1]; body = punch_t + 2.0
    total = body + END_LEN
    def draw(c, t):
        if t >= body: return draw_end(c, s, t - body)
        bg(c, t)
        outline_text(c, s['hook'], 300, 66)
        y = 640
        for st, l in zip(starts, lines):
            k = ease((t - st) / .35)
            if k <= 0: break
            c.save(); c.translate(0, 30 * (1 - k)); y2 = ctext(c, l, y, 68, True, INK, k, 880); c.restore(); y = y2 + 40
        k = ease((t - punch_t) / .35)
        if k > 0:
            c.save(); c.translate(0, 30 * (1 - k)); ctext(c, s['punch'], y + 40, 80, True, CORAL, k, 880); c.restore()
    return draw, total, starts + [punch_t], body


# ---------- Top-N list: title card, then one numbered card per item
def lst(s):
    items = s['items']; title_len = 2.4; per = 2.6
    body = title_len + per * len(items) + .4; total = body + END_LEN
    def draw(c, t):
        if t >= body: return draw_end(c, s, t - body)
        bg(c, t, glow=CORAL if s.get('warm') else BLUE)
        if t < title_len:
            k = ease(t / .4)
            pill(c, s.get('kicker', 'RANKED'), W / 2, 560, 34, CORAL, (1, 1, 1), k)
            ctext(c, s['hook'], 760, 82, True, INK, k, 880)
            return
        i = min(len(items) - 1, int((t - title_len) / per)); u = t - title_len - i * per
        n = len(items) - i if s.get('countdown', True) else i + 1
        progress(c, t - title_len, per * len(items))
        outline_text(c, s['hook'], 290, 50)
        k = ease(u / .35); x = 80 * (1 - k)
        c.save(); c.translate(x, 0)
        c.set_source_rgba(*CARD, k); rr(c, 90, 560, W - 270, 760, 48); c.fill()
        font(c, 220, True); c.set_source_rgba(*CORAL, k); c.move_to(140, 820); c.show_text(str(n))
        y = ctext(c, items[i][0], 940, 64, True, INK, k, W - 400, align='left', x0=140)
        ctext(c, items[i][1], y + 30, 42, False, SOFT, k, W - 400, align='left', x0=140)
        c.restore()
    events = [title_len + per * i for i in range(len(items))]
    return draw, total, events, body


# ---------- Debate: scenario, two options with animated vote bars, comment prompt
def debate(s):
    q_len = 3.2 + .03 * len(s['scenario']); vote = q_len + .6; body = vote + 4.2; total = body + END_LEN
    def draw(c, t):
        if t >= body: return draw_end(c, s, t - body)
        bg(c, t, glow=(0.55, 0.35, 1))
        pill(c, 'SETTLE THIS', W / 2, 250, 34, CORAL, (1, 1, 1))
        ctext(c, s['hook'], 420, 64, True, INK, 1, 880)
        k = ease((t - .5) / .4)
        c.set_source_rgba(*CARD, k); rr(c, 90, 640, W - 270, 380, 40); c.fill()
        ctext(c, s['scenario'], 730, 46, False, INK, k, W - 360)
        for j, (lab, col, letter) in enumerate(((s['a'], GOOD, 'A'), (s['b'], BAD, 'B'))):
            y = 1080 + j * 170; kk = ease((t - vote - j * .3) / .4)
            c.set_source_rgba(1, 1, 1, .08 * kk); rr(c, 90, y, W - 270, 130, 30); c.fill()
            c.set_source_rgba(*col, kk); c.arc(150, y + 65, 38, 0, 2 * math.pi); c.fill()
            font(c, 40, True); c.set_source_rgba(1, 1, 1, kk); w = c.text_extents(letter)[4]; c.move_to(150 - w / 2, y + 79); c.show_text(letter)
            sz = 42
            while sz > 28:
                font(c, sz, True)
                if c.text_extents(lab)[4] <= W - 270 - 160: break
                sz -= 2
            c.set_source_rgba(1, 1, 1, kk); c.move_to(212, y + 78); c.show_text(lab)
        k3 = ease((t - vote - 2.2) / .4)
        ctext(c, 'Comment A or B', 1490, 52, True, CORAL, k3, 860)
    return draw, total, [.5, vote, vote + .3, vote + 2.2], body


# ---------- Tips: numbered tips, each with an example table of rows
def tips(s):
    ts = s['tips']; title_len = 2.4; per = [3.4 + .02 * len(x['text']) for x in ts]
    starts = [title_len]
    for p in per[:-1]: starts.append(starts[-1] + p)
    body = starts[-1] + per[-1] + .3; total = body + END_LEN
    def draw(c, t):
        if t >= body: return draw_end(c, s, t - body)
        bg(c, t)
        if t < title_len:
            k = ease(t / .4)
            pill(c, s.get('kicker', 'HOW TO'), W / 2, 560, 34, CORAL, (1, 1, 1), k)
            ctext(c, s['hook'], 760, 80, True, INK, k, 880); return
        i = max(j for j, st in enumerate(starts) if t >= st); u = t - starts[i]; tip = ts[i]
        progress(c, t - title_len, body - title_len)
        outline_text(c, s['hook'], 290, 50)
        k = ease(u / .35)
        font(c, 40, True); c.set_source_rgba(*CORAL, k); c.move_to(110, 560); c.show_text(f"{i + 1} / {len(ts)}")
        y = ctext(c, tip['title'], 650, 66, True, INK, k, W - 300, align='left', x0=110)
        y = ctext(c, tip['text'], y + 20, 42, False, SOFT, k, W - 300, align='left', x0=110)
        rows = tip.get('rows') or []
        if rows:
            c.set_source_rgba(*CARD, k); rr(c, 90, y + 40, W - 270, 90 * len(rows) + 40, 36); c.fill()
            for r, (lab, val) in enumerate(rows):
                kr = ease((u - .5 - r * .25) / .3); yy = y + 120 + r * 90
                font(c, 42, False); c.set_source_rgba(*INK, kr); c.move_to(130, yy); c.show_text(lab)
                font(c, 42, True); w = c.text_extents(val)[4]; c.move_to(W - 230 - w, yy); c.show_text(val)
    return draw, total, starts, body


# ---------- App demo: real Roost screens in a phone frame with step captions
_png = {}
def screen(name):
    if name not in _png: _png[name] = cairo.ImageSurface.create_from_png(os.path.join(SCREENS, name + '.png'))
    return _png[name]

def demo(s):
    steps = s['steps']; per = [3.0 + .02 * len(x['caption']) for x in steps]
    starts = [.6]
    for p in per[:-1]: starts.append(starts[-1] + p)
    body = starts[-1] + per[-1]; total = body + END_LEN
    PW, PH = 600, 1298; PX, PY = (W - PW) / 2 - 40, 470
    def draw(c, t):
        if t >= body: return draw_end(c, s, t - body)
        bg(c, t)
        outline_text(c, s['hook'], 260, 58)
        i = max(j for j, st in enumerate(starts) if t >= st) if t >= starts[0] else 0; u = t - starts[i]; st = steps[i]
        # phone
        c.set_source_rgb(0.02, 0.02, 0.03); rr(c, PX - 18, PY - 18, PW + 36, PH + 36, 86); c.fill()
        c.save(); rr(c, PX, PY, PW, PH, 70); c.clip()
        img = screen(st['screen']); sc = PW / img.get_width()
        zoom = 1 + .06 * ease(u / per[i])          # slow push-in
        c.translate(PX + PW / 2, PY + PH / 2); c.scale(zoom, zoom); c.translate(-PW / 2, -PH / 2)
        c.scale(sc, sc); c.set_source_surface(img, 0, 0); c.paint()
        if i > 0 and u < .3:                       # crossfade from previous screen
            c.set_source_surface(screen(steps[i - 1]['screen']), 0, 0); c.paint_with_alpha(1 - u / .3)
        c.restore()
        # caption card
        k = ease(u / .35)
        font(c, 46, True); lines = wrap(c, st['caption'], 760); h = len(lines) * 58 + 50
        y = PY + PH - h - 30
        c.set_source_rgba(*CORAL, .96 * k); rr(c, 110, y + 30 * (1 - k), 820, h, 32); c.fill()
        for j, l in enumerate(lines):
            c.move_to(140, y + 30 * (1 - k) + 70 + j * 58); c.set_source_rgba(1, 1, 1, k); c.show_text(l)
    return draw, total, starts, body


FORMATS = {'pov': pov, 'list': lst, 'debate': debate, 'tips': tips, 'demo': demo}
SCREEN_NAMES = ['welcome', 'home', 'scan', 'itemized', 'bills', 'chores', 'list', 'money', 'report', 'remind']
