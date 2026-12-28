from poses import *
DOIGTS = tuple(f'{f}_0{i}_l' for f in FINGERS for i in (1, 2, 3)) + ('hand_l',)

def voie(t, cles):
    """Valeur au temps t d'un canal décrit par (temps, valeur), départs et arrêts freinés."""
    for (a, x), (c, y) in zip(cles, cles[1:]):
        if t <= c: u = min(1, max(0, (t - a) / (c - a))); return lerp(x, y, u * u * u * (u * (u * 6 - 15) + 10))
    return cles[-1][1]

def clip(b):
    u = b.u; P0, P1, s1 = -5, -37, -5; yp = b.leg * .71; T = 11.4
    def buste(P, s, cou, y, cuisse=50, tibia=0, pointe=30, al=None):
        """Assis sur les fesses. cuisse, tibia = angle avec le sol ; pointe : pied tendu."""
        j = Leg(cuisse + 90 + P, 1.5, 3, cuisse - tibia, pointe); al = al or Arm(90 + P + s, 5, 0, 5, curl=.05)
        return Pose(hips=(0, y, .11), pitch=P, spine=(s, 0, 0), neck=(cou, 0, 0), rest=('fesses',), l=j, r=copy.deepcopy(j), al=al, ar=copy.deepcopy(al))
    def pose_pieds(hy, hz):
        """Angles de la cuisse et du tibia quand le pied est à plat au sol."""
        dy, dz = yp - hy, b.ankle + .007 - hz; D = math.hypot(dy, dz); a = math.acos((b.L1 ** 2 + D * D - b.L2 ** 2) / (2 * b.L1 * D)); c = math.atan2(dz, dy) + a
        return math.degrees(c), math.degrees(math.atan2(dz - b.L1 * math.sin(c), dy - b.L1 * math.cos(c)))
    b.solve([(buste(P1, s1, 14, -.03 * u), 1)]); m = b.F['main_l'][1]; loin = (m.x, -m.y - .012, m.z); pres = [b.shw + .07 * u, .04 * u, .12]
    dep, ret = .4, 8.2                                                # départ de l'entrée, départ du retour
    def f(b, v):
        t = v * T; A = lambda a, c, x, y, r0, r1: voie(t, [(dep + a, x), (dep + c, y), (ret + r0, y), (ret + r1, x)])
        k = A(0, 1.9, 0, 1, .9, 2.8); P, y = lerp(P0, P1, k), -.03 * u * k; vie = math.sin(2 * math.pi * t / (T / 3))      # respiration visible
        q = b.solve([(buste(P, s1 * k, 0, y), 1)])[1]['thigh_l']; c0, t0 = pose_pieds(-q.y, q.z); d = A(.35, 1.75, 0, 1, 1.05, 2.45)       # pieds décollés
        e = voie(t, [(dep + 1.75, 0), (dep + 3.2, 1), (ret, 1), (ret + 1.2, 0)])                                                      # jambes tendues
        cuisse, tibia = lerp(lerp(c0, 54, d), 45, e), lerp(lerp(t0, -4, d), 42.5, e); pied = lerp(90 + t0, 28, d)
        g = A(.05, 1.7, 0, 1, 1.1, 2.75)                              # mains : du bout des doigts au sol à l'horizontale, paumes face à face
        pos = [lerp(i, j, g) for i, j in zip(pres, loin)]; pos[0] += .05 * math.sin(math.pi * g); an = rad(lerp(-58, 0, voie(g, [(0, 0), (.75, 1)])))
        main = Hand(tuple(pos), dir=(0, math.cos(an), math.sin(an)), normal=(-1, 0, 0), elbow=(lerp(.35, .3, g), -.7, lerp(-.2, -.7, g)), curl=0)
        return buste(P, s1 * k - 1.0 * vie, lerp(4, 15, k) + .7 * vie, y, cuisse, tibia, pied, main)
    R, q = b.solve([(f(b, 0), 1)]); pres[2] -= float(b.skin(R, q, np.isin(b.domb, [b.gi[g] for g in DOIGTS]))[:, 2].min()) - .002      # bout des doigts posé au sol
    return Clip(fn=f, dur=T, view=72, elev=8, props=[Prop('tapis', at=(0, .25, 0))])
