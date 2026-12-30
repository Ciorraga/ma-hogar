// Economía: cálculos y vista de los extractos. No consulta la API; app.js le pasa los datos.
export const COLORS={supermercado:'#2fb380',restaurantes:'#ff7d45',vivienda:'#5b7cfa',suministros:'#ffb02e',telefonia:'#22b8cf',transporte:'#e2557a',compras:'#a66bf0',hogar:'#b98a5a',salud:'#ff6b81',seguros:'#4c9a9a',suscripciones:'#d45fd0',ocio:'#3fa7ff',educacion:'#8bbf3f',impuestos:'#8a94ad',efectivo:'#c9a227',transferencias:'#7f8fd0',otros:'#9aa3b8',ingresos:'#19a67a',traspasos:'#6d7690'};
export const NOT_SPENDING=['ingresos','traspasos'];
const spends=category=>!NOT_SPENDING.includes(category);
const toDate=(month,day=1)=>new Date(Number(month.slice(0,4)),Number(month.slice(5,7))-1,day,12);
export const monthName=(month,year=false)=>new Intl.DateTimeFormat('es-ES',year?{month:'long',year:'numeric'}:{month:'long'}).format(toDate(month));
const daysIn=month=>new Date(Number(month.slice(0,4)),Number(month.slice(5,7)),0).getDate();
const plain=text=>String(text).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();

// Gasto de un mes: el total o el de la categoría filtrada. Los ingresos llegan ya en positivo.
export const spentIn=(month,category='')=>category?month.categories[category]||0:Object.entries(month.categories).reduce((n,[id,cents])=>n+(spends(id)?cents:0),0);
// Dinero acumulado día a día; posición 0 = día 1.
export function accumulate(movements,category,days){
 const perDay=Array(days).fill(0);
 for(const m of movements)if(category?m.category===category:spends(m.category))perDay[Number(m.day.slice(8,10))-1]-=m.amount_cents*(category==='ingresos'?-1:1);
 let total=0;return perDay.map(cents=>total+=cents);
}
export function visibleMovements(movements,{category='',q=''}){
 const words=plain(q).split(/\s+/).filter(Boolean);
 return movements.filter(m=>(!category||m.category===category)&&words.every(w=>plain(m.concept).includes(w)));
}

export function economyView(data,state,{esc,icon,empty}){
 const euro=(cents,round=false)=>new Intl.NumberFormat('es-ES',{style:'currency',currency:'EUR',maximumFractionDigits:round?0:2,minimumFractionDigits:round?0:2}).format((cents||0)/100);
 const upload=(text,cls)=>`<label class="btn ${cls}" for="statement-input">${text}</label>`;
 const input='<input id="statement-input" class="sr-only" type="file" accept=".xlsx,.xls,.csv,.txt,.pdf" multiple>';
 const notice=state.notice?`<div class="notice ${state.notice.bad?'':'info'} economy-notice" role="status"><span>${esc(state.notice.text)}</span>${state.notice.configure?'<button class="btn small" data-action="open-settings-section" data-id="banks">Abrir Ajustes de bancos</button>':''}<button class="btn small" data-action="economy-notice">Cerrar</button></div>`:'';
 if(!data.months.length)return `${notice}<div class="panel"><div id="drop" class="upload-zone">${input}${icon('file')}<h2>Sube el extracto de tu banco</h2><p class="muted">Arrastra aquí el Excel, CSV o PDF. Los gastos se ordenan solos por mes y tipo.</p>${upload('Elegir archivo','primary')}</div></div>`;

 const names=Object.fromEntries(data.categories.map(c=>[c.id,c.name])),category=state.category;
 const at=data.months.findIndex(m=>m.month===data.month),month=data.months[at],before=data.months[at-1],newest=at===data.months.length-1;
 const days=daysIn(data.month),lastDay=newest?Math.max(...data.movements.map(m=>Number(m.day.slice(8,10)))):days;
 const now=accumulate(data.movements,category,days),prior=before?accumulate(data.previous,category,daysIn(before.month)):null;
 const spent=spentIn(month,category),income=month.categories.ingresos||0;

 // Con el mes a medias se compara con el anterior hasta ese mismo día.
 let compare='';
 if(prior){
  const partial=lastDay<days,base=partial?prior[Math.min(lastDay,prior.length)-1]:prior.at(-1),diff=spent-base;
  compare=`${diff===0?'Lo mismo que':`${euro(Math.abs(diff))} ${diff>0?'más':'menos'} que`} en ${monthName(before.month)}${partial?` hasta el día ${lastDay}`:''}`;
 }

 const from=Math.min(at,Math.max(0,data.months.length-12)),shown=data.months.slice(from,from+12),pairs=!category;
 const top=Math.max(1,...shown.map(m=>Math.max(spentIn(m,category),pairs?m.categories.ingresos||0:0)));
 const height=cents=>Math.max(cents>0?.02:0,cents/top).toFixed(3);
 const bars=`<div class="bar-chart">${shown.map(m=>{const s=spentIn(m,category),i=m.categories.ingresos||0;return `<button class="bar-col" data-action="economy-month" data-id="${m.month}" ${m.month===data.month?'aria-current="true"':''} title="${esc(monthName(m.month,true))}: ${euro(s)}${pairs?`, ingresos ${euro(i)}`:''}" aria-label="${esc(monthName(m.month,true))}: ${euro(s)}"><span class="bar-value">${euro(s,true)}</span><span class="bar-pair"><i class="bar" style="--h:${height(s)}${category?`;--c:${COLORS[category]}`:''}"></i>${pairs?`<i class="bar income" style="--h:${height(i)}"></i>`:''}</span><span class="bar-label">${esc(new Intl.DateTimeFormat('es-ES',{month:'short'}).format(toDate(m.month)))}${m.month.endsWith('-01')?` ${m.month.slice(2,4)}`:''}</span></button>`}).join('')}</div>`;

 const slices=Object.entries(month.categories).filter(([id,cents])=>spends(id)&&cents!==0).sort((a,b)=>b[1]-a[1]),whole=slices.reduce((n,[,cents])=>n+Math.max(0,cents),0)||1;
 let offset=0;
 const rings=slices.filter(x=>x[1]>0).map(([id,cents])=>{const share=cents/whole*100,ring=`<circle class="slice ${category&&category!==id?'dim':''}" data-action="economy-category" data-id="${id}" cx="21" cy="21" r="15.9155" stroke="${COLORS[id]}" stroke-dasharray="${Math.max(.3,share-(slices.length>1?.7:0)).toFixed(2)} 100" stroke-dashoffset="${(-offset).toFixed(2)}"><title>${esc(names[id])}: ${euro(cents)}</title></circle>`;offset+=share;return ring}).join('');
 const breakdown=slices.length?`<div class="breakdown"><div class="donut"><svg viewBox="0 0 42 42" aria-hidden="true">${rings}</svg><div><strong>${euro(category&&spends(category)?month.categories[category]||0:spentIn(month),true)}</strong><span>${category&&spends(category)?`${Math.round(Math.max(0,month.categories[category]||0)/whole*100)} %`:'en total'}</span></div></div>
 <div class="category-list">${slices.map(([id,cents])=>`<button class="category-row" data-action="economy-category" data-id="${id}" aria-pressed="${category===id}" style="--c:${COLORS[id]}"><span>${esc(names[id])}</span><span class="muted">${cents>0?`${Math.round(cents/whole*100)} %`:''}</span><strong>${euro(cents)}</strong></button>`).join('')}</div></div>`:empty('wallet','No hay gastos este mes.');

 const peak=Math.max(1,...now.slice(0,lastDay),...(prior||[])),floor=Math.min(0,...now.slice(0,lastDay),...(prior||[]));
 const points=(values,length)=>values.slice(0,length).map((v,i)=>`${(i/30*600).toFixed(1)},${(190-(v-floor)/(peak-floor)*180).toFixed(1)}`);
 const line=points(now,lastDay),color=category?COLORS[category]:'var(--accent)';
 const pace=`<div class="pace" style="--c:${color}"><svg viewBox="0 0 600 200" preserveAspectRatio="none" role="img" aria-label="Acumulado de ${esc(monthName(data.month))}: ${euro(now[lastDay-1])}">${prior?`<polyline class="pace-before" points="${points(prior,prior.length).join(' ')}"/>`:''}<polygon class="pace-fill" points="0,200 ${line.join(' ')} ${((lastDay-1)/30*600).toFixed(1)},200"/><polyline class="pace-now" points="${line.length>1?line.join(' '):`${line[0]} 6,${line[0].split(',')[1]}`}"/></svg><span class="pace-top">${euro(peak,true)}</span><div class="pace-axis"><span>1</span><span>10</span><span>20</span><span>31</span></div></div><div class="legend"><span style="--c:${color}">${esc(monthName(data.month))}</span>${prior?`<span class="dashed">${esc(monthName(before.month))}</span>`:''}</div>`;

 const list=visibleMovements(data.movements,state),options=id=>data.categories.map(c=>`<option value="${c.id}" ${c.id===id?'selected':''}>${esc(c.name)}</option>`).join('');
 const present=data.categories.filter(c=>c.id===category||data.movements.some(m=>m.category===c.id)),unsorted=data.movements.filter(m=>m.category==='otros').length;
 const step=(delta,label,name)=>{const target=data.months[at+delta];return `<button class="round" data-action="economy-month" data-id="${target?.month||''}" ${target?'':'disabled'} aria-label="${label}">${icon(name)}</button>`};
 return `${notice}
 <div class="economy-bar"><div class="actions">${step(-1,'Mes anterior','left')}<h2>${esc(monthName(data.month,true).replace(/^./,c=>c.toUpperCase()))}</h2>${step(1,'Mes siguiente','right')}</div><div class="actions">${category?`<button class="btn filter-chip" data-action="economy-category" data-id="${category}" style="--c:${COLORS[category]}">${esc(names[category])}${icon('close')}</button>`:''}${input}${upload('Subir extracto','primary')}</div></div>
 <div class="page-grid">
 <div class="panel full economy-summary"><div><p class="muted">${category?esc(names[category]):'Gastos'}</p><div class="spend-total">${euro(spent)}</div><p class="muted small">${compare}</p>${category?'':`<dl><div><dt>Ingresos</dt><dd>${euro(income)}</dd></div><div><dt>${income-spent<0?'Has gastado de más':'Te queda'}</dt><dd class="${income-spent<0?'danger':'success'}">${euro(Math.abs(income-spent))}</dd></div></dl>`}</div>
 <div>${bars}${pairs?'<div class="legend"><span style="--c:var(--accent)">Gastos</span><span style="--c:var(--income)">Ingresos</span></div>':''}</div></div>
 <div class="panel"><div class="panel-head"><h3>En qué se va</h3></div>${breakdown}</div>
 <div class="panel"><div class="panel-head"><h3>${category==='ingresos'?'Ingresos día a día':'Gasto día a día'}</h3></div>${pace}</div>
 <div class="panel full"><div class="panel-head"><h3>Movimientos</h3></div>
 <div class="movement-filters"><div class="field"><label for="economy-q">Buscar</label><input id="economy-q" type="search" data-economy="q" value="${esc(state.q)}" placeholder="Comercio o concepto" autocomplete="off"></div><div class="field"><label for="economy-category">Tipo</label><select id="economy-category" data-economy="category"><option value="">Todos</option>${present.map(c=>`<option value="${c.id}" ${c.id===category?'selected':''}>${esc(c.name)}</option>`).join('')}</select></div></div>
 ${unsorted&&category!=='otros'?`<p class="small unsorted">Hay ${unsorted} sin clasificar. <button class="link" data-action="economy-category" data-id="otros">Verlos</button></p>`:''}
 <div class="movements">${list.map(m=>`<div class="movement"><time datetime="${m.day}">${Number(m.day.slice(8,10))} ${esc(new Intl.DateTimeFormat('es-ES',{month:'short'}).format(toDate(m.day)))}</time><span class="movement-name">${esc(m.concept)}</span><select class="movement-category" data-movement="${m.id}" aria-label="Tipo de ${esc(m.concept)}" style="--c:${COLORS[m.category]}">${options(m.category)}</select><strong class="${m.amount_cents>0?'success':''}">${m.amount_cents>0?'+':''}${euro(m.amount_cents)}</strong></div>`).join('')||empty('wallet','Ningún movimiento coincide con el filtro.')}</div></div>
 <div class="panel full"><details><summary>Extractos subidos (${data.statements.length})</summary>${data.statements.map(x=>`<div class="entry"><div class="grow"><strong>${esc(x.filename)}</strong><p class="muted">${x.count} movimientos, del ${esc(x.first.split('-').reverse().join('/'))} al ${esc(x.last.split('-').reverse().join('/'))}</p></div><button class="btn small danger" data-action="delete-statement" data-id="${x.id}">Quitar</button></div>`).join('')}</details></div>
 </div>`;
}
