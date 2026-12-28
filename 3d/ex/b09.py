from poses import *
def clip(b):
    pied = Plant(b.hipw + .01, b.leg * .52, yaw=2, knee=(.05, .3, 1))   # pieds à la largeur du bassin, genoux au-dessus des pieds
    bas = pont(b, .08 if b.name == 'femme' else 0, l=pied, r=pied); haut = pont(b, 1, neck=(59, 0, 0), l=pied, r=pied)      # nuque longue : la tête reste posée sur le tapis
    return Clip([K(0, bas), K(1.2, haut), K(2.6, haut), K(4.0, bas), K(4.5, bas)], view=70, props=[Prop('tapis')])
