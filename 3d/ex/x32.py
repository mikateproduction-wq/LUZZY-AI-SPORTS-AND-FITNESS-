"""Guerrier I vers guerrier III : le poids passe sur le pied avant, la jambe arrière s'allonge derrière pendant que le buste bascule à l'horizontale, tenue, retour en guerrier I ; puis l'autre jambe."""
from poses import *

T = 7.5                                                             # durée d'un côté
s5 = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur à l'instant t entre des points (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, s5((t - a) / (c - a)))
    return pts[-1][1]

def cdm(b, P):
    """Centre de masse approché (gauche, avant)."""
    R, p = b.solve([(P, 1)]); m = lambda x, y, k: p[x].lerp(p[y], k); h = (p['thigh_l'] + p['thigh_r']) / 2; e = (p['upperarm_l'] + p['upperarm_r']) / 2; S = [(.081, p['head'] + R['head'] @ V((0, 0, .08))), (.497, h.lerp(e, .5))]
    for s in 'lr': S += [(.028, m(f'upperarm_{s}', f'lowerarm_{s}', .44)), (.022, m(f'lowerarm_{s}', f'hand_{s}', .68)), (.100, m(f'thigh_{s}', f'calf_{s}', .43)), (.0465, m(f'calf_{s}', f'foot_{s}', .43)), (.0145, m(f'foot_{s}', f'ball_{s}', .5))]
    M = sum(w for w, _ in S); c = sum((q * (w / M) for w, q in S), V((0, 0, 0))); return c.x, -c.y

def angles(b, P, s):
    """La jambe s de la pose P, décrite en angles libres (flex, abd, rot, genou, pied) : la même position."""
    R, p = b.solve([(P, 1)]); sg = 1 if s == 'l' else -1; pel = R['pelvis'].transposed(); d1, d2 = pel @ (p[f'calf_{s}'] - p[f'thigh_{s}']).normalized(), pel @ (p[f'foot_{s}'] - p[f'calf_{s}']).normalized(); n = d1.cross(d2).normalized()
    if (R[f'thigh_{s}'] @ V((1, 0, 0))).dot(R['pelvis'] @ n) < 0: n = -n
    fl, ab = math.degrees(math.atan2(-d1.y, -d1.z)), math.degrees(math.asin(max(-1, min(1, sg * d1.x)))); lo = (Rx(-fl) @ Ry(-sg * ab)).transposed() @ n; ro = sg * math.degrees(math.atan2(lo.y, lo.x))
    kn = math.degrees(d1.angle(d2)); q2 = Rx(-fl) @ Ry(-sg * ab) @ Rz(sg * ro) @ Rx(kn); f = q2.transposed() @ pel @ R[f'foot_{s}'] @ Rz(sg * b.yaw0[s]); return fl, ab, ro, kn, math.degrees(math.atan2(f[2][1], f[1][1]))

def avant_pied(b, bx, by, yaw, heel, hanche, z=0):
    """Pied décrit par l'appui de l'avant du pied (bx, by), qui ne glisse pas quand le talon se lève ou que le pied pivote. hanche = (dehors, avant, haut). Renvoie le pied et la distance hanche-cheville."""
    c, s, d = math.cos(rad(heel)), math.sin(rad(heel)), b.ankle - b.ballz; r = b.foot * c - d * s; sy, cy = math.sin(rad(yaw)), math.cos(rad(yaw))
    a = (bx - r * sy, by - r * cy, z + b.ballz + b.foot * s + d * c); dy, dz = a[1] - hanche[1], a[2] - hanche[2]; L = math.hypot(dy, dz)
    return Plant(bx - b.foot * sy, by - b.foot * cy, z, yaw=yaw, heel=heel, knee=(math.sin(rad(yaw * .6)) * L, -dz, dy)), math.dist(a, hanche)

def cles(cote, T, trous=(), vites=()):
    """Images clés serrées des deux côtés (30 par seconde, 200 dans les passages « vites »). Dans un « trou » le moteur relie lui-même le pied posé et la jambe libre : les orteils se déroulent."""
    n = round(T * 30); g = {round(T * i / n, 5) for i in range(n + 1)}
    for a, c in vites: m = round((c - a) * 200); g |= {round(a + (c - a) * i / m, 5) for i in range(m + 1)}
    for a, c in trous: g = {t for t in g if t <= a - .004 or t >= c + .004} | {round(a, 5), round(c, 5)}
    un = [(t, cote(t)) for t in sorted(g)]; return [K(t, p, 'lin') for t, p in un] + [K(T + t, p.mirror(), 'lin') for t, p in un[1:]]

def clip(b):
    u, w = b.u, b.hipw * .80; axe = lambda k: Plant(w, 0, yaw=4, knee=(lerp(.07, -.12, k), 1, 0)); D = axe(0); Lt = b.leg * .9945; YAW = 40
    # guerrier I : genou avant au-dessus de la cheville, jambe arrière tendue, talon au sol
    ti, cu = rad(3), rad(24); y1, z1 = b.L2 * math.sin(ti) - b.L1 * math.cos(cu), b.ankle + b.L2 * math.cos(ti) + b.L1 * math.sin(cu); ya = y1 - math.sqrt(Lt ** 2 - (z1 - b.ankle) ** 2)
    BX, BY = w + .02 * u + b.foot * math.sin(rad(YAW)), ya + b.foot * math.cos(rad(YAW))
    def arriere(h):
        """Jambe arrière tendue, avant du pied fixe : le talon se lève et le pied s'aligne juste autant que l'avance du bassin le demande."""
        g = lambda q: avant_pied(b, BX, BY, lerp(YAW, 4, s5(q / 48)), q, h)
        if g(0)[1] <= Lt: return g(0)[0], 0
        lo, hi = 0, 88
        for _ in range(20): m = (lo + hi) / 2; lo, hi = (lo, m) if g(m)[1] <= Lt else (m, hi)
        return g(hi)[0], hi
    def bras(k): return Arm(lerp(174, 176, k), 6, 0, 5, curl=0)
    # guerrier III : équilibre calculé, centre de masse au-dessus du milieu du pied d'appui
    x3, y3, FIN = -w, -.15 * u, (-5, 1, 3, 3, 20)
    def trois(x, y): d = b.hip_h(9) - b.ankle; q = x - b.hipw + w; return Pose(hips=(x, y, b.ankle + math.sqrt(d * d - y * y - q * q) - .002), pitch=83, spine=(-1, 0, 0), neck=(-14, 0, 0), l=Leg(*FIN), r=axe(1), al=bras(1), ar=bras(1))
    for _ in range(6): c = cdm(b, trois(x3, y3)); x3 += -w - .004 - c[0]; y3 += .050 * u - c[1]
    P3 = trois(x3, y3); z3 = P3.hips[2]
    def corps(k, l=None):
        """k : 0 = guerrier I, 1 = guerrier III. Le buste s'incline un peu avant que la jambe quitte le sol."""
        s = s5(k); h = (x3 * s5(k / .75), lerp(y1, y3, s5(k / .92)), lerp(z1, z3, s5((k - .05) / .95)))
        return Pose(hips=h, pitch=lerp(9, 83, s5(k / .97)), spine=(lerp(-11, -1, s), 0, 0), neck=(lerp(2, -14, s), 0, 0), l=l, r=axe(s5(k / .75)), al=bras(s), ar=bras(s))
    hg = lambda P: (P.hips[0] + b.hipw, P.hips[1], P.hips[2])
    def appui(k): P = corps(k); P.l, t = arriere(hg(P)); return P, t
    k0 = next(i / 200 for i in range(200) if appui(i / 200)[1] > 56); a0, a1 = angles(b, appui(k0 - .01)[0], 'l'), angles(b, appui(k0)[0], 'l')
    def monte(k):
        if k <= k0: return appui(k)[0]
        v = (k - k0) / (1 - k0); e = (lambda v: v * v * (3 - 2 * v))(v); q = [lerp(p, f, e) + v * (1 - v) ** 2 * (p - o) / .01 * (1 - k0) for o, p, f in zip(a0, a1, FIN)]; o = 6.75 * v * (1 - v) ** 2; q[3] += 24 * o; q[4] -= 18 * o; return corps(k, Leg(*q))      # vitesse conservée au décollage
    # changement de jambe : le pied arrière rejoint le pied avant, puis l'autre recule
    zs = b.hip_h(5) - .004
    def rejoint(v):
        """v : 0 = guerrier I (droite devant), 1 = debout, pieds côte à côte."""
        m = piste(v, (0, 0), (1, 1)); h = (-.35 * w * math.sin(math.pi * v) ** 2, lerp(y1, .008, m), lerp(z1, zs, piste(v, (.10, 0), (1, 1)))); hl = (h[0] + b.hipw, h[1], h[2]); V0 = .30
        if v <= V0: L = arriere(hl)[0]
        else:
            t0 = arriere(((lambda q: (-.35 * w * math.sin(math.pi * V0) ** 2 + b.hipw, lerp(y1, .008, q), lerp(z1, zs, piste(V0, (.10, 0), (1, 1)))))(piste(V0, (0, 0), (1, 1)))))[1]; q = (v - V0) / (.97 - V0); p = .5 * s5(q) + .5 * q * q * (3 - 2 * q)
            yw = lerp(lerp(YAW, 4, s5(t0 / 48)), 4, p); he = piste(q, (0, t0), (.30, max(t0, 52)), (1, 0)); L = next(o for o in (avant_pied(b, lerp(BX, w + b.foot * math.sin(rad(4)), p), lerp(BY, b.foot * math.cos(rad(4)), p), yw, he + i, hl, .05 * u * math.sin(math.pi * min(1, max(0, q))) ** 1.4) for i in range(60)) if o[1] <= b.leg * .9985)[0]
        g = piste(v, (.02, 0), (.98, 1)); a = Arm(lerp(174, 74, g), 6, 0, lerp(5, 104, g), curl=.12 * g)
        return Pose(hips=h, pitch=lerp(9, 1, m) + 7 * math.sin(math.pi * v) ** 2, spine=(lerp(-11, -2, m), 0, 0), neck=(lerp(2, 1, m), 0, 0), l=L, r=D, al=a, ar=a)
    def cote(t):                                                     # jambe droite devant
        if t < 1.95: return monte(min(1, max(0, (t - .20) / 1.70)))
        if t < 4.10: P = monte(1); s = .9 * math.sin(2 * math.pi * (t - 1.95) / 1.075) * s5((t - 1.95) / .3) * s5((4.10 - t) / .3); return P.but(spine=(P.spine[0] - s, 0, 0), neck=(P.neck[0] + .6 * s, 0, 0))
        if t < 5.80: return monte(min(1, max(0, (5.65 - t) / 1.55)))
        v = (t - 5.70) / .90; return rejoint(v) if v <= 1 else rejoint(max(0, 2 - v)).mirror()
    ta, tr = .197 + 1.70 * k0, 5.653 - 1.55 * k0
    return Clip(cles(cote, T, trous=[(ta, ta + .18), (tr - .18, tr)], vites=[(5.70, T)]), view=-76, elev=7)
