"""Planche coudes - planche bras tendus : une main puis l'autre à la montée, un bras puis l'autre à la descente, le bras qui commence change à chaque répétition.
Pieds fixes, jambes et bassin alignés ; seules les épaules tournent un peu quand un seul bras porte."""
from poses import *

doux = lambda x: (lambda x: x * x * x * (x * (x * 6 - 15) + 10))(min(1, max(0, x)))
def piste(t, *pts):
    """Valeur au temps t d'une suite (temps, valeur), départs et arrivées freinés."""
    for (a, x), (c, y) in zip(pts, pts[1:]):
        if t <= c: return lerp(x, y, doux((t - a) / (c - a)))
    return pts[-1][1]
def tourne(pitch, phi):
    """Bassin incliné de pitch puis tourné de phi (vers la gauche) autour de l'axe du corps."""
    e = (Rx(pitch) @ Rz(phi)).to_euler('YXZ'); return dict(pitch=math.degrees(e.x), roll=math.degrees(e.y), yaw=math.degrees(e.z))

def clip(b):
    ec, xm = b.hipw * 1.25, b.shw * 1.0; L = math.sqrt((b.leg * .9985) ** 2 - (ec - b.hipw) ** 2); TAL = 72
    q = Rx(TAL) @ V((0, -b.foot, b.ballz - b.ankle)); ya, za = q.y, b.ballz - q.z
    def corps(z, yt, dx=0, phi=0, tors=0, nuque=-6):
        """z = hauteur du milieu des épaules ; dx = poids vers la gauche ; phi, tors = rotation du bassin, puis du buste par rapport au bassin."""
        a = math.asin((z - za) / (L + b.shh)); o = Toes(ec, yt, heel=TAL, knee=(0, math.sin(a), -math.cos(a))); c = L / (L + b.shh)
        return Pose(hips=(dx * c, yt + ya + L * math.cos(a), za + L * math.sin(a)), **tourne(90 - math.degrees(a), phi), spine=(0, 0, tors), neck=(nuque, 0, -tors * .6), l=o, r=o)
    def art(P): p = b.solve([(P, 1)])[1]; return p, b.F['poitrine'][0]
    PT = lambda: Palm(xm, 0, dir=(.04, 1, 0), elbow=(.55, -.45, -.7))
    # planche haute : épaules au-dessus des poignets, coudes à 5 degrés
    yt = -1.4 * b.u
    def pli(z): p, _ = art(corps(z, yt).but(al=PT(), ar=PT())); m = b.err['bras_l']; return -1 if m > 1e-5 else math.degrees((p['lowerarm_l'] - p['upperarm_l']).angle(p['hand_l'] - p['lowerarm_l'])), p
    for _ in range(4):
        lo, hi = .3, b.arm + .1
        for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if pli(m)[0] > 5 else (lo, m)
        HAUT = lo; yt += pli(HAUT)[1]['upperarm_l'].y
    # planche coudes : coudes sous les épaules
    BAS = b.elbowz + b.A1; ye = 0
    for _ in range(6):
        P = corps(BAS, yt).but(al=Forearm(xm, ye, dir=(-.10, 1), curl=0), ar=Forearm(xm, ye, dir=(-.10, 1), curl=0)); p, ch = art(P); ye = -p['upperarm_l'].y; e = V((xm, -ye, b.elbowz)); BAS += b.A1 - (p['upperarm_l'] - e).length
    FA = lambda: Forearm(xm, ye, dir=(-.10, 1), curl=0); p, ch = art(corps(BAS, yt).but(al=FA(), ar=FA())); w = p['hand_l']; wx, wy, wz = w.x, -w.y, w.z - b.wristz
    def pole(P, s, g):
        """Direction du coude (repère de la poitrine) qui le garde là où il était posé."""
        p, ch = art(P); sg = 1 if s == 'l' else -1; a, w = p[f'upperarm_{s}'], V((sg * g.x, -g.y, g.z + b.wristz)); ax = (w - a).normalized(); k = V((sg * xm, -ye, b.elbowz)) - a; k = ch.transposed() @ (k - ax * k.dot(ax)).normalized(); return sg * k.x, -k.y, k.z
    def bras(e, P, s):
        """Bras s ; e : 0 = avant-bras posé, 1 = main posée sous l'épaule."""
        if e <= 0: return FA()
        if e >= 1: return PT()
        g = Palm(lerp(wx, xm, e) + .035 * math.sin(math.pi * e), lerp(wy, 0, e), wz * (1 - e) + .062 * b.u * math.sin(math.pi * e) ** 1.2, dir=(lerp(-.10, .04, e), 1, 0))
        q = pole(P.but(**{'a' + s: g}), s, g); g.elbow = tuple(lerp(x, y, doux(e)) for x, y in zip(q, (.55, -.45, -.7))); return g
    M = 1.95                                                                                     # durée d'une montée ou d'une descente
    def montee(t):
        """Main droite d'abord, puis main gauche."""
        d, g = piste(t, (.06, 0), (.70, 1)), piste(t, (.94, 0), (1.60, 1)); r = piste(t, (.58, 0), (1.08, 1), (1.52, .55), (M, 0)); dx = piste(t, (0, 0), (.36, .7), (.70, .2), (1.05, -1), (1.55, -.8), (M, 0)) * .022 * b.u
        z = BAS
        for _ in range(5):                                                                       # tant que le coude gauche porte, l'épaule gauche reste à sa distance
            p, _ = art(corps(z, yt, dx, -1.5 * r, -6.5 * r).but(al=FA(), ar=PT() if d else FA())); v = p['upperarm_l'] - V((xm, -ye, b.elbowz)); z += (b.A1 - v.length) * b.A1 / v.z
        z = lerp(z, HAUT, piste(t, (.88, 0), (M, 1))); P = corps(z, yt, dx, -1.5 * r, -6.5 * r, lerp(-6, -8, t / M)); return P.but(al=bras(g, P, 'l'), ar=bras(d, P, 'r'))
    PB, PH = .30, .30; R = PB + 2 * M + PH                                                       # pauses en bas et en haut
    def rep(t):                                                                                  # la main droite mène la montée, le coude droit mène la descente
        if t < PB / 2: return montee(0)
        t -= PB / 2
        if t < M: return montee(t)
        t -= M
        if t < PH: return montee(M)
        t -= PH; return montee(max(0, M - t)).mirror()
    def f(b, w): t = (w % 1) * 2 * R; return rep(t) if t < R else rep(t - R).mirror()
    return Clip(fn=f, dur=2 * R, view=58, elev=12, props=[Prop('tapis', at=(0, yt * .5 + .12 * b.u, 0), size=(.80, 1.95 * b.u, .012))])
