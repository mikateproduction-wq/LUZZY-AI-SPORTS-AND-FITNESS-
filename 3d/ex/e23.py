import math
from poses import *

D = 9.6                                                     # garde, jab-cross, esquives, crochets, pivot, jab-cross, pivot retour

def courbe(P, t):
    """Courbe lisse et périodique (période D) qui passe par les points (temps, valeur) sans jamais les dépasser."""
    P = sorted((x % D, y) for x, y in P)
    if len(P) == 1: return P[0][1]
    P = [(x - D, y) for x, y in P[-2:]] + P + [(x + D, y) for x, y in P[:2]]; t %= D
    i = max(j for j in range(1, len(P) - 2) if P[j][0] <= t); pente = lambda j: (P[j + 1][1] - P[j][1]) / (P[j + 1][0] - P[j][0])
    def m(j): a, c = pente(j - 1), pente(j); return 2 * a * c / (a + c) if a * c > 0 else 0
    d = P[i + 1][0] - P[i][0]; s = (t - P[i][0]) / d
    return (1 + 2 * s) * (1 - s) ** 2 * P[i][1] + s * (1 - s) ** 2 * d * m(i) + s * s * (3 - 2 * s) * P[i + 1][1] + s * s * (s - 1) * d * m(i + 1)

def coup(t, *temps):
    """0 en garde, 1 au bout du coup : départ sec, bref contact, retour immédiat en garde. temps = (départ, contact, retour)."""
    P = [(0, 0)]
    for a, c, r in temps: P += [(a, 0), (c, 1), (c + .05, 1), (r, 0)]
    return courbe(P, t)

# --- chronologie (secondes)
JAB = ((.55, .78, 1.08), (6.45, 6.68, 6.98)); CROSS = ((.93, 1.17, 1.50), (6.83, 7.07, 7.40))
ESQ_D, ESQ_G = (1.62, 1.98, 2.36), (2.36, 2.72, 3.02)       # esquive vers sa droite, puis vers sa gauche
CRO_G, CRO_D = (2.94, 3.24, 3.64), (3.42, 3.78, 4.20)       # crochet gauche, crochet droit
PIV, RET = (4.95, 5.75), (7.95, 8.75)                       # pivot sur l'avant-pied gauche, puis retour
PSI = -50                                                   # angle du pivot (vers sa droite)

def etat(b, t):
    """Pose du corps sans les bras."""
    u = b.u; j, c = coup(t, *JAB), coup(t, *CROSS); ed, eg = coup(t, ESQ_D), coup(t, ESQ_G); hg, hd = coup(t, CRO_G), coup(t, CRO_D)
    arme = courbe([(0, 0), (2.60, 0), (2.93, 1), (3.24, 0)], t)                                                        # chargement avant le crochet gauche
    # petit rebond sur l'avant des pieds, plus discret pendant les coups et les esquives
    calme = max(j, c, ed, eg, hg, hd); r = (.5 - .5 * math.cos(2 * math.pi * 20 * t / D)) * (1 - .7 * calme)
    psi = courbe([(0, 0), (PIV[0], 0), (PIV[1], PSI), (RET[0], PSI), (RET[1], 0)], t)
    # déplacements : le pied avant avance avec le jab, le pied arrière suit ; retour après les crochets
    av = .11 * u
    lg = [(0, 0), (.50, 0), (.78, av), (4.52, av), (4.80, 0)]; lr = [(0, 0), (.80, 0), (1.06, av), (4.22, av), (4.50, 0)]
    yl, yr = courbe(lg, t), courbe(lr, t); pas = lambda a, z, h: h * math.sin(math.pi * (t - a) / (z - a)) ** 2 if a < t < z else 0
    zl = pas(.50, .78, .035) + pas(4.52, 4.80, .035); zr = pas(.80, 1.06, .03) + pas(4.22, 4.50, .03)
    # pivot : le pied arrière décrit l'arc en trois petits pas
    for a, z in (PIV, RET):
        n = 2; q = (z - a) / n
        for i in range(n): zr += pas(a + i * q, a + (i + 1) * q, .035)
    # pieds dans le repère de la garde (gauche, avant) ; tout tourne autour de l'avant du pied gauche
    lx, ly = .135 * u, .22 * u + yl; rx, ry = -.150 * u, -.24 * u + yr
    lyaw = -18 - 34 * hg + 8 * eg; ryaw = 48 - 40 * c - 34 * hd + 6 * ed; lh = 5 + 9 * r + 26 * hg + 5 * ed; rh = 16 + 10 * r + 16 * c + 16 * hd + 6 * eg
    hx = -.030 * u + .060 * u * (c * .7 + hd * .5) - .048 * u * ed + .055 * u * eg - .02 * u * hg + .03 * u * arme; hy = -.035 * u + (yl + yr) / 2 + u * (.035 * j + .060 * c + .035 * hd + .015 * hg)
    hz = b.hip_h(40, 6) + .020 * u * (r - .5) - u * (.012 * j + .020 * c + .062 * ed + .062 * eg + .030 * arme * (1 - eg) + .022 * hg + .022 * hd)
    byaw = -34 - 8 * j + 42 * c - 6 * ed + 14 * eg - 16 * hg + 34 * hd + 8 * arme * (1 - hg)                               # bassin (+ = vers sa gauche)
    tw = -4 - 8 * j + 20 * c - 10 * ed + 10 * eg - 18 * hg + 18 * hd + 6 * arme * (1 - hg)                                  # torsion du buste
    lat = -11 * ed + 11 * eg; pen = 7 + 3 * c + 7 * (ed + eg)
    piv = V((lx, ly, 0)); fa, sa = math.cos(rad(psi)), math.sin(rad(psi)); av0 = piv.y + b.foot * .8
    def tourne(x, y): x, y = x - piv.x, y - av0; return x * fa + y * sa + piv.x, -x * sa + y * fa + av0
    hx, hy = tourne(hx, hy); lx, ly = tourne(lx, ly); rx, ry = tourne(rx, ry)
    L = Plant(lx, ly, z=zl, yaw=lyaw + psi, heel=lh); R = Plant(-rx, ry, z=zr, yaw=ryaw - psi, heel=rh)
    tete = -(byaw + tw)                                                                                              # le regard reste sur l'adversaire
    P = Pose(hips=(hx, hy, hz), pitch=pen, yaw=byaw + psi, spine=(9, lat, tw), neck=(6, -lat * .55, tete), l=L, r=R)
    return P, psi, j, c, hg, hd

def pose(b, u):
    t = u * D; P, psi, j, c, hg, hd = etat(b, t); b.solve([(P, 1)]); Q, o = b.F['poitrine']; Qt = Q.transposed(); H, th = b.F['tete']; ui = b.u
    face = Rz(psi) @ V((0, -1, 0)); g = Rz(psi) @ V((1, 0, 0)); haut = V((0, 0, 1)); menton = th + H @ V((0, -.10, -.015)) * ui
    def bras(s):
        sg = 1 if s == 'l' else -1; loc = lambda v: (v.x * sg, -v.y, v.z); dedans = -g * sg; w1, w2 = (j, hg) if s == 'l' else (c, hd)
        main = lambda p, d, n, e: Hand(loc(Qt @ (p - o)), 'poitrine', dir=loc(Qt @ d.normalized()), normal=loc(Qt @ n.normalized()), elbow=tuple(e), curl=1)
        # garde : poings au niveau du menton, coudes serrés devant les côtes
        p = menton - dedans * (.100 * ui) + face * ((.19 if s == 'l' else .115) * ui) + haut * ((-.040 if s == 'l' else -.025) * ui)
        d = (face * .45 + dedans * .10 + haut).normalized(); n = (dedans - face * .25).normalized(); e = V((.22, -.12, -1))
        if not (w1 or w2): return main(p, d, n, e)
        # épaule réelle quand le bras se lève vers la cible
        ep = o + Q @ V((sg * b.shw, 0, 0)); vise = ep + face * b.arm * .8; ep = b.solve([(P.but(**{'a' + s: main(vise, face, -haut, e)}), 1)])[1][f'upperarm_{s}'].copy()
        if w1:      # direct : ligne droite vers le menton adverse, bras presque tendu (coude à 12°), poing tourné aux trois quarts
            dr = (menton + face * 1.2 + dedans * .02 - ep).normalized(); nd = (dedans * .75 - haut).normalized(); pd = ep + dr * (b.arm * .994 + b.palm) + nd * .022
            p = p.lerp(pd, w1); d = d.lerp(dr, min(1, w1 * 1.15)); n = n.lerp(nd, w1); e = e.lerp(V((.45, -.1, -1)), w1)
        if w2:      # crochet : coude à hauteur d'épaule plié à 90°, avant-bras à l'horizontale qui traverse devant le visage
            du = (face * .80 - dedans * .58 + haut * .02).normalized(); dc = (dedans * .95 + face * .42 + haut * .16).normalized(); nc = -haut * .55 - face * .85; nc = (nc - dc * nc.dot(dc)).normalized()
            co = ep + du * b.A1; po = co + dc * b.A2; pole = Qt @ (co - (ep + po) / 2); pole = V(loc(pole.normalized()))
            p = p.lerp(po + dc * b.palm + nc * .022, w2) - dedans * (.10 * ui * math.sin(math.pi * w2)); d = d.lerp(dc, w2); n = n.lerp(nc, w2); e = e.normalized().lerp(pole, w2)
        return main(p, d, n, e)
    return P.but(al=bras('l'), ar=bras('r'))

def clip(b):
    return Clip(fn=pose, dur=D, view=20)
