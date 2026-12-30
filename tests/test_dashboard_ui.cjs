const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const src=fs.readFileSync(require('node:path').join(__dirname,'../frontend/app.js'),'utf8');
const part=src.slice(src.indexOf('const dashboardBlocks='),src.indexOf('function authScreen()'));
function setup(values={}){const storage={getItem:k=>values[k]??null};const c=vm.createContext({localStorage:storage,esc:String});vm.runInContext(part+';this.config=dashboardConfig;this.setTablet=v=>tabletMode=v;',c);return c}
test('defaults provide independent dashboard blocks',()=>{const c=setup();assert.equal(c.config().length,5);assert.equal(c.config().find(x=>x.id==='news').wide,true);assert.equal(c.config().find(x=>x.id==='domotics').wide,true)});
test('economy is hidden and domotics shown by default',()=>{const c=setup();assert.equal(c.config().find(x=>x.id==='economy').visible,false);assert.equal(c.config().find(x=>x.id==='domotics').visible,true)});
test('saved configuration is validated and keeps new blocks',()=>{const c=setup({'ma-inicio-normal':JSON.stringify([{id:'events',visible:false,wide:true},{id:'events'},{id:'tasks'},{id:'shopping'}])});const blocks=c.config();assert.equal(blocks.length,5);assert.equal(blocks[0].id,'events');assert.equal(blocks[0].visible,false);assert.equal(blocks[0].wide,true);assert.equal(blocks.find(x=>x.id==='domotics').visible,true)});
test('domotics stays full width and can be hidden',()=>{const c=setup({'ma-inicio-normal':JSON.stringify([{id:'domotics',visible:false,wide:false}])});const block=c.config()[0];assert.equal(block.visible,false);assert.equal(block.wide,true)});
test('tablet and normal use independent preferences',()=>{const c=setup({'ma-inicio-tablet':JSON.stringify([{id:'economy',visible:true}])});assert.equal(c.config()[0].id,'weather');c.setTablet(true);assert.equal(c.config()[0].id,'economy');assert.equal(c.config()[0].visible,true)});
