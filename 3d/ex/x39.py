"""Isométrie du cou, assis droit : paume contre le front, derrière la tête, tempe gauche, tempe droite ; la tête ne bouge pas pendant les tenues."""
from poses import *
from anim import _frame

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur au temps t d une suite (temps, valeur), départs et arrivées freinés."""
    if t <= pts[0][0]: return pts[0][1]
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, doux((t - a) / (c - a)))
    return pts[-1][1]

# Main = (poignet, orientation, pôle du coude, doigts), en (dehors, avant, haut) dans le monde
def ori(fd, nm):
    """Orientation : fd = direction des doigts, nm = direction de la paume."""
    return _frame(V(fd), V(nm)).to_quaternion()
def main(w, fd, nm, coude=(.4, -.5, -1), curl=.12): return (V(w), ori(fd, nm), V(coude), curl)
def _sl(a, c, t): return a.slerp(c if a.dot(c) >= 0 else -c, t)
def trajet(L, u, avance=1.0):
    """Courbe de Bézier entre la première et la dernière main de L, les autres servant de points de contrôle. avance > 1 : la main s oriente avant d arriver."""
    s, so = doux(u), doux(u * avance); P = [m[0] for m in L]; Q = [m[1] for m in L]; E = [m[2] for m in L]
    while len(P) > 1: P = [a.lerp(c, s) for a, c in zip(P, P[1:])]; E = [a.lerp(c, s) for a, c in zip(E, E[1:])]; Q = [_sl(a, c, so) for a, c in zip(Q, Q[1:])]
    return P[0], Q[0], E[0], lerp(L[0][3], L[-1][3], s)
def bras(b, m):
    M = m[1].to_matrix(); fd, nm = M.col[0], M.col[1]
    return Hand(tuple(m[0] + fd * b.palm + nm * .022), "monde", dir=tuple(fd), normal=tuple(nm), elbow=tuple(m[2]), curl=m[3])

def clip(b):
    F = 14.8; base = assis_chaise(b).but(pitch=0); R, p = b.solve([(base, 1)]); o = p['head']; T = V((0, -o.y, o.z))
    v = b.v[b.domb == b.gi['head']] - np.array(b.h['head']); x, y, z = v[:, 0], -v[:, 1], v[:, 2]             # surface de la tête, en (gauche, avant, haut)
    front = lambda h: y[(abs(x) < .025) & (abs(z - h) < .014)].max(); nuque = lambda h: -y[(abs(x) < .025) & (abs(z - h) < .014)].min(); tempe = lambda a, h: x[(abs(y - a) < .018) & (abs(z - h) < .018)].max()
    def contact(c, fd, nm, coude, curl=.12): fd, nm = V(fd).normalized(), V(nm).normalized(); return main(T + V(c) - fd * b.palm - nm * .024, fd, nm, coude, curl)
    M = b.F['main_l'][0]; w = p['hand_l']; w = V((w.x, -w.y, w.z)); t2 = lambda c: (c.x, -c.y, c.z); cuisse = main(w, t2(-M.col[1]), t2(-M.col[2]), (.45, -.55, -.7), .15)
    fr = contact((0, front(.115), .115), (-.42, -.18, .88), (0, -.97, -.2), (.75, .5, -.8))
    ar = contact((.02, -nuque(.07), .07), (-.95, 0, .28), (0, 1, 0), (1, -.1, .05), .16)
    te = contact((tempe(.035, .085), .035, .085), (-.06, -.22, .97), (-1, 0, -.04), (1, .4, -.7))
    P = lambda c, fd, nm, el: main(T + V(c), fd, nm, el)
    a = P((.10, .34, -.10), (-.2, .2, 1), (0, -1, 0), (.8, .3, -.8)); c1 = P((.42, .30, -.25), (-.1, .5, .8), (-1, 0, 0), (1, .2, -.6)); c2 = P((.40, -.22, .06), (-.5, 0, .85), (-.8, .5, 0), (1, 0, 0))
    d = P((.27, -.12, .04), (-.4, 0, .9), (-.9, .3, 0), (1, .1, -.3)); e = P((.30, .26, -.12), (-.1, .3, .9), (-1, 0, 0), (1, .3, -.7))
    G = [(3.5, 4.8, [cuisse, c1, c2, ar]), (7.0, 8.0, [ar, d, te]), (10.2, 11.4, [te, e, cuisse])]; D = [(.3, 1.3, [cuisse, a, fr]), (3.5, 4.6, [fr, a, cuisse]), (10.2, 11.4, [cuisse, e, te]), (13.5, 14.6, [te, e, cuisse])]
    def suit(L, t):
        m = L[0][2][0]
        for t0, t1, S in L:
            if t >= t0: m = trajet(S, (t - t0) / (t1 - t0))
        return bras(b, m)
    def f(b, u): t = u * F; r = .5 * math.sin(2 * math.pi * 4 * t / F); return base.but(spine=(-r, 0, 0), neck=(r, 0, 0), al=suit(G, t), ar=suit(D, t))
    return Clip([K(t, f(b, t / F)) for t in (0, .8, 2.4, 4.1, 5.9, 9.1, 10.8, 12.5)] + [K(F, f(b, 0))], fn=f, dur=F, view=30, props=[Prop('chaise', at=(0, -.08, 0))])
