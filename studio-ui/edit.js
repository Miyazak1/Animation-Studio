'use strict';
// The visible selection, the version locked for editing and its eventual result
// are independent. Only a confirmed write is labelled as readable by the agent.
let chosen41='', latest41='', writing41=false, seenResult41='', sending41='';
const pickable41=r=>isImg(r)&&r.kind!=='审核节点';
function targets41(id){
 const marked=marks.filter(k=>isImg(get(k)));
 if(view==='compare')return [compare,id].filter(k=>isImg(get(k)));
 const current=isImg(get(id))&&(!marked.length||id===chosen41||view==='board'||view==='viewer');
 return [...new Set([...marked,...(current?[id]:[])])]
}
function compact41(text,action,icon,hint){
 return '<button class="minor41" data-do="'+action+'" title="'+E(hint||text)+'" aria-label="'+E(text)+'">'+I(icon)+'<span>'+E(text)+'</span></button>'
}
function editFooter(id){
 const lock=D.edit?.lock,last=D.edit?.last;
 const targets=targets41(id),multi=marks.length,monitor=paired&&['viewer','compare','board'].includes(view);
 const bar=$('status');
 const editing=!!lock||!!last?.pending;
 const visible=editing||monitor||!!id||multi>0;
 document.body.classList.toggle('monitor',monitor);
 document.body.classList.toggle('multi',visible);
 if(!visible){bar.innerHTML='';return}
 const location=view==='compare'?'B':id===chosen41?'当前':'显示中';
 const label=multi?'已选 '+multi+' 项':id?location+'　'+id:'当前工作区';
 const info=[...(multi?marks:[]),id&&'当前显示 '+id].filter(Boolean).join('　');
 const other=view!=='compare'&&view!=='board'&&multi>=2&&marks.filter(k=>media(get(k))).length>=2;
 const agent=paired?agentName():'Codex';
 let html='<span id="saved" role="status" data-state="'+(smoke?'preview':'saving')+'" title="只记录本机选择，不会自动发送图片或消息。">'+
  (smoke?I('link')+'预览模式':I('clock')+'正在记录')+'</span>';
 html+=multi?B(label+' ×','clear','','clear41',info+' · 清除多选'):'<span class="clip context41" title="'+E(info)+'">'+E(label)+'</span>';
 if(multi&&id&&!lock)html+='<span class="clip context41 current41" title="'+E(info)+'">'+E(location+'　'+id)+'</span>';
 html+=grow;
 if(other)html+=compact41('联看','board','grid');
 if(monitor&&multi===2&&view!=='compare'&&view!=='board')html+=compact41('对比','compare','compare');
 if(monitor)html+=compact41('复制上下文','copyContext','doc');
 if(lock){
  const state=lock.stale?.length?'版本已变，请核对':lock.status==='working'?'修改中':'已锁定';
  const hint='定位锁定图　'+lock.name+'　'+lock.id+(lock.refs.length?'　参考 '+lock.refs.join('、'):'')+(lock.stale?.length?'　请核对 '+lock.stale.join('、')+' 后重新锁定':'');
  html+='<button class="locked41" data-do="editlocate" data-state="'+lock.status+'" title="'+E(hint)+'" aria-label="'+E(hint)+'">'+I('lock')+
   '<strong>'+state+'</strong><span class="clip">'+E(lock.id)+'</span>'+(lock.refs.length?'<small>参考 '+lock.refs.length+'</small>':'')+'</button>'+
   B('解除锁定','editunlock','','unlock41','解除锁定 · '+lock.id)
 }else{
  if(last&&(last.pending||targets.length)){
   html+=compact41(last.pending?'查看 A/B':'最近对比','editlast','compare','查看 A 原图 '+last.id+' 和 B 新版 '+last.result)
  }
  if(!last?.pending&&targets.some(k=>pickable41(get(k)))){
   const hint=targets.length>1?'选择修改主图与参考图':'锁定 '+targets[0]+'，然后在 '+agent+' 中说明修改要求';
   html+=B('锁定修改','editlock','lock','edit41',hint)
  }
 }
 bar.innerHTML=html
}
function selection41(id,shot){
 const requestId=latest41=crypto.randomUUID();
 if(id!==chosen41)chosen41='';
 const explicitCurrent=!!id&&id===chosen41;
 editFooter(id);
 if(smoke)return;
 later('save',()=>{
  try{save(id,shot,requestId,explicitCurrent)}
  catch(e){sync41({requestId,ok:false,error:e.message});return}
  later('syncWait41',()=>sync41({requestId,ok:false,error:'记录超时，请重试'}),4500)
 },60);
 scheduleReturn41()
}
function sync41(x){
 if(x.requestId!==latest41||smoke)return;
 clearTimeout(timers.syncWait41);
 const saved=$('saved');
 if(saved){
  saved.dataset.state=x.ok?'saved':'failed';
  saved.title=x.ok?'选择已写入本机，项目中的 '+(paired?agentName():'Codex')+' 可按需读取。未发送图片或消息。':(x.error||'无法记录选择');
  saved.innerHTML=x.ok?I('check')+'已记录<span> · '+E(paired?agentName():'Codex')+' 可读取</span>':B('记录失败 · 重试','editretry','reload','','重新记录当前选择')
 }
 if(x.ok){
  confirmReturn41(x.requestId);
  later('expire41',()=>{
   if(x.requestId!==latest41||!saved?.isConnected)return;
   saved.dataset.state='expired';
   saved.title='已过五分钟，请更新当前浏览记录。已锁定的修改对象不变。';
   saved.innerHTML=B('记录过期 · 更新','editretry','clock','','重新记录当前选择')
  },300000)
 }
}
async function updateLock41(op,args){
 if(writing41)return;
 writing41=true;
 try{
  const edit=await ask(op,args);
  D.edit=edit;
  status();
  toast(op==='editlock'?'已锁定 '+edit.lock.id+'，可继续浏览其他画面':'已解除锁定');
 }finally{writing41=false}
}
function chooseLock41(){
 if(D.edit?.lock||D.edit?.last?.pending||writing41)return;
 const rows=targets41(['viewer','compare','board','visual','library','review','modeling','routes'].includes(view)?active:'').map(k=>get(k));
 const allowed=rows.filter(pickable41);if(!allowed.length)return;
 const save=(r,refs)=>updateLock41('editlock',{id:r.id,rev:Number(r.rev),refs});
 if(rows.length===1){
  const r=rows[0];
  if(r.id===active&&(chosen41===r.id||marks.includes(r.id)))return save(r,[]);
  modal('<h2>锁定这张图？</h2><p>仅修改以下图片。之后切换浏览不会更换修改对象。</p><div class="target41">'+img(r)+'<span>'+E(title(r))+'<small>'+E(r.id)+'</small></span></div>',()=>save(r,[]));
  $('modal').querySelector('.primary').textContent='确认锁定';return
 }
 const preferred=allowed.find(r=>r.id===active)||allowed[0];
 const dialog=$('modal');
 modal('<h2>锁定修改对象</h2><p>选择一张主图。浏览其他画面时，修改对象保持不变。</p>'+
  '<div class="edits41">'+rows.map((r,i)=>
    '<div class="target41"><label><input type="radio" name="target41" value="'+i+'" '+(r===preferred?'checked':'')+(pickable41(r)?'':' disabled')+'>'+
      img(r)+'<span><b>'+E(title(r))+'</b><small>'+E(r.id)+'</small></span></label>'+
    '<label class="ref41"><input type="checkbox" '+(view!=='compare'?'checked':'')+'>参考</label></div>'
   ).join('')+'</div>',async()=>{
    const r=rows[Number(dialog.querySelector('input[name=target41]:checked').value)];
    const refs=all('.target41 .ref41 input').flatMap((el,i)=>el.checked&&rows[i]!==r?[rows[i].id]:[]);
    await save(r,refs)
   });
 dialog.querySelector('.primary').textContent='锁定主图'
}
async function editAction41(k){
 if(k==='editretry')return status();
 if(k==='editlock')return chooseLock41();
 const {lock,last}=D.edit||{};
 if(k==='editlast'&&last&&!lock)return openResult41(last);
 if(!lock||writing41)return;
 if(k==='editlocate'){
  marks=[lock.id,...lock.refs];openAsset(lock.id);return
 }
 if(k==='editunlock'){
  const release=()=>updateLock41('editunlock',{token:lock.token,status:lock.status});
  if(lock.status!=='working')return release();
  modal('<h2>解除正在修改的锁定？</h2><p>'+E(lock.name)+'　'+E(lock.id)+'</p><p>解除后，此次修改无法再通过原锁登记新版。已开始的生成不会自动取消。</p>',release);
  $('modal').querySelector('.primary').textContent='确认解除'
 }
}
function openResult41(last){
 if(!isImg(get(last.id))||!isImg(get(last.result)))return toast('对比版本不完整，请刷新工作台');
 seenResult41=last.token;
 remember();
 pool=items.filter(isImg);
 marks=[last.id,last.result];
 startCompare(marks,false)
}
function scheduleReturn41(){
 const last=D.edit?.last;
 if(smoke||D.edit?.lock||!last?.pending||seenResult41===last.token)return;
 later('return41',()=>{
  if(smoke||D.edit?.lock||last.token!==D.edit?.last?.token||!D.edit.last.pending||seenResult41===last.token)return;
  // Preserve dialogs (including an unsent director review), credentials and a yet-unsaved pin.
  if($('modal').open||view==='settings')return;
  if(videoBusy||pinning||writing41||holding||document.activeElement?.matches('textarea,input:not([type=range]),[contenteditable=true]')){
   scheduleReturn41();return
  }
  openResult41(last)
 },250)
}
async function confirmReturn41(requestId){
 const last=D.edit?.last;
 if(!last?.pending||D.edit.lock||sending41||$('modal').open||view!=='compare'||compare!==last.id||active!==last.result)return;
 const images=all('.screen img');
 if(images.length!==2)return;
 const same=()=>requestId===latest41&&view==='compare'&&compare===last.id&&active===last.result&&!D.edit.lock&&D.edit.last?.token===last.token&&D.edit.last.pending;
 try{
  await Promise.all(images.map(im=>im.decode()));
  await new Promise(done=>requestAnimationFrame(done));
  if(!same()||sending41||$('modal').open||!images.every(im=>im.isConnected&&im.naturalWidth))return;
  sending41=last.token;
  try{
   const state=await ask('editack',{token:last.token,id:last.id,result:last.result,requestId});
   if(D.edit.last?.token===last.token&&!D.edit.lock){
    D.edit=state;
    status()
   }
  }catch(e){toast('对比未确认，点击「查看 A/B」重试。'+e.message)}
  finally{sending41=''}
 }catch(e){if(same())toast('回图未载入，检查文件后点击「查看 A/B」重试')}
}
