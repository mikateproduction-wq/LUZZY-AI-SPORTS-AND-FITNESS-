from poses import *
def clip(b):
    """Squat contrôlé, remontée enchaînée sans arrêt sur la pointe des pieds, pause en haut, talons reposés lentement."""
    T, haut, bas, e = 5.8, debout(b), squat(b, .95), b.shw * .95
    def rampe(t, a, z): u = max(0, min(1, (t - a) / (z - a))); return u * u * u * (u * (u * 6 - 15) + 10)
    def cheville(h):                                                     # avancée et hauteur de la cheville quand le talon se lève de h degrés
        c, s, d = math.cos(math.radians(h)), math.sin(math.radians(h)), b.ankle - b.ballz; return b.foot * (1 - c) + d * s, b.ballz + d * c + b.foot * s
    def tendu(h, y):                                                     # hauteur des hanches, jambes presque tendues, bassin avancé de y
        av, z = cheville(h); return z + math.sqrt((b.leg * .997) ** 2 - (e + av * .31 - b.hipw) ** 2 - (.02 + av * .95 - y) ** 2)
    ph = b.foot * 1.05                                                   # sur pointes : poids au-dessus de l'avant du pied
    def f(b, u):
        t = u * T; s = rampe(t, .1, 1.6) - rampe(t, 1.9, 3.15); m = rampe(t, 2.8, 3.65) - rampe(t, 4.35, 5.6)     # s = squat, m = montée sur pointes
        bras = Arm(118 * s, lerp(7, 3, s), 0, lerp(12, 6, s)); pied = Plant(e, .02, yaw=18, heel=44 * m, knee=(.42, 1, .15)); y = ph * m
        z = lerp(tendu(44 * m, y), bas.hips[2], s)
        return Pose(hips=(0, y + bas.hips[1] * s, z), pitch=bas.pitch * s, spine=(bas.spine[0] * s, 0, 0), neck=(bas.neck[0] * s, 0, 0), l=pied, r=pied, al=bras, ar=bras)
    return Clip(fn=f, dur=T, view=72)
