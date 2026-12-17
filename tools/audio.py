import numpy as np, wave
SR = 44100
def n2f(n): return 440 * 2 ** ((n - 69) / 12)
def env(n, a, d):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d); return e
def tone(f, dur, a=0.005, d=0.3, harm=(1, .3, .1)):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(h * np.sin(2 * np.pi * f * (i + 1) * t) for i, h in enumerate(harm))
    return s * env(n, a, d)
def add(buf, x, at):
    i = int(at * SR)
    if i >= len(buf): return
    x = x[:len(buf) - i]; buf[i:i + len(x)] += x

def music(total, seed=0, key=60, bpm=104):
    rng = np.random.default_rng(seed)
    buf = np.zeros(int(total * SR)); beat = 60 / bpm; bar = 4 * beat
    prog = [[0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 5]]  # I maj7, vi7, IV maj7, V
    nb = int(total / bar) + 1
    for b in range(nb):
        ch = prog[b % 4]; t0 = b * bar
        # soft pad
        for n in ch:
            f = n2f(key + n)
            nn = int(bar * SR); tt = np.arange(nn) / SR
            pad = (np.sin(2*np.pi*f*tt) + .5*np.sin(2*np.pi*f*1.003*tt) + .25*np.sin(2*np.pi*f*2*tt))
            e = np.minimum(1, tt / .25) * np.minimum(1, (bar - tt) / .3)
            add(buf, 0.045 * pad * e, t0)
        # bass on 1 and the "and" of 2
        for at in (0, 1.5 * beat, 2 * beat, 3.5 * beat):
            f = n2f(key - 24 + ch[0])
            x = tone(f, .45, .005, .22, (1, .4, .15)); add(buf, 0.18 * np.tanh(1.5 * x), t0 + at)
        # arpeggio pluck on 8ths
        for k in range(8):
            n = ch[[0, 2, 1, 3, 2, 1, 3, 2][k]] + 12
            add(buf, 0.075 * tone(n2f(key + n), .35, .003, .12, (1, .2, .05)), t0 + k * beat / 2)
        # drums
        for q in range(4):
            if q in (0, 2):
                nn = int(.3 * SR); tt = np.arange(nn) / SR; f = 45 + 80 * np.exp(-tt * 30)
                add(buf, 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9), t0 + q * beat)
            else:
                nn = int(.2 * SR); x = rng.standard_normal(nn); x = np.convolve(x, np.ones(6) / 6, 'same')
                add(buf, 0.07 * np.convolve(x, np.ones(14) / 14, 'same') * env(nn, .001, .05), t0 + q * beat)
            for h in (0, .5):
                nn = int(.05 * SR); x = rng.standard_normal(nn); x = np.diff(np.concatenate([[0], x]))
                add(buf, 0.012 * x * env(nn, .001, .012), t0 + (q + h) * beat)
    return buf

def pop(out=False):
    nn = int(.12 * SR); t = np.arange(nn) / SR
    f = (900 if out else 620) * (1 + 1.2 * np.exp(-t * 60))
    return 0.22 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35)
def chime():
    x = np.zeros(int(1.6 * SR))
    for i, n in enumerate((72, 76, 79, 84)): add(x, 0.12 * tone(n2f(n), 1.4, .005, .5, (1, .3, .08)), i * 0.07)
    return x

def make(path, total, msgs, end_at, seed=0):
    m = music(total, seed)
    fade = np.ones_like(m); fo = int(1.2 * SR); fade[-fo:] = np.linspace(1, 0, fo); fi = int(.05 * SR); fade[:fi] = np.linspace(0, 1, fi)
    m *= fade * 0.9
    for x in msgs:
        if x['t'] > 0: add(m, pop(x['mine']), x['t'])
    add(m, chime(), end_at)
    m = m / max(1e-6, np.abs(m).max()) * 0.8
    st = np.stack([m, m], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype('<i2').tobytes())
