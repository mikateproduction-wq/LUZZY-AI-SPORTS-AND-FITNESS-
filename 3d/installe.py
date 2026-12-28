"""Copie dans l'app les fichiers 3D exportés et génère la table des clips. Un export partiel ne retire aucune animation déjà installée."""
import os, shutil, json
RACINE = os.path.dirname(os.path.abspath(__file__)); S = RACINE + '/app3d/data/'; APP = RACINE + '/../expo/'; A = APP + 'assets/exercise3d/'
ids = [e['id'] for e in json.load(open(RACINE + '/exercises.json'))]; os.makedirs(A + 'clips', exist_ok=True)
for src, dst in [(RACINE + '/viewer/viewer.html', A)] + [(S + n + '.bin', A) for n in ('homme', 'femme')] + [(S + i + '.bin', A + 'clips/') for i in ids]:
    if os.path.exists(src): shutil.copy(src, dst)
ok = [i for i in ids if os.path.exists(f'{A}clips/{i}.bin')]; manque = [i for i in ids if i not in ok]
open(APP + 'constants/exercise3dClips.ts', 'w').write("/** Généré par le pipeline 3D (dossier 3d/) : une animation par exercice, homme et femme dans le même fichier. */\nexport const EXERCISE_3D_CLIPS: Record<string, number> = {\n" + ''.join(f"  {i}: require('@/assets/exercise3d/clips/{i}.bin') as number,\n" for i in ok) + "};\n")
print(len(ok), 'clips', sum(os.path.getsize(f'{A}clips/{i}.bin') for i in ok) // 1024, 'Ko', '| manquants :', manque or 'aucun')
