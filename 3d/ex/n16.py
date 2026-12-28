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

H, PO, DE, AT, FI = 1.60, .26, .59, 1.01, 1.38               # demi-cycle : poussée, décollage, atterrissage, fin d'amorti

def demi(b, t):
    """Fente pied gauche devant -> saut, changement de jambe en l'air -> fente pied droit devant."""
    x = b.hipw * .95; av = b.L1 * .94; bas = b.kneez + .085 + b.L1 * .985            # genou arrière à ~8 cm du sol
    rz = cheville(b, 0, 60)[1]; ar = -.05 * b.u - math.sqrt(b.L2 ** 2 - (rz - b.kneez - .085) ** 2) - cheville(b, 0, 60)[0]   # pied arrière : genou sous la hanche
    dg, dd = cheville(b, av, 38), cheville(b, ar, 72)                                  # chevilles au décollage (gauche devant, droite derrière)
    ag, ad = cheville(b, ar, 52), cheville(b, av, 14)                                  # chevilles à l'atterrissage
    z0 = min(hauteur(b, 0, *dg), hauteur(b, 0, *dd)); z1 = min(hauteur(b, 0, *ag), hauteur(b, 0, *ad)) - .055 * b.u
    V = AT - DE; v0 = (z1 - z0) / V + G * V / 2; v1 = v0 - G * V; mi = (DE + AT) / 2
    hz = piste(t, [(0, bas), (PO, bas - .025), (DE, z0, v0), (AT, z1, v1), (FI, bas - .012), (H, bas)])
    hg = piste(t, [(0, 0), (PO + .10, 0), (DE, 38), (mi, 30), (AT, 52), (FI, 60), (H, 60)])
    hd = piste(t, [(0, 60), (PO, 61), (DE, 72), (mi, 38), (AT, 14), (AT + .09, 0), (H, 0)])
    if t < DE: g, d = cheville(b, av, hg), cheville(b, ar, hd)
    elif t > AT: g, d = cheville(b, ar, hg), cheville(b, av, hd)
    else:                                                                               # en l'air : trajectoires par rapport au bassin
        f = -v1 * .4
        g = piste(t, [(DE, dg[0]), (mi, -.03), (AT, ag[0])]), hz + piste(t, [(DE, dg[1] - z0, 0), (mi, -.84 * b.leg), (AT, ag[1] - z1, f)])
        d = piste(t, [(DE, dd[0]), (mi, .05), (AT, ad[0])]), hz + piste(t, [(DE, dd[1] - z0, 0), (mi, -.70 * b.leg), (AT, ad[1] - z1, f)])
    c = piste(t, [(0, 0), (PO, 0), (DE, .40), (AT, .93), (FI, 1), (H, 1)])              # échange des bras et contre-rotation du buste
    bras = lambda k: Arm(lerp(-40, 48, k), 11, 0, lerp(72, 92, k) - 60 * k * (1 - k), curl=.75)
    buste = piste(t, [(0, 5), (PO, 7), (DE, 2), (mi, 3), (AT, 5), (AT + .2, 8), (H, 5)])
    return Pose(hips=(0, 0, hz), pitch=buste, yaw=lerp(-4, 4, c), spine=(0, 0, lerp(9, -9, c)), neck=(-buste * .7, 0, lerp(-5, 5, c)),
                l=pied(b, x, *g, hg, 3, (0, hz)), r=pied(b, x, *d, hd, 3, (0, hz)), al=bras(c), ar=bras(1 - c))

def clip(b):
    def f(b, u):
        t = (u % 1) * 2 * H; return demi(b, t) if t < H else demi(b, t - H).mirror()
    return Clip(fn=f, dur=2 * H, view=68)
