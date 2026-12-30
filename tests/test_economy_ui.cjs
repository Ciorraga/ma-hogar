const {test,before}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
let eco;
before(async()=>{eco=await import('data:text/javascript;base64,'+fs.readFileSync(path.join(__dirname,'../frontend/economy.js')).toString('base64'))});
const esc=x=>String(x).replaceAll('<','&lt;'),tools={esc,icon:()=>'',empty:(_,t)=>t};
const move=(id,day,concept,amount_cents,category)=>({id,day,concept,amount_cents,category});
const data=()=>({categories:[{id:'compras',name:'Compras'},{id:'ocio',name:'Ocio'},{id:'ingresos',name:'Ingresos'},{id:'otros',name:'Sin clasificar'}],month:'2026-12',
 months:[{month:'2026-11',categories:{compras:3000}},{month:'2026-12',categories:{compras:5000,ocio:1000,ingresos:90000}}],
 movements:[move(1,'2026-12-02','<b>Café Ámbar</b>',-5000,'compras'),move(2,'2026-12-04','Cine',-1000,'ocio'),move(3,'2026-12-01','Nómina',90000,'ingresos')],
 previous:[{day:'2026-11-03',amount_cents:-1000,category:'compras'},{day:'2026-11-20',amount_cents:-2000,category:'compras'}],
 statements:[{id:1,filename:'a.csv',count:3,first:'2026-12-01',last:'2026-12-04'}]});
test('income never counts as spending',()=>{const m=data().months[1];assert.equal(eco.spentIn(m),6000);assert.equal(eco.spentIn(m,'ocio'),1000);assert.equal(eco.spentIn(m,'ingresos'),90000)});
test('daily total accumulates and respects the filter',()=>{assert.deepEqual(eco.accumulate(data().movements,'',5),[0,5000,5000,6000,6000]);assert.deepEqual(eco.accumulate(data().movements,'ingresos',2),[90000,90000])});
test('search ignores accents and case',()=>assert.deepEqual(eco.visibleMovements(data().movements,{q:'ambar CAFE'}).map(m=>m.id),[1]));
test('view filters by type, escapes text and compares the same days',()=>{
 const all=eco.economyView(data(),{month:null,category:'',q:'',notice:null},tools);
 assert.ok(!all.includes('<b>Café'));assert.match(all,/50,00\s€ más que en noviembre hasta el día 4/);
 const one=eco.economyView(data(),{month:null,category:'ocio',q:'',notice:null},tools);
 assert.equal((one.match(/class="movement"/g)||[]).length,1);
});
test('first use only asks for the statement',()=>{const html=eco.economyView({...data(),months:[],month:null,movements:[]},{category:'',q:''},tools);assert.match(html,/statement-input/);assert.ok(!html.includes('bar-chart'))});
