from poses import *

def zmin(b, p, os): R, q = b.solve([(p, 1)]); return float(b.skin(R, q, np.isin(b.domb, [b.gi[g] for g in os]))[:, 2].min())
def zero(f, lo, hi, n=14):
    """Racine d'une fonction croissante, par dichotomie."""
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return (lo + hi) / 2
FESSES, DOS = ('pelvis', 'thigh_tw_l', 'thigh_tw_r'), ('spine_02', 'spine_03')

def creux(b, p):
    """Plus grand vide entre le bas du dos et le sol, au milieu du corps (mètres)."""
    R, q = b.solve([(p, 1)]); v = b.skin(R, q, np.isin(b.domb, [b.gi[g] for g in ('pelvis', 'spine_01', 'spine_02', 'spine_03')])); y = -(v[:, 1] - q['pelvis'].y); v = v[np.abs(v[:, 0]) < .03]; y = -(v[:, 1] - q['pelvis'].y)
    return max(float(v[np.abs(y + d) < .02][:, 2].min()) for d in np.arange(.08, .30, .03))

def clip(b):
    bx, by = math.sin(rad(74)), math.cos(rad(74)); r = b.arm * .985; yp = b.leg * .52
    bras = Palm(b.shw + r * bx, -b.shh + r * by, dir=(bx, by, 0), elbow=(0, -.35, -1)); base = dos(b, genoux=1, pieds=yp, al=bras, ar=copy.deepcopy(bras)); ref = []
    def sol(s):
        """Flexion s du bas du dos : omoplates et fesses restent posées, la tête aussi, le thorax ne glisse pas."""
        P = zero(lambda P: zmin(b, base.but(pitch=P, spine=(s, 0, 0)), DOS) - zmin(b, base.but(pitch=P, spine=(s, 0, 0)), FESSES), -130, -70); p = base.but(pitch=P, spine=(s, 0, 0))
        y = -b.solve([(p, 1)])[1]['spine_03'].y; ref.append(y); p = p.but(hips=(0, ref[0] - y, .11))
        return p.but(neck=(zero(lambda n: zmin(b, p.but(neck=(n, 0, 0)), ('head',)) - .002, -40, 35), 0, 0))
    neutre = sol(-16); plat = sol(zero(lambda s: .010 - creux(b, sol(s)), 0, 24, 6))      # creux naturel de 4 à 6 cm, puis bas du dos plaqué
    return Clip([K(0, neutre), K(.8, neutre), K(2.2, plat), K(5.2, plat), K(6.8, neutre), K(7.4, neutre)], view=86, elev=5, breathe=1, props=[Prop('tapis', at=(0, -.06, 0))])
