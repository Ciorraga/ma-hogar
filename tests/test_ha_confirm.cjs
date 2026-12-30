const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../frontend/app.js'),'utf8');
const code=source.slice(source.indexOf('async function confirmHaState('),source.indexOf('function haDeviceCard('));
function make(api){const c=vm.createContext({api,AbortController,setTimeout,clearTimeout,Date,Promise,encodeURIComponent});vm.runInContext(code,c);return c.confirmHaState}
test('confirms only the expected observed state',async()=>{let n=0;const confirm=make(async()=>({state:++n===2?'on':'off'}));assert.equal(await confirm('switch.test','on',1000),true);assert.equal(n,2)});
test('timeout does not claim success',async()=>{const confirm=make(async()=>({state:'off'}));assert.equal(await confirm('switch.test','on',10),false)});
test('connection error is not success',async()=>{const confirm=make(async()=>{throw Error('offline')});await assert.rejects(confirm('switch.test','on',1000),/offline/)});
