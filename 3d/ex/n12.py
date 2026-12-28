from poses import *
DOIGTS = tuple(f'{f}_0{i}_{s}' for f in FINGERS + ('thumb',) for i in (1, 2, 3) for s in 'lr') + ('hand_l', 'hand_r')
# Réglages propres à chaque morphologie : rotation, inclinaison et bascule du buste ; mains au sol (dehors, avant), leur orientation (cap, pente, roulis) ; coudes proche et lointain ; mains au centre (avant, haut).
REGLAGE = {'homme': dict(rot=50, yaw=4.5, bend=10, roll=3.2, sol=(.285, .05), cap=24, pente=-34, roulis=-38, pres=(1, -.55, .85), loin=(.7, -.07, .23), mi=(.9, -.35, -.20), centre=(.17, .51), p=2.7),
           'femme': dict(rot=55, yaw=4.5, bend=13.5, roll=4, sol=(.27, -.08), cap=30, pente=-40, roulis=-60, pres=(1, -.79, .95), loin=(.7, .50, -.24), mi=(.9, -.35, -.38), centre=(.18, .47), p=2.0)}

def clip(b):
    u, P, g = b.u, -43, REGLAGE[b.name]; j = Leg(95, 2, 3, 74, 22)                  # buste incliné en arrière, pieds levés, tibias presque à l'horizontale
    def pose(k, zs):
        """k = -1 (droite) à 1 (gauche). Le buste tourne, dos droit ; les paumes jointes passent au-dessus des cuisses et touchent le sol à côté de la hanche."""
        a, sg = abs(k), 1 if k >= 0 else -1; be, az, ro = rad(lerp(14, g['pente'], a ** 1.5)), rad(g['cap'] * k), rad(g['roulis']) * a ** 1.5 * sg
        d = V((math.cos(be) * math.sin(az), math.cos(be) * math.cos(az), math.sin(be))); lat = V((math.cos(az), -math.sin(az), 0)); n = -(lat * math.cos(ro) + lat.cross(d) * math.sin(ro))
        pole = lambda o: tuple(lerp(m, x, a) for m, x in zip(g['mi'], o)); pres, loin = pole(g['pres']), pole(g['loin'])
        x, y, z = g['sol'][0] * u * k * (1 + .16 * (1 - a * a)), lerp(g['centre'][0], g['sol'][1], a * a) * u, lerp(g['centre'][1] * u, zs, a ** g['p'])
        return Pose(hips=(0, 0, .11), pitch=P, yaw=g['yaw'] * k, roll=g['roll'] * k, spine=(1, g['bend'] * k, g['rot'] * k), neck=(12, -8 * k, 8 * k), rest=('fesses',), l=j, r=copy.deepcopy(j),
                    al=Hand((x, y, z), dir=tuple(d), normal=tuple(n), elbow=pres if k > 0 else loin, curl=.05), ar=Hand((-x, y, z), dir=(-d.x, d.y, d.z), normal=(n.x, -n.y, -n.z), elbow=loin if k > 0 else pres, curl=.05))
    z = .10
    for _ in range(3): R, q = b.solve([(pose(1, z), 1)]); z -= float(b.skin(R, q, np.isin(b.domb, [b.gi[o] for o in DOIGTS]))[:, 2].min()) - .002      # hauteur qui pose les mains au sol
    return Clip(fn=lambda b, v: pose(math.sin(math.pi / 2 * math.sin(2 * math.pi * v)), z), dur=3.8, view=0, elev=16, props=[Prop('tapis', at=(0, .10, 0), size=(.95, 1.5, .012))])      # ralentit et marque le contact de chaque côté
