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

EL, DE, AT, AM = .52, .92, 1.36, 1.72                         # bas de l'élan, décollage, atterrissage, fin d'amorti
TE, DB, PAS, NP = 3.76, 4.30, .37, 6                          # fin de la tenue (2 s), debout, durée d'un pas, nombre de pas en arrière
RE = DB + NP * PAS; FI = RE + .72                             # retour au départ, fin de boucle

def angles(b, hy, hz, ay, az):
    """Angle de la cuisse avec la verticale (+ = devant) et flexion du genou pour relier la hanche à la cheville."""
    dy, dz = ay - hy, az - hz; L = min(math.hypot(dy, dz), b.leg * .9995)
    k = math.pi - math.acos((b.L1 ** 2 + b.L2 ** 2 - L * L) / (2 * b.L1 * b.L2)); a = math.acos((b.L1 ** 2 + L * L - b.L2 ** 2) / (2 * b.L1 * L))
    return math.degrees(math.atan2(dy, -dz) + a), math.degrees(k)

def pose(b, t):
    u = b.u; J = 1.72 * u; y0, y1 = -J / 2, J / 2; x, yaw = b.shw * .92, 8             # J = longueur du saut
    dep, elan, fond, tenue = squat(b, .52), squat(b, .82), squat(b, 1.02), squat(b, .94)
    cd, ca = cheville(b, y0, 58), cheville(b, y1, 0)
    yd, ya = cd[0] + .42 * u, y1 - .36 * u
    z0 = hauteur(b, yd, *cd); z1 = ca[1] + math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(rad(54)) - (ca[0] - ya) ** 2)
    V = AT - DE; v0 = (z1 - z0) / V + G * V / 2; v1 = v0 - G * V; vy = (ya - yd) / V; mi = (DE + AT) / 2
    grp = piste(t, [(DE, 0), (mi, 1), (AT, 0)]); marche = b.hip_h(22) - .01; pas = J / (NP - 1)
    yb, ye, yf, yt = y0 + dep.hips[1] + .085 * u, y0 + elan.hips[1] + .10 * u, y1 + fond.hips[1] + .015 * u, y1 + tenue.hips[1] + .025 * u
    hy = piste(t, [(0, yb), (.18, yb), (EL, ye), (DE, yd, vy * 1.25), (AT, ya, vy * .8), (AM, yf), (AM + .45, yt), (TE, yt), (DB, y1 + .01), (DB + PAS, y1 - pas * .55), (RE - PAS, y0 + pas * .55), (RE, y0 + .01), (FI - .06, yb), (FI, yb)]) - .03 * u * grp
    hz = piste(t, [(0, dep.hips[2]), (.18, dep.hips[2]), (EL, elan.hips[2]), (DE, z0, v0), (AT, z1, v1), (AM, fond.hips[2]), (AM + .45, tenue.hips[2]), (TE, tenue.hips[2]), (DB, marche), (RE, marche), (FI - .06, dep.hips[2]), (FI, dep.hips[2])]) - .065 * u * grp
    def jambe(s):
        i0 = 0 if s == 'l' else 1; Y, Z, T = [(DB - .1, y1)], [(DB - .1, 0)], [(DB - .1, 0)]
        if DE < t < AT:                                                                 # en l'air : genoux ramenés, puis pieds lancés devant
            (c0, g0), (c1, g1) = angles(b, yd, z0, *cd), angles(b, ya, z1, *ca)
            c = rad(piste(t, [(DE, c0, 60), (mi + .03, 56), (AT, c1)])); g = rad(piste(t, [(DE, g0, 60), (mi - .01, 98), (AT, g1)]))
            ch = (hy + b.L1 * math.sin(c) + b.L2 * math.sin(c - g), hz - b.L1 * math.cos(c) - b.L2 * math.cos(c - g))
            return pied(b, x, *ch, piste(t, [(DE, 58), (mi, 34), (AT - .03, 0), (AT, 0)]), yaw, (hy, hz))
        if t <= DE: return pied(b, x, *cheville(b, y0, heel := piste(t, [(EL, 0), (DE - .22, 21), (DE, 58)])), heel, yaw, (hy, hz))
        for i in range(i0, NP, 2):                                                      # pas en arrière : la pointe se pose, puis le talon
            a = DB + i * PAS; z = a + PAS; Y += [(a, Y[-1][1]), (z, max(y0, y1 - (i + 1) * pas))]; T += [(a, 0), (a + PAS * .5, 18), (z, 14), (z + .12, 0)]; Z += [(a, 0), (a + PAS * .45, .07 * u), (z, 0)]
        heel = piste(t, T); return pied(b, x, *cheville(b, piste(t, Y), heel, piste(t, Z)), heel, yaw, (hy, hz))
    m = piste(t, [(DB, 0), (DB + .25, 1), (RE - .25, 1), (RE, 0)]); a = math.pi * (t - DB) / PAS; dx, sw = -.025 * u * m * math.sin(a), -m * math.cos(a)   # marche : poids sur le pied d'appui, bras opposés
    resp = .8 * math.sin(2 * math.pi * (t - AM - .4) / 1.64) * piste(t, [(AM + .4, 0), (AM + .8, 1), (TE - .3, 1), (TE, 0)])      # respiration pendant la tenue
    buste = piste(t, [(0, 32), (.18, 32), (EL, 48), (DE, 26), (mi, 24), (AT, 36), (AM, 47), (AM + .45, 42), (TE, 42), (DB, 5), (RE, 5), (FI - .06, 32), (FI, 32)])
    fl = piste(t, [(0, -44), (.18, -44), (EL - .02, -62), (DE + .03, 158), (mi, 154), (AT, 122), (AM, 118), (AM + .45, 124), (TE, 124), (DB, 6), (RE, 0), (FI - .06, -44), (FI, -44)])
    co = piste(t, [(0, 14), (EL, 12), (DE - .18, 42), (DE + .03, 14), (AT, 22), (AM, 16), (TE, 16), (DB, 20), (RE, 20), (FI - .06, 14), (FI, 14)])
    ec = piste(t, [(0, 12), (EL, 14), (DE - .18, 18), (DE + .03, 8), (AT, 10), (AM, 8), (TE, 8), (DB, 10), (RE, 10), (FI, 12)])
    bras = lambda s: Arm(fl + s * 9 * sw, ec, 0, co, curl=.2)
    return Pose(hips=(dx, hy, hz), pitch=buste, spine=(-resp, 0, 0), neck=(-buste * .58 + resp * .5, 0, 0), l=jambe('l'), r=jambe('r'), al=bras(1), ar=bras(-1))

def clip(b): return Clip(fn=lambda b, u: pose(b, (u % 1) * FI), dur=FI, view=74)
