const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
function fixture(state, handler = async () => []) {
  const calls = [], elements = new Map(), replaced = [];
  const element = () => ({addEventListener(){},setAttribute(){},isConnected:true});
  const root = {innerHTML:'',isConnected:true,setAttribute(){},querySelector(selector){
    if(!elements.has(selector))elements.set(selector,element());return elements.get(selector);
  },querySelectorAll(){return [];}};
  const context = {window:{},setTimeout,clearTimeout,document:{title:'',getElementById:()=>element()},
    location:{hash:'',pathname:'/',reload(){}},history:{replaceState(...args){replaced.push(args);}}};
  vm.runInNewContext(fs.readFileSync('src/projectbench/web/accounts.js','utf8'),context);
  const api = async path => {calls.push(path);return path==='/api/v1/auth/session'?state:handler(path);};
  const esc = value => String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const manager = context.window.createAccountManager({api,esc,view:()=>root,toast(){}});
  return {manager,root,calls,context,replaced};
}

test('unauthenticated startup shows login without fetching private datasets',async()=>{
  const f=fixture({authenticated:false,capabilities:[]});
  assert.equal(await f.manager.start(),false);
  assert.match(f.root.innerHTML,/Iniciar sesión/);
  assert.deepEqual(f.calls,['/api/v1/auth/session']);
});

test('restricted accounts cannot request the account manager dataset',async()=>{
  const f=fixture({authenticated:true,user:{id:'u'},capabilities:['project.read']});
  await f.manager.render(f.root,'cuentas');
  assert.match(f.root.innerHTML,/No tienes permiso/);
  assert.ok(!f.calls.includes('/api/v1/accounts'));
});

test('personal profile escapes nickname and does not expose a level editor',async()=>{
  const f=fixture({authenticated:true,capabilities:[],user:{id:'u',username:'safe',nickname:'<img onerror="bad">',level_access:10,revision:1,session_id:'s'}},async()=>[]);
  await f.manager.render(f.root,'cuenta');
  assert.match(f.root.innerHTML,/&lt;img onerror=&quot;bad&quot;&gt;/);
  assert.doesNotMatch(f.root.innerHTML,/<img onerror=/);
  assert.doesNotMatch(f.root.innerHTML,/name="level_access"/);
  assert.ok(f.calls.includes('/api/v1/auth/devices'));
});

test('pairing fragment is removed and requires an explicit redemption action',async()=>{
  const f=fixture({authenticated:false,capabilities:[]});
  f.context.location.hash='#vincular/temporary-test-token';
  assert.equal(await f.manager.start(),false);
  assert.equal(f.replaced[0][2],'/#cuenta');
  assert.match(f.root.innerHTML,/Vincular este navegador/);
  assert.ok(!f.calls.includes('/api/v1/auth/redeem'));
});

test('permission loss on a background read refreshes capabilities and preserves other data loading',async()=>{
  const state={authenticated:true,capabilities:['inventory.read']};
  const f=fixture(state);await f.manager.refresh();
  const result=await f.manager.optional('inventory.read',async()=>{
    state.capabilities=[];const error=new Error('revoked');error.status=403;throw error;
  },[]);
  assert.deepEqual(result,[]);
  assert.equal(f.manager.can('inventory.read'),false);
});


test('only a loopback connection offers explicit return to the local owner context',async()=>{
  const local=fixture({authenticated:false,capabilities:[],local_connection:true});
  await local.manager.start();
  assert.match(local.root.innerHTML,/Usar el acceso local de confianza/);
  const remote=fixture({authenticated:false,capabilities:[],local_connection:false});
  await remote.manager.start();
  assert.doesNotMatch(remote.root.innerHTML,/Usar el acceso local de confianza/);
});
