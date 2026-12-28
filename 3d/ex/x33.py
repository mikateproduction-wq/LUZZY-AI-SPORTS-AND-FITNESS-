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

PA, PO, VO, AM, N = .30, .30, .50, .32, 4                    # pause en fente, poussée, vol, amorti, nombre de sauts enchaînés
C = PO + VO + AM; FIN = PA + N * C + .42

def saut(b, t):
    """Du bas d'une fente (pied gauche devant) au bas de la fente opposée : poussée, ciseau en l'air, réception amortie. t = 0..C."""
    x = b.hipw * .95; av = b.L1 * .97; g_ = b.kneez + .065; bas = g_ + b.L1 * .985    # genou arrière à ~6 cm du sol
    rz = cheville(b, 0, 60)[1]; ar = -.06 * b.u - math.sqrt(b.L2 ** 2 - (rz - g_) ** 2) - cheville(b, 0, 60)[0]
    DE, AT = PO, PO + VO; mi = (DE + AT) / 2
    dg, dd = cheville(b, av, 42), cheville(b, ar, 75); ag, ad = cheville(b, ar, 50), cheville(b, av, 16)
    z0 = min(hauteur(b, 0, *dg), hauteur(b, 0, *dd)); z1 = min(hauteur(b, 0, *ag), hauteur(b, 0, *ad)) - .055 * b.u
    v0 = (z1 - z0) / VO + G * VO / 2; v1 = v0 - G * VO
    hz = piste(t, [(0, bas), (DE, z0, v0), (AT, z1, v1), (C, bas)])
    hg = piste(t, [(0, 0), (PO * .4, 0), (DE, 42), (mi, 34), (AT, 50), (C, 60)])
    hd = piste(t, [(0, 60), (DE, 75), (mi, 34), (AT, 16), (AT + .08, 0), (C, 0)])
    if t < DE: g, d = cheville(b, av, hg), cheville(b, ar, hd)
    elif t > AT: g, d = cheville(b, ar, hg), cheville(b, av, hd)
    else:                                                                               # ciseau : la jambe avant part tendue derrière, l'autre genou monte devant
        f = -v1 * .4
        g = piste(t, [(DE, dg[0]), (mi, -.05 * b.u), (AT, ag[0])]), hz + piste(t, [(DE, dg[1] - z0, 0), (mi, -.86 * b.leg), (AT, ag[1] - z1, f)])
        d = piste(t, [(DE, dd[0]), (mi, .11 * b.u), (AT, ad[0])]), hz + piste(t, [(DE, dd[1] - z0, 0), (mi, -.59 * b.leg), (AT, ad[1] - z1, f)])
    c = piste(t, [(0, 0), (DE, .42), (AT, .95), (C, 1)])
    bras = lambda k: Arm(lerp(-50, 66, k), 12, 0, lerp(78, 98, k) - 50 * k * (1 - k), curl=.9)
    buste = piste(t, [(0, 8), (DE, 2), (mi, 2), (AT, 5), (C, 8)])
    return Pose(hips=(0, 0, hz), pitch=buste, yaw=lerp(-5, 5, c), spine=(0, 0, lerp(12, -12, c)), neck=(-buste * .8, 0, lerp(-7, 7, c)),
                l=pied(b, x, *g, hg, 3, (0, hz)), r=pied(b, x, *d, hd, 3, (0, hz)), al=bras(c), ar=bras(1 - c))

def clip(b):
    def f(b, u):
        t = (u % 1) * FIN; k = min(N - 1, max(0, int((t - PA) / C))); p = saut(b, min(C, max(0, t - PA - k * C)))
        if k % 2 == 0: p = p.mirror()                                                   # départ jambe droite devant
        r = piste(t, [(0, 1), (PA, 0), (PA + N * C, 0), (FIN, 1)])                      # entre les séries : légère remontée, puis contre-mouvement
        return p.but(hips=(p.hips[0], p.hips[1], p.hips[2] + .03 * r), pitch=p.pitch - 3 * r, neck=(p.neck[0] + 2 * r, *p.neck[1:]))
    return Clip(fn=f, dur=FIN, view=62)
