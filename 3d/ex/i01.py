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

MARCHE = dict(D=.60, S=.70, y0=.0, W=.66, yaw=5, kc=8, km=11, tendu=0, raide=0, hx=(0, .14, .52, .80, 1), hy=(-16, 0, 0, 19, 50), wx=(.28, .56, .84), cuisse=(10, 30, 32), genou=(64, 47, 12), talon=(42, 6, -13),
              X=.015, Y=5, Yp=0, R=2.5, buste=3, dos=0, Ep=5, Ap=.5, bras=(0, 25), coude=(66, 12), abd=7, turn=(-4, 3), pron=0, main=0, curl=.4)
COURSE = dict(MARCHE, D=.36, S=.72, y0=-.15, W=.58, kc=20, km=38, raide=1, hx=(0, .12, .50, .75, 1), hy=(-4, 0, 0, 12, 42), wx=(.28, .60, .82), cuisse=(0, 43, 40), genou=(78, 90, 48), talon=(92, 56, 8),
              X=.010, Y=6, Yp=-.10, R=3, buste=6, dos=1, Ep=8, Ap=.40, bras=(-6, 32), coude=(94, 8), abd=10, turn=(-8, 10), curl=.6)
ETIRE = dict(MARCHE, D=.62, S=.86, y0=-.15, W=.80, yaw=3, tendu=1, hx=(0, .12, .55, .915, 1), hy=(-8, 0, 0, 0, 40), cuisse=(20, 44, 44), genou=(68, 66, 36), talon=(40, 8, -6),
             X=0, Y=1, R=0, buste=2, dos=-3, Ep=0, bras=(-46, 0), coude=(98, 0), abd=43, turn=(-38, 0), pron=45, main=-48, curl=.6)
# marche rapide, course régulière (171 pas par minute), marche, puis étirement mollet et hanche de chaque côté
H = [(0, 0, .60), (1.25, 1, .98), (2.15, 2, 1.25), (2.90, 3, 1.43), (7.80, 10, 1.43), (8.60, 11, 1.10), (9.90, 12.05, .03), (11.0, 12.07, .03), (12.1, 12.55, .03), (13.2, 12.57, .03), (14.0, 13, .60)]
def clip(b):
    course = lambda phi: seuil(phi, 1.4, 3) * (1 - seuil(phi, 9.8, 11.4))
    def f(b, u):
        t = u * H[-1][0]; phi = horloge(H, t); e = seuil(phi, 11.56, 12.0) * (1 - seuil(phi, 12.62, 13)); g = mix(mix(MARCHE, COURSE, course(phi)), ETIRE, e)
        g['dos'] -= 1.5 * e * math.sin(2 * math.pi * t / 2.6)          # respiration visible pendant l'étirement
        return Allure(b, g).pose(phi, lambda n: course(n) > .5)
    return Clip(fn=f, dur=H[-1][0], view=70)
