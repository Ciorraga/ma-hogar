// ma-hogar: frontend intencionadamente sin framework, bundler ni dependencias externas.
import {setWeather,paint as paintSky} from './sky.js';
import {economyView,spentIn,monthName,COLORS,NOT_SPENDING} from './economy.js';
const root=document.getElementById('app');
const S={page:'inicio',user:null,setup:false,users:[],month:new Date().toLocaleDateString('sv-SE').slice(0,7),data:{},modal:null,loading:false,cities:[],activeCityId:Number(localStorage.getItem('ma-city')||0),cityEdit:null,cityResults:[],theme:localStorage.getItem('ma-theme')||'system',wallpaper:false,refreshAt:null,renderEpoch:0,weatherRequestId:0,haCandidates:null,settingsSection:null};
const nav=[['inicio','home','Inicio'],['domotica','lamp','Domótica'],['calendario','calendar','Calendario'],['noticias','news','Noticias'],['economia','wallet','Economía'],['ajustes','settings','Ajustes']];
const pageTitle={calendario:'Calendario familiar',noticias:'Noticias',economia:'Economía',domotica:'Domótica',ajustes:'Ajustes'};
const greeting=()=>{const h=new Date().getHours();return `${h>=6&&h<14?'Buenos días':h>=14&&h<21?'Buenas tardes':'Buenas noches'}, ${S.user?.display_name||'familia'}`};
const heading=()=>S.page==='inicio'?greeting():pageTitle[S.page];
const ICONS={
 home:'<path d="M4 10.5 12 4l8 6.500V19a1.5 1.5 0 0 1-1.5 1.500h-13A1.5 1.5 0 0 1 4 19z"/><path d="M9.5 20.500v-6h5v6"/>',
 lamp:'<path d="M8.5 3.500h7l3 8.500h-13z"/><path d="M12 12v8.500M8 20.500h8"/>',
 calendar:'<rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
 news:'<path d="M4 5.500h12.500V18a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2z"/><path d="M16.5 9.500h4V18a2 2 0 0 1-2 2M7.5 9h5.500M7.5 12.500h5.500M7.5 16h3"/>',
 wallet:'<path d="M18 7.500V5.500A1.5 1.5 0 0 0 16.5 4H6a2.5 2.5 0 0 0 0 5h12.500A1.5 1.5 0 0 1 20 10.500V18a2 2 0 0 1-2 2H6a2.5 2.5 0 0 1-2.5-2.500v-11"/><path d="M16 14.300h.01"/>',
 settings:'<path d="M4 7h9M17.5 7H20M4 17h2.500M11 17h9"/><circle cx="15.2" cy="7" r="2.3"/><circle cx="8.7" cy="17" r="2.3"/>',
 refresh:'<path d="M20 11.500A8 8 0 0 0 5.7 7L4 9M4 4.500V9h4.500M4 12.500A8 8 0 0 0 18.3 17l1.7-2M20 19.500V15h-4.5"/>',
 left:'<path d="m14.5 6-6 6 6 6"/>',right:'<path d="m9.5 6 6 6-6 6"/>',close:'<path d="m6.5 6.5 11 11M17.5 6.500l-11 11"/>',
 expand:'<path d="M4 9V5.500A1.5 1.5 0 0 1 5.5 4H9M15 4h3.500A1.5 1.5 0 0 1 20 5.500V9M20 15v3.500a1.5 1.5 0 0 1-1.5 1.500H15M9 20H5.500A1.5 1.5 0 0 1 4 18.500V15"/>',
 layout:'<rect x="4" y="4" width="7" height="9" rx="2"/><rect x="14" y="4" width="6" height="5" rx="2"/><rect x="4" y="16" width="7" height="4" rx="1.5"/><rect x="14" y="12" width="6" height="8" rx="2"/>',
 users:'<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.5-4 3-6 6.5-6s6 2 6.5 6M15.5 4.800a3.5 3.5 0 0 1 0 6.400M18 14.500c2 .8 3.2 2.7 3.5 5.5"/>',
 pin:'<path d="M12 21s7-6 7-11.300A7 7 0 0 0 5 9.700C5 15 12 21 12 21z"/><circle cx="12" cy="9.7" r="2.5"/>',
 rss:'<path d="M5 11a8 8 0 0 1 8 8M5 5a14 14 0 0 1 14 14M5.8 18.200h.01"/>',
 palette:'<path d="M12 3.500a8.5 8.5 0 1 0 0 17c1.5 0 2-1 1.5-2.2-.6-1.5.4-2.8 2-2.800h2a3 3 0 0 0 3-3c0-5-3.8-9-8.5-9z"/><path d="M8 12h.010M10 8h.010M14.5 8h.01"/>',
 bank:'<path d="M4 9.5 12 4l8 5.500zM6 10v7M10 10v7M14 10v7M18 10v7M4 20h16"/>',
 flag:'<path d="M5.5 21V4M5.5 5c4-2.5 8 2.5 13 0v9c-5 2.5-9-2.5-13 0"/>',
 archive:'<rect x="3.5" y="4.5" width="17" height="4.5" rx="1.5"/><path d="M5 9v9a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9M10 13h4"/>',
 light:'<path d="M9 17.500c0-2-3-3.3-3-7.200a6 6 0 0 1 12 0c0 3.9-3 5.2-3 7.200zM9.7 20.500h4.6"/>',
 plug:'<path d="M9 3.500V8M15 3.500V8M6.5 8h11v3.500a5.5 5.5 0 0 1-11 0zM12 17v4"/>',
 fan:'<circle cx="12" cy="12" r="1.5"/><path d="M12 10.500c-3-2-2.5-7 .5-7s3.5 4 .8 7.200M13.3 12.800c3.3-1.5 7.3 1.5 5.8 4.100s-5.2 1-6.6-3M10.7 12.800c-.3 3.6-4.9 5.6-6.4 3s1.7-5 5.9-4.2"/>',
 blinds:'<path d="M4 4.500h16M5.5 4.500v11h13v-11M5.5 8.200h13M5.5 11.900h13M12 15.500V20"/>',
 climate:'<path d="M14 14.200V5.500a2.5 2.5 0 0 0-5 0v8.700a4 4 0 1 0 5 0zM11.5 9v8M17 6h3M17 9.500h2"/>',
 sensor:'<path d="M4.5 17a8.5 8.5 0 1 1 15 0M12 13.500l3.5-4"/><circle cx="12" cy="14.5" r="1.2"/>',
 file:'<path d="M13.5 3.500H7a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9zM13.5 3.500V9H19M9 13h6M9 16.500h4"/>',
 alert:'<path d="M12 4 2.8 19.500h18.400zM12 10v4.500M12 17h.01"/>'
};
const icon=name=>`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;
const euro=c=>new Intl.NumberFormat('es-ES',{style:'currency',currency:'EUR'}).format((Number(c)||0)/100);
const num=n=>new Intl.NumberFormat('es-ES').format(Number(n)||0);
const today=()=>{const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`};
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const formatDate=x=>{if(!x)return '—';let d=new Date(x.length===10?x+'T12:00:00':x);return Number.isNaN(+d)?esc(x):new Intl.DateTimeFormat('es-ES',{day:'2-digit',month:'short',year:'numeric'}).format(d)};
// Código WMO del tiempo a texto y dibujo.
const weatherText=n=>{n=Number(n);return ({0:'Despejado',1:'Casi despejado',2:'Intervalos nubosos',3:'Nublado',45:'Niebla',48:'Niebla helada',56:'Llovizna helada',57:'Llovizna helada',66:'Lluvia helada',67:'Lluvia helada',65:'Lluvia intensa',75:'Nieve intensa',80:'Chubascos',81:'Chubascos',82:'Chubascos fuertes',85:'Chubascos de nieve',86:'Chubascos de nieve'})[n]||(n>=95?'Tormenta':n>=71?'Nieve':n>=61?'Lluvia':n>=51?'Llovizna':'')};
function weatherIcon(code,day=true){
 const n=Number(code),rays='M12 2v4M12 18v4M2 12h4M18 12h4M4.9 4.900l2.8 2.800M16.3 16.300l2.8 2.800M4.9 19.100l2.8-2.800M16.3 7.700l2.8-2.8';
 const star=(x,y,k)=>`<g transform="translate(${x} ${y}) scale(${k})">${day?`<path class="wx-rays" fill="none" d="${rays}" style="stroke-width:1.8"/><circle class="wx-sun" cx="12" cy="12" r="4.7"/>`:'<path class="wx-moon" d="M20 14.500A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.500z"/>'}</g>`;
 const cloud=y=>`<path class="wx-cloud" transform="translate(0 ${y})" d="M18 46a10.5 10.5 0 0 1-.6-21 15 15 0 0 1 28.9 3.200A9 9 0 0 1 47 46z"/>`;
 const lines=(cls,d)=>`<path class="${cls}" fill="none" d="${d}"/>`;
 let art;
 if(n<=1)art=star(5,5,2.25);
 else if(n===2)art=star(24,0,1.6)+cloud(6);
 else if(n===45||n===48)art=cloud(-6)+lines('wx-fog','M14 47h36M20 55h26');
 else if(n>=95)art=cloud(-8)+'<path class="wx-bolt" d="M34 36 24 50h7l-3 11 12-16h-7l4-9z"/>';
 else if([71,73,75,77,85,86].includes(n))art=cloud(-8)+'<circle class="wx-flake" cx="21" cy="47" r="2.6"/><circle class="wx-flake" cx="33" cy="54" r="2.6"/><circle class="wx-flake" cx="44" cy="47" r="2.6"/>';
 else if(n>=51)art=(n>=80&&n<=82?star(26,-4,1.5):'')+cloud(-8)+lines('wx-drop','M22 45l-3 8M34 45l-4 12M45 45l-3 8');
 else art=cloud(0);
 return `<svg class="wx" viewBox="0 0 64 64" aria-hidden="true">${art}</svg>`;
}
const loadingBlock=()=>`<div class="skeleton" role="status"><span class="sr-only">Cargando…</span><i></i><i></i><i></i></div>`;
const empty=(name,text)=>`<div class="empty">${icon(name)}<p>${esc(text)}</p></div>`;
const ch=(t,sub='')=>`<div class="panel-head"><div><h3>${t}</h3>${sub?`<p class="muted small">${sub}</p>`:''}</div></div>`;
const more=(label,page)=>`<button class="more" data-action="navigate" data-id="${page}">${label}${icon('right')}</button>`;
const closeButton=()=>`<button class="round" type="button" data-action="close-modal" aria-label="Cerrar">${icon('close')}</button>`;
const blank=x=>x==null||x===''?'—':esc(x);
const pill=(t,type='')=>`<span class="label-chip ${type}">${esc(t)}</span>`;
const btn=(title,action,id='',cls='')=>`<button class="btn small ${cls}" data-action="${action}" data-id="${esc(id)}">${title}</button>`;
const field=(name,label,value='',type='text',more='')=>`<div class="field"><label>${esc(label)}</label><input name="${name}" type="${type}" value="${esc(value??'')}" ${more}/></div>`;
const errText=e=>e instanceof Error?e.message:String(e);
let toastTimer;
function toast(msg,bad=false){document.querySelector('.toast')?.remove();const el=document.createElement('div');el.className='toast'+(bad?' error':'');el.textContent=msg;document.body.appendChild(el);clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.remove(),5000)}
async function api(path,options={}){
 const opt={credentials:'same-origin',...options,headers:{...options.headers}};
 if(options.json!==undefined){opt.headers['Content-Type']='application/json';opt.body=JSON.stringify(options.json);delete opt.json}
 let res;try{res=await fetch('/api'+path,opt)}catch(e){throw new Error('No se puede conectar con la API de ma-hogar')}
 if(res.status===401&&S.user&&!path.startsWith('/auth/')){sessionExpired();throw new Error('Tu sesión ha caducado. Vuelve a entrar.')}
 if(!res.ok){let error;try{error=(await res.json()).detail}catch{}throw new Error(typeof error==='string'?error:`Error HTTP ${res.status}`)}
 return res.status===204?null:res.json();
}
// Sin sesión no se pueden mostrar datos: volver al acceso en vez de enseñar listas vacías.
function sessionExpired(){S.user=null;S.setup=false;dashboardDraft=null;S.renderEpoch++;closeModal();applyWallpaper(false);authScreen();toast('Tu sesión ha caducado. Vuelve a entrar.',true)}
// Eventos de varios días: ocupan todos los días entre el inicio y last_day.
const eventFirst=e=>e.start.slice(0,10),eventLast=e=>e.last_day||eventFirst(e);
async function get(path){try{return await api(path)}catch(e){return {_error:errText(e)}}}
const choices=(a,current)=>a.map(([value,label])=>`<option value="${esc(value)}" ${String(current??'')===String(value)?'selected':''}>${esc(label)}</option>`).join('');
const articleDate=v=>{const d=new Date(v||'');return Number.isNaN(+d)?'Leer artículo':new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}).format(d)};
const articleImage=n=>`<div class="article-media">${n.image?`<img class="article-thumb" src="${esc(n.image)}" loading="lazy" referrerpolicy="no-referrer" alt="" onerror="this.remove()">`:''}</div>`;
const articleTile=(n,lead=false)=>`<a class="article-card ${lead?'lead':''}" target="_blank" rel="noopener noreferrer" href="${esc(n.url)}">${articleImage(n)}<div class="article-body"><span class="article-meta"><span>${esc(n.source)}</span><span>${esc(articleDate(n.published))}</span></span><strong>${esc(n.title)}</strong></div></a>`;
function applyTheme(theme=S.theme){
 S.theme=theme;localStorage.setItem('ma-theme',theme);
 document.documentElement.dataset.theme=theme==='system'?(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):theme;
 const toggle=document.querySelector('[data-action="toggle-theme"]');if(toggle)toggle.textContent=document.documentElement.dataset.theme==='dark'?'Activar modo claro':'Activar modo oscuro';
 const select=document.querySelector('[data-theme-select]');if(select)select.value=theme;
}
// El tema nuevo se abre en círculo desde el botón pulsado, si el navegador lo admite.
function switchTheme(from){
 const root=document.documentElement,change=()=>{applyTheme(root.dataset.theme==='dark'?'light':'dark');paintSky()};
 if(!document.startViewTransition||root.dataset.effects==='0'){change();return}
 const box=from.getBoundingClientRect();
 root.style.setProperty('--vx',`${box.left+box.width/2}px`);root.style.setProperty('--vy',`${box.top+box.height/2}px`);
 root.classList.add('theme-change');
 document.startViewTransition(change).finished.finally(()=>root.classList.remove('theme-change'));
}
function applyEffects(on=localStorage.getItem('ma-effects')!=='0'){localStorage.setItem('ma-effects',on?'1':'0');document.documentElement.dataset.effects=on?'1':'0';paintSky()}
function applyWallpaper(present,version=''){
 S.wallpaper=!!present;document.body.classList.toggle('has-wallpaper',!!present);
 if(present) document.body.style.setProperty('--wallpaper-url',`url('/api/theme/background?v=${encodeURIComponent(version)}')`);
 else document.body.style.removeProperty('--wallpaper-url');
 paintSky();
}
const cityLabel=c=>`${c.name}${c.admin1?', '+c.admin1:''}${c.country?', '+c.country:''}`;
const dashboardBlocks=[['weather','Tiempo'],['events','Próximos eventos'],['domotics','Domótica'],['news','Noticias'],['economy','Economía']];
const dashboardDefaults=()=>dashboardBlocks.map(([id])=>({id,visible:id!=='economy',wide:id==='news'||id==='domotics'}));
const dashboardKey=()=>'ma-inicio-'+(tabletMode?'tablet':'normal');
let tabletMode=localStorage.getItem('ma-tablet')==='1',sidebarCompact=localStorage.getItem('ma-sidebar-compact')==='1',dashboardDraft=null;
function dashboardConfig(){const defaults=dashboardDefaults();try{const saved=JSON.parse(localStorage.getItem(dashboardKey())||'null');if(!Array.isArray(saved))return defaults;const seen=new Set();const valid=saved.filter(x=>x&&dashboardBlocks.some(([id])=>id===x.id)&&!seen.has(x.id)&&seen.add(x.id)).map(x=>({id:x.id,visible:x.visible!==false,wide:x.id==='domotics'||x.wide===true}));return [...valid,...defaults.filter(x=>!seen.has(x.id))]}catch{return defaults}}
function dashboardEditor(){return `<div class="panel dashboard-editor"><h3>Personalizar Inicio</h3><p class="muted small">Elige qué mostrar y cambia el orden o el tamaño.</p>${dashboardDraft.map((b,i)=>`<div class="dashboard-editor-row"><label><input type="checkbox" data-dashboard-visible="${b.id}" ${b.visible?'checked':''}> ${esc(dashboardBlocks.find(x=>x[0]===b.id)[1])}</label><label><input type="checkbox" data-dashboard-wide="${b.id}" ${b.wide?'checked':''} ${b.id==='domotics'?'disabled':''}> Ancho</label><button class="btn small" data-action="dashboard-up" data-id="${b.id}" ${i===0?'disabled':''} aria-label="Subir ${esc(b.id)}">↑</button><button class="btn small" data-action="dashboard-down" data-id="${b.id}" ${i===dashboardDraft.length-1?'disabled':''} aria-label="Bajar ${esc(b.id)}">↓</button></div>`).join('')}<div class="actions"><button class="btn primary" data-action="dashboard-save">Guardar</button><button class="btn" data-action="dashboard-cancel">Cancelar</button><button class="btn" data-action="dashboard-reset">Restablecer</button></div></div>`}
function authScreen(){
 const setup=S.setup;
 root.innerHTML=`<div class="auth-bg"><div class="auth-card"><img src="/icon.svg" alt=""><h1>${setup?'Bienvenido a ma-hogar':'Hola de nuevo'}</h1><p class="muted">${setup?'Crea la primera cuenta familiar. Después podrás añadir la segunda desde Ajustes.':'Accede a tu espacio privado familiar.'}</p>
 <form data-form="${setup?'setup':'login'}" class="stack">
 ${setup?field('display_name','Tu nombre','', 'text','required minlength="2"'):''}
 ${field('username','Usuario','','text','required minlength="2" autocomplete="username"')}
 ${field('password','Contraseña','','password','required minlength="10" autocomplete="current-password"')}
 <button class="btn primary btn-block" type="submit">${setup?'Crear hogar':'Entrar'}</button></form>
 <p class="tiny muted">Tus datos se guardan en tu servidor. No hay cuentas públicas ni registro abierto.</p></div></div>`;
}
// Con contenido delante, el sol o la luna quedan difuminados para no estorbar la lectura.
const softenSky=()=>document.getElementById('sky').classList.toggle('soft',!!S.user&&(S.page!=='inicio'||scrollY>70));
const navIndex=()=>nav.findIndex(([key])=>key===S.page);
function shell(){
 document.body.classList.toggle('tablet-mode',tabletMode);
 document.body.classList.toggle('sidebar-compact',sidebarCompact);
 root.innerHTML=`<div class="layout">
 <aside class="rail"><button class="brand" data-action="navigate" data-id="inicio" aria-label="ma-hogar: ir a Inicio"><img src="/icon.svg" alt=""><span>ma-hogar</span></button>
  <nav class="nav" aria-label="Principal" style="--i:${navIndex()}">${nav.map(([key,ico,name])=>`<button data-action="navigate" data-id="${key}" class="${key===S.page?'active':''}" ${key===S.page?'aria-current="page"':''} title="${name}">${icon(ico)}<span class="nav-text">${name}</span></button>`).join('')}</nav>
  <button class="sidebar-collapse" data-action="sidebar-toggle" aria-label="${sidebarCompact?'Expandir menú':'Reducir menú'}" title="${sidebarCompact?'Expandir menú':'Reducir menú'}" aria-pressed="${sidebarCompact}">${icon('left')}</button>
 </aside>
 <main class="workspace"><header class="topbar" data-page="${S.page}"><div class="heading"><div class="clock" id="clock" aria-hidden="true"></div><h1>${esc(heading())}</h1><p class="page-date muted" id="page-date"></p></div>
  <div class="top-actions"><button class="round only-home" data-action="dashboard-edit" aria-label="Personalizar Inicio" title="Personalizar Inicio">${icon('layout')}</button><button class="round" data-action="refresh" aria-label="Actualizar" title="Actualizar">${icon('refresh')}</button>${tabletMode?`<button class="round" data-action="tablet-fullscreen" aria-label="Pantalla completa" title="Pantalla completa">${icon('expand')}</button>`:''}
  <details class="profile-menu"><summary class="round profile-trigger" aria-label="Menú de usuario">${esc(S.user?.display_name?.[0]?.toUpperCase()||'M')}</summary><div class="profile-dropdown"><strong>${esc(S.user?.display_name||'Usuario')}</strong><button data-action="toggle-theme">${document.documentElement.dataset.theme==='dark'?'Activar modo claro':'Activar modo oscuro'}</button><button data-action="tablet-toggle">${tabletMode?'Salir del modo tablet':'Modo tablet'}</button><button data-action="logout">Cerrar sesión</button></div></details></div></header>
 <section id="page-content">${loadingBlock()}</section></main></div>`;
 updatePageDate();softenSky();
}
function updatePageDate(){
 const node=document.getElementById('page-date');if(!node)return;
 const now=new Date();node.textContent=new Intl.DateTimeFormat('es-ES',{weekday:'long',day:'numeric',month:'long'}).format(now);node.dataset.date=today();
 const clock=document.getElementById('clock'),time=now.toLocaleTimeString('es-ES',{hour:'2-digit',minute:'2-digit'});
 if(clock&&clock.textContent!==time){clock.textContent=time;const title=document.querySelector('.topbar h1');if(title)title.textContent=heading()}
}
// Navegación SPA: URL compartible, historial real para Atrás/Adelante, sin recargar el documento.
function routeFromAddress(){
 const params=new URLSearchParams(location.search);
 const page=nav.some(([key])=>key===params.get('page'))?params.get('page'):'inicio';
 const section=page==='ajustes'&&settingSections.some(x=>x.id===params.get('section'))?params.get('section'):null;
 return {page,section};
}
function routeUrl(page,section){
 const url=new URL(location.href);
 if(page==='inicio')url.searchParams.delete('page');else url.searchParams.set('page',page);
 if(page==='ajustes'&&section)url.searchParams.set('section',section);else url.searchParams.delete('section');
 return url.pathname+url.search+url.hash;
}
function saveRoute(replace=false){
 const fn=replace?'replaceState':'pushState';
 history[fn]({maHogar:true,page:S.page,section:S.settingsSection},'',routeUrl(S.page,S.settingsSection));
}
function updateShellUI(){
 document.querySelectorAll('.nav [data-action="navigate"]').forEach(el=>{
  const active=el.dataset.id===S.page;
  el.classList.toggle('active',active);
  if(active)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');
 });
 document.querySelector('.nav')?.style.setProperty('--i',navIndex());softenSky();
 const bar=document.querySelector('.topbar');if(bar){bar.dataset.page=S.page;bar.querySelector('h1').textContent=heading()}
}
function navigateTo(page,section=null,{record=true,scroll=true}={}){
 if(!nav.some(([key])=>key===page))return;
 if(page!=='ajustes')section=null;
 if(S.page===page&&S.settingsSection===section)return;
 S.page=page;S.settingsSection=section;
 if(page!=='inicio')dashboardDraft=null;
 economy.notice=null;
 S.cityEdit=null;S.cityResults=[];S.haCandidates=null;bankDraft=null;
 if(record)saveRoute();
 updateShellUI();renderPage();
 if(scroll)window.scrollTo({top:0,behavior:'instant'});
}
// Reconciliación incremental: no sustituir toda la vista si solo cambió un dato.
// Mantiene nodos, imágenes cargadas, foco y posición de lectura siempre que sea posible.
function patchNode(current,next){
 if(current.isEqualNode(next))return;
 if(current.nodeType!==next.nodeType||current.nodeName!==next.nodeName){current.replaceWith(next.cloneNode(true));return}
 if(current.nodeType===Node.TEXT_NODE||current.nodeType===Node.COMMENT_NODE){
  if(current.nodeValue!==next.nodeValue)current.nodeValue=next.nodeValue;
  return;
 }
 if(current.nodeType!==Node.ELEMENT_NODE)return;
  for(const attr of [...current.attributes])if(!next.hasAttribute(attr.name)&&!(current instanceof HTMLDetailsElement&&attr.name==='open'))current.removeAttribute(attr.name);
 for(const attr of next.attributes)if(current.getAttribute(attr.name)!==attr.value)current.setAttribute(attr.name,attr.value);
 const focused=current===document.activeElement;
 if(current instanceof HTMLInputElement){
  if(!focused&&current.type!=='file'){
   if(current.type==='checkbox'||current.type==='radio')current.checked=next.checked;
   else if(current.value!==next.value)current.value=next.value;
  }
 }else if(current instanceof HTMLTextAreaElement){
  if(!focused&&current.value!==next.value)current.value=next.value;
 }else if(current instanceof HTMLSelectElement){
  if(!focused&&current.value!==next.value)current.value=next.value;
 }
 let i=0;
 while(i<next.childNodes.length){
  const n=next.childNodes[i],old=current.childNodes[i];
  if(!old)current.appendChild(n.cloneNode(true));else patchNode(old,n);
  i++;
 }
 while(current.childNodes.length>next.childNodes.length)current.lastChild.remove();
}
function updatePageHTML(box,html){
 const template=document.createElement('template');template.innerHTML=html;
 let i=0;
 while(i<template.content.childNodes.length){
  const next=template.content.childNodes[i],old=box.childNodes[i];
  if(!old)box.appendChild(next.cloneNode(true));else patchNode(old,next);
  i++;
 }
 while(box.childNodes.length>template.content.childNodes.length)box.lastChild.remove();
}
function view(){
 const route=routeFromAddress();S.page=route.page;S.settingsSection=route.section;
 shell();saveRoute(true);renderPage();
}
async function renderPage(){
 const page=S.page,section=S.settingsSection,box=document.getElementById('page-content');if(!box)return;
 const epoch=++S.renderEpoch;
 const key=page+'|'+(section||'');
 const changed=box.dataset.viewKey!==key;
 // Solo mostrar Cargando al cambiar de pantalla. Dentro de la misma pantalla actualizar sin parpadeo.
 if(changed){box.innerHTML=loadingBlock();box.dataset.viewKey=key}
 try{
  let html='';
  if(page==='inicio')html=await dashboard();
  if(page==='calendario')html=await calendarPage();
  if(page==='noticias')html=await newsPage();
  if(page==='economia')html=await economyPage();
  if(page==='domotica')html=await domoticsPage();
  if(page==='ajustes')html=await settingsPage();
  if(S.page===page&&S.settingsSection===section&&epoch===S.renderEpoch&&document.getElementById('page-content')===box){
   if(changed){box.classList.add('entering');box.innerHTML=html;setTimeout(()=>box.classList.remove('entering'),1300)}else updatePageHTML(box,html);
   S.refreshAt=new Date();
  }
 }catch(e){if(epoch!==S.renderEpoch)return;box.innerHTML=`<div class="panel">${empty('alert',errText(e))}<button class="btn" data-action="refresh">Reintentar</button></div>`}
}
const tempColor=t=>`hsl(${t<=0?214:t<16?214-(t/16)*44:Math.max(14,48-(t-16)*2)} 78% ${t<16?64:58}%)`;
function weatherWidget(wx,wide=false){
 const cities=S.cities.length>1?`<div class="city-tabs" role="tablist" aria-label="Localidades">${S.cities.map(c=>`<button type="button" role="tab" aria-selected="${c.id===S.activeCityId}" class="city-tab ${c.id===S.activeCityId?'active':''}" data-action="select-city" data-id="${c.id}" title="${esc(cityLabel(c))}">${esc(c.name)}</button>`).join('')}</div>`:`<h3>${esc(wx.city||S.cities[0]?.name||'El tiempo')}</h3>`;
 const w=wx.current||{},f=wx.daily||{},days=(f.time||[]).slice(0,7),high=Math.max(...days.map((_,i)=>f.temperature_2m_max[i])),low=Math.min(...days.map((_,i)=>f.temperature_2m_min[i])),span=Math.max(1,high-low);
 const body=wx._error?`<div class="notice">${esc(wx._error)}</div>`:w.temperature_2m==null?empty('alert','No hay datos del tiempo ahora mismo.'):`<div class="weather-now">${weatherIcon(w.weather_code,w.is_day!==0)}<div><div class="big-temp">${Math.round(w.temperature_2m)}°</div><p>${esc(weatherText(w.weather_code))}</p></div><dl class="weather-facts"><dt>Sensación</dt><dd>${Math.round(w.apparent_temperature)}°</dd><dt>Humedad</dt><dd>${w.relative_humidity_2m} %</dd><dt>Viento</dt><dd>${Math.round(w.wind_speed_10m||0)} km/h</dd></dl></div>
 <div class="forecast">${days.map((date,i)=>{const max=f.temperature_2m_max[i],min=f.temperature_2m_min[i];return `<div class="day" title="${esc(weatherText(f.weather_code[i]))}"><span>${i===0?'Hoy':new Intl.DateTimeFormat('es-ES',{weekday:'short'}).format(new Date(date+'T12:00:00'))}</span>${weatherIcon(f.weather_code[i])}<span class="max">${Math.round(max)}°</span><span class="range"><i style="--top:${((high-max)/span*100).toFixed(0)}%;--bottom:${((min-low)/span*100).toFixed(0)}%;--hot:${tempColor(max)};--cold:${tempColor(min)}"></i></span><span class="min">${Math.round(min)}°</span><span class="rain" title="Probabilidad de lluvia">${f.precipitation_probability_max[i]??0} %</span></div>`}).join('')}</div><p class="tiny muted" style="margin-top:16px">Datos de <a target="_blank" rel="noopener noreferrer" href="https://open-meteo.com/">Open-Meteo</a>${wx.stale?'. Sin conexión: últimos datos guardados':''}</p>`;
 return `<div class="panel weather-panel ${wide?'dashboard-wide':'dashboard-normal'}">${cities}${body}</div>`;
}
async function changeCity(cityId){
 if(!S.cities.some(c=>c.id===cityId)||S.activeCityId===cityId)return;
 S.activeCityId=cityId;localStorage.setItem('ma-city',String(cityId));
 document.querySelectorAll('.weather-panel .city-tab').forEach(tab=>{
  const active=Number(tab.dataset.id)===cityId;
  tab.classList.toggle('active',active);tab.setAttribute('aria-selected',String(active));
 });
 const requestId=++S.weatherRequestId;
 const weather=await get('/weather?city_id='+cityId);
 if(S.page!=='inicio'||S.activeCityId!==cityId||requestId!==S.weatherRequestId)return;
 setWeather(weather);
 const old=document.querySelector('#page-content .weather-panel');
 if(!old)return;
 const template=document.createElement('template');template.innerHTML=weatherWidget(weather,old.classList.contains('dashboard-wide'));
 patchNode(old,template.content.firstElementChild);
}
const shortDay=x=>new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'short'}).format(new Date(x+'T12:00:00'));
const eventTime=e=>e.all_day?'Todo el día':new Date(e.start).toLocaleTimeString('es-ES',{hour:'2-digit',minute:'2-digit'});
// Eventos agrupados por día; los que ya habían empezado se muestran en el primer día visible.
function agenda(events,from){
 const days=new Map();for(const e of events){const day=eventFirst(e)<from?from:eventFirst(e);if(!days.has(day))days.set(day,[]);days.get(day).push(e)}
 return [...days].map(([day,items])=>{const d=new Date(day+'T12:00:00');return `<div class="agenda-day"><div class="agenda-date ${day===today()?'today':''}"><b>${d.getDate()}</b>${day===today()?'Hoy':['weekday','month'].map(x=>new Intl.DateTimeFormat('es-ES',{[x]:'short'}).format(d)).join(' ')}</div><div class="agenda-list">${items.map(e=>`<div class="agenda-event" style="--c:${esc(e.color)}"><strong>${esc(e.title)}</strong><p>${eventLast(e)>eventFirst(e)?`Del ${shortDay(eventFirst(e))} al ${shortDay(eventLast(e))}`:eventTime(e)}, ${esc(e.calendar)}${e.location?`<br>${esc(e.location)}`:''}</p></div>`).join('')}</div></div>`}).join('');
}
const haOn=d=>d.entities.some(e=>['light','switch','fan'].includes(e.domain)&&!e.entity_category&&e.state==='on');
function economyBlock(data){
 if(data._error)return `<div class="notice">${esc(data._error)}</div>`;
 const month=(data.months||[]).find(m=>m.month===data.month);
 if(!month)return empty('wallet','Sube el extracto de tu banco para ver aquí los gastos.');
 const names=Object.fromEntries(data.categories.map(c=>[c.id,c.name])),parts=Object.entries(month.categories).filter(([id,cents])=>!NOT_SPENDING.includes(id)&&cents>0).sort((a,b)=>b[1]-a[1]);
 return `<div class="spend-total">${euro(spentIn(month))}</div><div class="spend-bar">${parts.map(([id,cents])=>`<i style="--v:${cents};--c:${COLORS[id]}"></i>`).join('')}</div>${parts.slice(0,4).map(([id,cents])=>`<div class="spend-key" style="--c:${COLORS[id]}">${esc(names[id])}<strong>${euro(cents)}</strong></div>`).join('')}`;
}
async function dashboard(){
 const config=dashboardConfig(),enabled=id=>config.some(b=>b.id===id&&b.visible);
 const citiesData=enabled('weather')?await get('/weather/cities'):[];S.cities=Array.isArray(citiesData)?citiesData:[];
 if(enabled('weather')&&!S.cities.some(c=>c.id===S.activeCityId))S.activeCityId=S.cities[0]?.id||0;
 const [sum,wx,ev,newsData,ha]=await Promise.all([enabled('economy')?get('/economy'):{},enabled('weather')?get('/weather?city_id='+S.activeCityId):{},enabled('events')?get('/calendars/events'):{},enabled('news')?get('/news'):{},enabled('domotics')?get('/ha/devices'):{}]);
 setWeather(wx);
 const next=(ev.items||[]).filter(x=>eventLast(x)>=today()).slice(0,5),articles=(newsData.items||[]).slice(0,4),devices=haGroups(ha.items||[]),lit=devices.filter(haOn).length;
 const blocks={
  events:()=>`${ch('Próximos eventos')}${ev._error||ev.errors?.length?`<div class="notice" style="margin-bottom:14px">${esc(ev._error||ev.errors.join(', '))}</div>`:''}${next.length?agenda(next,today()):empty('calendar','No hay eventos próximos. Conecta tus calendarios en Ajustes.')}${more('Ver calendario','calendario')}`,
  domotics:()=>`${ch('Domótica',devices.length?(lit?`${lit} ${lit===1?'dispositivo encendido':'dispositivos encendidos'}`:'Todo apagado'):'')}${ha._error||ha.error?`<div class="notice">${esc(ha._error||ha.error)}</div>`:!ha.configured?`${empty('lamp','Conecta Home Assistant para controlar la casa desde aquí.')}<div class="actions" style="justify-content:center"><button class="btn primary" data-action="open-settings-section" data-id="home-assistant">Conectar Home Assistant</button></div>`:`<div class="ha-device-grid">${devices.map(haDeviceCard).join('')}</div>${devices.length?'':empty('lamp','Todavía no has elegido dispositivos.')}`}${ha.configured?more('Ver domótica','domotica'):''}`,
  news:()=>`${ch('Noticias')}${articles.length?`<div class="article-grid dashboard-articles">${articles.map((n,i)=>articleTile(n,i===0)).join('')}</div>`:empty('news','Añade tus periódicos en Ajustes para ver aquí los titulares.')}${more('Ver noticias','noticias')}`,
  economy:()=>`${ch(sum.month?`Gastos de ${monthName(sum.month)}`:'Economía')}${economyBlock(sum)}${more('Ver economía','economia')}`
 };
 const grid=config.filter(b=>b.visible).map(b=>b.id==='weather'?weatherWidget(wx,b.wide):`<div class="panel ${b.wide?'dashboard-wide':'dashboard-normal'}">${blocks[b.id]()}</div>`);
 return `${dashboardDraft?dashboardEditor():''}<div class="dashboard-grid">${grid.map((x,i)=>x.replace('<div class="panel',`<div style="--n:${i}" class="panel`)).join('')||empty('layout','Has ocultado todos los bloques de Inicio.')}</div>`;
}
async function calendarPage(){
 const ev=await get('/calendars/events?month='+S.month);
 const [y,m]=S.month.split('-').map(Number);const first=new Date(y,m-1,1),last=new Date(y,m,0).getDate();const offset=(first.getDay()+6)%7;
 let cells=[];for(let i=0;i<42;i++){
  const d=i-offset+1, dt=new Date(y,m-1,d),iso=`${dt.getFullYear()}-${String(dt.getMonth()+1).padStart(2,'0')}-${String(dt.getDate()).padStart(2,'0')}`;
  const items=(ev.items||[]).filter(e=>eventFirst(e)<=iso&&eventLast(e)>=iso);
  cells.push(`<div class="calendar-cell ${dt.getMonth()!==m-1?'outside':''} ${iso===today()?'today':''}"><div class="number">${dt.getDate()}</div>${items.slice(0,3).map(e=>`<div class="calendar-event" style="--c:${esc(e.color)}" title="${esc(e.calendar)}: ${esc(e.title)}">${esc(e.title)}</div>`).join('')}${items.length>3?`<small>+${items.length-3} más</small>`:''}</div>`)
 }
 return `<div class="panel"><div class="panel-head"><div><h2>${new Intl.DateTimeFormat('es-ES',{month:'long',year:'numeric'}).format(first).replace(/^./,c=>c.toUpperCase())}</h2></div><div class="actions"><button class="round" data-action="prev-month" aria-label="Mes anterior">${icon('left')}</button><button class="btn" data-action="today-month">Hoy</button><button class="round" data-action="next-month" aria-label="Mes siguiente">${icon('right')}</button></div></div>
 ${ev.errors?.length?`<div class="notice">${esc(ev.errors.join(' | '))}</div>`:''}
 <div class="calendar-grid">${['L','M','X','J','V','S','D'].map(x=>`<div class="weekhead">${x}</div>`).join('')}${cells.join('')}</div>
  <div class="rule"></div>${agenda((ev.items||[]).filter(e=>eventFirst(e).slice(0,7)<=S.month&&eventLast(e).slice(0,7)>=S.month),S.month+'-01')||empty('calendar','No hay eventos este mes. Puedes añadir calendarios en Ajustes.')}</div>`;
}
async function newsPage(){const data=await get('/news');
 const items=data.items||[];
 return `${data._error||data.errors?.length?`<div class="notice" style="margin-bottom:16px">Algunas fuentes no se han podido actualizar: ${esc(data._error||data.errors.join(', '))}</div>`:''}
 <div class="panel">${items.length?`<div class="article-grid">${items.map((n,i)=>articleTile(n,i===0)).join('')}</div>`:empty('news','Todavía no hay noticias. Añade un periódico para empezar.')}</div>
 <div class="actions" style="margin-top:16px"><button class="btn" data-action="open-settings-section" data-id="rss">Configurar periódicos</button></div>`}

const economy={month:null,category:'',q:'',notice:null};
let economyData=null;
const economyHTML=()=>economyView(economyData,economy,{esc,icon,empty});
async function economyPage(){
 const data=await get('/economy'+(economy.month?'?month='+encodeURIComponent(economy.month):''));
 if(data._error)throw new Error(data._error);
 economyData=data;return economyHTML();
}
// Filtrar no necesita volver a consultar el servidor.
function drawEconomy(){const box=document.getElementById('page-content');if(box&&S.page==='economia'&&economyData)updatePageHTML(box,economyHTML())}
async function uploadStatements(files){
 const texts=[];let bad=false,configure=false,saved=null;S.loading=true;
 for(const file of Array.from(files||[])){
  toast(`Leyendo ${file.name}…`);
  try{
   if(file.size>10_000_000)throw new Error('supera los 10 MB');
   const r=await api('/economy/statements',{method:'POST',json:{filename:file.name,file_base64:await fileBase64(file)}});
   if(!saved||r.to>saved)saved=r.to;
   const parts=[r.imported?`${r.imported} movimientos añadidos, del ${formatDate(r.from)} al ${formatDate(r.to)}.`:'No hay nada nuevo: todos los movimientos ya estaban.'];
   if(r.imported&&r.repeated)parts.push(`${r.repeated} ya estaban.`);
   if(r.unclassified)parts.push(`${r.unclassified} sin clasificar.`);
   if(r.warnings.length){bad=true;parts.push(`${r.warnings.length} filas no se han podido leer (${r.warnings.slice(0,8).map(w=>`${w.line}: ${w.message}`).join(', ')}${r.warnings.length>8?'…':''}).`)}
   texts.push(`${file.name}: ${parts.join(' ')}`);
  }catch(e){bad=true;const text=errText(e);if(text.includes('Ajustes → Bancos'))configure=true;texts.push(`${file.name}: ${text}`)}
 }
 S.loading=false;document.querySelector('.toast')?.remove();
 if(!texts.length)return;
 economy.notice={text:texts.join(' '),bad,configure};
 if(saved)Object.assign(economy,{month:saved.slice(0,7),category:'',q:''});
 await renderPage();
}
async function changeCategory(id,category,scope=null){
 const r=await api('/economy/movements/'+id,{method:'PUT',json:{category,scope}});
 if(r.ask){
  const movement=economyData.movements.find(m=>m.id===Number(id)),wrap=document.createElement('div');wrap.className='modal-wrap';wrap.id='bill-modal';
  wrap.innerHTML=`<div class="modal"><div class="modal-head"><h2>¿Cambiar también los demás?</h2>${closeButton()}</div><p>Hay ${r.ask} ${r.ask===1?'movimiento más':'movimientos más'} de «${esc(movement?.concept||'este comercio')}» con otro tipo.</p><div class="actions" style="margin-top:20px"><button class="btn primary" data-action="economy-scope" data-scope="all" data-id="${esc(id)}" data-value="${esc(category)}">Cambiar todos</button><button class="btn" data-action="economy-scope" data-scope="one" data-id="${esc(id)}" data-value="${esc(category)}">Solo este</button></div></div>`;
  document.body.appendChild(wrap);wrap.querySelector('.primary').focus();drawEconomy();return;
 }
 toast(r.remembered?(r.changed>1?`${r.changed} movimientos cambiados. Los próximos irán igual.`:'Tipo cambiado. Los próximos irán igual.'):'Tipo cambiado solo en este movimiento.');
 await renderPage();
}
const fileBase64=file=>new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result).split(',')[1]||'');reader.onerror=()=>reject(new Error('No se puede leer el archivo'));reader.readAsDataURL(file)});
const bankWarnings=list=>list?.length?`<div class="notice">${list.length} fila(s) no se han podido leer: ${esc(list.slice(0,15).map(w=>`fila ${w.line} (${w.message})`).join(', '))}${list.length>15?'…':''}</div>`:'';
// Alta y edición de bancos: qué columna del archivo contiene cada dato.
let bankDraft=null;
// Las opciones de los desplegables cambian con cada archivo: pintar de nuevo, sin reconciliar.
const renderBanks=()=>{const box=document.getElementById('page-content');if(box)box.dataset.viewKey='';return renderPage()};
const bankConfigFrom=data=>({columns:bankDraft.columns,...Object.fromEntries(['date','value_date','concept','amount','debit','credit','date_order','decimal'].map(k=>[k,data[k]||''])),invert:!!data.invert});
function bankDraftForm(){const c=bankDraft.config,cols=(name,label,none)=>`<div class="field"><label>${label}</label><select name="${name}">${choices([['',none],...bankDraft.columns.map(x=>[x,x])],c[name])}</select></div>`;
 return `<div class="rule"></div><h3>${bankDraft.id?'Editar banco':'Nuevo banco'}</h3>${bankDraft.file?`<form data-form="bank-header" class="actions" style="margin:10px 0"><label class="tiny">Los nombres de las columnas están en la fila <input name="header_row" type="number" min="1" max="60" value="${bankDraft.header_row}" style="width:70px" required></label><button class="btn small" type="submit">Volver a leer</button></form>`:'<p class="muted tiny">Para comprobar la lectura o si han cambiado las columnas, vuelve a subir un archivo de ejemplo arriba.</p>'}
 <form data-form="bank-profile" class="stack">${field('name','Nombre del banco',bankDraft.name,'text','required minlength="2" maxlength="80" placeholder="Ej.: ING"')}
 <div class="fields">${cols('date','Fecha','Elige una columna')}${cols('value_date','Fecha valor (opcional)','No la tiene')}${cols('concept','Concepto','Elige una columna')}${cols('amount','Importe','Usa cargo y abono')}${cols('debit','Cargo (si va aparte)','No la tiene')}${cols('credit','Abono (si va aparte)','No la tiene')}
 <div class="field"><label>Formato de fecha</label><select name="date_order">${choices([['dmy','Día/mes/año'],['mdy','Mes/día/año'],['ymd','Año/mes/día']],c.date_order)}</select></div><div class="field"><label>Formato de importe</label><select name="decimal">${choices([['comma','1.234,56'],['dot','1,234.56']],c.decimal)}</select></div></div>
 <label class="tiny"><input type="checkbox" name="invert" ${c.invert?'checked':''}> En este banco los gastos aparecen en positivo</label>
 <div class="actions">${bankDraft.file?'<button class="btn" type="button" data-action="bank-profile-test">Comprobar lectura</button>':''}<button class="btn primary" type="submit">Guardar banco</button><button class="btn" type="button" data-action="bank-profile-cancel">Cancelar</button></div></form><div id="bank-test"></div>`}
const bankTestResult=r=>`<div class="rule"></div><h3>${r.count} movimientos leídos</h3>${bankWarnings(r.warnings)}${r.items.map(x=>`<div class="entry"><div class="grow"><strong>${esc(x.concept)}</strong><p class="muted tiny">${formatDate(x.operation_date)}</p></div><strong>${euro(x.amount_cents)}</strong><span class="muted tiny">${x.amount_cents<0?'Gasto':'Ingreso'}</span></div>`).join('')}<p class="muted tiny">Comprueba que las fechas y los signos son correctos antes de guardar.</p>`;
function haLabel(d){
 const a=d.attributes||{};
 if(haPending.has(d.entity_id))return haPending.get(d.entity_id);
 if(d.domain==='light'&&d.state==='on'&&a.brightness)return `Al ${Math.round(a.brightness/2.55)}\u00a0%`;
 if(d.domain==='climate')return `${a.current_temperature??'—'} °C ahora, ${a.temperature??'—'} °C de objetivo`;
 if(['sensor','binary_sensor'].includes(d.domain))return `${d.state}${a.unit_of_measurement?' '+a.unit_of_measurement:''}`;
 return ({on:'Encendido',off:'Apagado',open:'Abierto',closed:'Cerrado',unavailable:'No disponible',unknown:'Sin datos'})[d.state]||d.state;
}
const haPending=new Map();
function haControl(d){
 const id=esc(d.entity_id);
 if(['light','switch','fan'].includes(d.domain))return `<button class="switch" role="switch" aria-checked="${d.state==='on'}" aria-label="${esc(d.name)}" data-action="ha-action" data-id="${id}" data-command="${d.state==='on'?'turn_off':'turn_on'}" ${haPending.has(d.entity_id)?'disabled aria-busy="true"':''}><span></span></button>`;
 if(d.domain==='cover')return `<div class="actions"><button class="btn small" data-action="ha-action" data-id="${id}" data-command="open_cover">Abrir</button><button class="btn small" data-action="ha-action" data-id="${id}" data-command="close_cover">Cerrar</button></div>`;
 if(d.domain==='climate'){
  const modes=Array.isArray(d.attributes?.hvac_modes)?d.attributes.hvac_modes:[];
  const labels={heat:'Calor',cool:'Frío',auto:'Auto',heat_cool:'Calor/frío',off:'Apagado',dry:'Seco',fan_only:'Ventilación'};
  return `<div class="climate"><div class="ha-controls"><input class="ha-temperature" data-ha-temp="${id}" type="number" min="${esc(d.attributes?.min_temp??5)}" max="${esc(d.attributes?.max_temp??40)}" step="0.5" value="${esc(d.attributes?.temperature??21)}" aria-label="Temperatura objetivo"/><button class="btn small primary" data-action="ha-temperature" data-id="${id}">Fijar</button></div><div class="actions">${modes.filter(x=>labels[x]).map(mode=>`<button class="btn small" aria-pressed="${d.state===mode}" data-action="ha-action" data-id="${id}" data-command="set_hvac_mode" data-value="${mode}">${labels[mode]}</button>`).join('')}</div></div>`;
 }
 return '';
}
function haGroups(entities){const groups=new Map();for(const e of entities){const key=e.device_id||e.entity_id;if(!groups.has(key))groups.set(key,{id:key,name:e.device_id?e.device_name:e.name,entities:[]});groups.get(key).entities.push(e)}return [...groups.values()]}
function haState(e){const cls=e.attributes?.device_class;const binary={smoke:['Sin humo','Humo detectado'],moisture:['Seco','Humedad detectada'],door:['Cerrada','Abierta'],window:['Cerrada','Abierta'],motion:['Sin movimiento','Movimiento detectado'],tamper:['Sin manipulación','Manipulación detectada'],battery:['Normal','Batería baja'],problem:['Sin incidencias','Incidencia detectada']};let label=haLabel(e);if(e.domain==='binary_sensor'&&['on','off'].includes(e.state))label=(binary[cls]||['Inactivo','Activo'])[e.state==='on'?1:0];return label}
const haOffline=e=>['unknown','unavailable'].includes(e.state);
function haEntity(e,named=true){return `<div class="ha-function"><div>${named?`<strong>${esc(e.name)}</strong>`:''}<p>${esc(haState(e))}</p></div>${haOffline(e)?'':haControl(e)}</div>`}
async function confirmHaState(id,expected,timeout=2000){const deadline=Date.now()+timeout;while(Date.now()<deadline){const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),Math.max(1,deadline-Date.now()));try{const state=await api('/ha/devices/'+encodeURIComponent(id)+'/state',{signal:controller.signal});if(state.state===expected)return true}catch(e){if(Date.now()>=deadline)return false;throw e}finally{clearTimeout(timer)}const wait=Math.min(400,deadline-Date.now());if(wait>0)await new Promise(resolve=>setTimeout(resolve,wait))}return false}
function haDeviceCard(d){
 const main=d.entities.filter(e=>!e.entity_category&&!e.hidden),controls=main.filter(e=>['switch','light','fan','cover','climate'].includes(e.domain));
 // Sin controles se enseñan sus lecturas principales en vez de esconderlas en los detalles.
 const shown=controls.length?controls:main.slice(0,3),rest=d.entities.filter(e=>!shown.includes(e)),first=shown[0],single=shown.length===1&&first.domain!=='climate'&&first.domain!=='cover';
 const active=controls.find(e=>e.domain==='climate'?!['off','unknown','unavailable'].includes(e.state):e.domain==='cover'?false:e.state==='on');
 const type=(active||first)?.domain,kind=type==='climate'?(active?.state==='cool'?'cool':'heat'):type;
 const glyph={light:'light',switch:'plug',fan:'fan',cover:'blinds',climate:'climate'}[type]||'sensor';
 return `<div class="ha-device ${active?'is-on':''}" data-kind="${kind||'sensor'}"><div class="ha-head"><span class="ha-glyph">${icon(glyph)}</span><div><strong>${esc(d.name)}</strong>${single&&controls.length?`<p>${esc(haState(first))}</p>`:''}</div>${single?(controls.length?(haOffline(first)?'':haControl(first)):`<span class="reading">${esc(haState(first))}</span>`):''}</div>${single?'':shown.map(e=>haEntity(e,shown.length>1)).join('')}${rest.length?`<details><summary>Ver detalles (${rest.length})</summary>${rest.map(e=>haEntity(e)).join('')}</details>`:''}</div>`;
}
function haSelection(entities,selected){return haGroups(entities).map(d=>`<div class="ha-device"><label class="ha-select-entry"><input type="checkbox" data-ha-select="${esc(d.id)}" ${d.entities.some(e=>selected?.includes(e.entity_id))?'checked':''}><span><strong>${esc(d.name)}</strong><small>${d.entities.length} funciones${d.entities[0].device_id?'':', sin dispositivo'}</small></span></label><details><summary>Ver funciones</summary>${d.entities.map(e=>`<p class="muted tiny">${esc(e.name)} · ${esc(e.entity_id)}</p>`).join('')}</details></div>`).join('')}
async function domoticsPage(){
 const data=await get('/ha/devices');
 if(data._error)return `<div class="panel">${empty('alert',data._error)}</div>`;
 if(!data.configured)return `<div class="panel">${empty('lamp','Conecta Home Assistant para ver y controlar tus dispositivos desde aquí.')}<div class="actions" style="justify-content:center"><button class="btn primary" data-action="open-settings-section" data-id="home-assistant">Conectar Home Assistant</button></div></div>`;
 const devices=haGroups(data.items||[]),lit=devices.filter(haOn).length;
 return `<div class="panel">${ch(lit?`${lit} ${lit===1?'dispositivo encendido':'dispositivos encendidos'}`:'Todo apagado')}${data.error?`<div class="notice" style="margin-bottom:16px">${esc(data.error)}</div>`:''}<div class="ha-device-grid">${devices.map(haDeviceCard).join('')}</div>${devices.length?'':empty('lamp','Todavía no has elegido dispositivos.')}<div class="actions" style="margin-top:20px"><button class="btn" data-action="open-settings-section" data-id="home-assistant">Elegir dispositivos</button></div></div>`;
}
const settingSections=[
 {id:'appearance',icon:'palette',title:'Apariencia',description:'Tema, efectos y foto de fondo'},
 {id:'home-assistant',icon:'lamp',title:'Home Assistant',description:'Conexión y dispositivos de domótica'},
 {id:'cities',icon:'pin',title:'Localidades del tiempo',description:'Ciudades que se muestran en Inicio'},
 {id:'calendars',icon:'calendar',title:'Calendarios de Google',description:'Añadir, editar o quitar calendarios'},
 {id:'holidays',icon:'flag',title:'Festivos',description:'Nacionales, autonómicos y locales'},
 {id:'rss',icon:'news',title:'Periódicos',description:'Fuentes de noticias y sus enlaces'},
 {id:'banks',icon:'bank',title:'Bancos y extractos',description:'Para archivos que no se reconocen solos'},
 {id:'users',icon:'users',title:'Cuentas familiares',description:'Personas con acceso a ma-hogar'},
 {id:'backups',icon:'archive',title:'Copias de seguridad',description:'Crear y descargar copias'}
];
async function settingsPage(){
 const section=S.settingsSection;
 if(!section)return `<div class="panel"><div class="settings-menu">${settingSections.map(item=>`<button class="settings-menu-item" data-action="open-settings-section" data-id="${item.id}"><span class="bullet">${icon(item.icon)}</span><span class="settings-menu-copy"><strong>${item.title}</strong><small>${item.description}</small></span>${icon('right')}</button>`).join('')}</div></div>`;
 const item=settingSections.find(x=>x.id===section);
 if(!item){S.settingsSection=null;return settingsPage()}
 // Consultar únicamente los recursos necesarios para el apartado abierto.
 const config=['cities','calendars','rss','appearance'].includes(section)?await get('/config'):{settings:{},cities:[],calendars:[],sources:[]};
 const users=section==='users'?await get('/users'):[];
 const ha=section==='home-assistant'?await get('/ha/config'):{};
 const holiday=section==='holidays'?await get('/holidays/config'):{};
 const banks=section==='banks'?await get('/bank/profiles'):[];
 const backups=section==='backups'?await get('/backups'):{};
 S.users=Array.isArray(users)?users:S.users;
 const cfg=config.settings||{};
 let content='';
 switch(section){
 case 'cities': content=`<div class="panel">${ch('Localidades del tiempo','La primera se usa también para el cielo de fondo cuando no has elegido otra en Inicio')}
 ${(config.cities||[]).map(c=>`<div class="entry"><div class="bullet">${icon('pin')}</div><div class="grow"><strong>${esc(c.name)}</strong><p class="muted tiny">${esc([c.admin1,c.country].filter(Boolean).join(', '))}</p></div>${btn('Editar','edit-city',c.id)}${btn('Quitar','delete-city',c.id,'danger')}</div>`).join('')}
 <div class="rule"></div><form data-form="city-search" class="stack"><div class="field"><label id="city-search-label">${S.cityEdit?'Sustituir la localidad seleccionada':'Buscar y añadir localidad'}</label><input name="query" minlength="2" maxlength="100" placeholder="Ej.: Arganda del Rey" required/></div><div class="actions"><button class="btn primary" type="submit">Buscar ciudad</button>${S.cityEdit?'<button class="btn" type="button" data-action="cancel-city">Cancelar edición</button>':''}</div></form>
 <div id="city-search-results">${(S.cityResults||[]).length?`<p class="muted tiny" style="margin:12px 0">Selecciona la localidad correcta:</p>${S.cityResults.map(c=>`<div class="entry"><div class="grow"><strong>${esc(c.name)}</strong><p class="muted tiny">${esc([c.admin1,c.country].filter(Boolean).join(', '))}</p></div>${btn(S.cityEdit?'Usar esta ciudad':'Añadir','choose-city',c.geo_id,'primary')}</div>`).join('')}`:''}</div></div>`;break;
 case 'users': content=`<div class="panel">${ch('Cuentas familiares','Hasta dos cuentas. Toda la información es compartida.')}
 ${(S.users||[]).map(u=>`<div class="entry"><div class="bullet">${icon('users')}</div><div class="grow"><strong>${esc(u.display_name)}</strong><p class="muted">${esc(u.username)}</p></div></div>`).join('')}
 ${S.users.length<2?`<div class="rule"></div><form data-form="add-user" class="stack"><h3>Añadir segundo usuario</h3>${field('display_name','Nombre','','text','required')}${field('username','Usuario','','text','required')}${field('password','Contraseña (mín. 10 caracteres)','','password','required minlength="10"')}<button class="btn primary" type="submit">Crear segundo usuario</button></form>`:''}</div>`;break;
 case 'calendars': content=`<div class="panel">${ch('Calendarios de Google','Añade el enlace privado iCal de cada calendario')}
 <div class="notice info">Google Calendar (PC) → Ajustes → Tu calendario → Integrar calendario → Dirección secreta en formato iCal. Mantén el enlace en privado; equivale a acceso de lectura.</div>
 ${(config.calendars||[]).map(c=>`<div class="entry"><div class="bullet" style="background:${esc(c.color)}25;color:${esc(c.color)}">${icon('calendar')}</div><div class="grow"><strong>${esc(c.label)}</strong><p class="muted">Calendario privado conectado</p></div>${btn('Editar','edit-calendar',c.id)}${btn('Quitar','delete-calendar',c.id,'danger')}</div>`).join('')}
 <div class="rule"></div><form data-form="calendar" class="stack">${field('label','Nombre de calendario','','text','placeholder="Mi calendario" required')}${field('url','Enlace privado iCal','','url','placeholder="https://calendar.google.com/calendar/ical/..." required')}<div class="field"><label>Color</label><input type="color" name="color" value="#526bda"/></div><button class="btn primary" type="submit">Añadir calendario</button></form></div>`;break;
 case 'rss': content=`<div class="panel">${ch('Periódicos','Admite fuentes RSS y Atom')}
 ${(config.sources||[]).map(s=>`<div class="entry"><div class="bullet">${icon('rss')}</div><div class="grow"><strong>${esc(s.name)}</strong><p class="muted tiny">${esc(s.url)}</p></div>${btn('Editar','edit-source',s.id)}${btn('Quitar','delete-source',s.id,'danger')}</div>`).join('')}
 <div class="rule"></div><form data-form="source" class="stack">${field('name','Medio','','text','placeholder="Ej: RTVE" required')}${field('url','URL RSS / Atom','','url','placeholder="https://..." required')}<button class="btn primary" type="submit">Añadir fuente</button></form></div>`;break;
 case 'appearance': content=`<div class="panel">${ch('Apariencia','El tema y los efectos se guardan solo en este dispositivo')}
 <div class="field"><label>Modo de color</label><select id="theme-select" data-theme-select><option value="system" ${S.theme==='system'?'selected':''}>Automático (sistema)</option><option value="light" ${S.theme==='light'?'selected':''}>Claro</option><option value="dark" ${S.theme==='dark'?'selected':''}>Oscuro</option></select></div>
  <label style="display:block;margin-top:16px"><input type="checkbox" data-effects ${document.documentElement.dataset.effects==='0'?'':'checked'}> Efectos animados (lluvia, nieve, nubes). Desactívalos si la pantalla va lenta.</label>
 <div class="rule"></div><h3>Imagen de fondo</h3><p class="muted tiny" style="margin:7px 0 12px">JPG, PNG o WebP de hasta 6 MB. Se adapta a la pantalla sin deformarse, con recorte si es necesario. Compartido para los dos usuarios.</p>
 <form data-form="wallpaper-upload" class="stack"><div class="field"><label>Selecciona una fotografía</label><input name="picture" type="file" accept="image/jpeg,image/png,image/webp" required/></div><div class="actions"><button class="btn primary" type="submit">Aplicar fondo</button><button class="btn" type="button" data-action="remove-wallpaper" ${config.wallpaper?'':'disabled'}>Fondo por defecto</button></div></form></div>`;break;
 case 'banks': content=`<div class="panel full">${ch('Bancos y extractos','Casi todos los extractos se reconocen solos. Si el tuyo falla, indica aquí qué columnas usa.')}${banks._error?`<div class="notice">${esc(banks._error)}</div>`:''}
 ${(Array.isArray(banks)?banks:[]).map(b=>`<div class="entry"><div class="bullet">${icon('bank')}</div><div class="grow"><strong>${esc(b.name)}</strong><p class="muted tiny">${esc([b.config.date,b.config.concept,b.config.amount||[b.config.debit,b.config.credit].filter(Boolean).join(' / ')].join(', '))}</p></div>${btn('Editar','bank-profile-edit',b.id)}${btn('Quitar','delete-bank-profile',b.id,'danger')}</div>`).join('')||'<p class="muted">Todavía no hay bancos configurados.</p>'}
 <div class="rule"></div><form data-form="bank-inspect" class="stack"><div class="field"><label>${bankDraft?.id?`Archivo de ejemplo de ${esc(bankDraft.name)}`:'Añadir un banco: sube un archivo de movimientos como ejemplo'}</label><input name="sample" type="file" accept=".xlsx,.xls,.csv,.txt" required></div><p class="muted tiny">Solo se usa para leer los nombres de las columnas; no se guarda ni se importa.</p><button class="btn primary" type="submit">Leer columnas</button></form>
 ${bankDraft?bankDraftForm():''}</div>`;break;
 case 'home-assistant': content=`<div class="panel full">${ch('Home Assistant','Conexión local con tu instalación')}
 <div class="notice info">En Home Assistant → Perfil → Seguridad crea un <strong>token de acceso de larga duración</strong>. La URL debe ser una IP privada accesible desde el servidor, por ejemplo http://192.168.1.50:8123. No uses localhost si HA está en otro contenedor.</div>
 <form data-form="ha-config" class="stack" style="margin-top:14px">
 ${field('url','Dirección de Home Assistant',ha.url||'','url','placeholder="http://192.168.1.50:8123" required')}
 ${field('token',ha.has_token?'Sustituir token (opcional)':'Token de larga duración','','password',ha.has_token?'placeholder="Deja vacío para conservar el actual"':'required')}
 <div class="actions"><button class="btn primary" type="submit">Guardar conexión</button><button class="btn" type="button" data-action="ha-test">Comprobar conexión</button><button class="btn" type="button" data-action="ha-discover">Buscar dispositivos</button>${ha.has_token?'<button class="btn danger" type="button" data-action="ha-disconnect">Desconectar</button>':''}</div>
 </form>
  ${S.haCandidates?`<div class="rule"></div><h3>Selecciona tus dispositivos</h3><p class="muted tiny">Se incorporan sus controles y sensores disponibles. No se activan entidades deshabilitadas en Home Assistant.</p><div class="ha-select-list">${haSelection(S.haCandidates,ha.selected)}</div><button class="btn primary" data-action="ha-save-entities">Guardar selección</button>`:''}
 </div>`;break;
 case 'holidays': content=`<div class="panel">${ch('Festivos','Aparecen en el calendario familiar')}
 <form data-form="holiday-config" class="stack"><div class="field"><label>Comunidad autónoma</label><select name="region">${choices(Object.entries(holiday.regions||{}),holiday.config?.region||'MD')}</select></div>
 ${field('city','Municipio (referencia)',holiday.config?.city||'','text','placeholder="Ej.: Arganda del Rey"')}
 <label class="ha-select-entry"><input type="checkbox" name="enabled" ${holiday.config?.enabled?'checked':''}/> Mostrar festivos en el calendario</label>
 <button class="btn primary" type="submit">Guardar festivos</button></form>
 <div class="rule"></div><h3>Festivos locales del municipio</h3><p class="muted tiny">Los nacionales y autonómicos se calculan automáticamente. Añade las fechas locales oficiales del ayuntamiento (normalmente dos por año).</p>
 ${(holiday.local||[]).map(h=>`<div class="entry"><div class="grow"><strong>${esc(h.name)}</strong><p class="muted tiny">${formatDate(h.date)}</p></div>${btn('Quitar','delete-local-holiday',h.id,'danger')}</div>`).join('')}
 <form data-form="local-holiday" class="stack">${field('date','Fecha','','date','required')}${field('name','Nombre del festivo','','text','required')}<button class="btn primary" type="submit">Añadir festivo local</button></form>
 </div>`;break;
 case 'backups': content=`<div class="panel">${ch('Copias de seguridad','Incluyen la base de datos y los archivos subidos')}
 <div class="notice info">Copia automática diaria mientras ma-hogar está funcionando. No incluye la clave de Home Assistant. Descarga también copias fuera de la Raspberry para estar protegido ante un fallo de la tarjeta.</div>
 <div class="actions" style="margin-top:13px"><button class="btn primary" type="button" data-action="backup-create">Crear copia ahora</button></div>
 ${(backups.items||[]).slice(0,12).map(b=>`<div class="entry"><div class="bullet">${icon('archive')}</div><div class="grow"><strong>${formatDate(b.created_at)}</strong><p class="muted tiny">${esc((b.bytes/1024/1024).toFixed(2))} MB</p></div><a class="btn small" href="/api/backups/${encodeURIComponent(b.filename)}">Descargar</a></div>`).join('')||'<p class="muted tiny" style="margin-top:12px">Sin copias todavía.</p>'}
 <p class="muted tiny" style="margin-top:12px">La restauración se realiza con ma-hogar detenido siguiendo el README, para no dañar SQLite. Las copias son privadas.</p></div>`;break;
 }
 return `<div class="settings-active"><button class="btn settings-back" data-action="settings-back">${icon('left')}Todos los ajustes</button><div class="page-grid settings-content">${content}</div></div>`;
}

async function openSettingsEditor(kind,id){
 let item;
 if(kind==='calendar')item=await api(`/calendars/detail/${id}`);
 else {const conf=await api('/config');item=(conf.sources||[]).find(s=>s.id===Number(id));}
 if(!item)throw new Error('Elemento no encontrado');
 const modal=document.createElement('div');modal.className='modal-wrap';modal.id='bill-modal';
 const isCal=kind==='calendar';
 modal.innerHTML=`<div class="modal"><div class="modal-head"><h2>Editar ${isCal?'calendario':'fuente RSS'}</h2>${closeButton()}</div><form class="stack" data-form="edit-${kind}"><input type="hidden" name="id" value="${id}" />
 ${field(isCal?'label':'name',isCal?'Nombre del calendario':'Nombre del medio',isCal?item.label:item.name,'text','required')}
 ${field('url',isCal?'Dirección privada iCal':'Dirección RSS',item.url,'url','required')}
 ${isCal?`<div class="field"><label>Color del calendario</label><input type="color" name="color" value="${esc(item.color)}"/></div>`:''}
 <button class="btn primary" type="submit">Guardar cambios</button></form></div>`;
 document.body.appendChild(modal);
}
function closeModal(){document.getElementById('bill-modal')?.remove();S.modal=null}
async function handleClick(e){
 const hit=e.target.closest('[data-action]');if(!hit)return;
 const action=hit.dataset.action,id=hit.dataset.id;
 if(e.type==='click' && hit.matches('input[type=checkbox]'))return;
  try{
   if(action==='tablet-toggle'){tabletMode=!tabletMode;localStorage.setItem('ma-tablet',tabletMode?'1':'0');dashboardDraft=null;shell();renderPage();return}
   if(action==='sidebar-toggle'){sidebarCompact=!sidebarCompact;localStorage.setItem('ma-sidebar-compact',sidebarCompact?'1':'0');document.body.classList.toggle('sidebar-compact',sidebarCompact);hit.setAttribute('aria-pressed',String(sidebarCompact));hit.setAttribute('aria-label',sidebarCompact?'Expandir menú':'Reducir menú');hit.title=sidebarCompact?'Expandir menú':'Reducir menú';return}
   if(action==='tablet-fullscreen'){if(document.fullscreenElement)await document.exitFullscreen();else if(document.documentElement.requestFullscreen)await document.documentElement.requestFullscreen();else toast('Pantalla completa no disponible en este navegador.',true);return}
   if(action==='dashboard-edit'){dashboardDraft=dashboardConfig().map(x=>({...x}));renderPage();return}
   if(action==='dashboard-cancel'){dashboardDraft=null;renderPage();return}
   if(action==='dashboard-reset'){dashboardDraft=dashboardDefaults();renderPage();return}
   if(action==='dashboard-save'){localStorage.setItem(dashboardKey(),JSON.stringify(dashboardDraft));dashboardDraft=null;renderPage();return}
   if(action==='dashboard-up'||action==='dashboard-down'){const i=dashboardDraft.findIndex(x=>x.id===id),j=i+(action==='dashboard-up'?-1:1);if(i>=0&&j>=0&&j<dashboardDraft.length)[dashboardDraft[i],dashboardDraft[j]]=[dashboardDraft[j],dashboardDraft[i]];renderPage();return}
   if(action==='economy-month'){if(id){economy.month=id;await renderPage()}return}
   if(action==='economy-category'){economy.category=economy.category===id?'':id;drawEconomy();return}
   if(action==='economy-notice'){economy.notice=null;drawEconomy();return}
   if(action==='bank-profile-edit'){const b=(await api('/bank/profiles')).find(x=>x.id===Number(id));if(!b)throw new Error('Banco no encontrado');bankDraft={id:b.id,name:b.name,columns:b.config.columns,config:b.config,file:null};await renderBanks();document.querySelector('[data-form="bank-profile"]')?.scrollIntoView({block:'start'});return}
   if(action==='bank-profile-cancel'){bankDraft=null;renderBanks();return}
   if(action==='bank-profile-test'){const form=hit.closest('form'),out=document.getElementById('bank-test');out.innerHTML='';const r=await api('/bank/profiles/test',{method:'POST',json:{file_base64:bankDraft.file,config:bankConfigFrom(Object.fromEntries(new FormData(form)))}});out.innerHTML=bankTestResult(r);out.scrollIntoView({block:'nearest'});return}
  if(action==='open-settings-section'){navigateTo('ajustes',id);return}
  if(action==='settings-back'){navigateTo('ajustes');return}
  if(action==='navigate'){navigateTo(id);return}
  if(action==='refresh'){hit.classList.add('spin');try{await api('/refresh',{method:'POST'});await renderPage()}finally{hit.classList.remove('spin')}return}
  if(action==='toggle-theme'){switchTheme(document.querySelector('.profile-trigger'));return}
  if(action==='select-city'){await changeCity(Number(id));return}
  if(action==='edit-calendar'||action==='edit-source'){await openSettingsEditor(action==='edit-calendar'?'calendar':'source',id);return}
  if(action==='edit-city'){S.cityEdit=Number(id);S.cityResults=[];renderPage();return}
  if(action==='cancel-city'){S.cityEdit=null;S.cityResults=[];renderPage();return}
  if(action==='choose-city'){
    const path=S.cityEdit?`/weather/cities/${S.cityEdit}`:'/weather/cities';
    await api(path,{method:S.cityEdit?'PUT':'POST',json:{geo_id:Number(id)}});
    S.cityEdit=null;S.cityResults=[];toast('Localidad guardada');renderPage();return;
  }
  if(action==='delete-city'){
    if(!confirm('¿Quitar esta localidad?'))return;
    await api(`/weather/cities/${id}`,{method:'DELETE'});
    S.activeCityId=0;localStorage.removeItem('ma-city');toast('Localidad eliminada');renderPage();return;
  }
  if(action==='remove-wallpaper'){
    await api('/theme/background',{method:'DELETE'});applyWallpaper(false);toast('Fondo por defecto restaurado');renderPage();return;
  }
  if(action==='ha-test'){const r=await api('/ha/test');toast(r.message||'Conexión correcta');return}
  if(action==='ha-discover'){
    toast('Consultando dispositivos…');const r=await api('/ha/entities');S.haCandidates=r.items||[];toast(`${S.haCandidates.length} entidades disponibles`);renderPage();return;
  }
  if(action==='ha-disconnect'){
    if(!confirm('¿Desconectar Home Assistant y ocultar todos los dispositivos?'))return;
    await api('/ha/config',{method:'DELETE'});S.haCandidates=null;toast('Desconectado');renderPage();return;
  }
  if(action==='ha-save-entities'){
    const chosen=new Set([...document.querySelectorAll('[data-ha-select]:checked')].map(x=>x.dataset.haSelect));
    const ids=S.haCandidates.filter(e=>chosen.has(e.device_id||e.entity_id)).map(e=>e.entity_id);
    await api('/ha/entities',{method:'PUT',json:{entity_ids:ids}});toast('Dispositivos seleccionados');renderPage();return;
  }
  if(action==='ha-action'||action==='ha-temperature'){
    const node=action==='ha-temperature'?document.querySelector(`[data-ha-temp="${CSS.escape(id)}"]`):null;
    const command=action==='ha-temperature'?'set_temperature':hit.dataset.command;
    const value=action==='ha-temperature'?Number(node?.value):hit.dataset.value||null;
    if(haPending.has(id))return;
    const checking=['turn_on','turn_off'].includes(command),label=command==='turn_on'?'Encendiendo…':command==='turn_off'?'Apagando…':'Enviando…';
    haPending.set(id,label);hit.disabled=true;hit.setAttribute('aria-busy','true');const flips=hit.matches('.switch'),oldLabel=hit.textContent;if(flips)hit.setAttribute('aria-checked',String(command==='turn_on'));else hit.textContent=label;
    try{await api('/ha/devices/'+encodeURIComponent(id)+'/action',{method:'POST',json:{action:command,value}});if(checking){const confirmed=await confirmHaState(id,command==='turn_on'?'on':'off');toast(confirmed?(command==='turn_on'?'Dispositivo encendido':'Dispositivo apagado'):'Orden enviada; todavía no se ha confirmado el estado',!confirmed)}else toast('Orden enviada a Home Assistant')}
    finally{haPending.delete(id);hit.disabled=false;hit.removeAttribute('aria-busy');if(!flips)hit.textContent=oldLabel;if(S.user)await renderPage()}
    return;
  }
  if(action==='delete-local-holiday'){
    if(!confirm('¿Eliminar esta fecha local?'))return;
    await api('/holidays/local/'+id,{method:'DELETE'});toast('Festivo local eliminado');renderPage();return;
  }
  if(action==='backup-create'){
    hit.disabled=true;
    try{await api('/backups',{method:'POST'});toast('Copia creada correctamente');await renderPage()}
    finally{hit.disabled=false}
    return;
  }
  if(action==='logout'){await api('/auth/logout',{method:'POST'});S.user=null;await boot();return}
  if(action==='prev-month'||action==='next-month'||action==='today-month'){
   if(action==='today-month')S.month=today().slice(0,7);
   else{const [y,m]=S.month.split('-').map(Number),d=new Date(y,m-1+(action==='next-month'?1:-1),1);S.month=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`}
   renderPage();return
  }
  if(action==='close-modal'){closeModal();return}
  if(action.startsWith('delete-')){
   const url={ 'delete-statement':`/economy/statements/${id}`,
    'delete-calendar':`/calendars/${id}`,'delete-source':`/news/sources/${id}`,'delete-bank-profile':`/bank/profiles/${id}` }[action];
   if(!url)return;
   if(!confirm(action==='delete-statement'?'¿Quitar este extracto y todos sus movimientos?':'¿Eliminar este elemento?'))return;
   await api(url,{method:'DELETE'});toast('Eliminado');renderPage();return;
  }
 }catch(ex){toast(errText(ex),true)}
}
async function handleSubmit(e){
 const form=e.target.closest('[data-form]');if(!form)return;e.preventDefault();
 const name=form.dataset.form;let data=Object.fromEntries(new FormData(form).entries());
 const submit=form.querySelector('button[type=submit]');if(submit)submit.disabled=true;
 try{
  if(name==='setup'||name==='login'){
    if(name==='setup')await api('/auth/setup',{method:'POST',json:data});
    else await api('/auth/login',{method:'POST',json:data});
    toast(name==='setup'?'Tu hogar está listo':'Sesión iniciada');await boot();return;
  }
   if(name==='bank-inspect'||name==='bank-header'){const sample=form.querySelector('[name=sample]')?.files?.[0];if(sample&&sample.size>10000000)throw new Error('El archivo supera 10 MB');const file=sample?await fileBase64(sample):bankDraft.file;const r=await api('/bank/profiles/inspect',{method:'POST',json:{file_base64:file,header_row:data.header_row?Number(data.header_row):null}});
    // Al editar se conserva lo ya configurado mientras las columnas sigan existiendo.
    const old=bankDraft?.id?bankDraft.config:null,keep=old&&['date','value_date','concept','amount','debit','credit'].every(k=>!old[k]||r.columns.includes(old[k]));
    bankDraft={id:bankDraft?.id,name:document.querySelector('[data-form="bank-profile"] [name=name]')?.value||bankDraft?.name||'',columns:r.columns,config:keep?old:r.suggestion,file,header_row:r.header_row};await renderBanks();return}
   if(name==='bank-profile'){const id=bankDraft.id;await api('/bank/profiles'+(id?'/'+id:''),{method:id?'PUT':'POST',json:{name:data.name,config:bankConfigFrom(data)}});bankDraft=null;toast('Banco guardado');renderBanks();return}
  if(name==='city-search'){
    const r=await api('/weather/search?q='+encodeURIComponent(data.query));
    S.cityResults=r.items||[];if(!S.cityResults.length)toast('No se ha encontrado esa localidad. Prueba con otro nombre.',true);
    renderPage();return;
  }
  else if(name==='wallpaper-upload'){
    const file=form.querySelector('input[type=file]')?.files?.[0];
    if(!file)throw new Error('Selecciona una imagen');
    if(file.size>6_000_000)throw new Error('La imagen supera los 6 MB');
    const r=await api('/theme/background',{method:'PUT',headers:{'Content-Type':file.type},body:file});
    applyWallpaper(true,r.version);
  }
  else if(name==='ha-config'){
    await api('/ha/config',{method:'PUT',json:{url:data.url,token:data.token||''}});
    S.haCandidates=null;
  }
  else if(name==='holiday-config'){
    data.enabled=!!form.querySelector('[name=enabled]:checked');await api('/holidays/config',{method:'PUT',json:data});
  }
  else if(name==='local-holiday')await api('/holidays/local',{method:'POST',json:data});
  else if(name==='calendar'){await api('/calendars',{method:'POST',json:data})}
  else if(name==='source'){await api('/news/sources',{method:'POST',json:data})}
  else if(name==='edit-calendar'||name==='edit-source'){
    const id=data.id;delete data.id;
    await api(name==='edit-calendar'?`/calendars/${id}`:`/news/sources/${id}`,{method:'PUT',json:data});closeModal();
  }
  else if(name==='add-user'){await api('/users',{method:'POST',json:data})}
  toast('Guardado correctamente');renderPage();
 }catch(ex){toast(errText(ex),true)}finally{if(submit)submit.disabled=false}
}
async function refreshSky(){const cities=await get('/weather/cities');if(!Array.isArray(cities)||!cities.length)return;const city=cities.find(c=>c.id===S.activeCityId)||cities[0];setWeather(await get('/weather?city_id='+city.id))}
async function boot(){try{const auth=await api('/auth/status');S.setup=auth.setup;S.user=auth.user;if(!S.user){applyWallpaper(false);softenSky();authScreen()}else {const cfg=await get('/config');applyWallpaper(cfg.wallpaper,cfg.wallpaper_version);view();if(S.page!=='inicio')refreshSky()}}catch(e){root.innerHTML=`<div class="auth-bg"><div class="auth-card"><h1>Servidor no disponible</h1><p class="muted">${esc(errText(e))}</p><button class="btn primary" style="margin-top:20px" onclick="location.reload()">Reintentar</button></div></div>`}}
applyTheme();applyEffects();
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',()=>{if(S.theme==='system'){applyTheme('system');paintSky()}});
function mayRefresh(){
 if(!S.user||S.loading||document.hidden||S.modal||dashboardDraft||document.querySelector('.modal-wrap'))return false;
 // Evitar perder datos en formularios abiertos: no refrescar Ajustes ni formularios activos.
 if(S.page==='ajustes')return false;
 if(document.activeElement?.matches('input:not([type=checkbox]),textarea,select,[contenteditable="true"]'))return false;
 return true;
}
async function backgroundRefresh(){
 if(!mayRefresh())return;
 // Intervalo de 45 s: sincroniza cambios locales entre dispositivos.
 // El servidor conserva sus TTL independientes para RSS, meteo y calendarios.
 await renderPage();
}
setInterval(backgroundRefresh,45000);
setInterval(updatePageDate,2000);
setInterval(()=>{if(S.user&&!document.hidden&&S.page!=='inicio')refreshSky()},900000);
setInterval(()=>{if(S.page==='domotica')backgroundRefresh()},12000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden){updatePageDate();if(mayRefresh())backgroundRefresh()}});
window.addEventListener('focus',()=>{updatePageDate();if(mayRefresh())backgroundRefresh()});
window.addEventListener('scroll',softenSky,{passive:true});
window.addEventListener('popstate',()=>{
 if(!S.user)return;
 const route=routeFromAddress();
 navigateTo(route.page,route.section,{record:false});
});
root.addEventListener('click',handleClick);
root.addEventListener('submit',handleSubmit);
root.addEventListener('change',e=>{const el=e.target;if(!dashboardDraft)return;const id=el.dataset.dashboardVisible||el.dataset.dashboardWide;if(!id)return;const block=dashboardDraft.find(x=>x.id===id);if(block)block[el.dataset.dashboardVisible?'visible':'wide']=el.checked});
root.addEventListener('input',e=>{if(e.target.dataset.economy==='q'){economy.q=e.target.value;drawEconomy()}});
root.addEventListener('change',e=>{
 const el=e.target;
 if(el.dataset.economy==='category'){economy.category=el.value;drawEconomy();return}
 if(!el.dataset.movement)return;
 const value=el.value;el.blur();changeCategory(el.dataset.movement,value).catch(ex=>{toast(errText(ex),true);drawEconomy()});
});
document.addEventListener('click',e=>{const hit=e.target.closest?.('#bill-modal [data-action]');if(hit?.dataset.action==='close-modal')closeModal();if(hit?.dataset.action==='economy-scope'){const {id,value,scope}=hit.dataset;closeModal();changeCategory(id,value,scope).catch(ex=>toast(errText(ex),true))}});
document.addEventListener('pointermove',e=>{const panel=e.target.closest?.('.panel');if(!panel)return;const box=panel.getBoundingClientRect();panel.style.setProperty('--mx',`${e.clientX-box.left}px`);panel.style.setProperty('--my',`${e.clientY-box.top}px`)},{passive:true});
document.addEventListener('click',e=>{const menu=document.querySelector('.profile-menu');if(menu?.open&&(!menu.contains(e.target)||e.target.closest('[data-action]')))menu.open=false});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(document.getElementById('bill-modal')){closeModal();return}const menu=document.querySelector('.profile-menu[open]');if(menu){menu.open=false;menu.querySelector('summary')?.focus()}}});
document.addEventListener('submit',e=>{if(e.target.closest('#bill-modal'))handleSubmit(e)});
document.addEventListener('change',e=>{if(e.target.matches('[data-theme-select]')){applyTheme(e.target.value);paintSky();return}if(e.target.matches('[data-effects]')){applyEffects(e.target.checked);return}if(e.target.id==='statement-input'){const files=[...e.target.files];e.target.value='';uploadStatements(files)}});
// En Economía se puede soltar el extracto en cualquier punto de la pantalla.
const dropping=e=>S.user&&S.page==='economia'&&e.dataTransfer?.types.includes('Files');
document.addEventListener('dragover',e=>{if(dropping(e)){e.preventDefault();document.body.classList.add('dropping')}});
document.addEventListener('dragleave',e=>{if(!e.relatedTarget)document.body.classList.remove('dropping')});
document.addEventListener('drop',e=>{document.body.classList.remove('dropping');if(dropping(e)){e.preventDefault();uploadStatements(e.dataTransfer.files)}});
boot();
