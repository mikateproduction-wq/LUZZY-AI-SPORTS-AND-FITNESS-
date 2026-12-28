"""Guerrier II : pieds très écartés, pied avant ouvert à 90°, genou avant plié au-dessus de la cheville, bras à l'horizontale, regard au-dessus de la main avant ; puis l'autre côté."""
from poses import *

T = 6.4                                                             # durée d'un côté
def piste(t, *pts):
    """Valeur à l'instant t entre des points (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: u = max(0, (t - a) / (c - a)); return lerp(x, y, u * u * u * (u * (u * 6 - 15) + 10))
    return pts[-1][1]
def bosse(t, a, c): return math.sin(math.pi * (t - a) / (c - a)) ** 2 if a < t < c else 0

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

def clip(b):
    e, OUV = math.radians(10), 18                                   # cuisse avant à 10° de l'horizontale ; ouverture du bassin vers la jambe avant
    L = b.leg * .997; c, s = math.cos(math.radians(OUV)) * b.hipw, math.sin(math.radians(OUV)) * b.hipw
    zf = b.ankle + b.L2 + b.L1 * math.sin(e); av = b.L1 * math.cos(e); ar = math.sqrt(L * L - (zf - b.ankle) ** 2 - s * s)
    D = (av + ar + 2 * c) / 2; xf = D - av - c                      # demi-écart des chevilles ; décalage du bassin quand le tibia avant est vertical
    def bassin(k):                                                  # la jambe arrière reste tendue : la hanche tourne autour de la cheville arrière
        x, o = xf * k, math.radians(OUV * k); d = D + x - b.hipw * math.cos(o); return x, b.ankle + math.sqrt(L * L - d * d - (b.hipw * math.sin(o)) ** 2)
    taille = Hand((b.hipw + .055 * b.u, .035, .115 * b.u), 'hanches', dir=(-.25, .85, -.45), normal=(-1, -.25, 0), elbow=(1, -.45, -.1), curl=.12); T_ = Arm(0, 90, 0, 3, curl=0)      # mains sur les hanches ; bras à l'horizontale, paumes vers le sol
    def cote(t):                                                    # pied gauche devant
        av_ = piste(t, (.10, 0), (.85, 1), (5.65, 1), (6.35, 0)); re = piste(t, (.60, 0), (1.05, 1), (5.45, 1), (5.85, 0))
        k = piste(t, (.95, 0), (2.30, 1), (4.55, 1), (5.75, 0)); m = piste(t, (1.35, 0), (2.55, 1), (4.60, 1), (5.85, 0)); g = piste(t, (2.05, 0), (2.80, 1), (4.35, 1), (5.05, 0))
        r = max(bosse(t, .10, .85), bosse(t, 5.65, 6.35)); x, z = bassin(k); w = 1.0 * math.sin(2 * math.pi * (t - 2.6) / 1.95) * piste(t, (2.4, 0), (2.9, 1), (4.2, 1), (4.6, 0))
        yl = lerp(8, 90, av_)
        P = Pose(hips=(x, .004, z), yaw=OUV * k, spine=(-w - 2 * k, 0, (4 - OUV) * k), neck=(w * .7 + 2 * k, 0, 72 * g),
                    l=Plant(D, 0, .105 * b.foot * r, yaw=yl, heel=-6 * r, knee=(math.sin(rad(yl)), math.cos(rad(yl)), 0)), r=Plant(D, 0, yaw=lerp(8, -8, re), knee=(math.sin(rad(lerp(8, -8, re))), 1, 0)))
        P.al, P.ar = melange(b, P, 'l', taille, T_, m), melange(b, P, 'r', taille, T_, m); return P
    def f(b, u):
        t = (u % 1) * 2 * T; return cote(t) if t < T else cote(t - T).mirror()
    return Clip(fn=f, dur=2 * T, view=8, elev=8, props=[Prop('tapis', at=(0, .05, 0), size=(.75, 2 * D + .55, .012), yaw=90)])
