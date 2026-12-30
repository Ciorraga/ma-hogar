const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../frontend/app.js'),'utf8');
const start=source.indexOf('function haGroups(');
const end=source.indexOf('async function domoticsPage()',start);
const context=vm.createContext({esc:String,icon:()=>'',haLabel:e=>e.state,haControl:()=>'<button>Control</button>'});
vm.runInContext(source.slice(start,end),context);
test('groups by device identity, not similar names',()=>{
 const groups=context.haGroups([
  {entity_id:'switch.a',device_id:'one',device_name:'Enchufe'},
  {entity_id:'sensor.a',device_id:'one',device_name:'Enchufe'},
  {entity_id:'switch.b',device_id:'two',device_name:'Enchufe'},
  {entity_id:'sensor.sun',name:'Sol'},
 ]);
 assert.equal(groups.length,3);
 assert.equal(groups[0].entities.length,2);
 assert.equal(groups[2].id,'sensor.sun');
});
test('configuration is separated from primary functions',()=>{
 const card=context.haDeviceCard({name:'Enchufe',entities:[
  {entity_id:'switch.a',domain:'switch',name:'Enchufe',state:'on'},
  {entity_id:'switch.lock',domain:'switch',name:'Bloqueo',state:'off',entity_category:'config'},
  {entity_id:'sensor.power',domain:'sensor',name:'Potencia',state:'10'},
 ]});
 assert.ok(card.indexOf('Bloqueo')>card.indexOf('<details>'));
 assert.ok(card.indexOf('Enchufe</strong>')<card.indexOf('<details>'));
 assert.ok(card.indexOf('Potencia')>card.indexOf('<details>'));
});
test('smoke and unavailable sensors have meaningful states',()=>{
 assert.match(context.haEntity({name:'Humo',domain:'binary_sensor',state:'on',attributes:{device_class:'smoke'}}),/Humo detectado/);
 assert.doesNotMatch(context.haEntity({name:'Enchufe',state:'unavailable'}),/<button>/);
});
test('a lit device glows and sensor-only devices show their reading',()=>{
 const lamp=state=>context.haDeviceCard({name:'Salón',entities:[{domain:'light',name:'Salón',state}]});
 assert.match(lamp('on'),/is-on/);assert.doesNotMatch(lamp('off'),/is-on/);assert.doesNotMatch(lamp('unavailable'),/is-on|<button>/);
 assert.match(context.haDeviceCard({name:'Termómetro',entities:[{domain:'sensor',name:'Temperatura',state:'21.5'}]}),/reading">21.5/);
});
