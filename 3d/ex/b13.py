"""Chat-vache : mains et genoux fixes, le dos se creuse à l'inspiration (tête levée), s'arrondit à l'expiration (menton rentré)."""
from poses import *

def doux(u): u = max(0, min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10)

def table(b):
    """Quatre pattes, bras presque tendus : épaules à l'aplomb des poignets, hanches à l'aplomb des genoux, dos droit."""
    q = quatre_pattes(b, genoux=b.hipw); w = V((b.shw, 0, b.wristz))
    for _ in range(10):
        e = b.solve([(q, 1)])[1]['upperarm_l']; y = q.hips[1] + e.y
        q = q.but(hips=(0, y, q.hips[2]), pitch=q.pitch - math.degrees((b.arm * .985 - (e - w).length) / b.shh), l=Kneel(b.hipw, y), r=Kneel(b.hipw, y))
    return q

def clip(b):
    q = table(b); VACHE, CHAT, T, TENUE = -40, 68, 2.8, .5; D = 2 * (T + TENUE)
    def pose(f, y, p, n=0): return q.but(hips=(0, y, q.hips[2]), pitch=p, spine=(f, 0, 0), neck=(n, 0, 0))
    ep = lambda P: b.solve([(P, 1)])[1]['upperarm_l']; e0 = ep(q); w = V((b.shw, 0, b.wristz))
    def assiette(f, y, p):
        """Bassin (avant, inclinaison) pour que les épaules restent au-dessus des mains, bras tendus, quand le dos fléchit de f degrés."""
        R = b.arm * np.interp(f, (VACHE, 0, CHAT), (.985, .985, .997))                                 # chat : les bras repoussent le sol
        g = lambda y, p: (lambda e: (e.y - e0.y, (e - w).length - R))(ep(pose(f, y, p)))
        for _ in range(8):
            a, c, d = g(y, p), g(y + .01, p), g(y, p + 1); m = np.array([[(c[i] - a[i]) / .01, d[i] - a[i]] for i in (0, 1)]); dy, dp = np.linalg.solve(m, a); y -= max(-.05, min(.05, dy)); p -= max(-12, min(12, dp))
        return y, p
    F = np.linspace(VACHE - 1, CHAT + 1, 12); Y, y, p = [], q.hips[1], q.pitch - VACHE / 2
    for f in F: y, p = assiette(f, y, p); Y.append((y, p))
    cy, cp = (np.polyfit(F, [v[i] for v in Y], 6) for i in (0, 1))
    def flex(t):                                                                                      # flexion du dos à l'instant t : 0 = dos plat au début de la boucle
        t = (t - d0) % D; return lerp(VACHE, CHAT, doux((t - TENUE) / T) - doux((t - 2 * TENUE - T) / T))
    lo, hi = 0, 1
    for _ in range(30): m = (lo + hi) / 2; lo, hi = (m, hi) if lerp(CHAT, VACHE, doux(m)) > 0 else (lo, m)
    d0 = T * (1 - lo)
    def f(b, u):
        t = u * D; k = flex(t); h = flex(t - .14)                                                     # la tête suit le bassin avec un léger retard
        return pose(k, float(np.polyval(cy, k)), float(np.polyval(cp, k)), -6 + (h * 36 / CHAT if h > 0 else h * 24 / -VACHE))
    return Clip(fn=f, dur=D, view=82, elev=8, props=[Prop('tapis', at=(0, -.45 * b.u, 0))])
