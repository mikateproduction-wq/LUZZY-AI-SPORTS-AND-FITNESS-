# Animations 3D des exercices

Ce dossier fabrique les 150 animations de l'app (un homme et une femme par exercice). L'app n'utilise que le résultat, copié dans `expo/assets/exercise3d/`. Rien d'ici n'est embarqué dans l'APK.

## Contenu
- `ex/<id>.py` : le mouvement de chaque exercice. C'est le fichier à modifier pour corriger une animation.
- `lots/` et `exercises.json` : fiches des exercices (instructions de l'app).
- `lib/` : moteur d'animation, poses, accessoires, contrôle automatique, rendu de contrôle, panneau Blender.
- `personnages.blend` : l'homme et la femme avec leur squelette.
- `viewer/` : lecteur 3D affiché par l'app (three.js, hors connexion).
- `GUIDE.md` : comment écrire et juger un mouvement.

## Installation (Linux ou WSL, Python 3.13, Node, gcc)
```
cd 3d
python3.13 -m venv venv && venv/bin/pip install -r requirements.txt
cd viewer && npm ci && npm run build && cd ..
```

## Corriger un exercice
```
venv/bin/python apercu.py b05            # contrôle + planche sheets/b05_homme.png
venv/bin/python apercu.py b05 --femme
venv/bin/python export_app.py b05        # export pour l'app
python3 installe.py                      # copie dans expo/ et régénère la table des clips
```
`export_app.py modeles` réexporte les deux personnages. Quand tous les exercices sont exportés, `python3 viewer/galerie.py` crée une page de contrôle et `venv/bin/python lib/make_blend.py` crée le fichier Blender complet avec le panneau LUZZY.

## Licences
- Personnages construits avec MPFB2 / MakeHuman, ressources CC0. `lib/make_chars.py` sert seulement à les reconstruire et demande l'extension MPFB2 dans Blender.
- three.js et fflate : licence MIT, mention conservée dans `viewer.html`.
