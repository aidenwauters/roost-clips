import numpy as np, wave
from audio import SR, n2f, env, add
from audio2 import STYLES
def soft(f, dur, a, d, harm):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(h * np.sin(2*np.pi*f*(i+1)*t) for i, h in enumerate(harm))
    return s * np.minimum(1, t / a) * np.exp(-t / d)
def lowpass(x, fc):
    a = np.exp(-2*np.pi*fc/SR); y = np.empty_like(x); z = 0.0
    # vectorised one-pole via scipy-free cumulative trick is messy; loop is fine for ~1M samples in numpy? use lfilter if present
    try:
        from scipy.signal import lfilter; return lfilter([1-a], [1, -a], x)
    except Exception:
        for i in range(len(x)): z = (1-a)*x[i] + a*z; y[i] = z
        return y
def space(x):
    y = x.copy()
    for d, g in ((.11, .28), (.23, .2), (.37, .14), (.53, .09), (.71, .06)):
        k = int(d * SR); y[k:] += g * x[:-k]
    return y
def music(total, st, seed=0):
    key, bpm = st['key'], min(st['bpm'], 96) * 0.85   # slower, relaxed
    buf = np.zeros(int(total * SR)); beat = 60 / bpm; bar = 4 * beat
    for b in range(int(total / bar) + 1):
        ch = st['prog'][b % len(st['prog'])]; t0 = b * bar
        nn = int(bar * SR); tt = np.arange(nn) / SR; e = np.minimum(1, tt / .6) * np.minimum(1, (bar - tt) / .6)
        for n in ch:   # warm pad, main bed
            f = n2f(key + n); add(buf, .06 * (np.sin(2*np.pi*f*tt) + .4*np.sin(2*np.pi*f*1.003*tt)) * e, t0)
        add(buf, .16 * soft(n2f(key - 24 + ch[0]), bar * .95, .03, bar * .5, (1, .2)), t0)  # one soft bass note per bar
        steps = 4 * st['arpdiv']
        for k in range(steps):   # gentle bell notes, every other step
            if k % 2: continue
            idx = st['arp'][k % len(st['arp'])]
            if idx is None: continue
            add(buf, .05 * soft(n2f(key + 12 + ch[idx % len(ch)]), 1.4, .012, .5, (1, .08, .03)), t0 + k * beat / st['arpdiv'])
        for q in (0, 2):   # very soft heartbeat kick, no snares or hats
            m = int(.3 * SR); x = np.arange(m) / SR; f = 45 + 40 * np.exp(-x * 25)
            add(buf, .14 * np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-x * 10), t0 + q * beat)
    return space(lowpass(buf, 2400))
def pop(out=False):
    nn = int(.09 * SR); t = np.arange(nn) / SR; f = (760 if out else 560) * (1 + .5 * np.exp(-t * 50))
    return .1 * np.sin(2*np.pi*np.cumsum(f)/SR) * np.minimum(1, t / .004) * np.exp(-t * 40)
def chime():
    x = np.zeros(int(2.2 * SR))
    for i, n in enumerate((72, 76, 79, 84)): add(x, .07 * soft(n2f(n), 2, .01, .7, (1, .15)), i * .09)
    return x
def make(path, total, msgs, end_at, style):
    m = music(total, STYLES[style], style)
    fade = np.ones_like(m); fo = int(1.6 * SR); fade[-fo:] = np.linspace(1, 0, fo); fi = int(.4 * SR); fade[:fi] = np.linspace(0, 1, fi)
    m = m / max(1e-6, np.abs(m).max()) * 0.45 * fade
    for x in msgs:
        if x['t'] > 0: add(m, pop(x['mine']), x['t'])
    add(m, chime(), end_at)
    m = m / max(1e-6, np.abs(m).max()) * 0.7
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([m, m], 1) * 32767).astype('<i2').tobytes())
