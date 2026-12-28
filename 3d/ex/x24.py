from poses import *
import bisect
G = 9.81                                                     # vol : chute libre réelle du bassin

def piste(t, pts):
    """Courbe lisse par pts = [(t, valeur[, pente ou (pente d'arrivée, pente de départ)])]. Sans pente donnée : aucun dépassement, paliers immobiles."""
    T, X, n = [p[0] for p in pts], [p[1] for p in pts], len(pts)
    if isinstance(X[0], tuple): return tuple(piste(t, [(p[0], p[1][i]) for p in pts]) for i in range(len(X[0])))
    if t <= T[0]: return X[0]
    if t >= T[-1]: return X[-1]
    i = bisect.bisect_right(T, t) - 1; h = [b - a for a, b in zip(T, T[1:])]; d = [(b - a) / c for a, b, c in zip(X, X[1:], h)]
    def pente(j, depart):
        if len(pts[j]) > 2 and pts[j][2] is not None: return pts[j][2][depart] if isinstance(pts[j][2], tuple) else pts[j][2]
        if j in (0, n - 1) or d[j - 1] * d[j] <= 0: return 0
        a, c = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]; return (a + c) / (a / d[j - 1] + c / d[j])
    u = (t - T[i]) / h[i]; a, c = pente(i, 1) * h[i], pente(i + 1, 0) * h[i]
    return (1 + 2 * u) * (1 - u) ** 2 * X[i] + u * (1 - u) ** 2 * a + u * u * (3 - 2 * u) * X[i + 1] + u * u * (u - 1) * c

def cheville(b, y, heel, z=0):
    """Position (avant, haut) de la cheville d'un pied posé en y, talon levé de heel degrés."""
    c, s, d = math.cos(rad(heel)), math.sin(rad(heel)), b.ankle - b.ballz
    return y + b.foot - (b.foot * c - d * s), z + b.ballz + b.foot * s + d * c

def pied(b, x, ay, az, heel, yaw, hanche):
    """Pied dont la cheville est en (ay, az), genou plié dans le plan de la jambe et dans l'axe du pied. hanche = (avant, haut)."""
    y0, z0 = cheville(b, 0, heel); dy, dz = ay - hanche[0], az - hanche[1]
    return Plant(x, ay - y0, az - z0, yaw=yaw, heel=heel, knee=(math.sin(rad(yaw)) * math.hypot(dy, dz), -dz, dy))

def hauteur(b, hy, ay, az, tendu=.985):
    """Hauteur du bassin (avancé de hy) pour une jambe tendue à tendu x sa longueur, cheville en (ay, az)."""
    return az + math.sqrt(max(.01, (tendu * b.leg) ** 2 - (ay - hy) ** 2))

H, EL, CH, DE, AT, AM, TO, LE = 1.55, .26, .42, .68, 1.02, 1.33, 1.36, 1.45   # élan, charge, décollage, atterrissage, amorti, orteils posés, orteils levés

def pied3(b, s, x, ay, az, heel, yaw, hanche):
    """Pied du côté s, cheville en (x monde + à gauche, ay, az) ; le genou reste dans l'axe du pied. hanche = centre du bassin."""
    c = 1 if s == 'l' else -1; y0, z0 = cheville(b, 0, heel); dy, dz = ay - hanche[1], az - hanche[2]; a = rad(yaw)
    return Plant(c * x, ay - y0, az - z0, yaw=yaw, heel=heel, knee=(-dz * math.sin(a), -dz * math.cos(a), dy))

def demi(b, t):
    """Appui sur le pied gauche -> bond latéral vers la droite -> réception sur le pied droit, jambe gauche croisée derrière."""
    u, w = b.u, b.hipw; D = .56 * u; X, Y = D + .25 * u, -.48 * u                      # D = appui, (X, Y) = pied libre croisé derrière
    haut = lambda dx, dy, az, g: az + math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(rad(g)) - dx * dx - dy * dy)
    hy, xt = -.05 * u, D - .075 * u; xd, xa = D - w - .28 * u, -D + w + .19 * u        # bassin : en appui, au décollage, à la réception
    cd, ca, ct = cheville(b, 0, 36), cheville(b, 0, 16), cheville(b, Y, 62)
    bas, fond = haut(.06, hy, b.ankle, 74), haut(.06, hy, b.ankle, 86)
    z0, z1 = haut(D - xd - w, -.03 * u, cd[1], 14), haut(-D - xa + w, -.05 * u, ca[1], 32)
    V = AT - DE; v0 = (z1 - z0) / V + G * V / 2; v1 = v0 - G * V; vx = (xa - xd) / V
    h = (piste(t, [(0, xt), (EL, xt), (CH, xt - .07 * u), (DE, xd, vx), (AT, xa, vx), (AM + .04, -xt), (H, -xt)]),
         piste(t, [(0, hy), (EL, hy), (DE, -.03 * u), (AT, -.05 * u), (AM, hy), (H, hy)]),
         piste(t, [(0, bas), (.10, bas), (CH, fond), (DE, z0, v0), (AT, z1, v1), (AM, fond), (H, bas)]))
    # jambe d'appui, puis jambe libre qui balaie derrière
    kg = piste(t, [(0, 0), (CH + .06, 0), (DE, 36), (AT, 48), (TO, 62), (H, 62)])
    if t <= DE: g = (D, *cheville(b, 0, kg))
    else: g = (piste(t, [(DE, D, vx), (AT, .10 * u), (TO, -X), (H, -X)]), piste(t, [(DE, cd[0]), (AT, -.30 * u), (TO, ct[0]), (H, ct[0] - .01)]),
               piste(t, [(DE, cd[1], v0 * 1.05), (DE + .20, .40 * u), (AT, .36 * u), (TO, ct[1]), (LE, ct[1]), (H, ct[1] + .045)]))
    # jambe libre qui part se poser de l'autre côté
    kd = piste(t, [(0, 62), (EL, 62), (DE, 34), (AT, 16), (AT + .09, 0), (H, 0)])
    if t >= AT: d = (-D, *cheville(b, 0, kd))
    else: d = (piste(t, [(0, X), (EL, X), (DE, -.06 * u), (AT, -D, -.9)]), piste(t, [(0, ct[0] - .01), (EL, ct[0] - .01), (DE, -.20 * u), (AT, ca[0])]),
               piste(t, [(0, ct[1] + .045), (EL - .06, ct[1] + .055), (DE - .08, .36 * u), (DE + .06, .37 * u), (AT, ca[1], -.9)]))
    c = piste(t, [(0, 0), (EL + .04, 0), (DE, .50), (AT, .80), (AM + .05, 1), (H, 1)])
    def bras(k): m = 4 * k * (1 - k); return Arm(lerp(-34, 52, k), lerp(26, -20, k) + 14 * m, 0, lerp(38, 42, k) + 22 * m, curl=.35)
    buste = piste(t, [(0, 28), (.10, 28), (CH, 33), (DE, 18), (AT, 20), (AM, 34), (H, 28)])
    return Pose(hips=h, pitch=buste, roll=piste(t, [(0, 3), (EL, 3), (DE, -7), (AT, 1), (AM, -4), (H, -3)]), yaw=lerp(-10, 10, c), spine=(4, 0, lerp(20, -20, c)),
                neck=(-buste * .62 - 3, 0, lerp(-8, 8, c)), l=pied3(b, 'l', *g, kg, 5, h), r=pied3(b, 'r', *d, kd, 5, h), al=bras(c), ar=bras(1 - c))

def clip(b):
    def f(b, u):
        t = (u % 1) * 2 * H; return demi(b, t) if t < H else demi(b, t - H).mirror()
    return Clip(fn=f, dur=2 * H, view=18)
