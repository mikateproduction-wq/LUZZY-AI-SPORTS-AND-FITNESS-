from poses import *
def _s(x): x = max(0, min(1, x)); return x * x * x * (x * (x * 6 - 15) + 10)
def clip(b):
    h = .405 * b.u; dos_ = np.isin(b.domb, [b.gi[g] for g in ('spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r')]); v = b.v[dos_]
    def epais(d): return float(v[(abs(v[:, 2] - b.hip0.z - d) < .02) & (abs(v[:, 0]) < .12)][:, 1].max()) - b.hip0.y                                 # épaisseur du dos à la distance d des hanches
    D = .72 * b.shh; w0, w1 = epais(D), epais(.88 * b.shh) - .004; TOP = 90 + math.degrees(math.asin((b.ankle + b.L2 - h - w1) / (b.shh + b.L1))); SEAT = 15
    pf = D + b.L1                                                    # tibias verticaux en haut
    def pose(th, d0):                                                # le haut du dos pivote sur l'arête du banc (arête à y = 0, z = h)
        c, s = math.cos(rad(th)), math.sin(rad(th)); d = lerp(d0, D, _s((th - SEAT) / 30)); w = lerp(w0, w1, _s((th - 40) / 50)); m = (th - SEAT) / (TOP - SEAT)
        pied = Plant(b.hipw + .03, pf, yaw=5, knee=(.09, 1, .6)); main = Hand((.013, .20 * b.u, -.10 * b.u), 'poitrine', dir=(-.02, .42, .95), normal=(-1, 0, 0), elbow=(.6, .05, -1), curl=0)   # mains jointes : la poussée vient des jambes
        return Pose(hips=(0, d * s + w * c, h - d * c + w * s), pitch=-th, neck=(lerp(8, 30, m), 0, 0), l=pied, r=pied, al=main, ar=main)
    fes = np.isin(b.domb, [b.gi[g] for g in PARTS['fesses']])
    def sol(p): R, q = b.solve([(p, 1)]); return b.skin(R, q, fes)[:, 2].min()
    d0 = D
    for _ in range(4): d0 += (sol(pose(SEAT, d0)) - .001) / math.cos(rad(SEAT))      # assis au sol, dos contre le banc
    lo, hi = SEAT, 60
    for _ in range(12):                                              # bas de la répétition : fesses à 5 cm du sol
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if sol(pose(mid, d0)) < .05 else (lo, mid)
    FR = lo; T = [(0, SEAT), (.4, SEAT), (1.8, TOP), (3.1, TOP), (4.4, FR), (4.6, FR), (5.8, TOP), (7.1, TOP), (8.6, SEAT), (9.0, SEAT)]
    def f(b, u):
        t = u * 9.0
        for (ta, a), (tb, c) in zip(T, T[1:]):
            if t <= tb: return pose(lerp(a, c, _s((t - ta) / (tb - ta))), d0)
        return pose(SEAT, d0)
    return Clip(fn=f, dur=9.0, view=62, props=[Prop('banc', at=(0, -.20, 0), size=(1.15, .40, h))])
