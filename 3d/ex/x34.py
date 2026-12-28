"""Burpee au tempo 3-1-X-1 : descente de 3 s, planche tenue 1 s, bas de pompe tenu 1 s, puis poussée et saut à effort maximal."""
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

def melange(b, P, s, G0, G1, k):
    """Bras s de la pose P entre deux intentions G0 et G1 (k de 0 à 1) : la main tourne autour de l'épaule au lieu de couper tout droit."""
    if k <= 0 or k >= 1: return G1 if k >= 1 else G0
    sg = 1 if s == 'l' else -1; tri = lambda v: (sg * v.x, -v.y, v.z); q = []; lim = .011; long = .985 * b.arm; bout = lambda R, p: min((p[n] + R[n] @ (b.t[n] - b.h[n])).z for n in (f'{f}_03_{s}' for f in FINGERS + ('thumb',))); f0 = (b.h[f'middle_01_{s}'] - b.h[f'hand_{s}']).normalized()
    for g in (G0, G1):
        R, p = b.solve([(P.but(**{'a' + s: g}), 1)]); lim = min(lim, bout(R, p)) if isinstance(g, Palm) else lim; e = p[f'upperarm_{s}']; d = p[f'hand_{s}'] - e; q.append((e, d, R[f'lowerarm_{s}'].transposed() @ R[f'hand_{s}'], d.normalized().cross(R[f'upperarm_{s}'] @ b.n0e[s])))
    (e0, d0, h0, p0), (e1, d1, h1, p1) = q; tour = Quaternion().slerp(d0.rotation_difference(d1), k)
    w = e0.lerp(e1, k) + tour @ d0.normalized() * min(long, lerp(d0.length, d1.length, k)); po = tri(R['spine_03'].transposed() @ p0.lerp(p1, k))
    R, p = b.solve([(P.but(**{'a' + s: Hand(tri(w), 'monde', elbow=po)}), 1)]); h = R[f'lowerarm_{s}'] @ h0.to_quaternion().slerp(h1.to_quaternion(), k).to_matrix(); fd, nm = h @ f0, h @ b.m0[s]      # le poignet passe d'un pli à l'autre, sans se casser
    H = Hand(tri(w + fd * b.palm + nm * .022), 'monde', dir=tri(fd), normal=tri(nm), elbow=po, curl=max(0, lerp(G0.curl, G1.curl, k / .55) if isinstance(G1, Palm) else lerp(G0.curl, G1.curl, (k - .45) / .55) if isinstance(G0, Palm) else lerp(G0.curl, G1.curl, k)))      # doigts ouverts près du sol
    if w.z < .35:                                            # la main se présente au-dessus du sol : aucun doigt ne le traverse
        H.pos = (H.pos[0], H.pos[1], H.pos[2] + max(0, lim - bout(*b.solve([(P.but(**{'a' + s: H}), 1)]))))
    return H

def pompe(b, mains, coudes, flex, creux, talon=72, bord=-9, nuque=-6):
    """Corps rigide qui pivote sur les orteils fixes, mains à y = 0. coudes = angle bras-buste en bas, flex = pli du coude en haut,
    creux = distance poitrine-sol en bas. Renvoie une fonction : 0 = en haut, 1 = en bas."""
    ft = Rx(talon) @ (b.h['ball_l'] - b.h['foot_l']); cy, cz = ft.y, b.ballz - ft.z; L = b.leg - .0008       # cheville par rapport aux orteils
    def pose(a, y, o=coudes):
        c, s = math.cos(rad(a)), math.sin(rad(a)); m = Palm(mains, 0, elbow=(math.sin(rad(o)), -.3, -math.cos(rad(o)))); j = Toes(b.hipw, y, heel=talon)
        return Pose(hips=(0, y + cy + L * c, cz + L * s), pitch=84 - a, spine=(8, 0, 0), neck=(nuque - 2, 0, 0), l=j, r=j, al=m, ar=m)
    def bas_pied(a): return -cy - (L + b.shh) * math.cos(rad(a)) - b.shy * math.sin(rad(a))
    def pli(a):
        R, p = b.solve([(pose(a, bas_pied(a)), 1)]); return math.degrees((p['lowerarm_l'] - p['upperarm_l']).angle(p['hand_l'] - p['lowerarm_l'])) if b.err['bras_l'] < 1e-4 else -1
    lo, hi = 2, 60
    for _ in range(18): a = (lo + hi) / 2; lo, hi = (a, hi) if pli(a) > flex else (lo, a)
    haut = lo; y = bas_pied(haut); tronc = np.isin(b.domb, [b.gi[g] for g in ('spine_01', 'spine_02', 'spine_03')])
    def vide(a): v = b.skin(*b.solve([(pose(a, y), 1)]), tronc); return v[-v[:, 1] > bord][:, 2].min()
    lo, hi = -8, haut
    for _ in range(14): a = (lo + hi) / 2; lo, hi = (a, hi) if vide(a) < creux else (lo, a)
    bas = hi
    def ouvert(o):
        R, p = b.solve([(pose(bas, y, o), 1)]); d = R['spine_03'].transposed() @ (p['lowerarm_l'] - p['upperarm_l']); return math.degrees(math.atan2(d.x, -d.z))
    lo, hi = 0, 110
    for _ in range(14): o = (lo + hi) / 2; lo, hi = (o, hi) if ouvert(o) < coudes else (lo, o)
    return lambda k: pose(lerp(haut, bas, k), y, lo)

def burpee(b, T, approche):
    """T = instants : main au sol, départ arrière, planche, début de pompe, bas, début de poussée, haut, départ avant, pieds revenus, détente, décollage, atterrissage, amorti, debout, fin.
    approche = durée pendant laquelle les mains vont chercher le sol."""
    MS, RA, PL, PD, PB, PP, PH, RV, PR, EX, DE, AT, AM, DB, FIN = T; u = b.u; xs, yaw = b.hipw * 1.6, 25; mx = b.shw * 1.1
    f = pompe(b, mx, 45, 10, .075); mid = lambda P: (b.solve([(P, 1)]), b.F['poitrine'][1])[1]
    def epaules(pitch, dos): m = mid(Pose(hips=(0, 0, 0), pitch=pitch, spine=(dos, 0, 0))); return -m.y, m.z       # milieu des épaules par rapport au bassin
    # accroupi, mains au sol : bassin un peu derrière les pieds, bras presque tendus, dos long
    SP, SD, SN = 82, 22, -34; oy, oz = epaules(SP, SD); hy = -.085 * u; ym = hy + oy + .08 * u; eS = [hy + oy, b.wristz + math.sqrt((.97 * b.arm) ** 2 - (.08 * u) ** 2 - (mx - b.shw) ** 2)]
    F = lambda k: (lambda P: (setattr(P, 'hips', (0, P.hips[1] + ym, P.hips[2])), [setattr(m, 'y', m.y + ym) for m in (P.al, P.l)], P)[2])(f(k))
    haut = F(0); m = mid(haut); eP = [-m.y, m.z]; yo = haut.l.y; coude = haut.al.elbow; sol = lambda: Palm(mx, ym, elbow=coude)
    def bassin(e, pitch, dos): o = epaules(pitch, dos); return e[0] - o[0], e[1] - o[1]
    for _ in range(5):                                       # coudes presque tendus (97 % de l'allonge)
        R, p = b.solve([(Pose(hips=(0, *bassin(eS, SP, SD)), pitch=SP, spine=(SD, 0, 0), al=sol(), ar=sol()), 1)]); eS[1] += .97 * b.arm - math.dist(p['upperarm_l'], (mx, -ym, b.wristz))
    hS = bassin(eS, SP, SD)
    def talon(h, ball=b.foot):
        """Talon levé juste assez pour que la cheville ne dépasse pas 33° de flexion et que la jambe atteigne le sol."""
        lo, hi = 0, 80
        def trop(t):
            ay, az = cheville(b, ball - b.foot, t); d = math.hypot(ay - h[0], az - h[1]); d = min(d, b.leg - 1e-4)
            pen = math.degrees(math.acos(max(-1, min(1, (b.L2 ** 2 + d * d - b.L1 ** 2) / (2 * b.L2 * d)))) + math.atan2(h[0] - ay, h[1] - az)); return pen - t > 33
        if not trop(0): return 0
        for _ in range(20): x = (lo + hi) / 2; lo, hi = (x, hi) if trop(x) else (lo, x)
        return hi
    tS = talon(hS); z0 = cheville(b, 0, 46)[1] + math.sqrt((.988 * b.leg) ** 2 - (.05 * u - cheville(b, 0, 46)[0]) ** 2); z1 = cheville(b, 0, 24)[1] + math.sqrt((.965 * b.leg) ** 2 - (.01 - cheville(b, 0, 24)[0]) ** 2)
    V = AT - DE; v0 = (z1 - z0) / V + G * V / 2; v1 = v0 - G * V; hd = b.hip_h(4) - .012; zA = b.stand * .77
    mi = MS * .52; ap = (DE + AT) / 2; me = EX + (DE - EX) * .5
    HY = [(0, .012), (mi, -.19 * u), (MS, hS[0]), (EX, hS[0]), (me, -.10 * u), (DE, .05 * u), (ap, .045 * u), (AT, .01), (AM, -.13 * u), (DB, .012), (FIN, .012)]
    HZ = [(0, hd), (mi, lerp(hd, hS[1], .46)), (MS, hS[1]), (EX, hS[1]), (DE, z0, v0), (AT, z1, v1), (AM, zA), (DB, hd), (FIN, hd)]
    PI = [(0, 0), (mi, 50), (MS, SP), (EX, SP), (me, 40), (DE, 4), (ap, -2), (AT, 8), (AM, 34), (DB, 0), (FIN, 0)]
    DO = [(0, 0), (mi, 2), (MS, SD), (EX, SD), (DE, -4), (ap, -8), (AT, 0), (AM, -3), (DB, 0), (FIN, 0)]
    NU = [(0, 0), (mi, -18), (MS, SN), (EX, SN), (DE, -8), (ap, -6), (AT, -4), (AM, -16), (DB, 0), (FIN, 0)]
    BR = [(0, 0), (mi, 16), (MS, 3), (EX, 3), (me, 40), (DE, 140), (ap, 170), (AT, 140), (AM, 58), (DB, 0), (FIN, 0)]              # angle du bras avec la verticale, dans le monde
    CO = [(0, 12), (mi, 14), (MS, 14), (EX, 14), (me, 46), (DE, 26), (ap, 6), (AT, 12), (AM, 34), (DB, 12), (FIN, 12)]
    def debout_(t):
        h = (piste(t, HY), piste(t, HZ)); pi, do = piste(t, PI), piste(t, DO); fl = piste(t, BR) + pi + .85 * do
        a = Arm(fl, lerp(7, 9, min(1, max(0, fl / 90))), 0, piste(t, CO), curl=.12)
        if DE < t < AT:
            hl = piste(t, [(DE, 46), (ap, 34), (AT, 24)]); y0, a0 = cheville(b, 0, 46); y1, a1 = cheville(b, 0, 24)
            ay = piste(t, [(DE, y0), (AT, y1)]); az = h[1] + piste(t, [(DE, a0 - z0, 0), (AT, a1 - z1, 0)])
        else:
            hl = max(talon(h), piste(t, [(0, 0), (EX + (DE - EX) * .35, 0), (DE, 46)]) if t <= DE else piste(t, [(AT, 24), (AT + .10, 0)])); ay, az = cheville(b, 0, hl)
        P = Pose(hips=(0, *h), pitch=pi, spine=(do, 0, 0), neck=(piste(t, NU), 0, 0), l=pied(b, xs, ay, az, hl, yaw, h)); P.r = P.l; P.al = P.ar = a
        k = piste(t, [(MS - approche, 0), (MS, 1)]) if t < EX else piste(t, [(EX, 1), (EX + .31, 0)])
        if k > 0: P.al, P.ar = melange(b, P, 'l', a, sol(), k), melange(b, P, 'r', a, sol(), k)
        return P
    def bond(v, retour):
        """v : 0 = accroupi, 1 = planche. Les mains portent le poids, les deux pieds passent en l'air ensemble."""
        w = v * v * (3 - 2 * v); bo = math.sin(math.pi * v) ** 2; pi, do = lerp(SP, haut.pitch, w) + (3 if retour else 0) * bo, lerp(SD, 8, w) + (0 if retour else 4) * bo
        e = [lerp(x, y, w) for x, y in zip(eS, eP)]; h = bassin((e[0], e[1] - .012 * u * bo), pi, do); ball = lerp(b.foot, yo, v * v * (3 - 2 * v)); hl = piste(v, [(0, tS), (.20, 52), (.50, 78), (1, 72)])
        ay, az = cheville(b, ball - b.foot, hl, (.115 if retour else .095) * u * math.sin(math.pi * v)); j = pied(b, lerp(xs, b.hipw, w), ay, az, hl, yaw * (1 - w), h)
        return Pose(hips=(0, *h), pitch=pi, spine=(do, 0, 0), neck=(lerp(SN, haut.neck[0], w), 0, 0), l=j, r=j, al=sol(), ar=sol())
    def pose(b, x):
        t = (x % 1) * FIN; s5 = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
        if t <= RA or t >= PR: return debout_(t)
        if t < PL: return bond((t - RA) / (PL - RA), False)
        if t > RV: return bond(1 - (t - RV) / (PR - RV), True)
        am = .10 * math.sin(math.pi * min(1, (t - PL) / .26)) ** 2                                        # réception : les coudes amortissent un peu, le corps reste droit
        return F(min(1, am + s5((t - PD) / (PB - PD)) - s5((t - PP) / (PH - PP))))
    return Clip(fn=pose, dur=FIN, view=62)

def clip(b):
    #            3 s de descente ; planche tenue 1 s ; pompe 1 s, bas tenu 1 s ; poussée, retour et saut maximal ; 1 s debout
    return burpee(b, (3.10, 3.20, 3.60, 4.65, 5.65, 6.65, 7.15, 7.25, 7.65, 7.70, 8.12, 8.65, 8.97, 9.60, 10.5), 1.9)
