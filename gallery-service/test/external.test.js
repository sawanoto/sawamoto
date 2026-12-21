import {test} from 'node:test';
import assert from 'node:assert/strict';
import {generateKeyPair,exportJWK,SignJWT} from 'jose';
import {getPlatformProxy} from 'wrangler';
import worker from '../worker.js';

const env={ACCESS_TEAM:'external-test',ACCESS_AUD:'gallery',OWNER_EMAIL:'owner@example.org',
  GITHUB_TOKEN:'dummy',REPO:'example/gallery',BRANCH:'main',SUBMISSION_CLIENT_ID:'sample.access'};
const path='/api/v1/submissions';
const image=new Blob([Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAIAAABLbSncAAAAFUlEQVR4nGP8//8/AzbAhFV00EoAAFbUAw037MyjAAAAAElFTkSuQmCC','base64')],{type:'image/png'});
const id=crypto.randomUUID();
function form(pair=false){
  const data=new FormData();
  data.set('category','portrait');
  data.set('drawing',image,'drawing.png');
  if(pair) data.set('reference',image,'photo.png');
  return data;
}

test('service JWT only creates validated portraits in a single commit',async t=>{
  const proxy=await getPlatformProxy({persist:false});
  t.after(()=>proxy.dispose());
  env.IMAGES=proxy.env.IMAGES;
  const {publicKey,privateKey}=await generateKeyPair('RS256');
  const key={...await exportJWK(publicKey),kid:'test'};
  const sign=claims=>new SignJWT(claims).setProtectedHeader({alg:'RS256',kid:key.kid})
    .setIssuer('https://external-test.cloudflareaccess.com').setAudience(env.ACCESS_AUD).setExpirationTime('2m').sign(privateKey);
  const claims={common_name:env.SUBMISSION_CLIENT_ID,type:'app',sub:''};
  const service=await sign(claims), owner=await sign({email:env.OWNER_EMAIL,sub:'owner'});
  const send=(body=form(),token=service,route=path,config=env,requestId=id)=>worker.fetch(new Request('https://admin.test'+route,
    {method:'POST',body,headers:{'Idempotency-Key':requestId,'Cf-Access-Jwt-Assertion':token}}),config);
  const writes=[];
  let saved, conflict=false;
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    if(url.endsWith('/certs')) return Response.json({keys:[key]});
    if(opts.method==='GET'){
      if(url.endsWith('/heads/main'))return Response.json({object:{sha:'head'}});
      if(url.endsWith('/commits/head'))return Response.json({tree:{sha:'root'}});
      if(url.endsWith('/trees/root?recursive=1'))return Response.json({tree:conflict?[{path:'content/galleries/'+id+'.json',sha:'old'}]:[]});
      if(url.endsWith('/blobs/old'))return Response.json({content:Buffer.from(JSON.stringify(saved)).toString('base64')});
      throw Error('unexpected read');
    }
    writes.push({url,body:JSON.parse(opts.body)});
    return Response.json({sha:'new'});
  });
  assert.equal((await send(form(),'')).status,401);
  assert.equal((await send(form(),owner)).status,403);
  assert.equal((await send(form(),await sign({...claims,common_name:'other'}))).status,403);
  assert.equal((await send(form(),service,'/api/items')).status,403);
  assert.equal((await send(form(),service,path,{...env,SUBMISSION_CLIENT_ID:''})).status,503);
  assert.equal((await send(form(),service,path,env,'bad')).status,400);
  for(const [name,value,status] of [['category','life',400],['remove','1',400],['comment','a'.repeat(2001),400],
    ['date','2026-02-30',400],['reference',new Blob(['bad'],{type:'image/jpeg'}),415],
    ['drawing',new Blob([image],{type:'image/jpeg'}),415],
    ['drawing',new Blob([new Uint8Array(1500001)],{type:'image/jpeg'}),413]]){
    const data=form();data.set(name,value);
    assert.equal((await send(data)).status,status,name);
  }
  const missing=form();missing.delete('drawing');assert.equal((await send(missing)).status,400);
  const dup=form();dup.append('drawing',image);assert.equal((await send(dup)).status,400);
  assert.equal(writes.length,0);
  for(const pair of [false,true]){
    const data=form(pair);
    if(pair){data.set('comment','手描き');data.set('source','AI生成');data.set('date','2026-01-12');}
    const response=await send(data);
    assert.equal(response.status,201);
    assert.deepEqual(await response.json(),{id,number:1,commit:'new'});
    const changes=writes.find(x=>x.url.endsWith('/trees')).body.tree;
    saved=JSON.parse(changes.find(x=>x.path.endsWith(id+'.json')).content);
    assert.equal(saved.photos.length,pair?2:1);
    assert.equal(saved.date,pair?'2026-01-12':new Date(Date.now()+32400000).toISOString().slice(0,10));
    if(pair){assert.equal(saved.description,'手描き');assert.equal(saved.source,'AI生成');}
    assert.equal(writes.at(-1).body.force,false);
    writes.length=0;
  }
  conflict=true;
  assert.equal((await send()).status,409);
  assert.equal(writes.length,0);
});
