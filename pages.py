"""Pages HTML de l'application (mobile d'abord). Aucune ressource externe : tout est dans ce fichier,
l'application marche donc même sans Internet (Wi-Fi de la salle, point d'accès du PC)."""

STYLE = """
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0f1d1a"><link rel="manifest" href="/manifest.json">
<style>
/* Idée : le tableau noir de la salle. Fond ardoise, texte à la craie, code en jaune craie. */
:root{--bg:#f2f5f1;--card:#ffffff;--text:#13221e;--mut:#5b716a;--line:#d6dfda;--accent:#b8860b;--ok:#17724a;--okbg:#dff3e8;--bad:#b3261e;--badbg:#fbe0dc;--warn:#8a5a00;--warnbg:#fdecc8;
 --board:#0f1d1a;--board2:#16302a;--chalk:#f2eee3;--yellow:#f3cf5b;--field:#ffffff;--ring:#17724a}
body.sombre{--bg:#0f1d1a;--card:#152824;--text:#f2eee3;--mut:#93b3a9;--line:#2a4a43;--accent:#f3cf5b;--ok:#62d6a0;--okbg:rgba(98,214,160,.12);--bad:#ff7466;--badbg:rgba(255,116,102,.13);--warn:#f4a93d;--warnbg:rgba(244,169,61,.13);--field:#0f1d1a;--ring:#62d6a0}
@media (prefers-color-scheme:dark){body:not(.sombre):not(.clair){--bg:#0f1d1a;--card:#152824;--text:#f2eee3;--mut:#93b3a9;--line:#2a4a43;--accent:#f3cf5b;--ok:#62d6a0;--okbg:rgba(98,214,160,.12);--bad:#ff7466;--badbg:rgba(255,116,102,.13);--warn:#f4a93d;--warnbg:rgba(244,169,61,.13);--field:#0f1d1a;--ring:#62d6a0}}
*{box-sizing:border-box}
body{margin:0;font-family:"Segoe UI",system-ui,-apple-system,Roboto,sans-serif;background:var(--bg);color:var(--text);min-height:100vh;
 background-image:radial-gradient(1200px 500px at 50% -120px,rgba(255,255,255,.07),transparent)}
body.sombre{background-image:radial-gradient(1000px 520px at 50% -140px,rgba(243,207,91,.08),transparent),repeating-linear-gradient(115deg,rgba(255,255,255,.012) 0 2px,transparent 2px 7px)}
.mono{font-family:"Cascadia Mono",Consolas,"SF Mono",ui-monospace,monospace}
.bar{background:var(--board);color:var(--chalk);padding:14px max(16px,env(safe-area-inset-left)) 14px max(16px,env(safe-area-inset-right));border-bottom:3px solid var(--yellow);display:flex;align-items:center;gap:12px}
.bar .logo{flex:none;width:38px;height:38px}
.bar h1{margin:0;font-size:1.1rem;line-height:1.2;letter-spacing:.01em}
.bar small{display:block;color:#9fc0b5;font-size:.8rem;margin-top:2px}
.bar .droite{margin-left:auto;display:flex;gap:8px;align-items:center}
.live{display:inline-flex;align-items:center;gap:7px;font-size:.78rem;font-weight:700;letter-spacing:.08em;color:#ff8f84;border:1px solid rgba(255,143,132,.5);padding:4px 10px;border-radius:99px}
.live i{width:8px;height:8px;border-radius:50%;background:#ff5a4d;animation:pulse 1.4s infinite}
.live.off{color:#9fc0b5;border-color:rgba(159,192,181,.4)}.live.off i{background:#9fc0b5;animation:none}
@keyframes pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.35;transform:scale(.8)}}
.tls{display:inline-flex;align-items:center;gap:6px;font-size:.75rem;color:#bfe3d6;border:1px solid rgba(191,227,214,.35);padding:4px 10px;border-radius:99px;white-space:nowrap}
main{max-width:980px;margin:0 auto;padding:18px max(16px,env(safe-area-inset-left)) 40px max(16px,env(safe-area-inset-right));display:flex;flex-direction:column;gap:16px}
.carte{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;min-width:0}
.carte h2{margin:0 0 12px;font-size:.78rem;letter-spacing:.12em;text-transform:uppercase;color:var(--mut);font-weight:700}
label{display:block;margin:14px 0 6px;font-weight:600;font-size:.92rem}
input{width:100%;padding:14px;font-size:1.05rem;border:1.5px solid var(--line);border-radius:12px;background:var(--field);color:var(--text);font-family:inherit}
input:focus{outline:3px solid rgba(243,207,91,.55);border-color:var(--accent)}
button{font:inherit;font-weight:600;padding:13px 18px;border:0;border-radius:12px;background:var(--board);color:var(--chalk);cursor:pointer;margin:8px 8px 0 0}
body.sombre button{background:#21443b}
button:focus-visible{outline:3px solid var(--yellow);outline-offset:2px}
button.vert{background:var(--ok);color:#fff}body.sombre button.vert{background:#2f9e6e;color:#fff}
button.rouge{background:var(--bad);color:#fff}body.sombre button.rouge{background:#c8453a}
button.gris{background:transparent;color:var(--text);border:1.5px solid var(--line)}
button.plein{width:100%;margin:18px 0 0;padding:16px;font-size:1.05rem}
.msg{padding:13px 14px;border-radius:12px;margin-top:14px;font-weight:600}
.ok{background:var(--okbg);color:var(--ok)}.ko{background:var(--badbg);color:var(--bad)}.warn{background:var(--warnbg);color:var(--warn)}
small.g,.g{color:var(--mut)}
.pill{display:inline-block;padding:2px 11px;border-radius:99px;font-size:.8rem;font-weight:700}
.p-annule{background:var(--badbg);color:var(--bad);text-decoration:line-through}.p-ok{background:var(--okbg);color:var(--ok)}.p-retard{background:var(--warnbg);color:var(--warn)}
/* page professeur */
.scene{display:grid;grid-template-columns:minmax(0,1fr) 150px;gap:18px;align-items:center}
.codeblock .lab{font-size:.78rem;letter-spacing:.14em;text-transform:uppercase;color:var(--mut);font-weight:700}
.code{font-family:"Cascadia Mono",Consolas,ui-monospace,monospace;font-size:min(17vw,7.2rem);font-weight:700;letter-spacing:.06em;line-height:1.05;color:var(--yellow);margin:4px 0;font-variant-numeric:tabular-nums;text-shadow:0 0 24px rgba(243,207,91,.18);white-space:nowrap}
.anneau{position:relative;width:150px;height:150px;justify-self:center}
.anneau svg{transform:rotate(-90deg);width:100%;height:100%}
.anneau circle{fill:none;stroke-width:9}
.anneau .fond{stroke:var(--line)}
.anneau .arc{stroke:var(--ring);stroke-linecap:round;stroke-dasharray:326.7;stroke-dashoffset:0;transition:stroke-dashoffset 1s linear,stroke .3s}
.anneau.vite .arc{stroke:var(--bad)}
.anneau b{position:absolute;inset:0;display:grid;place-items:center;font-size:2.4rem;font-variant-numeric:tabular-nums}
.anneau em{position:absolute;left:0;right:0;bottom:34px;text-align:center;font-style:normal;font-size:.7rem;letter-spacing:.1em;color:var(--mut)}
@media(max-width:640px){.scene{grid-template-columns:minmax(0,1fr)}.anneau{width:110px;height:110px}.anneau b{font-size:1.8rem}.anneau em{bottom:22px}}
.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px}
.kpi b{display:block;font-size:2rem;line-height:1.1;font-variant-numeric:tabular-nums}
.kpi span{font-size:.78rem;letter-spacing:.1em;text-transform:uppercase;color:var(--mut);font-weight:700}
.kpi.k1 b{color:var(--ok)}.kpi.k2 b{color:var(--warn)}.kpi.k3 b{color:var(--bad)}
.dessous{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:16px}
@media(max-width:820px){.dessous{grid-template-columns:minmax(0,1fr)}}
.tablewrap{overflow-x:auto}
table{width:100%;border-collapse:collapse}
th{font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;color:var(--mut);text-align:left;padding:6px 8px;border-bottom:1px solid var(--line)}
td{padding:10px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
.av{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:50%;background:var(--board2);color:var(--yellow);font-size:.75rem;font-weight:700;margin-right:10px;vertical-align:middle}
.vide{padding:22px 8px;text-align:center;color:var(--mut)}
.term{background:#0a1412;color:#cfe3dc;border-radius:12px;padding:12px 14px;font-family:"Cascadia Mono",Consolas,ui-monospace,monospace;font-size:12.5px;line-height:1.75;min-height:210px;max-height:290px;overflow:auto;border:1px solid #1d332d}
.term div{white-space:nowrap}.term .m{color:#ff8a7e;font-weight:700}.term .b{color:#6ee0a8}.term .n{color:#8fb0a6}
.chaine{display:flex;align-items:center;flex-wrap:wrap;gap:0;margin:2px 0 14px;row-gap:8px}
.chaine .bl{width:20px;height:20px;border-radius:5px;background:var(--ok);flex:none;opacity:.92}
.chaine .bl.x{background:var(--bad)}
.chaine .lien{width:9px;height:3px;background:var(--ok);flex:none;opacity:.6}.chaine .lien.x{background:var(--bad)}
.chaine .reste{font-size:.8rem;color:var(--mut);margin-right:8px}
.actions{display:flex;flex-wrap:wrap}
.reseau{display:flex;align-items:center;gap:8px;margin-top:10px;color:var(--mut);font-size:.9rem}
.reseau svg{flex:none}
.seancehead{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;justify-content:space-between}
.seancehead .nom{font-size:1.35rem;font-weight:700}
.seancehead input{max-width:320px}
/* page étudiant */
.hero{background:var(--board);color:var(--chalk);padding:6px max(16px,env(safe-area-inset-left)) 30px max(16px,env(safe-area-inset-right))}
.hero .in{max-width:520px;margin:0 auto}
.hero .etat{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14);border-radius:14px;padding:14px 16px;margin-top:6px}
.hero .etat b{font-size:1.05rem}.hero .etat small{display:block;color:#a9c9be;margin-top:3px}
.etu{max-width:520px;margin:-18px auto 0;padding:0 max(16px,env(safe-area-inset-left)) 40px max(16px,env(safe-area-inset-right))}
.champcode{font-family:"Cascadia Mono",Consolas,ui-monospace,monospace;font-size:2rem;font-weight:700;text-align:center;letter-spacing:.45em;padding:16px 8px 16px calc(8px + .45em)}
.ticket{position:relative;background:var(--card);border:1px solid var(--line);border-radius:18px;overflow:hidden;animation:monte .5s ease-out}
@keyframes monte{from{transform:translateY(14px);opacity:0}to{transform:none;opacity:1}}
.ticket .haut{background:var(--board);color:var(--chalk);padding:20px 18px;display:flex;gap:14px;align-items:center}
.ticket .rond{flex:none;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;background:#2f9e6e}
.ticket.retard .rond{background:#d98e1f}
.ticket .haut h3{margin:0;font-size:1.15rem}.ticket .haut small{color:#a9c9be}
.ticket .perfo{position:relative;height:0;border-top:2px dashed var(--line);margin:0 18px}
.ticket .perfo::before,.ticket .perfo::after{content:"";position:absolute;top:-13px;width:24px;height:24px;border-radius:50%;background:var(--bg);border:1px solid var(--line)}
.ticket .perfo::before{left:-30px}.ticket .perfo::after{right:-30px}
.ticket .bas{padding:18px;display:grid;grid-template-columns:1fr 1fr;gap:14px 12px}
.ticket .bas span{display:block;font-size:.7rem;letter-spacing:.12em;text-transform:uppercase;color:var(--mut);font-weight:700}
.ticket .bas b{font-size:1rem;word-break:break-word}
.ticket .pied{padding:0 18px 16px;color:var(--mut);font-size:.82rem}
/* login */
.login{max-width:420px;margin:9vh auto 0;padding:0 16px}
.login .cadenas{width:54px;height:54px;border-radius:16px;background:var(--board2);display:grid;place-items:center;margin-bottom:14px;border:1px solid var(--line)}
.login input{font-family:"Cascadia Mono",Consolas,ui-monospace,monospace;font-size:1.6rem;letter-spacing:.5em;text-align:center}
/* page attaque */
.cartes{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
button.atk{display:block;text-align:left;width:100%;margin:0;padding:16px;border-radius:14px;background:var(--card);color:var(--text);border:1.5px solid var(--line)}
body.sombre button.atk{background:var(--card)}
button.atk:hover{border-color:var(--bad)}
button.atk .n{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:8px;background:var(--badbg);color:var(--bad);font-size:.85rem;font-weight:800;margin-right:8px}
button.atk b{font-size:1rem}
button.atk span.d{display:block;margin-top:6px;font-weight:400;color:var(--mut);font-size:.88rem;line-height:1.4}
.journal-attaque .msg{margin-top:8px;font-weight:500;font-size:.93rem}
</style>
"""

LOGO = '<svg class="logo" viewBox="0 0 40 40" aria-hidden="true"><rect x="2" y="2" width="36" height="36" rx="10" fill="#16302a" stroke="#f3cf5b" stroke-width="2"/><path d="M20 9l9 3.4v7.2c0 5.2-3.6 9.2-9 11.4-5.4-2.2-9-6.2-9-11.4v-7.2z" fill="none" stroke="#f3cf5b" stroke-width="2" stroke-linejoin="round"/><path d="M15.5 20.2l3.3 3.3 6-6.6" fill="none" stroke="#f2eee3" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
CADENAS = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="10" width="16" height="11" rx="2.5"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg>'
WIFI = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 9a15 15 0 0 1 20 0"/><path d="M5.5 12.8a10 10 0 0 1 13 0"/><path d="M9 16.4a5 5 0 0 1 6 0"/><circle cx="12" cy="20" r="1" fill="currentColor"/></svg>'


CMAC_JS = r'''/* AES-128 + AES-CMAC écrits à la main (comme crypto_maison.py), pour que le téléphone calcule sa signature. */
const AESJS=(()=>{
function gm(a,b){let p=0;for(let i=0;i<8;i++){if(b&1)p^=a;const h=a&128;a=(a<<1)&255;if(h)a^=27;b>>=1;}return p;}
const SB=new Uint8Array(256);for(let x=0;x<256;x++){let v=0;if(x){for(let y=1;y<256;y++)if(gm(x,y)===1){v=y;break;}}
 let r=v;for(let k=1;k<=4;k++)r^=((v<<k)|(v>>(8-k)))&255;SB[x]=r^99;}
function expand(key){const w=[];for(let i=0;i<4;i++)w.push(key.slice(4*i,4*i+4));let rc=1;
 for(let i=4;i<44;i++){let t=w[i-1].slice();if(i%4===0){t=[SB[t[1]]^rc,SB[t[2]],SB[t[3]],SB[t[0]]];rc=gm(rc,2);}
  w.push(w[i-4].map((b,j)=>b^t[j]));}
 return w;}
function enc(blk,w){const s=Array.from(blk);const ark=r=>{for(let c=0;c<4;c++)for(let j=0;j<4;j++)s[4*c+j]^=w[4*r+c][j];};
 ark(0);for(let r=1;r<=10;r++){for(let i=0;i<16;i++)s[i]=SB[s[i]];
  const t=s.slice();for(let c=0;c<4;c++)for(let j=0;j<4;j++)s[4*c+j]=t[4*((c+j)%4)+j];
  if(r<10)for(let c=0;c<4;c++){const a=s.slice(4*c,4*c+4);
   s[4*c]=gm(a[0],2)^gm(a[1],3)^a[2]^a[3];s[4*c+1]=a[0]^gm(a[1],2)^gm(a[2],3)^a[3];
   s[4*c+2]=a[0]^a[1]^gm(a[2],2)^gm(a[3],3);s[4*c+3]=gm(a[0],3)^a[1]^a[2]^gm(a[3],2);}
  ark(r);}
 return Uint8Array.from(s);}
function dbl(b){const o=new Uint8Array(16);for(let i=0;i<16;i++)o[i]=((b[i]<<1)|(i<15?b[i+1]>>7:0))&255;if(b[0]&128)o[15]^=0x87;return o;}
function cmac(key,msg){const w=expand(key),L=enc(new Uint8Array(16),w),K1=dbl(L),K2=dbl(K1);
 const n=Math.max(1,Math.ceil(msg.length/16)),full=msg.length>0&&msg.length%16===0,d=(n-1)*16;let last=new Uint8Array(16);
 if(full){for(let i=0;i<16;i++)last[i]=msg[d+i]^K1[i];}
 else{const rest=msg.slice(d);last.set(rest);last[rest.length]=0x80;for(let i=0;i<16;i++)last[i]^=K2[i];}
 let x=new Uint8Array(16);for(let b=0;b<n-1;b++){const t=new Uint8Array(16);for(let i=0;i<16;i++)t[i]=x[i]^msg[16*b+i];x=enc(t,w);}
 const t=new Uint8Array(16);for(let i=0;i<16;i++)t[i]=x[i]^last[i];return enc(t,w);}
const hex=u=>Array.from(u).map(b=>b.toString(16).padStart(2,'0')).join('');
const unhex=h=>Uint8Array.from(h.match(/../g).map(x=>parseInt(x,16)));
return {cmac,hex,unhex,signature:(cleHex,cne,code)=>hex(cmac(unhex(cleHex),new TextEncoder().encode('PRES'+cne+code))).slice(0,16)};
})();
'''


def barre(titre, sous, droite=""):
    return f'<div class="bar">{LOGO}<div><h1>{titre}</h1><small>{sous}</small></div><div class="droite">{droite}</div></div>'


PAGE_ETUDIANT = ("""<!doctype html><html lang="fr"><head><title>Présence en classe</title>%%STYLE%%</head><body>
<div class="hero"><div class="in">
%%BARRE%%
<div class="etat" id="etat">Chargement…</div>
</div></div>
<div class="etu">
<div class="carte" id="inscarte" style="display:none"><form id="fi" autocomplete="off">
<h2>Première fois : inscris ce téléphone</h2>
<p class="g" style="margin:0 0 4px;font-size:.9rem">Le serveur te donne <b>ta propre clé secrète AES</b>. Elle reste dans ce téléphone et signe chacune de tes présences. À faire une seule fois, en salle.</p>
<label for="inom">Nom et prénom</label><input id="inom" required maxlength="60" autocomplete="name" placeholder="ex. Sara Alami">
<label for="icne">Numéro étudiant (CNE)</label><input id="icne" required maxlength="20" placeholder="ex. K123456">
<button type="submit" class="plein">Inscrire mon téléphone</button></form><div id="irep"></div></div>
<div class="carte" id="formcarte"><form id="f" autocomplete="off">
<h2>Valider ma présence</h2>
<div id="moi" style="display:none;margin-bottom:6px"></div>
<div id="gid"><label for="nom">Nom et prénom</label><input id="nom" maxlength="60" autocomplete="name" placeholder="ex. Sara Alami">
<label for="cne">Numéro étudiant (CNE)</label><input id="cne" maxlength="20" placeholder="ex. K123456"></div>
<label for="code">Code affiché par le professeur</label>
<input id="code" class="champcode" required inputmode="numeric" pattern="[0-9]{6}" maxlength="6" placeholder="······" autocomplete="one-time-code">
<button type="submit" class="vert plein">Valider ma présence</button></form><div id="rep"></div></div>
<p class="g" style="font-size:.85rem;text-align:center;margin:6px 8px">Le code change toutes les 30 secondes et n'est visible que dans la salle.</p>
</div>
<script>
%%CMAC%%
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
let seanceNom='',cp=false;
function lire(){try{return JSON.parse(localStorage.getItem('eleve')||'null');}catch(e){return null;}}
function ecrire(v){try{if(v)localStorage.setItem('eleve',JSON.stringify(v));else localStorage.removeItem('eleve');}catch(e){}}
let memoire=null;
function moi(){return lire()||memoire;}
function vues(){const id=moi();
 $('inscarte').style.display=(cp&&!id)?'block':'none';
 $('formcarte').style.display=(cp&&!id)?'none':'block';
 $('gid').style.display=(cp&&id)?'none':'block';
 $('nom').required=$('cne').required=!(cp&&id);
 const m=$('moi');if(cp&&id){m.style.display='block';m.innerHTML='<div class="msg ok" style="margin:0">📱 Téléphone de <b>'+esc(id.nom)+'</b> · '+esc(id.cne)+'</div><a href="#" id="oubli" class="g" style="font-size:.82rem">Ce n\\'est pas moi / changer</a>';
  $('oubli').onclick=e=>{e.preventDefault();ecrire(null);memoire=null;vues();};}else m.style.display='none';}
async function etat(){const j=await (await fetch('/api/etat')).json();const e=$('etat');cp=!!j.cles_perso;vues();
 if(j.ouverte){seanceNom=j.nom;e.innerHTML='<b>'+esc(j.nom)+'</b> · séance en cours<small>Temps restant : '+j.restant_min+' min'+(j.reseau?' · réseau de la salle requis':'')+(j.fenetre_restante_s===0?' · <b>présences fermées</b>':(j.fenetre_restante_s>0?' · présences ouvertes encore '+Math.ceil(j.fenetre_restante_s/60)+' min':''))+'</small>';}
 else{e.innerHTML='<b>Aucune séance ouverte</b><small>Demande au professeur de démarrer la séance.</small>';}}
etat();setInterval(etat,15000);
$('code').addEventListener('input',()=>{$('code').value=$('code').value.replace(/\\D/g,'');});
$('fi').addEventListener('submit',async ev=>{ev.preventDefault();
 const r=await fetch('/api/inscription',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nom:$('inom').value.trim(),cne:$('icne').value.trim()})});
 const j=await r.json();const d=$('irep');
 if(r.ok){const v={nom:j.nom,cne:j.cne,cle:j.cle};memoire=v;ecrire(v);vues();}
 else{d.className='msg ko';d.textContent=j.message;}});
$('f').addEventListener('submit',async ev=>{ev.preventDefault();
 const id=moi();let nomv=$('nom').value.trim(),cnev=$('cne').value.trim();const corps={code:$('code').value};
 if(cp&&id){nomv=id.nom;cnev=id.cne;corps.tag=AESJS.signature(id.cle,cnev.toUpperCase(),corps.code);}
 corps.nom=nomv;corps.cne=cnev;
 const r=await fetch('/api/presence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(corps)});
 const j=await r.json();const d=$('rep');
 if(j.statut==='present'||j.statut==='retard'){
  const retard=j.statut==='retard';const h=new Date().toLocaleTimeString('fr-FR',{hour:'2-digit',minute:'2-digit',second:'2-digit'});
  $('formcarte').outerHTML='<div class="ticket '+(retard?'retard':'')+'" id="rep"><div class="haut"><div class="rond"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div><div><h3>'+(retard?'Présence enregistrée (retard)':'Présence enregistrée')+'</h3><small>'+(cp?'Signée avec la clé de ton téléphone':'Présence confirmée par le serveur')+'</small></div></div><div class="perfo"></div><div class="bas"><div><span>Étudiant</span><b>'+esc(nomv)+'</b></div><div><span>CNE</span><b>'+esc(cnev)+'</b></div><div><span>Séance</span><b>'+esc(seanceNom||'—')+'</b></div><div><span>Heure</span><b class="mono">'+h+'</b></div></div><div class="pied">Tu peux fermer cette page. Le professeur voit ton nom en direct.</div></div>';
 } else {d.className='msg '+(j.statut==='bloque'?'warn':'ko');d.textContent=j.message;$('code').value='';}});
</script></body></html>""").replace("%%CMAC%%", CMAC_JS).replace("%%STYLE%%", STYLE).replace("%%BARRE%%", barre("Présence en classe", "Code temporaire AES-CMAC", '<span class="tls">' + CADENAS + ' TLS 1.3</span>'))

PAGE_LOGIN = ("""<!doctype html><html lang="fr"><head><title>Professeur</title>%%STYLE%%</head><body class="sombre">
<div class="login">
<div class="cadenas">%%CADENAS%%</div>
<h1 style="margin:0 0 4px">Espace professeur</h1><p class="g" style="margin:0 0 18px">Entre le PIN affiché dans le terminal du serveur.</p>
<div class="carte"><form id="f"><label for="pin">Code PIN</label>
<input id="pin" inputmode="numeric" maxlength="6" required autocomplete="off" placeholder="······"><button type="submit" class="plein">Entrer</button></form><div id="rep"></div></div>
</div>
<script>document.getElementById('f').addEventListener('submit',async e=>{e.preventDefault();
const r=await fetch('/api/prof/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pin:document.getElementById('pin').value})});
if(r.ok)location.reload();else{const d=document.getElementById('rep');d.className='msg ko';d.textContent='PIN incorrect';}});</script></body></html>""").replace("%%STYLE%%", STYLE).replace("%%CADENAS%%", CADENAS.replace('width="14" height="14"', 'width="26" height="26"'))

PAGE_PROF = ("""<!doctype html><html lang="fr"><head><title>Professeur</title>%%STYLE%%</head><body class="sombre">
%%BARRE%%
<main>
<div class="carte" id="seance"></div>

<div class="carte" id="zonecode" style="display:none"><div class="scene">
 <div class="codeblock"><div class="lab">Code de présence</div><div class="code" id="code">--- ---</div>
  <small class="g" id="rest"></small><div id="fen" class="pill p-ok" style="margin-top:10px;display:none"></div></div>
 <div class="anneau" id="anneau"><svg viewBox="0 0 120 120"><circle class="fond" cx="60" cy="60" r="52"/><circle class="arc" id="arc" cx="60" cy="60" r="52"/></svg><b id="sec">30</b><em>SECONDES</em></div>
</div></div>

<div class="kpis">
 <div class="kpi k1"><b id="kp">0</b><span>Présents</span></div>
 <div class="kpi k2"><b id="kr">0</b><span>En retard</span></div>
 <div class="kpi k3"><b id="kf">0</b><span>Refus</span></div>
</div>

<div class="dessous">
 <div class="carte"><h2>Liste de présence</h2><div class="tablewrap"><table id="liste"><thead><tr><th>Étudiant</th><th>CNE</th><th>Heure</th><th>Statut</th></tr></thead><tbody></tbody></table></div></div>
 <div class="carte"><h2>Journal en direct</h2><div class="term" id="direct"></div></div>
</div>

<div class="carte"><h2>Retardataire : ajout à la main</h2>
 <p class="g" style="margin:0 0 4px">Après la fermeture de la fenêtre, tu peux ajouter un élève toi-même. Il est marqué « en retard · manuel » et le journal le note.</p>
 <div class="seancehead" style="justify-content:flex-start"><input id="mn" placeholder="Nom et prénom" maxlength="60" style="max-width:240px" aria-label="Nom du retardataire"><input id="mc" placeholder="CNE" maxlength="20" style="max-width:150px" aria-label="CNE du retardataire"><button class="gris" onclick="ajoutManuel()" style="margin:0">Ajouter</button></div>
 <div id="mrep"></div></div>

<div class="carte"><h2>Contrôle surprise</h2>
 <p class="g" style="margin:0 0 4px">Tire 5 présents au hasard. Appelle-les dans la salle : si l'un d'eux est absent, sa présence est annulée.</p>
 <button class="gris" onclick="controle()" style="margin-top:6px">🎲 Tirer 5 étudiants au sort</button>
 <div id="tires"></div></div>

<div class="carte"><h2>Journal scellé · chaîne AES-CMAC</h2>
 <div class="chaine" id="chaine"></div>
 <div id="journal" class="msg ok" style="margin-top:0">—</div>
 <div class="actions"><button onclick="location='/api/export'" class="gris">Exporter la liste (CSV)</button><button onclick="location='/api/export_scelle'" class="gris">Export scellé (AES + RSA)</button>
 <button onclick="location='/attaque'" class="rouge">Mode attaque (démonstration)</button></div></div>
</main>
<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
async function post(u,d){const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d||{})});return r.json();}
const WIFI='%%WIFI%%';
let etatPrec=null;
function ui(j){const cle=j.ouverte?'ouverte:'+j.nom+':'+(j.reseau||''):'fermee';
 $('live').className='live'+(j.ouverte?'':' off');$('live').lastChild.textContent=j.ouverte?'SÉANCE EN COURS':'AUCUNE SÉANCE';
 if(cle!==etatPrec){etatPrec=cle;const s=$('seance');
  if(j.ouverte){s.innerHTML='<div class="seancehead"><div><h2 style="margin-bottom:4px">Séance en cours</h2><div class="nom">'+esc(j.nom)+'</div><small class="g">se termine dans <span id="rm"></span> min</small></div><div><button class="rouge" onclick="terminer()" style="margin:0">Terminer la séance</button></div></div>'
    +'<div class="reseau">'+WIFI+(j.reseau?'<span>Réseau de la salle : <b class="mono">'+esc(j.reseau)+'</b></span>':'<span>Aucune restriction de réseau</span>')+'</div>';
   $('zonecode').style.display='block';}
  else{s.innerHTML='<h2>Nouvelle séance</h2><div class="seancehead"><input id="ns" value="Cryptographie" aria-label="Nom de la séance"><label class="g" style="margin:0;font-size:.85rem">Fenêtre de présence (min)<input id="nf" type="number" min="1" max="90" value="15" style="width:90px;margin-left:8px;padding:10px"></label><button class="vert" onclick="demarrer()" style="margin:0">Démarrer la séance (90 min)</button></div>';$('zonecode').style.display='none';}}
 if(j.ouverte){const r=$('rm');if(r)r.textContent=j.restant_min;}}
async function demarrer(){await post('/api/seance/demarrer',{nom:$('ns').value,fenetre:parseInt($('nf').value)||0});tick();}
async function terminer(){if(confirm('Terminer la séance ?')){await post('/api/seance/terminer');tick();}}
function chaine(ok,nb,faux){const max=26;const debut=Math.max(0,nb-max);let h='';
 if(nb===0){$('chaine').innerHTML='<span class="reste">aucune ligne pour le moment</span>';return;}
 if(debut>0)h+='<span class="reste">… '+debut+' lignes</span>';
 for(let i=debut;i<nb;i++){const x=!ok&&(i+1)>=faux;if(i>debut)h+='<span class="lien'+(x?' x':'')+'"></span>';h+='<span class="bl'+(x?' x':'')+'" title="ligne '+(i+1)+'"></span>';}
 $('chaine').innerHTML=h;}
async function tick(){const j=await (await fetch('/api/code')).json();ui(j);
 if(j.ouverte){$('code').textContent=j.code.slice(0,3)+' '+j.code.slice(3);$('rest').textContent='Il change toutes les 30 secondes · tu peux le lire à voix haute';
  const fr=j.fenetre_restante_s,fe=$('fen');
  if(fr===null||fr===undefined){fe.style.display='none';}
  else{fe.style.display='inline-block';
   if(fr>0){fe.className='pill p-ok';fe.textContent='Fenêtre de présence ouverte encore '+Math.floor(fr/60)+' min '+String(fr%60).padStart(2,'0')+' s';}
   else{fe.className='pill p-retard';fe.textContent='Fenêtre fermée : les présences ne sont plus acceptées';$('code').style.opacity=.25;}}
  if(fr!==0)$('code').style.opacity=1;
  $('sec').textContent=j.restant_s;$('arc').style.strokeDashoffset=(326.7*(1-j.restant_s/30)).toFixed(1);$('anneau').className='anneau'+(j.restant_s<=5?' vite':'');}
 const l=await (await fetch('/api/liste')).json();
 $('kp').textContent=l.presents;$('kr').textContent=l.retards;$('kf').textContent=l.refus;
 const tb=$('liste').querySelector('tbody');
 tb.innerHTML=l.lignes.length?l.lignes.map(x=>{const ini=esc(x.nom.split(/\\s+/).map(m=>m[0]||'').slice(0,2).join('').toUpperCase());
  return '<tr><td><span class="av">'+ini+'</span>'+esc(x.nom)+'</td><td class="mono">'+esc(x.cne)+'</td><td class="mono">'+esc(x.heure)+'</td><td><span class="pill '+(x.statut==='present'?'p-ok':x.statut==='annule'?'p-annule':'p-retard')+'">'+(x.statut==='present'?'présent':x.statut==='annule'?'annulé':'en retard')+'</span>'+(x.manuel?' <small class="g">manuel</small>':'')+'</td></tr>';}).join('')
  :'<tr><td colspan="4" class="vide">Personne n\\'a encore validé sa présence.</td></tr>';
 $('journal').className='msg '+(l.journal_ok?'ok':'ko');$('journal').style.marginTop='0';
 $('journal').textContent=l.journal_ok?'Journal intact ('+l.nb_lignes+' lignes scellées)':'JOURNAL FALSIFIÉ à la ligne '+l.journal_ligne;
 chaine(l.journal_ok,l.nb_lignes,l.journal_ligne);}
async function ajoutManuel(){const r=await fetch('/api/ajout_manuel',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nom:$('mn').value,cne:$('mc').value})});
 const j=await r.json();const d=$('mrep');d.className='msg '+(r.ok?'ok':'ko');d.textContent=j.message;if(r.ok){$('mn').value='';$('mc').value='';}tick();}
async function controle(){const j=await post('/api/controle');const t=$('tires');
 if(!j.tires.length){t.innerHTML='<div class="msg warn">Personne à contrôler pour le moment.</div>';return;}
 t.innerHTML=j.tires.map(x=>'<div class="msg ok" style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between" id="c_'+esc(x.cne)+'"><span><b>'+esc(x.nom)+'</b> <span class="mono">'+esc(x.cne)+'</span></span><span>'
  +'<button class="vert" data-cne="'+esc(x.cne)+'" style="margin:0 6px 0 0;padding:8px 14px" onclick="verdict(this.dataset.cne,true)">Présent ✔</button><button class="rouge" data-cne="'+esc(x.cne)+'" style="margin:0;padding:8px 14px" onclick="verdict(this.dataset.cne,false)">Absent ✘</button></span></div>').join('');}
async function verdict(cne,present){await post('/api/controle/resultat',{cne:cne,present:present});
 const e=document.getElementById('c_'+cne);if(e){e.className='msg '+(present?'ok':'ko');e.innerHTML='<b>'+esc(cne)+'</b> : '+(present?'confirmé dans la salle ✔':'absent, présence annulée ✘');}tick();}
async function direct(){const j=await (await fetch('/api/journal/recent')).json();
 $('direct').innerHTML=j.lignes.length?j.lignes.map(l=>{const mauvais=/ REFUS | BLOQUE | ABSENT /.test(l);const bon=/ PRESENT | RETARD | OK /.test(l);
  return '<div class="'+(mauvais?'m':bon?'b':'n')+'">'+(mauvais?'✘ ':bon?'✔ ':'· ')+esc(l)+'</div>';}).join(''):'<div class="n">En attente de tentatives…</div>';}
setInterval(direct,1000);direct();
tick();setInterval(tick,1000);
</script></body></html>""").replace("%%STYLE%%", STYLE).replace("%%BARRE%%", barre("Poste de contrôle", "Présence · code temporaire AES-CMAC", '<span class="live off" id="live"><i></i>AUCUNE SÉANCE</span><span class="tls">' + CADENAS + ' TLS 1.3</span>')).replace("%%WIFI%%", WIFI.replace("'", "\\'"))

PAGE_ATTAQUE = ("""<!doctype html><html lang="fr"><head><title>Mode attaque</title>%%STYLE%%</head><body class="sombre">
%%BARRE%%
<main>
<div class="carte"><h2>Choisis une attaque</h2>
<p class="g" style="margin:0 0 14px">Ces attaques passent par la <b>vraie</b> API de présence. Chacune doit être refusée. Pour de vraies attaques depuis un autre programme, lance <span class="mono">attaquant.py</span>.</p>
<div class="cartes">
<button class="atk" onclick="a1()"><b><span class="n">1</span>Code inventé</b><span class="d">Le pirate tape un code au hasard.</span></button>
<button class="atk" onclick="a2()"><b><span class="n">2</span>Ancien code (expiré)</b><span class="d">Un code vieux de 2 minutes, parfaitement valide à l'époque.</span></button>
<button class="atk" onclick="a3()"><b><span class="n">3</span>Rejouer une présence</b><span class="d">Il renvoie la requête d'un étudiant déjà présent.</span></button>
<button class="atk" onclick="a4()"><b><span class="n">4</span>Force brute (10 essais)</b><span class="d">Il essaie les codes à la suite, jusqu'au blocage.</span></button>
<button class="atk" onclick="a5()"><b><span class="n">5</span>Falsifier le journal</b><span class="d">Il modifie une ligne du journal scellé.</span></button>
<button class="atk" onclick="a6()"><b><span class="n">6</span>Ami absent (hors réseau)</b><span class="d">Bon code, mais depuis une adresse hors de la salle.</span></button>
<button class="atk" onclick="a7()"><b><span class="n">7</span>Valider pour un ami absent</b><span class="d">Bon code, mais sans la clé secrète du téléphone de l'ami.</span></button>
</div>
<button class="gris" onclick="location='/prof'">← Retour au poste de contrôle</button></div>
<div class="carte journal-attaque"><h2>Résultats</h2><div id="res"><div class="g">Aucune attaque lancée pour le moment.</div></div></div>
</main>
<script>
const R=document.getElementById('res');let premier=true;
function ajoute(html){if(premier){R.innerHTML='';premier=false;}R.insertAdjacentHTML('afterbegin',html);}
function ligne(t,j,attendu){const bon=(j.statut!=='present'&&j.statut!=='retard');ajoute('<div class="msg '+(bon?'ok':'ko')+'">'+t+' → '+(j.message||JSON.stringify(j))+(bon?' (attaque bloquée ✔)':' (ATTAQUE RÉUSSIE ✘)')+'</div>');}
async function pres(nom,cne,code){const r=await fetch('/api/presence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({nom,cne,code})});return r.json();}
async function a1(){ligne('Code inventé 123456',await pres('Pirate','X1','123456'));}
async function a2(){const o=await (await fetch('/api/attaque/ancien_code')).json();ligne('Ancien code '+o.code+' (il y a 2 minutes)',await pres('Pirate','X2',o.code));}
async function a3(){const l=await (await fetch('/api/liste')).json();if(!l.lignes.length){ajoute('<div class="msg warn">Il faut au moins un étudiant présent.</div>');return;}
 const e=l.lignes[0];const c=(await (await fetch('/api/code')).json()).code;ligne('Rejeu de la présence de '+e.nom,await pres(e.nom,e.cne,c));}
async function a4(){let blocs=0,derniere={};for(let i=0;i<10;i++){derniere=await pres('Pirate','X4','00000'+i);if(derniere.statut==='bloque')blocs++;}
 ligne('Force brute : 10 codes essayés, '+blocs+' bloqué(s) par la limite d\\'essais',derniere);}
async function a6(){const j=await (await fetch('/api/attaque/hors_reseau')).json();
 if(!j.actif){ajoute('<div class="msg warn">'+j.message+'</div>');return;}
 ajoute('<div class="msg '+(j.bloque?'ok':'ko')+'">Ami absent avec le BON code '+j.code_utilise+' depuis une IP hors salle → '+j.message+(j.bloque?' (attaque bloquée ✔)':' (ATTAQUE RÉUSSIE ✘)')+'</div>');}
async function a7(){const l=await (await fetch('/api/liste')).json();const c=(await (await fetch('/api/code')).json()).code;
 const cne=prompt('CNE de l\\'ami absent (inscrit sur son téléphone) :','K000000')||'K000000';
 ligne('Validation pour l\\'ami '+cne+' avec le BON code '+c+' mais sans sa clé',await pres('Ami absent',cne,c));}
async function a5(){const j=await (await fetch('/api/attaque/journal_falsifie')).json();
 const l=await (await fetch('/api/liste')).json();let ch='';
 if(j.ligne>0){const nb=Math.min(l.nb_lignes,26);ch='<div class="chaine" style="margin:10px 0 0">';for(let i=1;i<=nb;i++){const x=i>=j.ligne;if(i>1)ch+='<span class="lien'+(x?' x':'')+'"></span>';ch+='<span class="bl'+(x?' x':'')+'" title="ligne '+i+'"></span>';}ch+='</div>';}
 ajoute('<div class="msg '+(j.detecte?'ok':'ko')+'">Falsification de la ligne '+j.ligne+' du journal → '+j.message+ch+'</div>');}
</script></body></html>""").replace("%%STYLE%%", STYLE).replace("%%BARRE%%", barre("Mode attaque", "Un faux étudiant attaque le vrai serveur : tout doit être refusé", '<span class="tls">démonstration</span>'))
