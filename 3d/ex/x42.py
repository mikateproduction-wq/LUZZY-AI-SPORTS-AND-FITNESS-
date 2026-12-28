from poses import *
def _s(x): x = max(0, min(1, x)); return x * x * x * (x * (x * 6 - 15) + 10)
PAS, HAUT, LOIN, FIN = .62, .5, .9, .4                               # durée d'un pas, tenue au départ, tenue jambes longues, tenue de fin
def clip(b):
    pied = np.isin(b.domb, [b.gi['foot_l'], b.gi['ball_l']]); semelle = b.v[pied] - np.array(b.h['foot_l'])
    def cheville(th): c, s = math.cos(rad(th)), math.sin(rad(th)); return -float((semelle[:, 2] * c - semelle[:, 1] * s).min())   # hauteur de cheville, pied relevé de th degrés sur le talon
    A = [31, 28, 25, 22]                                             # inclinaison du bassin et hauteur réelle des hanches
    def base(a): return pont(b, a / 31, neck=(6 + 1.7 * a, 0, 0))
    Z = [b.solve([(base(a), 1)])[1]['thigh_l'].z for a in A[::-1]]
    def hanche(a): return -b.shh * (1 - math.cos(rad(a))), float(np.interp(a, A[::-1], Z))
    y0 = b.leg * .46; a1, rel = 27, 32; L = math.sqrt(b.L1 ** 2 + b.L2 ** 2 + 2 * b.L1 * b.L2 * math.cos(rad(20)))                 # genoux pliés de 20 degrés au plus loin
    hy, hz = hanche(a1); y1 = hy + math.sqrt(L * L - (hz - cheville(rel)) ** 2)
    NIV = {'l': [0, .2, .6, 1], 'r': [0, .4, .8, 1]}; dur = HAUT + 6 * PAS + LOIN + 6 * PAS + FIN
    def marche(t, s):                                                # avancée du pied (0 à 1) et hauteur du pas : un seul pied à la fois
        retour = t > HAUT + 6 * PAS + LOIN / 2; t0 = HAUT + (6 * PAS + LOIN if retour else 0); n = NIV[s][::-1] if retour else NIV[s]; q, z = n[0], 0
        for i in range(3):
            u = _s((t - t0 - (2 * i + (s == 'r')) * PAS) / PAS); q += (n[i + 1] - n[i]) * u; z += .045 * math.sin(math.pi * u)
        return q, z
    def loin(t): return _s((t - HAUT) / (6 * PAS)) - _s((t - HAUT - 6 * PAS - LOIN) / (6 * PAS))
    def f(b, u):
        t = u * dur; a = lerp(31, a1, loin(t)); hy, hz = hanche(a); p = base(a)
        for s in 'lr':
            q, z = marche(t, s); th = rel * _s(q * 1.15); y, h = lerp(y0, y1, q), cheville(th) + z; dy, dz = y - hy, hz - h; d = math.hypot(dy, dz)
            tibia = math.degrees(math.asin(dz / d) + math.acos(max(-1, min(1, (d * d + b.L2 ** 2 - b.L1 ** 2) / (2 * d * b.L2)))))                         # pente du tibia
            setattr(p, s, Ankle((b.hipw + .01, y, h), pole=(0, .3, 1), foot=90 - tibia - th))
        return p
    return Clip(fn=f, dur=dur, view=72, props=[Prop('tapis', at=(0, -.42, 0), size=(.75, 1.15, .012))])
