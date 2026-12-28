"""Happy baby : genoux vers la poitrine, mains au bord externe des pieds, genoux ouverts et tibias verticaux, légère traction vers le sol, tenue respirée."""
from poses import *

def zmin(b, p, os): R, q = b.solve([(p, 1)]); return float(b.skin(R, q, np.isin(b.domb, [b.gi[g] for g in os]))[:, 2].min())
def zero(f, lo, hi, n=14):
    """Racine d'une fonction croissante, par dichotomie."""
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return (lo + hi) / 2

def clip(b):
    k = b.u; ref = []; paume = Palm(b.shw + .13, -b.shh + b.arm * .93, .012, dir=(.12, 1, .13), elbow=(1, -.1, .1), curl=.01)
    g = .86 if b.name == 'homme' else .77                      # hauteur de la prise sur le tibia, selon la longueur des bras
    prise = Hand((.060 * k, .004, -g * b.L2), 'tibia', dir=(-.05, -.55, -.85), normal=(-1, 0, 0), curl=.42, elbow=(1, .1, -.2))      # bord externe de la jambe, juste au-dessus de la cheville
    genou = Hand((.018 * k, .052 * k, -.065 * k), 'tibia', dir=(-.80, -.15, -.55), normal=(-.15, -1, 0), curl=.35, elbow=(1, -.2, -.5))
    def sol(a, c, j, bras=paume):
        """Couché sur le dos, thorax fixe, crâne au sol. a = bascule du bassin. j = jambe, ou fonction de la position de la hanche."""
        p = Pose(hips=(0, 0, .11), pitch=-90 - a, spine=(a + c, 0, 0), rest=('dos', 'fesses'), lift=-.004, al=bras, ar=bras)
        for _ in range(3):
            q = b.solve([(p, 1)])[1]; ref.append(-q['clavicle_l'].y); h = q['thigh_l']; p = p.but(hips=(0, p.hips[1] + ref[0] - ref[-1], .11)); m = j((h.x, -h.y + ref[0] - ref[-1], h.z)) if callable(j) else j; p = p.but(l=m, r=m)
        return p.but(neck=(zero(lambda n: zmin(b, p.but(neck=(n, 0, 0)), ('head',)) - .001, -35, 30), 0, 0))
    def ouvert(beta, az, inc=0, ext=0):
        """Cuisse à beta degrés au-dessus du sol, écartée de az degrés ; tibia vertical (inc = penché vers la tête, ext = vers l'extérieur)."""
        def j(h):
            c = math.cos(rad(beta)); g = (h[0] + b.L1 * c * math.sin(rad(az)), h[1] - b.L1 * c * math.cos(rad(az)), h[2] + b.L1 * math.sin(rad(beta)))
            u = (math.sin(rad(ext)), -math.sin(rad(inc)), math.cos(rad(inc)) * math.cos(rad(ext))); e = tuple(x + b.L2 * y for x, y in zip(g, u)); return Ankle(e, pole=tuple(x - (y + z) / 2 for x, y, z in zip(g, h, e)), foot=2)
        return j
    def allonge(p): q = b.solve([(p, 1)])[1]; return ((q['hand_l'] - q['upperarm_l']).length + b.err['bras_l']) / b.arm
    y = b.leg * .50; pied = Plant(.12, y, yaw=3, knee=(.05, .3, 1)); repos = sol(0, 0, pied)
    leve = sol(4, 0, Leg(92, 7, 3, 118, 14), Arm(48, 18, -10, 44, pron=35, curl=.1)); groupe = sol(10, 0, Leg(125, 13, 4, 138, 10), genou)
    beta = zero(lambda x: allonge(sol(8, 0, ouvert(x, 38, 3), prise)) - .97, 4, 45, 9)
    tire = sol(8, 0, ouvert(beta, 38, 3), prise); monte = sol(10, 0, ouvert(beta + 7, 33, 16), prise)
    return Clip([K(0, repos), K(.3, repos), K(1.05, leve, 'in'), K(1.75, groupe, 'out'), K(2.35, groupe), K(3.8, monte), K(4.7, tire), K(8.3, tire), K(9.5, groupe), K(9.6, groupe), K(10.35, leve, 'in'), K(11.1, repos, 'out')], view=36, elev=20, breathe=1.4, props=[Prop('tapis', at=(0, -.14 * k, 0))])
