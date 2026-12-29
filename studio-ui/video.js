'use strict';
let currentPacket='',provider=null,videoBusy=false;
const presets={
 kling:{name:'可灵 Kling',base:'https://api-singapore.klingai.com',model:'kling-v2-6',quality:'pro',tip:'文生视频、首帧或首尾帧。默认地址为新加坡，保存前请核对账户区域和服务根地址。图生视频沿用输入画幅。'},
 ark:{name:'火山方舟 Seedance',base:'https://ark.cn-beijing.volces.com/api/v3',model:'',quality:'720p',tip:'填写模型或接入点 ID。参考图与首尾帧分开使用，部分模型要求 adaptive。'},
 custom:{name:'自定义异步接口',base:'',model:'',quality:'720p',tip:'Bearer 鉴权 · 使用约定的 /tasks JSON 协议，详见 local-tools/视频与联动.md。'}
};
const input=(id,label,value='',type='text',ph='')=>'<label>'+label+'<input autocomplete="off" step="any" type="'+type+'" id="'+id+'" value="'+E(value)+'" placeholder="'+E(ph)+'"></label>';
const selectBox=(id,label,options,value)=>'<label>'+label+'<select id="'+id+'">'+options.map(([k,t])=>'<option value="'+E(k)+'" '+(k===value?'selected':'')+'>'+E(t)+'</option>').join('')+'</select></label>';
const val=id=>$(id).value.trim();
function cloudPage(){
 return rail()+'<main><div class="scroll"><div class="videoPage" id="cloudPage"></div></div></main>'
}
function formSettings(c){
 const p=presets[c.provider],jwt=c.auth==='jwt';
 $('cloudPage').innerHTML='<div class="flex"><h1>视频服务</h1>'+grow+B('视频生成','tab:generate','next')+'</div><p class="dim">密钥由当前 Windows 账户加密保存。手动导出无需配置。本地推理尚未启用。</p>'+
 '<div class="fields">'+selectBox('service','服务商',Object.entries(presets).map(([k,x])=>[k,x.name]),c.provider)+
 (c.provider==='kling'?selectBox('authType','认证方式',[['key','API Key'],['jwt','Access Key / Secret Key']],c.auth):'<span></span>')+
 '</div><p class="dim">'+E(p.tip)+'</p>'+input('baseUrl','API 地址',c.base,'url','https://…')+input('modelId','模型 ID',c.model)+
 input('apiKey',jwt?'Access Key':'API Key','','password',c.configured?'已保存，留空沿用':'仅在此处输入')+
 (jwt?input('apiSecret','Secret Key','','password',c.configured?'已保存，留空沿用':''):'')+
 '<div class="fields">'+input('seconds','默认时长（秒）',c.seconds,'number')+input('ratio','画幅',c.ratio)+
 input('quality',c.provider==='kling'?'模式 · std / pro':'分辨率',c.quality)+selectBox('currency','费用币种',[['CNY','人民币'],['USD','美元']],c.currency)+
 input('limit','单次估算上限',c.limit==='0'?'':c.limit,'number','填写正数')+'</div>'+
 '<p class="dim">按你填写的估算拦截超限提交，实际扣费由服务商决定。更换配置前请先收回在途任务。</p>'+
 '<div class="flex wrap">'+B('保存配置','providerSave','','primary')+(provider.configured?B('测试已保存连接','providerTest','link')+grow+B('移除凭据','providerForget'):'')+'</div><p id="cloudInfo" role="status"></p>';
 $('service').onchange=()=>{let k=val('service');formSettings(k===provider.provider?provider:{...provider,...presets[k],provider:k,configured:false,auth:'key'})};
 if($('authType'))$('authType').onchange=()=>formSettings({...c,auth:val('authType'),configured:false,base:val('baseUrl'),model:val('modelId')});
}
function pickPacket(){
 let rows=D.video.packets.filter(t=>t.shot===page);
 return rows.find(t=>t.id===currentPacket)||rows[0]
}
function generatePage(){
 if(!D.shots.some(t=>t.镜号===page))page=D.shots[0]?.镜号||'';
 const p=pickPacket(),c=provider,rows=D.video.packets.filter(t=>t.shot===page);
 currentPacket=p?.id||'';
 const jobs=D.video.cloud;
 $('cloudPage').innerHTML='<div class="flex"><h1>视频生成</h1>'+grow+B(c.configured?presets[c.provider].name+' · '+c.model:'配置视频服务','tab:settings','link','soft')+'</div>'+
 (D.shots.length?selectBox('cloudShot','镜头',D.shots.map(t=>[t.镜号,t.镜号+'　'+t.页题+'　·　'+t.画面.slice(0,28)]),page):'<p>请先登记分镜。</p>')+
 (p?selectBox('cloudPlan','提示词版本',rows.map(t=>[t.id,t.id+'　'+t.body.mode]),p.id)+
 '<p class="copy">'+E(p.body.zh||p.body.en)+'</p><p class="dim">'+E(p.body.changes)+'</p>'+refStrip(p.body.refs)+
 '<div class="flex wrap">'+B('生成前核对','quoteVideo','','primary')+B('修改方案','editPlan:'+p.id,'doc')+B('手动导出','exportVideo:'+p.id,'folder')+'</div>':
 (D.shots.length?'<p class="dim">可在 Codex 中说「为 '+E(page)+' 准备可灵样片方案」，也可以在这里填写提示词。</p>'+B('新建样片方案','editPlan','plus','soft'):''))
 +'<p id="cloudInfo" role="status"></p><h2>生成记录</h2><div id="cloudRows">'+jobList(jobs)+'</div>';
 if($('cloudShot'))$('cloudShot').onchange=()=>{page=val('cloudShot');currentPacket='';generatePage();status()};
 if($('cloudPlan'))$('cloudPlan').onchange=()=>{currentPacket=val('cloudPlan');generatePage();status()};
 status()
}
function refStrip(refs){
 return '<div class="refStrip">'+refs.map(x=>'<figure>'+img(get(x.id))+'<figcaption>'+E(x.role)+' · '+E(x.id)+'</figcaption></figure>').join('')+'</div>'
}
function jobList(jobs){
 return jobs.map(t=>'<article><div class="flex wrap"><b>'+E(t.options.packet)+'</b><small>'+E(t.options.config.model)+'</small>'+grow+E(t.state)+'</div><small>'+E(t.updated)+'　'+E(t.remote||t.job)+'　估算 '+E(t.options.estimate)+' '+E(t.options.config.currency)+'</small>'+
 (t.message?'<p>'+E(t.message)+'</p>':'')+'<div class="flex wrap">'+
 (t.asset&&get(t.asset)?B('观看','open:'+t.asset,'play','soft')+badge(get(t.asset))+B('审核','review:'+t.asset,'check')+revise(get(t.asset)):
 t.state==='提交待核实'?B('关联服务商任务号','recoverVideo:'+t.job):['失败','已取消'].includes(t.state)?'':B('查询结果','pollVideo:'+t.job,'reload')+(t.state==='排队中'&&t.options.config.provider!=='kling'?B('申请取消','cancelVideo:'+t.job):''))+
 B('返工','editPlan:'+t.options.packet,'doc')+'</div>'+(t.asset?notesFor(get(t.asset)):'')+'</article>').join('')||'<p class="dim">暂无云端任务</p>'
}
async function fillCloud(){
 const node=$('cloudPage');if(!node)return;
 try{provider=await ask('provider');if(!node.isConnected)return;
 if(view==='settings')formSettings(provider);else generatePage()
 }catch(e){node.textContent=e.message}
}
function editor(id){
 const p=D.video.packets.find(t=>t.id===id),b=p?.body||{},options=[['','未选择'],...items.filter(isImg).map(t=>[t.id,title(t)+' · '+t.id])];
 const line=x=>'<div class="fields refLine">'+selectBox('','参考图',options,x.id)+input('','用途',x.role)+'</div>';
 const refs=b.refs||marks.filter(k=>isImg(get(k))).map((id,i)=>({id,role:i?'尾帧':'首帧'}));
 modal('<h2>'+E(p?.shot||page)+' · '+(p?'新建修订':'样片方案')+'</h2><div class="videoForm">'+input('intent','导演意图',b.intent)+input('motion','运镜与动作',b.motion)+
 '<label>实际发送的提示词<textarea required id="promptText">'+E(b.params?.language==='en'?b.en:b.zh||b.en)+'</textarea></label>'+input('negative','负面提示词',b.negative)+
 '<div id="refLines">'+refs.map(line).join('')+'</div><button type="button" id="addRef">＋ 参考图</button>'+
 input('changes','本次修改',p?'':'首轮样片')+'<p>保存新版本，不会提交生成。云端参数沿用当前服务配置。</p></div>',async()=>{
  const rr=all('.refLine').map(n=>({id:n.querySelector('select').value,role:n.querySelector('input').value.trim()})).filter(x=>x.id);
  const lang=b.params?.language==='en'||(!b.zh&&b.en)?'en':'zh';
  const shot=p?.shot||page;
  if(!val('changes'))throw Error('请记录本次变化');
  const key=await ask('packet',{shot,segment:p?.segment||'01',plan:p?.plan||'A',mode:b.mode||'样片',deps:b.deps||[],intent:val('intent'),motion:val('motion'),[lang]:val('promptText'),negative:val('negative'),changes:val('changes'),refs:rr,model:provider?.configured?provider.model:'',params:{language:lang}});
  page=shot;currentPacket=key;toast('已保存新版本')
 });
 $('addRef').onclick=()=>$('refLines').insertAdjacentHTML('beforeend',line({role:'首帧'}));
 $('modal').querySelector('.primary').textContent='保存方案'
}
function showQuote(){
 if(!provider.configured)return tab('settings');
 const p=pickPacket(),c=provider;
 modal('<h2>确认生成 · '+E(p.id)+'</h2><p>'+E(c.model)+'　'+E(c.base)+'</p><p>请按服务商报价填写本次估算，上限 '+E(c.limit)+' '+c.currency+'。</p><div class="videoForm">'+input('estimate','估算费用（'+c.currency+'）','','number')+'</div>',async()=>{
  const q=await ask('quote',{packet:p.id,estimate:val('estimate')});if(q.config.revision!==c.revision)throw Error('配置已变化，请刷新后重新核对');
  return ()=>confirmQuote(q)
 });
 $('modal').querySelector('.primary').textContent='下一步 · 核对内容'
}
function confirmQuote(q){
 modal('<h2>上传与费用确认</h2><p>'+E(q.packet)+'　'+E(q.mode)+'</p><p>'+E(q.config.base)+'<br>'+E(q.config.model)+' · '+q.seconds+' 秒 · '+E(q.quality)+' · '+E(q.ratio)+'</p>'+(q.ratio!==D.cfg.aspect?'<p class="amber">项目目标为 '+E(D.cfg.aspect)+'，请确认输出画幅和后期裁切。</p>':'')+'<p class="copy">'+E(q.prompt)+'</p><p>'+E(q.negative)+'</p>'+refStrip(q.refs)+
 '<p>以上提示词与 '+q.refs.length+' 张图片将发给服务商。预计 '+E(q.estimate)+' '+q.config.currency+'，实际金额以服务商为准。</p><label><input type="checkbox" required> 同意本次上传及计费</label>',async()=>{
  const t=await ask('generate',{token:q.token,confirm:'同意上传并计费'});toast(t.state);currentPacket=q.packet
 });
 $('modal').querySelector('.primary').textContent='提交一次'
}
async function videoAct(k,a){
 if(k==='prepareVideo'){currentPacket=a||'';tab('generate');return}
 if(k==='editPlan')return editor(a);
 if(k==='quoteVideo')return showQuote();
 if(k==='providerForget')return modal('<h2>移除本账户的服务凭据？</h2><p>已提交的任务仍可能计费，恢复配置后才能取回结果。</p>',()=>ask('forgetprovider',{confirm:'forget'}));
 if(k==='recoverVideo')return modal('<h2>仅关联已有任务</h2><div class="videoForm">'+input('remote','核对服务商、输入和时间后填写原任务号')+'</div>',()=>ask('reconcile',{job:a,remote:val('remote'),confirm:'已核对'}));
 if(k==='cancelVideo')return modal('<h2>申请取消排队任务？</h2><p>是否取消及费用以服务商为准。</p>',()=>ask('cancelvideo',{job:a,confirm:'cancel'}));
 if(videoBusy)return toast('正在查询，请稍候');
 videoBusy=true;
 try{
  let msg='';
  if(k==='providerSave'){
   provider=await ask('saveprovider',{provider:val('service'),base:val('baseUrl'),model:val('modelId'),auth:$('authType')?val('authType'):'key',key:val('apiKey'),secret:$('apiSecret')?val('apiSecret'):'',seconds:+val('seconds'),ratio:val('ratio'),quality:val('quality'),currency:val('currency'),limit:val('limit')});
   if(view==='settings')formSettings(provider);msg='已加密保存'
  }
  if(k==='providerTest'){if(val('baseUrl')!==provider.base||val('apiKey')||$('apiSecret')?.value||val('service')!==provider.provider)throw Error('请先保存新配置');msg=await ask('testprovider')}
  if(k==='pollVideo'){msg=(await ask('pollvideo',{job:a})).state;await reload()}
  if(k==='exportVideo'){msg='已导出至 '+(await ask('handoff',{packet:a})).folder;await reload()}
  if($('cloudInfo'))$('cloudInfo').textContent=msg;toast(msg)
 }finally{videoBusy=false}
}
let cursor=0;
setInterval(async()=>{
 if(!D||smoke||videoBusy||$('modal').open||view==='settings'||!D.video.cloud)return;
 const jobs=D.video.cloud.filter(t=>['排队中','生成中','取消待核实'].includes(t.state));if(!jobs.length)return;
 const j=jobs[cursor++%jobs.length];videoBusy=true;
 try{
  const t=await ask('pollvideo',{job:j.job});
  if(t.state!==j.state){if($('modal').open)refreshPending=true;else await reload();if(t.asset)toast('视频已回库，可在视频生成页审阅')}
 }catch(e){if(view==='generate'&&$('cloudInfo'))$('cloudInfo').textContent=e.message}
 finally{videoBusy=false}
},12000)
