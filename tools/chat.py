import cairocffi as cairo, math, subprocess, sys, os, json

W, H, FPS = 1080, 1920, 30
BG = (0.043, 0.051, 0.078)
INK = (0.94, 0.95, 0.98)
SOFT = (0.60, 0.64, 0.75)
IN_BUB = (0.15, 0.165, 0.21)
OUT_BUB = (0x12/255, 0x40/255, 0xe0/255)
BLUE = OUT_BUB
CORAL = (1, 0x5a/255, 0x36/255)
NAMEC = {'Sam': (1, .62, .35), 'Alex': (.45, .85, .6), 'Jordan': (.78, .6, 1), 'Maya': (1, .55, .75), 'Mom': (1, .55, .75), 'Dad': (.45, .75, 1), 'Ella': (.45, .85, .6), 'Jake': (1, .62, .35), 'Chris': (.45, .75, 1)}
FONT = 'Inter'
BODY = 46
X0, X1 = 64, 930          # keep clear of TikTok's right-side buttons
CHAT_TOP, CHAT_BOT = 560, 1460

ICON = cairo.ImageSurface.create_from_png(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'roost-profile.png'))

def ease(x):
    x = max(0, min(1, x)); return 1 - (1 - x) ** 3

def font(c, size, bold=False):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)

def wrap(c, text, maxw):
    words, lines, cur = text.split(' '), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if c.text_extents(t)[4] > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur: lines.append(cur)
    return lines

def rr(c, x, y, w, h, r):
    r = min(r, h / 2, w / 2)
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def build(script):
    """Lay out every message once; return list with size and timing."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10); c = cairo.Context(s); font(c, BODY)
    msgs, t, prev = [], script['start'], None
    for who, text in script['msgs']:
        mine = who == 'You'
        lines = wrap(c, text, 640)
        tw = max(c.text_extents(l)[4] for l in lines)
        showname = (not mine) and who != prev
        bh = len(lines) * 60 + 44
        h = bh + (44 if showname else 0) + 14
        typing = 0 if not msgs else (0.55 if not mine else 0.25)
        msgs.append(dict(who=who, mine=mine, lines=lines, w=tw + 56, bh=bh, h=h, name=showname, t=t + typing, ttype=t))
        t += typing + 0.75 + 0.032 * len(text)
        prev = who
    return msgs, t

def draw_chat(c, script, msgs, t):
    c.set_source_rgb(*BG); c.paint()
    # header
    c.set_source_rgb(0.075, 0.085, 0.12); c.rectangle(0, 380, W, 150); c.fill()
    c.set_source_rgb(*BLUE); c.arc(120, 455, 46, 0, 2 * math.pi); c.fill()
    c.save(); c.translate(120 - 46, 455 - 46); c.scale(92 / 1080, 92 / 1080); c.arc(540, 540, 540, 0, 2*math.pi); c.clip(); c.set_source_surface(ICON, 0, 0); c.paint(); c.restore()
    font(c, 40, True); c.set_source_rgb(*INK); c.move_to(190, 448); c.show_text(script['group'])
    font(c, 30); c.set_source_rgb(*SOFT); c.move_to(190, 492); c.show_text(script['members'])
    # visible messages and scroll
    vis = [m for m in msgs if t >= m['t']]
    typing = next((m for m in msgs if m['ttype'] <= t < m['t'] and not m['mine']), None)
    total = sum(m['h'] for m in vis) + (110 if typing else 0)
    # animate the newest message's height in so the list slides up smoothly
    if vis:
        k = 1 if vis[-1]['t'] <= 0 else ease((t - vis[-1]['t']) / 0.22); total -= vis[-1]['h'] * (1 - k)
    y = CHAT_BOT - total
    c.save(); c.rectangle(0, 535, W, CHAT_BOT - 535 + 40); c.clip()
    for i, m in enumerate(vis):
        k = 1 if m['t'] <= 0 else (ease((t - m['t']) / 0.22) if i == len(vis) - 1 else 1)
        yy = y
        if m['name']:
            font(c, 32, True); c.set_source_rgb(*NAMEC.get(m['who'], SOFT)); c.move_to(X0 + 22, yy + 32); c.show_text(m['who']); yy += 44
        bx = X1 - m['w'] if m['mine'] else X0
        c.save()
        cx, cy = (bx + m['w'], yy + m['bh']) if m['mine'] else (bx, yy + m['bh'])
        sc = 0.85 + 0.15 * k
        c.translate(cx, cy); c.scale(sc, sc); c.translate(-cx, -cy)
        c.push_group()
        c.set_source_rgb(*(OUT_BUB if m['mine'] else IN_BUB)); rr(c, bx, yy, m['w'], m['bh'], 34); c.fill()
        font(c, BODY); c.set_source_rgb(1, 1, 1) if m['mine'] else c.set_source_rgb(*INK)
        for j, l in enumerate(m['lines']):
            c.move_to(bx + 28, yy + 22 + 46 + j * 60 - 6); c.show_text(l)
        c.pop_group_to_source(); c.paint_with_alpha(k)
        c.restore()
        y += m['h']
    if typing:
        font(c, 30, True); c.set_source_rgb(*NAMEC.get(typing['who'], SOFT)); c.move_to(X0 + 22, y + 30); c.show_text(typing['who'] + ' is typing')
        c.set_source_rgb(*IN_BUB); rr(c, X0, y + 44, 150, 64, 32); c.fill()
        for d in range(3):
            a = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 9 - d * 0.9))
            c.set_source_rgba(*SOFT, a); c.arc(X0 + 42 + d * 34, y + 76, 10, 0, 2 * math.pi); c.fill()
    c.restore()
    # compose bar
    c.set_source_rgb(0.075, 0.085, 0.12); c.rectangle(0, CHAT_BOT + 40, W, 120); c.fill()
    c.set_source_rgb(0.15, 0.165, 0.21); rr(c, X0, CHAT_BOT + 62, X1 - X0, 76, 38); c.fill()
    font(c, 34); c.set_source_rgb(*SOFT); c.move_to(X0 + 34, CHAT_BOT + 112); c.show_text('Message')

def draw_hook(c, text, t):
    font(c, 64, True)
    lines = wrap(c, text, 920)
    a = 1
    for i, l in enumerate(lines):
        e = c.text_extents(l); x = (W - e[4]) / 2; y = 200 + i * 80
        c.move_to(x, y); c.text_path(l)
        c.set_source_rgba(0, 0, 0, a); c.set_line_width(12); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
        c.set_source_rgba(1, 1, 1, a); c.fill()

def draw_end(c, script, u):
    c.set_source_rgb(*BLUE); c.paint()
    g = cairo.RadialGradient(W / 2, 700, 60, W / 2, 800, 1000); g.add_color_stop_rgba(0, 1, 1, 1, .12); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.set_source(g); c.paint()
    k = ease(u / 0.45)
    sz = 380 * (0.8 + 0.2 * k)
    c.save(); c.translate(W / 2 - sz / 2, 560 - sz / 2); c.scale(sz / 1080, sz / 1080)
    c.arc(540, 540, 540, 0, 2 * math.pi); c.clip(); c.set_source_surface(ICON, 0, 0); c.paint_with_alpha(k); c.restore()
    def ctext(txt, y, size, bold, col, a):
        font(c, size, bold); e = c.text_extents(txt); c.move_to((W - e[4]) / 2, y); c.set_source_rgba(*col, a); c.show_text(txt)
    k2 = ease((u - 0.25) / 0.4); k3 = ease((u - 0.55) / 0.4)
    hs = 84
    while hs > 52:
        font(c, hs, True)
        if c.text_extents(script['end1'])[4] <= 960: break
        hs -= 4
    ctext(script['end1'], 900, hs, True, (1, 1, 1), k2)
    font(c, 44)
    for i, l in enumerate(wrap(c, script['end2'], 860)):
        ctext(l, 990 + i * 60, 44, False, (.84, .87, 1), k2)
    # pill
    c.set_source_rgba(1, 1, 1, k3); rr(c, W / 2 - 300, 1150, 600, 120, 60); c.fill()
    ctext('roostsplit.com', 1230, 56, True, BLUE, k3)
    ctext('Free · no daily limits', 1340, 40, False, (.84, .87, 1), k3)

def render(script, out):
    msgs, tend = build(script)
    hold = 1.0
    chat_len = tend + hold
    total = chat_len + 3.2
    n = int(total * FPS)
    tmp = out + '.part.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    for f in range(n):
        t = f / FPS
        if t < chat_len:
            draw_chat(c, script, msgs, t); draw_hook(c, script['hook'], t)
        else:
            u = t - chat_len
            draw_end(c, script, u)
            if u < 0.35:  # quick wipe up from the chat
                pass
        p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
    if p.returncode == 0: os.replace(tmp, out)
    return total

def still(script, t, path):
    msgs, tend = build(script)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    if t < tend + 1: draw_chat(c, script, msgs, t); draw_hook(c, script['hook'], t)
    else: draw_end(c, script, t - tend - 1)
    s.write_to_png(path)
