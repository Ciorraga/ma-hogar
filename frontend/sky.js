// Cielo de fondo: sigue la hora, el amanecer y anochecer reales y el tiempo de la localidad elegida.
// Las estrellas se dibujan una vez; solo la lluvia y la nieve mantienen una animación en el lienzo.
const html=document.documentElement;
const sky=document.getElementById('sky'),canvas=sky.querySelector('canvas'),ctx=canvas.getContext('2d');
const calm=matchMedia('(prefers-reduced-motion: reduce)');
let sunrise=7.5*60,sunset=20.5*60,particles=[],frame=0,last=0;

const minutes=text=>{const m=/T(\d{2}):(\d{2})/.exec(text||'');return m?Number(m[1])*60+Number(m[2]):null};
const kind=code=>{
 const n=Number(code);
 if(n>=95)return 'storm';
 if([71,73,75,77,85,86].includes(n))return 'snow';
 if(n>=51)return 'rain';
 if(n===45||n===48)return 'fog';
 if(n===3)return 'cloudy';
 return n===2?'partly':'clear';
};
const moving=()=>html.dataset.effects!=='0'&&!calm.matches&&!document.hidden;

function placeSun(){
 // Recorre la mitad derecha del cielo para no tapar el reloj.
 const now=new Date(),t=now.getHours()*60+now.getMinutes(),day=t>=sunrise&&t<sunset;
 const phase=Math.abs(t-sunrise)<50?'dawn':Math.abs(t-sunset)<50?'dusk':day?'day':'night';
 const span=day?sunset-sunrise:1440-(sunset-sunrise),progress=(day?t-sunrise:(t-sunset+1440)%1440)/span;
 sky.style.setProperty('--orb-x',`${(56+progress*36).toFixed(1)}%`);
 sky.style.setProperty('--orb-y',`${(17-9*Math.sin(Math.PI*progress)).toFixed(1)}vh`);
 sky.dataset.orb=day?'sun':'moon';
 if(html.dataset.sky!==phase){html.dataset.sky=phase;paint()}
}

function size(){
 const ratio=Math.min(devicePixelRatio||1,2);
 canvas.width=innerWidth*ratio;canvas.height=innerHeight*ratio;ctx.setTransform(ratio,0,0,ratio,0,0);
}

function stars(){
 // Semilla fija: las mismas estrellas en cada repintado.
 let seed=7;const random=()=>(seed=seed*16807%2147483647)/2147483647;
 ctx.fillStyle='#fff';
 for(let i=0;i<150;i++){
  const depth=random();
  ctx.globalAlpha=.25+depth*.6;ctx.beginPath();
  ctx.arc(random()*innerWidth,random()*innerHeight*.75,.4+depth*depth*1.1,0,7);ctx.fill();
 }
 ctx.globalAlpha=1;
}

function drop(anywhere){
 const depth=Math.random(),snow=sky.dataset.weather==='snow';
 return {x:Math.random()*(innerWidth+120),y:anywhere?Math.random()*innerHeight:-30,depth,
  speed:snow?22+depth*38:620+depth*520,phase:Math.random()*6};
}

function draw(delta){
 const snow=sky.dataset.weather==='snow',dark=html.dataset.theme==='dark';
 ctx.clearRect(0,0,innerWidth,innerHeight);
 ctx.fillStyle=ctx.strokeStyle=snow||dark?'#fff':'#3d5f96';ctx.lineCap='round';
 for(const p of particles){
  p.y+=p.speed*delta;p.x-=snow?Math.sin(p.y/60+p.phase)*.4:p.speed*delta*.12;
  if(p.y>innerHeight+30)Object.assign(p,drop(false));
  ctx.globalAlpha=(snow?.45:.14)+p.depth*(snow?.45:.24);ctx.beginPath();
  if(snow){ctx.arc(p.x,p.y,1.2+p.depth*2,0,7);ctx.fill()}
  else{const length=10+p.depth*16;ctx.lineWidth=.8+p.depth*.7;ctx.moveTo(p.x,p.y);ctx.lineTo(p.x+length*.12,p.y-length);ctx.stroke()}
 }
 ctx.globalAlpha=1;
}

function loop(time){
 frame=requestAnimationFrame(loop);
 // 30 imágenes por segundo bastan y alivian una tablet siempre encendida.
 if(time-last<32)return;
 draw(Math.min(.06,(time-last)/1000));last=time;
}

export function paint(){
 cancelAnimationFrame(frame);frame=0;size();ctx.clearRect(0,0,innerWidth,innerHeight);
 if(document.body.classList.contains('has-wallpaper'))return;
 const weather=sky.dataset.weather;
 if(['rain','storm','snow'].includes(weather)){
  if(html.dataset.effects==='0')return;
  const amount=Math.min(1.4,innerWidth*innerHeight/1300000);
  particles=Array.from({length:Math.round((weather==='snow'?90:weather==='storm'?170:110)*amount)},()=>drop(true));
  draw(0);if(moving()){last=performance.now();frame=requestAnimationFrame(loop)}
 }else if(html.dataset.theme==='dark'&&html.dataset.sky!=='day'&&weather!=='cloudy'&&weather!=='fog')stars();
}

export function setWeather(data){
 const code=data?.current?.weather_code;if(code==null)return;
 sunrise=minutes(data.daily?.sunrise?.[0])??sunrise;sunset=minutes(data.daily?.sunset?.[0])??sunset;
 const next=kind(code);
 if(sky.dataset.weather!==next){sky.dataset.weather=next;paint()}
 placeSun();
}

let resizing;
addEventListener('resize',()=>{clearTimeout(resizing);resizing=setTimeout(paint,150)});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)placeSun();paint()});
calm.addEventListener('change',paint);
setInterval(placeSun,60000);
placeSun();paint();
