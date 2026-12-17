import numpy as np, wave
from audio import SR, n2f, env, tone, add, pop, chime
STYLES = [
 dict(key=60, bpm=104, prog=[[0,4,7,11],[-3,0,4,7],[-7,-3,0,4],[-5,-1,2,5]], kick=[0,2], snare=[1,3], hat=2, swing=0,
      bass=[0,1.5,2,3.5], lead=(1,.2,.05), ld=.12, arp=[0,2,1,3,2,1,3,2], arpdiv=2, pad=.045),          # bright pluck pop
 dict(key=65, bpm=84, prog=[[2,5,9,12],[-5,-1,2,5],[0,4,7,11],[-3,0,4,7]], kick=[0,2.5], snare=[1,3], hat=2, swing=.12,
      bass=[0,2.5], lead=(1,.05,.02), ld=.5, arp=[3,2,0,1], arpdiv=1, pad=.06),                              # lo-fi keys
 dict(key=67, bpm=122, prog=[[0,4,7],[-5,-1,2],[-3,0,4],[-7,-3,0]], kick=[0,1,2,3], snare=[1,3], hat=4, swing=0,
      bass=[0,.5,1,1.5,2,2.5,3,3.5], lead=(1,.6,.4,.3,.2), ld=.08, arp=[0,1,2,1,0,1,2,1], arpdiv=2, pad=.03), # dance pop
 dict(key=62, bpm=114, prog=[[0,4,7],[5,9,12],[0,4,7],[-5,-1,2]], kick=[0,2], snare=[1,3], hat=2, swing=.08,
      bass=[0,1,2,3], lead=(1,0,.15,0,.05), ld=.07, arp=[0,1,2,1,2,1,0,2], arpdiv=2, pad=.02),               # bouncy marimba
 dict(key=57, bpm=98, prog=[[0,3,7,10],[0,3,7,10],[5,8,12,15],[5,8,12,15]], kick=[0,1.75,2.5], snare=[1,3], hat=4, swing=.05,
      bass=[0,.75,1.5,2,2.75,3.5], lead=(1,.5,.3,.2), ld=.06, arp=[3,None,2,None,3,1,None,0], arpdiv=2, pad=.035), # funky minor
 dict(key=64, bpm=108, prog=[[0,4,7],[4,7,11],[5,9,12],[5,9,12]], kick=[0,1,2,3], snare=[.75,1.5,2.75,3.5], hat=2, swing=0,
      bass=[0,1.5,2,3.5], lead=(1,.1,.4,.05,.2), ld=.18, arp=[2,1,0,1,2,None,1,0], arpdiv=2, pad=.03),      # tropical
]
def music(total, st, seed=0):
    rng = np.random.default_rng(seed); key, bpm = st['key'], st['bpm']
    buf = np.zeros(int(total * SR)); beat = 60 / bpm; bar = 4 * beat
    for b in range(int(total / bar) + 1):
        ch = st['prog'][b % len(st['prog'])]; t0 = b * bar
        nn = int(bar * SR); tt = np.arange(nn) / SR; e = np.minimum(1, tt / .25) * np.minimum(1, (bar - tt) / .3)
        for n in ch:
            f = n2f(key + n); add(buf, st['pad'] * (np.sin(2*np.pi*f*tt) + .5*np.sin(2*np.pi*f*1.004*tt)) * e, t0)
        for i, at in enumerate(st['bass']):
            n = ch[0] + (7 if (len(st['bass']) > 4 and i % 2) else 0)
            add(buf, 0.17 * np.tanh(1.6 * tone(n2f(key - 24 + n), .4, .005, .18, (1, .4, .15))), t0 + at * beat)
        steps = 4 * st['arpdiv']
        for k in range(steps):
            idx = st['arp'][k % len(st['arp'])]
            if idx is None: continue
            n = ch[idx % len(ch)] + 12
            sw = st['swing'] * beat if (k % 2 and st['arpdiv'] == 2) else 0
            add(buf, 0.07 * tone(n2f(key + n), max(.3, st['ld'] * 3), .003, st['ld'], st['lead']), t0 + k * beat / st['arpdiv'] + sw)
        for q in st['kick']:
            m = int(.3 * SR); x = np.arange(m) / SR; f = 45 + 80 * np.exp(-x * 30)
            add(buf, 0.5 * np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-x * 9), t0 + q * beat)
        for q in st['snare']:
            m = int(.2 * SR); x = np.convolve(rng.standard_normal(m), np.ones(14) / 14, 'same')
            add(buf, 0.07 * x * env(m, .001, .05), t0 + q * beat)
        for h in range(4 * st['hat']):
            m = int(.05 * SR); x = np.diff(np.concatenate([[0], rng.standard_normal(m)]))
            sw = st['swing'] * beat if h % 2 else 0
            add(buf, 0.012 * x * env(m, .001, .012), t0 + h * beat / st['hat'] + sw)
    return buf
def make(path, total, msgs, end_at, style):
    m = music(total, STYLES[style], style)
    fade = np.ones_like(m); fo = int(1.2 * SR); fade[-fo:] = np.linspace(1, 0, fo); fade[:int(.05*SR)] = np.linspace(0, 1, int(.05*SR))
    m *= fade * 0.9
    for x in msgs:
        if x['t'] > 0: add(m, pop(x['mine']), x['t'])
    add(m, chime(), end_at)
    m = m / max(1e-6, np.abs(m).max()) * 0.8
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([m, m], 1) * 32767).astype('<i2').tobytes())
