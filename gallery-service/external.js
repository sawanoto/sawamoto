export const endpoint = '/api/v1/submissions';
const limit = 3_100_000;
const fields = new Set(['category','drawing','reference','date','comment','source']);
function reject(message, status=400) {
  throw Object.assign(new Error(message), {status});
}

async function parse(request) {
  if (!/^multipart\/form-data\s*;/i.test(request.headers.get('content-type') || '') || !request.body)
    reject('multipart/form-data が必要です。',415);
  const chunks=[];
  let size=0;
  const reader=request.body.getReader();
  while (true) {
    const {value,done}=await reader.read();
    if (done) break;
    size+=value.length;
    if (size>limit) {
      await reader.cancel();
      reject('送信容量を超えています。',413);
    }
    chunks.push(value);
  }
  let data;
  try {
    data=await new Response(new Blob(chunks),{headers:{'Content-Type':request.headers.get('content-type')}}).formData();
  } catch { reject('投稿形式が不正です。'); }
  const seen=new Set();
  for (const [key,value] of data) {
    if (!fields.has(key) || seen.has(key)) reject('未対応または重複した項目です。');
    seen.add(key);
    if ((key==='drawing'||key==='reference') !== (value instanceof Blob)) reject('項目の形式が不正です。');
  }
  return data;
}

async function normalize(file,images) {
  if (!file || !file.size) reject('画像が必要です。');
  if (file.size>1_500_000) reject('画像は1枚1.5MB以下です。',413);
  if (!['image/jpeg','image/png'].includes(file.type)) reject('JPEGかPNGを使用してください。',415);
  if (!images) reject('画像処理が未設定です。',503);
  let info, jpeg;
  try {
    info=await images.info(file.stream());
  } catch { reject('画像の形式を確認してください。',415); }
  if (info.format!==file.type || !info.width || !info.height || info.width*info.height>40_000_000)
    reject('形式が一致する4000万画素以下の画像を使用してください。',415);
  try {
    const result=await images.input(file.stream())
      .transform({width:1920,height:1920,fit:'scale-down',background:'#ffffff'})
      .output({format:'image/jpeg',quality:85,anim:false});
    jpeg=await result.response().blob();
  } catch { reject('画像を変換できません。形式と画像処理の利用枠を確認してください。',422); }
  if (jpeg.size>1_500_000) reject('変換後の画像が大きすぎます。縮小してください。',413);
  return jpeg;
}

export async function submit(request,repo,images,validate) {
  if (request.method!=='POST') reject('POSTのみ利用できます。',405);
  const id=request.headers.get('Idempotency-Key');
  if (!id) reject('Idempotency-Key が必要です。');
  const data=await parse(request);
  if (data.get('category')!=='portrait') reject('未対応のカテゴリーです。');
  const keys=data.has('reference') ? ['drawing','reference'] : ['drawing'];
  const photos=keys.map(()=>'assets/images/galleries/'+crypto.randomUUID()+'.jpg');
  const today=new Date(Date.now()+9*3600000).toISOString().slice(0,10);
  const date=data.get('date')??today;
  if (date.startsWith('0000-')) reject('制作日を確認してください。');
  const item=validate({id,kind:data.get('category'),photos,date,
    description:data.get('comment'),source:data.get('source')});
  const form=new FormData();
  form.set('item',JSON.stringify(item));
  form.set('paths',JSON.stringify(photos));
  for (const key of keys) {
    const file=await normalize(data.get(key),images);
    form.append('images',file,'photo.jpg');
  }
  // No version field: a repeated ID always conflicts, never replaces an existing entry.
  const result=await repo.save(form);
  return {id,...result};
}
