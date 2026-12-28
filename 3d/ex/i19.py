from poses import *

def ease(u, m=.6):
    """Départ et arrivée freinés ; m = part du trajet qui accélère ou freine (petit = vitesse plus constante)."""
    u = max(0, min(1, u)); r = m / 2; g = lambda x: x ** 3 / r ** 2 - x ** 4 / (2 * r ** 3)
    return (g(u) if u < r else 1 - r - g(1 - u) if u > 1 - r else u - r / 2) / (1 - r)

def chaine(b, talon=20, ouverture=8):
    """Mains et orteils fixes, bras et jambes tendus : tout le mouvement vient des hanches et des épaules.
    Renvoie pose(k, souffle) : 0 = planche, 1 = chien tête en bas (bras et dos presque sur une ligne)."""
    L, A, H0, zw = b.leg * .997, b.arm * .994, 72, b.wristz; ep = lambda p: b.solve([(p, 1)])[1]['upperarm_l']
    def corps(j, tangage, y, k, souffle=0):                               # j = angle de la jambe avec le sol, y = orteils
        h = lerp(H0, talon, k); ft = Matrix.Rotation(rad(h), 3, 'X') @ (b.h['ball_l'] - b.h['foot_l']); cy, cz = y + ft.y, b.ballz - ft.z
        o = Toes(b.hipw, y, heel=h, knee=(0, 1, -.3)); m = Palm(b.shw, 0, elbow=(.8, -.5, -.3))
        return Pose(hips=(0, cy + L * math.cos(rad(j)), cz + L * math.sin(rad(j))), pitch=tangage, spine=(lerp(8, -5, k) - souffle, 0, 0), neck=(lerp(-8, 8, k) + souffle, 0, 0), l=o, r=o, al=m, ar=m)
    def pose(k, y, j, souffle=0):                                         # l'épaule tombe à une longueur de bras du poignet
        t = 84 - j + 60 * k
        for _ in range(6):
            p = corps(j, t, y, k, souffle); q = ep(p); h = V((0, -p.hips[1], p.hips[2])); d = V((0, q.y - h.y, q.z - h.z)); T = d.length; w = V((0, 0, zw)); e = w - h; D = e.length
            c = max(-1, min(1, (T * T + D * D - A * A) / (2 * T * D))); vise = math.degrees(math.atan2(e.z, -e.y) + math.acos(c)); t += math.degrees(math.atan2(d.z, -d.y)) - vise
        return corps(j, t, y, k, souffle)
    lo, hi = 8, 30; y = -1.3 * b.u                                        # planche : épaules à l'aplomb des poignets, corps droit
    for _ in range(18): j0 = (lo + hi) / 2; lo, hi = (j0, hi) if ep(corps(j0, 84 - j0, y, 0)).z < zw + A else (lo, j0)
    y += ep(corps(j0, 84 - j0, y, 0)).y
    def angle(p):
        q = b.solve([(p, 1)])[1]; h = V((0, -p.hips[1], p.hips[2])); s, m = q['upperarm_l'], q['hand_l']; u, v = V((0, s.y - m.y, s.z - m.z)), V((0, h.y - s.y, h.z - s.z)); return math.degrees(u.angle(v))
    lo, hi = j0, 75
    for _ in range(14): j1 = (lo + hi) / 2; lo, hi = (j1, hi) if angle(pose(1, y, j1)) > ouverture and b.err['bras_l'] < .001 else (lo, j1)
    f = lambda k, souffle=0: pose(k, y, lerp(j0, lo, k), souffle); f.info = (j0, lo, y, angle(f(1))); return f

def clip(b):
    f = chaine(b); D = 7.0                                                # inspire en planche 0-0,8 s, expire en poussant les hanches 0,8-3,0 s, respire en haut 3,0-4,4 s, retour freiné 4,4-6,6 s
    def pose(b, u): t = u * D; return f(ease((t - .8) / 2.2) - ease((t - 4.4) / 2.2), 1.2 * math.sin(2 * math.pi * 2 * u))
    return Clip(fn=pose, dur=D, view=75, props=[Prop('tapis', at=(0, -.62 * b.u, 0), size=(.75, 2.05, .012))])
