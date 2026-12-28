from poses import *

def ease(u, m=.5):
    """Départ et arrivée freinés ; m = part du trajet qui accélère ou freine (petit = vitesse plus constante)."""
    u = max(0, min(1, u)); r = m / 2; g = lambda x: x ** 3 / r ** 2 - x ** 4 / (2 * r ** 3)     # intégrale d'une montée de vitesse douce (smoothstep)
    return (g(u) if u < r else 1 - r - g(1 - u) if u > 1 - r else u - r / 2) / (1 - r)

def pompe(b, mains, coudes, flex, creux, epaule=0, genoux=False, talon=72, support=0, bord=-9, nuque=-6):
    """Corps rigide qui pivote sur ses appuis fixes (orteils, ou genoux si genoux=True). coudes = angle bras-buste en bas,
    flex = pli du coude en haut, creux = distance poitrine-support en bas, epaule = avance des épaules sur les poignets en haut.
    Renvoie une fonction : 0 = en haut, 1 = en bas."""
    ft = Matrix.Rotation(rad(talon), 3, 'X') @ (b.h['ball_l'] - b.h['foot_l']); cy, cz = ft.y, b.ballz - ft.z      # cheville par rapport aux orteils
    L = b.L1 if genoux else b.leg - .0008; roule = [0, 0]
    def pivot(a):
        if not genoux: return cy, cz
        z = b.kneez + lerp(*roule, (34 - a) / 22); return cy + math.sqrt(b.L2 ** 2 - (z - cz) ** 2), z            # genou au sol, tibia vers les orteils
    def pose(a, y, o=coudes):
        c, s = math.cos(rad(a)), math.sin(rad(a)); m = Palm(mains, 0, support, elbow=(math.sin(rad(o)), -.3, -math.cos(rad(o))))
        py, pz = pivot(a); j = Toes(b.hipw, y, heel=talon, knee=(0, 0, -1) if genoux else None)
        return Pose(hips=(0, y + py + L * c, pz + L * s), pitch=84 - a, spine=(8, 0, 0), neck=(nuque - 2, 0, 0), l=j, r=j, al=m, ar=m)
    if genoux:                                                                       # le genou roule sur le bas de la cuisse : toujours au contact
        jambe = np.isin(b.domb, [b.gi[g] for g in ('thigh_l', 'calf_l')]); roule = [-.002 - b.skin(*b.solve([(pose(a, 0), 1)]), jambe)[:, 2].min() for a in (34, 12)]
    def pied(a): return epaule - pivot(a)[0] - (L + b.shh) * math.cos(rad(a)) - b.shy * math.sin(rad(a))
    def pli(a):
        R, p = b.solve([(pose(a, pied(a)), 1)]); return math.degrees((p['lowerarm_l'] - p['upperarm_l']).angle(p['hand_l'] - p['lowerarm_l'])) if b.err['bras_l'] < 1e-4 else -1
    lo, hi = 2, 60
    for _ in range(18): a = (lo + hi) / 2; lo, hi = (a, hi) if pli(a) > flex else (lo, a)
    haut = lo; y = pied(haut); tronc = np.isin(b.domb, [b.gi[g] for g in ('spine_01', 'spine_02', 'spine_03')])
    def vide(a):
        v = b.skin(*b.solve([(pose(a, y), 1)]), tronc); return v[-v[:, 1] > bord][:, 2].min() - support
    lo, hi = -8, haut
    for _ in range(14): a = (lo + hi) / 2; lo, hi = (a, hi) if vide(a) < creux else (lo, a)
    bas = hi
    def ouvert(o):
        R, p = b.solve([(pose(bas, y, o), 1)]); d = R['spine_03'].transposed() @ (p['lowerarm_l'] - p['upperarm_l']); return math.degrees(math.atan2(d.x, -d.z))
    lo, hi = 0, 110
    for _ in range(14): o = (lo + hi) / 2; lo, hi = (o, hi) if ouvert(o) < coudes else (lo, o)
    return lambda k: pose(lerp(haut, bas, k), y, lo)

def clip(b):
    H = .42; av = .07                                         # banc : hauteur, distance poignets-bord avant
    f = pompe(b, mains=b.shw + .03, coudes=45, flex=9, creux=.04, epaule=-.05, talon=62, support=H, bord=-av)
    D = 3.6                                                   # descente 1,6 s, creux 0,3 s, poussée 1,1 s, haut 0,6 s
    def pose(b, u): t = u * D; return f(ease((t - .3) / 1.6) - ease((t - 2.2) / 1.1))
    return Clip(fn=pose, dur=D, view=70, elev=12, props=[Prop('banc', at=(0, .18 - av, 0), size=(1.10, .36, H))])
