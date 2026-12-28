from poses import *

def ss(x): x = min(1, max(0, x)); return x * x * x * (x * (x * 6 - 15) + 10)
def avance(t, t0, t1, d):
    """Progression 0 -> 1 à vitesse constante entre t0 et t1, avec d secondes d'élan au départ et de freinage à la fin."""
    L = t1 - t0; x = min(L, max(0, t - t0)); g = lambda y: y ** 3 - y ** 4 / 2
    a = d * g(min(1, x / d)); m = min(max(0, x - d), L - 2 * d); f = d * (.5 - g(1 - (x - L + d) / d)) if x > L - d else 0
    return (a + m + f) / (L - d)
def bras(d, pli, coude, **k):
    """Bras libre défini par sa direction d et le sens où le coude plie (dehors, avant, haut)."""
    z = -V((d[0], -d[1], d[2])).normalized(); y = -V((pli[0], -pli[1], pli[2])); y = (y - z * y.dot(z)).normalized(); x = y.cross(z)
    return Arm(math.degrees(-math.atan2(-z.y, z.z)), math.degrees(-math.asin(max(-1, min(1, z.x)))), math.degrees(math.atan2(-y.x, x.x)), coude, **k)

T = 14.0
def f(b, u):
    """0,2 à 5 s : cercles vers l'avant, de plus en plus grands. 5,2 à 9,1 s : vers l'arrière. 9,1 à 14 s : balancés alternés, puis retour bras en croix."""
    t = u * T; dt = debout(b, ecart=.13, yaw=8, genou=6)
    if t < 9.15:
        if t < 5.1: ph = 5 * avance(t, .15, 5.05, .5); ray = 6 * ss((t - .1) / .7) + 19 * ss((t - .6) / 3.4) - 20 * ss((t - 4.1) / .95)
        else: ph = -4 * avance(t, 5.15, 9.15, .5); ray = 5 + 20 * ss((t - 5.2) / 2.6) - 25 * ss((t - 8.05) / 1.05)
        ph *= 2 * math.pi; r = rad(ray); a = bras((math.cos(r), math.sin(r) * math.sin(ph), math.sin(r) * math.cos(ph)), (0, 1, 0), 5, curl=.07)
        return dt.but(al=a, ar=copy.copy(a), shrug=-3)
    bas = ss((t - 9.15) / .95) - ss((t - 13.0) / .95); s = math.sin(4 * math.pi * avance(t, 9.75, 13.35, .5))
    def bal(s): return Arm(84 * s + 46 * s * s, lerp(90, 9, bas), 0, lerp(5, 9, bas), curl=lerp(.07, .13, bas))
    return dt.but(al=bal(s), ar=bal(-s), shrug=-3, spine=(0, 0, -7 * s), neck=(0, 0, 7 * s), hips=(0, 0, dt.hips[2] - .008 * s * s))

def clip(b): return Clip(fn=f, dur=T, view=35)
