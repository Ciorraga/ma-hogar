const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../frontend/app.js'),'utf8');
test('theme reflects actual mode and preserves system setting',()=>{const button={},select={};const storage={};const c=vm.createContext({S:{theme:'system'},localStorage:{setItem:(k,v)=>storage[k]=v},document:{documentElement:{dataset:{}},querySelector:q=>q.includes('toggle-theme')?button:select},matchMedia:()=>({matches:true})});vm.runInContext(source.slice(source.indexOf('function applyTheme('),source.indexOf('function applyWallpaper(')),c);c.applyTheme('system');assert.equal(c.document.documentElement.dataset.theme,'dark');assert.match(button.textContent,/modo claro/);assert.equal(select.value,'system');c.applyTheme('light');assert.match(button.textContent,/modo oscuro/);assert.equal(storage['ma-theme'],'light')});
test('header date uses local calendar day',()=>{const node={dataset:{}};const c=vm.createContext({document:{getElementById:id=>id==='page-date'?node:null},Date,Intl,today:()=> '2026-10-28'});vm.runInContext(source.slice(source.indexOf('function updatePageDate()'),source.indexOf('// Navegación SPA:')),c);c.updatePageDate();assert.match(node.textContent,/\d/);assert.equal(node.dataset.date,'2026-10-28')});
