from poses import *
import numpy as np

# --- Moteur d'allure : appui = pied verrouillé au sol (cinématique inverse), envol = angles de cuisse, genou et pied en courbe lisse.
# Phase 0 = le pied gauche se pose, 0.5 = le pied droit se pose. Longueurs en proportion du personnage.
def mix(a, c, t): return {k: mix(a[k], c[k], t) for k in a} if isinstance(a, dict) else [mix(x, y, t) for x, y in zip(a, c)] if isinstance(a, (list, tuple)) else a + (c - a) * t
def seuil(x, a, c): u = min(1, max(0, (x - a) / (c - a))); return u * u * u * (u * (u * 6 - 15) + 10)
def sind(a): return math.sin(math.radians(a))
def cosd(a): return math.cos(math.radians(a))
def onde(phi, ph): return math.cos(2 * math.pi * (phi - ph))
def hermite(x, x0, x1, y0, y1, m0, m1): h = x1 - x0; u = (x - x0) / h; return y0 * (1 + 2 * u) * (1 - u) ** 2 + m0 * h * u * (1 - u) ** 2 + y1 * u * u * (3 - 2 * u) + m1 * h * u * u * (u - 1)
def monotone(xs, ys, x):
    """Courbe lisse sans dépassement (talon pendant l'appui)."""
    n = len(xs); d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]; m = [d[0]] + [0 if p * q <= 0 else 2 * p * q / (p + q) for p, q in zip(d, d[1:])] + [d[-1]]
    i = max(0, min(n - 2, sum(x > v for v in xs) - 1)); return hermite(x, xs[i], xs[i + 1], ys[i], ys[i + 1], m[i], m[i + 1])
def courbe(xs, ys, m0, m1, x):
    """Spline cubique, pentes imposées aux deux bouts (raccord avec l'appui)."""
    n = len(xs); h = [q - p for p, q in zip(xs, xs[1:])]; A = np.eye(n); B = np.zeros(n); B[0], B[-1] = m0, m1
    for i in range(1, n - 1): A[i, i - 1:i + 2] = 1 / h[i - 1], 2 / h[i - 1] + 2 / h[i], 1 / h[i]; B[i] = 3 * ((ys[i] - ys[i - 1]) / h[i - 1] ** 2 + (ys[i + 1] - ys[i]) / h[i] ** 2)
    m = np.linalg.solve(A, B); i = max(0, min(n - 2, sum(x > v for v in xs) - 1)); return hermite(x, xs[i], xs[i + 1], ys[i], ys[i + 1], m[i], m[i + 1])
def cheville(b, y, z, h): v = b.ankle - b.ballz; return y + b.foot - b.foot * cosd(h) + v * sind(h), z + b.ballz + v * cosd(h) + b.foot * sind(h)

class Allure:
    def __init__(s, b, g): s.b, s.g = b, g; s.S, s.y0 = g['S'] * b.leg, g['y0'] * b.leg; s.haut()
    def appui(s, p, raide):
        """Pied au sol : (avant, hauteur, talon) ; il recule à vitesse constante comme sur un tapis. raide = 1 : la chaussure déroule sur sa pointe (course)."""
        u = p / s.g['D']; h = monotone(s.g['hx'], s.g['hy'], u); return s.y0 + s.S * (.5 - u), (s.b.foot + .05) * sind(max(0, -h)) + raide * .080 * s.b.u * sind(max(0, h - min(8, h * .8))), h
    def bassin(s, phi): g = s.g; return -g['Y'] * onde(phi, g['Yp']), -g['R'] * onde(phi, g['D'] * .4)       # rotation, inclinaison
    def hanche(s, phi, sg): yw, ro = s.bassin(phi); return -sg * s.b.hipw * sind(yw), -sg * s.b.hipw * sind(ro)
    def porte(s, p, sg, k):
        """Hauteur du bassin pour que la jambe en appui à la phase p ait le genou fléchi de k degrés."""
        b = s.b; ay, az = cheville(b, *s.appui(p, s.g['raide'])); hy, hz = s.hanche(p if sg > 0 else p - .5, sg); d2 = b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * cosd(k); return az + math.sqrt(d2 - (ay - hy) ** 2) - hz
    def haut(s):
        g, D = s.g, s.g['D']; zc, zm = s.porte(0, 1, g['kc']), s.porte(D / 2, 1, g['km']); s.A = (zm - zc) / (1 - math.cos(2 * math.pi * D)); s.M = zm - s.A
        s.zt = s.porte(.567, 1, 5) if g['tendu'] > 0 else 0
    def z(s, phi):
        z = s.M + s.A * math.cos(4 * math.pi * (phi - s.g['D'] / 2)); w = s.g['tendu']
        return z if w <= 0 else lerp(z, s.zt + .9 * (s.b.hip_h(12) - s.zt) * math.sin(2 * math.pi * (phi - .06)) ** 2, w)
    def angles(s, p, sg, raide):
        """Angles de la jambe en appui : cuisse, genou, talon."""
        b = s.b; phi = p if sg > 0 else p - .5; y, z, h = s.appui(p, raide); ay, az = cheville(b, y, z, h); hy, hz = s.hanche(phi, sg); dy, dz = ay - hy, s.z(phi) + hz - az
        d = min(math.hypot(dy, dz), b.leg - 1e-4); k = math.acos(max(-1, min(1, (d * d - b.L1 ** 2 - b.L2 ** 2) / (2 * b.L1 * b.L2)))); return math.degrees(math.atan2(dy, dz) + math.atan2(b.L2 * math.sin(k), b.L1 + b.L2 * math.cos(k))), math.degrees(k), h
    def jambe(s, phi, sg, r0, r1):
        """r0, r1 : chaussure raide pendant ce cycle, puis au prochain appui."""
        b, g, D = s.b, s.g, s.g['D']; p = (phi if sg > 0 else phi + .5) % 1; x = g['W'] * b.hipw; kn = (.10, 1, .12)
        if p < D: th, ka, h = s.angles(p, sg, r0); y, z, _ = s.appui(p, r0); ay, az = cheville(b, y, z, h)
        else:
            w = (p - D) / (1 - D); e = .004; a0, a1, c0, c1 = s.angles(D - e, sg, r0), s.angles(D, sg, r0), s.angles(0, sg, r1), s.angles(e, sg, r1); q = (1 - D) / e
            th, ka, h = (courbe([0, *g['wx'], 1], [a1[i], *g[n], c0[i]], (a1[i] - a0[i]) * q, (c1[i] - c0[i]) * q, w) for i, n in enumerate(('cuisse', 'genou', 'talon')))
            hy, hz = s.hanche(phi, sg); ay = hy + b.L1 * sind(th) + b.L2 * sind(th - ka); az = s.z(phi) + hz - b.L1 * cosd(th) - b.L2 * cosd(th - ka)
        if r0 and (h > 1 if p < D else r1 or w < .8): return Ankle((x, ay, az), pole=kn, foot=h - (ka - th))
        y0, z0 = cheville(b, 0, 0, h); return Plant(x, ay - y0, az - z0, yaw=g['yaw'], heel=h, knee=kn)
    def pose(s, phi, raide=lambda n: 0):
        g, b = s.g, s.b; yw, ro = s.bassin(phi); ep = g['Ep'] * onde(phi, g['Ap'] - .5)                      # épaules à l'opposé du bassin
        def bras(sg): c = onde(phi, g['Ap'] - (0 if sg > 0 else .5)); return Arm(g['bras'][0] + g['bras'][1] * c, g['abd'], g['turn'][0] - g['turn'][1] * c, g['coude'][0] + g['coude'][1] * c, pron=g['pron'], wrist=g['main'], curl=g['curl'])
        return Pose(hips=(g['X'] * b.u * onde(phi, g['D'] / 2), 0, s.z(phi)), pitch=g['buste'], roll=ro, yaw=yw, spine=(g['dos'], -ro, ep - yw), neck=(-(g['buste'] + g['dos']) * .9, 0, -ep),
                    l=s.jambe(phi, 1, raide(math.floor(phi)), raide(math.floor(phi) + 1)), r=s.jambe(phi, -1, raide(math.floor(phi + .5) - .5), raide(math.floor(phi + .5) + .5)), al=bras(1), ar=bras(-1))
def horloge(pts, t):
    """Phase en fonction du temps : pts = (seconde, phase, cycles par seconde)."""
    i = max(0, min(len(pts) - 2, sum(t > q[0] for q in pts) - 1)); (t0, p0, r0), (t1, p1, r1) = pts[i], pts[i + 1]; return hermite(t, t0, t1, p0, p1, r0, r1)

TROT = dict(D=.40, S=0, y0=-.05, W=.75, yaw=4, kc=20, km=34, tendu=0, raide=1, hx=(0, .28, .55, .78, 1), hy=(16, 0, 0, 12, 42), wx=(.28, .58, .82), cuisse=(18, 40, 32), genou=(90, 84, 50), talon=(70, 50, 24),
            X=.012, Y=4, Yp=.80, R=2, buste=4, dos=1, Ep=6, Ap=.32, bras=(-2, 30), coude=(90, 8), abd=9, turn=(-7, 10), pron=0, main=0, curl=.55)
VITE = dict(TROT, D=.37, kc=22, km=34, cuisse=(26, 54, 40), genou=(98, 96, 56), talon=(72, 48, 26), buste=6, bras=(0, 38), coude=(94, 8), X=.008)
LENT = dict(TROT, D=.60, y0=-.03, W=.85, yaw=6, kc=37, km=6, raide=0, hx=(0, .24, .6, .82, 1), hy=(12, 0, 0, 6, 28), wx=(.28, .52, .80), cuisse=(44, 66, 40), genou=(80, 78, 46), talon=(48, 22, 16),
            X=.032, Y=3, R=1.5, buste=1, dos=1, Ep=4, Ap=.30, bras=(2, 24), coude=(66, 12), curl=.35, abd=12, turn=(-6, 12))
# trot sur place, accélération, trot, retour au calme en marche lente
H = [(0, 0, 1.36), (2.20, 3, 1.36), (2.85, 4, 1.72), (5.17, 8, 1.72), (5.82, 9, 1.36), (6.55, 10, 1.30), (7.50, 11, .94), (9.63, 13, .94), (10.55, 14, 1.36)]
def clip(b):
    lent = lambda phi: seuil(phi, 9.8, 11.2) * (1 - seuil(phi, 12.8, 14))
    def f(b, u):
        phi = horloge(H, u * H[-1][0]); g = mix(mix(TROT, VITE, seuil(phi, 2.8, 4) * (1 - seuil(phi, 7.8, 9))), LENT, lent(phi)); return Allure(b, g).pose(phi, lambda n: lent(n) < .5)
    return Clip(fn=f, dur=H[-1][0], view=55)
