from poses import *

def clip(b):
    """Bras levé, coude plié derrière la tête, main entre les omoplates ; l'autre main pousse doucement le coude vers l'arrière."""
    u = b.u; gros = b.thighr > .1
    dt = debout(b, ecart=.12, yaw=8)
    def dos_(z, pole): return Hand((.035 * u, -.112 if gros else -.100, z * u), 'poitrine', dir=(-.12, .06, -1), normal=(0, 1, .04), elbow=pole, curl=.06)
    def prise(p, haut=0):
        """Main droite sur le dessus et le devant du coude gauche."""
        q = b.solve([(p, 1)])[1]; Q, o = b.F['poitrine']; E = Q.transposed() @ (q['lowerarm_l'] - o)
        return Hand((-E.x + .005, -E.y + .020 * u, E.z + (.052 if gros else .040) + haut), 'poitrine', dir=(-1, .05, -.10), normal=(-.10, -.30, -1), elbow=(1, -.95 if gros else -1.25, .60), curl=.28)
    nq = (6 if gros else 9, 0, 0)
    leve = dt.but(al=Arm(166, 6, 0, 22, curl=.1), ar=Arm(0, 24, 20, 30))
    plie = dt.but(neck=nq, al=dos_(.015 if gros else .048, (.30, .30, 1)), ar=Arm(4, 100, 78, 70, curl=.1))
    pousse = dt.but(neck=nq, al=dos_(-.020 if gros else .014, (.34, -.06, 1)))
    pret, tenu, etire = plie.but(ar=prise(plie, .06)), plie.but(ar=prise(plie)), pousse.but(ar=prise(pousse))
    un = [K(.2, dt), K(1.05, leve), K(1.75, plie), K(2.30, pret), K(2.50, tenu), K(3.30, etire), K(5.30, etire), K(5.70, tenu), K(5.92, pret), K(6.32, plie), K(6.85, leve), K(7.45, dt)]
    return Clip([K(0, dt)] + un + [K(k.t + 7.45, k.pose.mirror(), k.ease) for k in un], view=155, breathe=1)
