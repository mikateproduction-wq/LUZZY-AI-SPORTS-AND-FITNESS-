"""Page de contrôle autonome : les 150 animations avec le vrai lecteur de l'app. Usage : python3 viewer/galerie.py -> apercu_web/LUZZY-150-animations-3D.html"""
import os; RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import json, base64, html
R = RACINE + '/'; os.makedirs(R + 'apercu_web', exist_ok=True); b = lambda f: base64.b64encode(open(f'{R}app3d/data/{f}.bin', 'rb').read()).decode()
E = json.load(open(R + 'exercises.json')); L = {'beginner': 'Débutant', 'intermediate': 'Intermédiaire', 'advanced': 'Avancé', 'expert': 'Expert', 'extreme': 'Extrême'}
data = [dict(id=e['id'], n=e['name'], d=L.get(e['difficulty'], e['difficulty']), i=e['instructions'], c=b(e['id'])) for e in E]
P = '''<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LUZZY AI : 150 animations 3D</title><style>
*{box-sizing:border-box}body{margin:0;font:16px/1.45 system-ui,sans-serif;background:#f4f5f7;color:#15181d}main{max-width:1040px;margin:auto;padding:16px;display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}
@media(min-width:820px){main{grid-template-columns:minmax(0,1.35fr) minmax(0,1fr)}}h1{font-size:20px;margin:0}iframe{width:100%;height:min(56vh,480px);border:0;border-radius:14px;background:#fff;display:block}
.bar{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}button,input{font:inherit;min-height:44px;border-radius:10px;border:1px solid #c9ced6;background:#fff;color:inherit;padding:0 14px}button{cursor:pointer}button[aria-pressed=true]{background:#c43d0c;border-color:#c43d0c;color:#fff}
:focus-visible{outline:3px solid #1d5fd1;outline-offset:2px}input{width:100%}ul{list-style:none;margin:8px 0 0;padding:0;max-height:62vh;overflow:auto;background:#fff;border-radius:14px}li button{width:100%;text-align:left;border:0;border-radius:0;border-bottom:1px solid #eceef1;display:flex;justify-content:space-between;gap:12px;align-items:center}li small{color:#5a626e}li button[aria-current=true]{background:#fdebe3}ol{padding-left:22px}p{margin:4px 0;color:#5a626e}</style></head><body><main>
<section><h1 id="t"></h1><p id="s"></p><iframe id="f" title="Animation 3D de l'exercice"></iframe><div class="bar"><button id="h" aria-pressed="true">Homme</button><button id="w" aria-pressed="false">Femme</button><button id="p">Précédent</button><button id="x">Suivant</button></div><ol id="i"></ol></section>
<section><label for="q">Chercher un exercice</label><input id="q" type="search" placeholder="Nom ou code (ex. squat, b01)"><ul id="l"></ul></section></main><script>
const D=__D__,B=__B__,V=__V__;const $=i=>document.getElementById(i);let k=0,who='homme',ok=0;const f=$('f'),post=(c,...a)=>f.contentWindow.postMessage({luzzy:c,args:a},'*');
function show(n){k=(n+D.length)%D.length;const e=D[k];$('t').textContent=e.n;$('s').textContent=(k+1)+' / '+D.length+' · '+e.id+' · '+e.d;$('i').replaceChildren(...e.i.map(x=>{const l=document.createElement('li');l.textContent=x;return l}));if(ok){post('clip',e.c);post('who',who)}for(const b of $('l').querySelectorAll('button')){const c=b.dataset.k==k;b.setAttribute('aria-current',c)}}
function sel(w){who=w;$('h').setAttribute('aria-pressed',w=='homme');$('w').setAttribute('aria-pressed',w=='femme');post('who',w)}
function list(){const q=$('q').value.trim().toLowerCase();$('l').replaceChildren(...D.map((e,j)=>[e,j]).filter(([e])=>!q||(e.n+' '+e.id).toLowerCase().includes(q)).map(([e,j])=>{const l=document.createElement('li'),b=document.createElement('button'),s=document.createElement('small');b.dataset.k=j;b.append(e.n);s.textContent=e.id;b.append(s);b.setAttribute('aria-current',j==k);b.onclick=()=>show(j);l.append(b);return l}))}
addEventListener('message',m=>{if(m.source!==f.contentWindow)return;window.log=(window.log||[]);window.log.push(m.data);let d;try{d=JSON.parse(m.data)}catch{return}if(d.type=='boot'&&!ok){ok=1;post('body','homme',B.homme);post('body','femme',B.femme);show(k)}});
$('h').onclick=()=>sel('homme');$('w').onclick=()=>sel('femme');$('p').onclick=()=>show(k-1);$('x').onclick=()=>show(k+1);$('q').oninput=list;list();show(0);f.srcdoc=V;
</script></body></html>'''
j = lambda o: json.dumps(o, ensure_ascii=False).replace('</', '<\\/')
s = P.replace('__D__', j(data)).replace('__B__', j(dict(homme=b('homme'), femme=b('femme')))).replace('__V__', j(open(R + 'viewer/viewer.html').read()))
open(R + 'apercu_web/LUZZY-150-animations-3D.html', 'w').write(s); print(len(s) // 1024, 'Ko')
