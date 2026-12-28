import math
from mathutils import Vector
from poses import *

def lisse(u): u = max(0, min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10)
def piste(t, cles):
    """Valeurs (tuples) interpolées avec départs et arrêts freinés. cles = [(instant, valeurs), ...]"""
    if t <= cles[0][0]: return cles[0][1]
    for (t0, a), (t1, c) in zip(cles, cles[1:]):
        if t <= t1: k = lisse((t - t0) / max(1e-6, t1 - t0)); return tuple(lerp(x, y, k) for x, y in zip(a, c))
    return cles[-1][1]

def au_sol(b, P, sens=1, **m):
    """Corps allongé (sens 1 = à plat ventre, -1 = sur le dos) : place les membres par leurs hauteurs réelles au-dessus du sol.
    al/ar = (direction du bras, direction de l'avant-bras, hauteur du coude, hauteur du poignet, pouce) ; directions dans le plan du sol :
    0 = vers les pieds, 90 = sur le côté, 180 = au-dessus de la tête ; pouce 0 = paume côté ventre, 90 = pouce côté dos.
    l/r = (écart, hauteur du genou, hauteur de la cheville, pointe du pied)."""
    if P.rest and 'l' in m and 'r' in m:                          # les jambes placées changent l'appui des cuisses : un premier passage
        if P.rest != ('ventre',): Q = au_sol(b, P.but(rest=('ventre',)), sens, l=m['l'], r=m['r']); P = P.but(l=Q.l, r=Q.r)
    R, p = b.solve([(P, 1)]); z = p['pelvis'] - R['pelvis'] @ (b.h['pelvis'] - b.hip0); P = P.but(rest=None, hips=(z.x, -z.y, z.z)); ch, pel = R['spine_03'].transposed(), R['pelvis'].transposed()
    tete = -sens; dorsal = Vector((0, 0, sens))                   # axe du corps vers la tête, en y Blender ; côté du dos
    for s in 'lr':
        sg = 1 if s == 'l' else -1
        if s in m:
            ab, zk, za, pt = m[s]; hj = p[f'thigh_{s}']; c = math.sin(math.radians(ab))
            def seg(z0, z1, L): h = max(-.9, min(.9, (z1 - z0) / L)); r = math.sqrt(1 - h * h); return Vector((sg * r * c, -tete * r * math.sqrt(1 - c * c), h))
            d1, d2 = pel @ seg(hj.z, zk, b.L1), pel @ seg(zk, za, b.L2)
            fl = math.degrees(math.atan2(-d1.y, -d1.z)); a1 = math.degrees(math.asin(max(-1, min(1, sg * d1.x)))); fl2 = math.degrees(math.atan2(-d2.y, -d2.z))
            setattr(P, s, Leg(fl, a1, 4, max(0, fl - fl2), pt))
        if 'a' + s in m:
            t1, t2, ze, zw, po = m['a' + s]
            def dirw(t, h): t = math.radians(t); r = math.sqrt(max(0, 1 - h * h)); return Vector((sg * r * math.sin(t), -tete * r * math.cos(t), h))
            def axe(t): t = math.radians(t); return Vector((sg * math.cos(t), tete * math.sin(t), 0))
            sj = p[f'upperarm_{s}'].copy(); Q = P
            for _ in range(4):                                     # l'épaule suit le bras : quelques passes suffisent
                h1 = max(-.95, min(.95, (ze - sj.z) / b.A1)); h2 = max(-.95, min(.95, (zw - ze) / b.A2)); d1, d2 = dirw(t1, h1), dirw(t2, h2)
                th = axe(t2) * math.cos(math.radians(po)) + dorsal * math.sin(math.radians(po)); th = (th - d2 * th.dot(d2)).normalized()
                e1, e2, et = ch @ d1, ch @ d2, ch @ th
                ab = math.asin(max(-1, min(1, sg * e1.x))); fl = math.atan2(-e1.y, -e1.z); q0 = Rx(-math.degrees(fl)) @ Ry(-sg * math.degrees(ab)); lo = q0.transposed() @ e2
                tu = math.degrees(math.atan2(sg * lo.x, -lo.y)); el = math.degrees(e1.angle(e2)); q = q0 @ Rz(sg * tu); q2 = q @ Rx(-el)
                pr = math.degrees(math.atan2(et.dot(q @ Vector((-sg, 0, 0))), et.dot(q2 @ Vector((0, -1, 0)))))
                wr = math.degrees(math.asin(min(0, h2))) * math.cos(math.radians(po)); A = Arm(math.degrees(fl) % 360, math.degrees(ab), tu, el, pr, wr, 0); Q = P.but(**{'a' + s: A}); sj = b.solve([(Q, 1)])[1][f'upperarm_{s}']
            P = Q
    return P

def clip(b):
    D = 3.6; k = b.u
    base = ventre(b, spine=(-5, 0, 0), neck=(-2, 0, 0), rest=('ventre', 'cuisses')); h = b.solve([(base, 1)])[1]['upperarm_l'].z; sn = lambda a: math.sin(math.radians(a))
    e = h + b.A1 * sn(1); bs, bh = (166, 174, .066 * k, .042, 15), (166, 174, e, e + b.A2 * sn(4), 30)
    js, jh = (5, b.kneez + .012, .044 * k, 74), (5, .120 * k, .165 * k, 60)
    mix = lambda a, c, w: tuple(lerp(x, y, w) for x, y in zip(a, c))
    def pose(b, u):
        f = lambda x: lisse(1.18 * math.sin(math.pi * x)) if 0 <= x <= 1 else 0          # monte, marque le haut, redescend sans à-coup
        w = f((u % 1) * 2); z = f((u % 1) * 2 - 1); d = w - z                                # w : bras droit et jambe gauche ; z : l'inverse
        P = base.but(spine=(-5 - 2 * (w + z), 0, -3 * d), neck=(-2 + 1.6 * (w + z), 0, 3 * d))
        return au_sol(b, P, ar=mix(bs, bh, w), l=mix(js, jh, w), al=mix(bs, bh, z), r=mix(js, jh, z))
    return Clip(fn=pose, dur=D, view=62, elev=20, props=[Prop('tapis', at=(0, .02, 0), size=(.80, 2.1 * k, .012))])
