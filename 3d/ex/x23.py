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

BA, DE, AT, AM, DB, FI = .62, .88, 1.46, 1.78, 2.60, 3.0      # bas de l'élan, décollage, atterrissage, fin d'amorti, debout, fin

def angles(b, hy, hz, ay, az):
    """Angle de la cuisse avec la verticale (+ = devant) et flexion du genou pour relier la hanche à la cheville."""
    dy, dz = ay - hy, az - hz; L = min(math.hypot(dy, dz), b.leg * .9995)
    k = math.pi - math.acos((b.L1 ** 2 + b.L2 ** 2 - L * L) / (2 * b.L1 * b.L2)); a = math.acos((b.L1 ** 2 + L * L - b.L2 ** 2) / (2 * b.L1 * L))
    return math.degrees(math.atan2(dy, -dz) + a), math.degrees(k)

def pose(b, t):
    x, y0, yaw = b.hipw * 1.05, .02, 7; mi = (DE + AT) / 2
    elan, sol = squat(b, .60), squat(b, .86)
    cd, ca = cheville(b, y0, 54), cheville(b, y0, 24)
    yd, ya = .075 * b.u, .045 * b.u; z0, z1 = hauteur(b, yd, *cd), hauteur(b, ya, *ca) - .045 * b.u
    V = AT - DE; v0 = (z1 - z0) / V + G * V / 2; v1 = v0 - G * V
    grp = piste(t, [(DE, 0), (mi, 1), (AT, 0)])                                        # groupé : 0 = jambes tendues, 1 = genoux à la poitrine
    debz = b.hip_h(4) - .012
    hz = piste(t, [(0, debz), (.12, debz), (BA, elan.hips[2]), (DE, z0, v0), (AT, z1, v1), (AM, sol.hips[2]), (AM + .06, sol.hips[2]), (DB, debz), (FI, debz)]) - .115 * b.u * grp
    hy = piste(t, [(0, 0), (.12, 0), (BA, elan.hips[1] + .065 * b.u), (DE, yd), (AT, ya), (AT + .14, lerp(ya, sol.hips[1] + .065 * b.u, .72)), (AM, sol.hips[1] + .065 * b.u), (AM + .06, sol.hips[1] + .065 * b.u), (DB, 0), (FI, 0)]) - .075 * b.u * grp
    heel = piste(t, [(0, 0), (BA + .06, 0), (DE, 54), (mi, 22), (AT, 24), (AT + .17, 0), (FI, 0)])
    if DE < t < AT:                                                                     # en l'air : les cuisses montent au-dessus des hanches, puis se rallongent
        (c0, g0), (c1, g1) = angles(b, yd, z0, *cd), angles(b, ya, z1, *ca)
        c = rad(piste(t, [(DE, c0), (mi, 113), (AT, c1, 40)])); g = rad(piste(t, [(DE, g0), (mi, 126), (AT, g1, 90)]))
        ch = (hy + b.L1 * math.sin(c) + b.L2 * math.sin(c - g), hz - b.L1 * math.cos(c) - b.L2 * math.cos(c - g))
    else: ch = cheville(b, y0, heel)
    buste = piste(t, [(0, 2), (.12, 2), (BA, 29), (DE, 3), (mi, 13), (AT, 10), (AT + .14, 25), (AM, 33), (AM + .06, 33), (DB, 2), (FI, 2)])
    dos = piste(t, [(0, 0), (BA, 2), (DE, -4), (mi, 16), (AT, 4), (AM, 2), (DB, 0), (FI, 0)])
    fl = piste(t, [(0, 4), (.12, 4), (BA - .04, -34), (DE, 78), (mi, 62), (AT, 44), (AM, 30), (DB, 4), (FI, 4)])
    co = piste(t, [(0, 90), (.12, 90), (BA - .04, 72), (DE, 96), (mi, 92), (AT, 88), (AM, 88), (DB, 90), (FI, 90)])
    ec = piste(t, [(0, 9), (BA, 13), (DE, 16), (mi, 24), (AT, 18), (AM, 14), (DB, 9), (FI, 9)])
    j, a = pied(b, x, *ch, heel, yaw, (hy, hz)), Arm(fl, ec, 0, co, curl=.75)
    return Pose(hips=(0, hy, hz), pitch=buste, spine=(dos, 0, 0), neck=(-(buste + dos) * .55, 0, 0), l=j, r=j, al=a, ar=a)

def clip(b): return Clip(fn=lambda b, u: pose(b, (u % 1) * FI), dur=FI, view=62)
