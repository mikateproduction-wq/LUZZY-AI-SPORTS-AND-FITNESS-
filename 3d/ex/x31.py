"""Planche groupée : accroupi mains au sol, les épaules avancent bras tendus, le dos s'arrondit et les deux pieds quittent le sol, genoux contre la poitrine.
L'avancée des épaules est calculée pour que le centre de gravité soit au-dessus des mains pendant toute la tenue."""
from poses import *

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur au temps t d'une suite (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, doux((t - a) / (c - a)))
    return pts[-1][1]
MASSES = (('pelvis', 'spine_03', .5, .29), ('spine_03', 'neck_01', .5, .16), ('head', 'head', 0, .075), *((f'{a}_{s}', f'{c}_{s}', k, m) for s in 'lr' for a, c, k, m in
          (('upperarm', 'lowerarm', .55, .027), ('lowerarm', 'hand', .5, .016), ('hand', 'hand', 0, .006), ('thigh', 'calf', .42, .14), ('calf', 'foot', .43, .043), ('foot', 'ball', .5, .013))))
def gravite(p):
    """Avancée du centre de gravité (masses moyennes des segments)."""
    return -sum(m * lerp(p[a].y, p[c].y, k) for a, c, k, m in MASSES) / sum(m for *_, m in MASSES)

def clip(b):
    u = b.u; PSI, centre, mx = rad(48), .035 * u, b.shw * 1.05
    def main(k):
        """Main au sol, doigts ouverts vers l'extérieur ; quand le poids avance (k = 1), il passe dans les doigts et le talon de la main s'allège."""
        c, s = math.cos(rad(16 * k)), math.sin(rad(16 * k)); return Palm(mx, 0, b.palm / .62 * s, dir=(math.sin(PSI) * c, math.cos(PSI) * c, -s), normal=(-math.sin(PSI) * s, -math.cos(PSI) * s, -c), elbow=(.45, -.45, -.8))
    def cale(P, av):
        """Déplace le corps pour que l'épaule soit à av devant le poignet, bras tendus."""
        h = V((0, 0, .5)); m = P.al; w = V((m.x, -m.y, m.z)) - V((m.normal[0], -m.normal[1], m.normal[2])).normalized() * b.wristz
        for _ in range(4):
            p = b.solve([(P.but(hips=(0, -h.y, h.z)), 1)])[1]; s = p['upperarm_l']; dx = s.x - w.x; R = b.arm * .9985
            h += V((0, w.y - av, w.z + math.sqrt(max(.01, R * R - av * av - dx * dx)))) - V((0, s.y, s.z))
        return P.but(hips=(0, -h.y, h.z))
    pieds = np.isin(b.domb, [b.gi[g] for g in ('foot_l', 'ball_l')])
    def groupe(av, r=0): genoux = Leg(111, -3, 0, PLI, 22); return cale(Pose(pitch=64 - r * .3, spine=(36 + r, 0, 0), neck=(-30 - r * .4, 0, 0), l=genoux, r=genoux, al=main(1), ar=main(1), shrug=-4), av)
    for PLI in range(131, 149, 2):                                                               # genoux assez pliés pour que les pieds soient à 6 cm du sol
        lo, hi = .02, b.arm * .75
        for _ in range(16): m = (lo + hi) / 2; lo, hi = (m, hi) if gravite(b.solve([(groupe(m), 1)])[1]) < centre else (lo, m)
        if b.skin(*b.solve([(groupe(lo), 1)]), pieds)[:, 2].min() > .055 * u: break
    AV = lo; G = groupe(AV); p = b.solve([(G, 1)])[1]; c0 = V((0, p['foot_l'].y, p['foot_l'].z)); xg = abs(p['foot_l'].x)
    yt, xp = -.50 * u, b.hipw * .72                                                              # orteils au sol
    def talon(h): q = Rx(h) @ V((0, -b.foot, b.ballz - b.ankle)); return yt + q.y, b.ballz - q.z
    def appui(k, h):                                                                             # k : 0 = accroupi, 1 = épaules en avant, prêt à décoller
        o = Toes(xp, yt, heel=h, knee=(.16 * (1 - k) + .02, 1, -.25))
        return cale(Pose(pitch=lerp(52, 62, k), spine=(lerp(22, 34, k), 0, 0), neck=(lerp(-26, -30, k), 0, 0), l=o, r=o, al=main(k), ar=main(k), shrug=-4 * k), lerp(.02 * u, AV * .93, k))
    D0, D1 = 1.95, 2.33                                                                  # D0-D1 : les orteils quittent le sol
    def pose(t):
        """Première moitié du clip : du sol à la tenue."""
        if t <= D0 + 1e-6: k = piste(t, (.3, 0), (D0 + .25, 1)); return appui(k, piste(t, (.3, 57), (D0 + .1, 88)))
        s = doux((t - D0 + .30) / 1.25); e = piste(t, (D0 - .1, 0), (D0 + .8, 1)); r = 0
        P = groupe(lerp(AV * .93, AV, e)); P = P.but(pitch=lerp(62, 64, e), spine=(lerp(34, 36, e), 0, 0)); P = cale(P, lerp(AV * .93, AV, e))
        y0, z0 = talon(90); hz = P.hips[2] - G.hips[2]; hy = P.hips[1] - G.hips[1]; y, z = lerp(y0, -c0.y + hy, s), lerp(z0 + .045 * u, c0.z + hz, s)
        q = Ankle((lerp(xp, xg, s), y, z), pole=(.02, 1, lerp(-.25, -.55, s)), foot=lerp(6, 22, s)); return P.but(l=q, r=q) if s < 1 else P
    ts = [.3 + (D0 - .3) * i / 14 for i in range(15)] + [D1 + (3.0 - D1) * i / 8 for i in range(9)]
    aller = [(t, pose(t)) for t in ts]; H0, H1 = 3.0, 5.6
    tenue = [(H0 + (H1 - H0) * i / 16, groupe(AV, 1.6 * math.sin(2 * math.pi * i / 16) * math.sin(math.pi * i / 16))) for i in range(1, 16)]
                                                                                          # retour : même chemin, un peu plus rapide
    retour = [(H1 + (H0 - t) * .8, P) for t, P in reversed(aller)]; fin = retour[-1][0] + .25
    ks = [K(0, aller[0][1])] + [K(t, P, 'lin') for t, P in aller + tenue + retour] + [K(fin, aller[0][1], 'lin')]
    return Clip(ks, view=68, elev=8, props=[Prop('tapis', at=(0, -.25 * u, 0), size=(.80, 1.5 * u, .012))])
