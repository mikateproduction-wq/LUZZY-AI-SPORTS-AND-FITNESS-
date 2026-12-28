"""Genou vers la poitrine : sur le dos, jambes longues ; un genou monte, les deux mains le tirent, l'autre jambe reste au sol ; tenue, retour, autre côté."""
from poses import *

def zmin(b, p, os): R, q = b.solve([(p, 1)]); return float(b.skin(R, q, np.isin(b.domb, [b.gi[g] for g in os]))[:, 2].min())
def zero(f, lo, hi, n=14):
    """Racine d'une fonction croissante, par dichotomie."""
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return (lo + hi) / 2

def clip(b):
    ref = []; paume = Palm(b.shw + .10, -b.shh + b.arm * .95, .012, dir=(.10, 1, .13), elbow=(1, -.1, .1), curl=.01)
    def sol(a, c, l=None, al=paume, ar=paume):
        """Couché sur le dos. a = bascule du bassin, c = flexion en plus. Le thorax ne glisse pas, le talon et le crâne reposent au sol. l = jambe qui bouge."""
        p = Pose(hips=(0, 0, .11), pitch=-90 - a, spine=(a + c, 0, 0), rest=('dos', 'fesses'), lift=-.004, al=al, ar=ar); long_ = lambda f: Leg(f - a, 3, 6, 4, 22)
        p = p.but(l=long_(0), r=long_(0)); y = -b.solve([(p, 1)])[1]['clavicle_l'].y; ref.append(y); p = p.but(hips=(0, ref[0] - y, .11))
        f = zero(lambda f: zmin(b, p.but(r=long_(f)), ('foot_r',)) - .001, -8, 12); p = p.but(l=l or long_(f), r=long_(f))
        return p.but(neck=(zero(lambda n: zmin(b, p.but(neck=(n, 0, 0)), ('head',)) - .001, -35, 30), 0, 0))
    k = b.u; pole = (.95, -.25, -.55)
    main_l = Hand((.030 * k, .050 * k, -.034 * k), 'tibia_l', dir=(-.92, -.25, -.30), normal=(-.25, -1, 0), curl=.40, elbow=pole)     # les deux mains juste sous le genou, doigts qui l'enveloppent
    main_r = Hand((-.034 * k, .046 * k, -.092 * k), 'tibia_l', dir=(.92, -.25, -.10), normal=(.25, -1, 0), curl=.40, elbow=pole)
    def tenu(a, w, g): return sol(a, 0, Leg(w - a, -2, 0, g, 16), main_l, main_r)                 # w = angle de la cuisse avec le sol
    def portee(p): q = b.solve([(p, 1)])[1]; return ((q['hand_r'] - q['upperarm_r']).length + b.err['bras_r']) / b.arm
    w0 = 180 - zero(lambda x: portee(tenu(5, 180 - x, 136)) - .965, 30, 70, 9)                     # le genou est juste assez près pour être saisi
    repos = sol(0, 0); glisse = sol(2, 0, Leg(44, 1, 2, 86, 22), Arm(30, 12, -15, 36, pron=40), Arm(26, 10, -15, 34, pron=40))      # le talon remonte au ras du sol
    pre = sol(4, 0, Leg(108, -3, 0, 124, 18), Arm(54, 10, -25, 46, pron=40, curl=.15), Arm(52, -8, -30, 38, pron=40, curl=.15))
    prise = tenu(6, w0, 136); tire = tenu(12, min(144, w0 + 10), 140)
    cote = [K(.25, repos), K(1.05, glisse, 'in'), K(1.55, pre, 'lin'), K(2.2, prise, 'out'), K(2.9, tire), K(5.0, tire), K(5.9, pre, 'in'), K(6.45, glisse, 'lin'), K(7.3, repos, 'out')]
    return Clip([K(0, repos)] + cote + [K(q.t + 7.3, q.pose.mirror(), q.ease) for q in cote], view=62, elev=16, breathe=1.2, props=[Prop('tapis', at=(0, (b.leg - b.shh - .23) / 2, 0), size=(.80, 1.98 * b.u, .012))])
