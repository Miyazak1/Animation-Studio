'use strict';
// A model version, its source drawings and each returned image have separate review identities.
const v4Types={reference:'二维参考',blockout:'空间草模',layout:'设计灰模',production:'生产模型',output:'模型回图',sample:'样片',composite:'合成'};
const v4Routes={
 A:['灰模辅助 AI','灰模定机位，审核回图后与造型参考一起交给生成模型。','设计参考 / 灰模预演 / 精绘分镜 / 视频样片'],
 B:['本机渲染','核对生产模型、材质、灯光和动画，在本机渲染并审核样片。','生产模型 / 动作与灯光 / 本机渲染 / 合成'],
 C:['混合制作','保留三维画面的空间与动作，逐层核对 AI 画面的遮挡、光影和连续性。','三维底片 / 遮罩与生成 / 合成 / 连续性审核'],
 AI:['纯 AI','沿用视觉参考和文字分镜，可跳过三维制作。','视觉设定 / 精绘分镜 / 视频样片']
};
const v4Scope={project:'项目',scene:'场景',shot:'镜头'};
let modelVersion='',routeScope='project',routeKey='';
const isBlend=r=>/\.blend$/i.test(r?.path);
const node4=id=>D.v4?.nodes?.[id];
const cat4=()=>D.v4?.subjects||[];
const subject4=key=>cat4().find(t=>t.family===key);
const rows4=ids=>[...new Set(ids||[])].map(id=>get(id)).filter(Boolean);
const rel4=(id,side)=>rows4(node4(id)?.[side]);
const name4=r=>v4Types[node4(r?.id)?.type]||r?.kind||'';
function preview4(r){
 if(media(r))return r;
 let exact=get(node4(r?.id)?.preview||'');
 if(isImg(exact))return exact;
 return null
}
function cover4(r,cls=''){
 let p=preview4(r);
 return p?img(p,cls):I('cube')
}
function entry4(r,cls=''){
 const n=node4(r.id);
 if(!n&&!isBlend(r))return '';
 return B(isBlend(r)?'查看模型与回图':'查看二维 / 三维关联','asset4:'+r.id,'link',cls)
}
function issues4(list,title='待核对'){
 if(!list?.length)return '';
 return '<div class="issues4"><small class="amber">'+E(title)+'</small><p class="note">'+list.map(E).join('<br>')+'</p></div>'
}
function issuesFor4(r){
 const n=node4(r.id);
 const todo=[...(n?.issues||[])];
 if(r.state==='需复核')todo.unshift('上游版本或参考清单有变，请核对来源、下游与关联镜头，再决定是否采用。');
 return issues4(todo)+issues4(n?.meta?.warnings,'工程检查')
}
function modelReview4(r){
 const n=node4(r.id);
 if(!n&&!isBlend(r))return '';
 const count=rel4(r.id,'outputs').filter(t=>node4(t.id)?.type==='output').length;
 return '<div class="review4">'+(isBlend(r)?'<p>审核对象为 Blender 工程。关联回图 '+count+' 项，采用状态分别记录。</p>':'')+issuesFor4(r)+'</div>'
}
function sceneDetails4(r){
 const info=node4(r.id)?.meta,scenes=info?.scenes;
 if(!scenes?.length)return '<p class="dim">尚无工程检查记录，可在 Codex 中检查场景与摄影机。</p>';
 return '<details class="shots4"><summary>'+scenes.length+' 个场景 · 摄影机与输出设置</summary>'+scenes.map(s=>{
   let cams=(s.cameras||[]).map(t=>typeof t==='string'?t:t.name);
   return '<div><strong>'+E(s.name)+'</strong>'+(s.name===info.defaultScene?' <small>默认</small>':'')+'　'+E(s.camera||'无活动摄影机')+'<p class="dim">'+E([s.width&&s.height?s.width+' × '+s.height:'',s.fps?s.fps+' fps':'',s.start!=null&&s.end!=null?s.start+'–'+s.end+' 帧':'',s.engine].filter(Boolean).join('　'))+'</p>'+(cams.length>1?'<small>全部摄影机　'+E(cams.join('、'))+'</small>':'')+'</div>'
 }).join('')+'</details>'
}
function assetRow4(r,role=''){
 const n=node4(r.id);
 const desc=[role||n?.role||name4(r),r.id].filter(Boolean).join('　');
 return '<button data-do="asset4:'+E(r.id)+'" class="version4 '+(r.id===modelVersion?'current4':'')+'" title="'+E(desc)+'"><span class="mini4">'+cover4(r)+'</span><span><strong>'+E(title(r))+'</strong><small>'+E(desc)+'</small></span>'+badge(r)+'</button>'
}
function relations4(r,side){
 const direct=rel4(r.id,side);
 if(!direct.length)return '';
 const label=side==='inputs'?'来源版本':'下游版本';
 const seen=new Set([r.id,...direct.map(t=>t.id)]),chain=[...direct];
 for(const t of chain) for(const v of rel4(t.id,side)){
    if(seen.has(v.id))continue;
    seen.add(v.id);chain.push(v)
 }
 const indirect=chain.slice(direct.length);
 return '<section class="refs4"><h3>'+label+'　<small>'+direct.length+'</small></h3>'+direct.map(t=>assetRow4(t)).join('')+
  (indirect.length?'<details><summary>间接关联 · '+indirect.length+'</summary>'+indirect.map(t=>assetRow4(t)).join('')+'</details>':'')+'</section>'
}
function modelPreview4(r){
 let pic=preview4(r),n=node4(r.id);
 if(!pic)return '<div class="holder4">'+I(isBlend(r)?'cube':'doc')+'<p>'+E(isBlend(r)?'尚无预览回图':'文档参考')+'</p>'+(isBlend(r)?'<small>在 Codex 中指定视角，渲染后回到这里审看。</small>':B('查看材料','open:'+r.id,'doc'))+'</div>';
 let source=rel4(r.id,'inputs').filter(isImg);
 if(n?.type==='output'||n?.type==='composite'||n?.type==='sample'){
   source.push(...rel4(r.id,'inputs').filter(isBlend).flatMap(v=>rel4(v.id,'inputs').filter(isImg)))
 }
 const refs=rows4(source.filter(v=>v.id!==pic.id).map(v=>v.id));
 const previewLabel=pic.id===r.id?'':B('回图 · '+pic.id,'asset4:'+pic.id,'link','clip','跳转到回图版本');
 const paired=refs.length===1?B('参考对比','pair:'+refs[0].id+','+pic.id,'compare','soft','A 参考图　B 当前画面'):refs.length>1?'<details class="pairs4"><summary>选择参考图对比</summary>'+refs.map(t=>B(t.name+' · '+t.id,'pair:'+t.id+','+pic.id,'compare','clip')).join('')+'</details>':'';
 return '<button class="hero4" data-do="open:'+pic.id+'" title="查看画面 '+E(pic.id)+'">'+img(pic)+I(isVid(pic)?'play':'lens')+'</button><div class="caption4">'+previewLabel+grow+(isImg(pic)?paired:'')+'</div>'
}
function checklist4(s){
 if(!s)return '';
 const todo=s.missing||[],required=s.required||[],ids=rows4(s.ids);
 if(!required.length&&!s.optional?.length)return '';
 const block=required.map(k=>{
   const rs=ids.filter(x=>node4(x.id)?.role===k&&node4(x.id)?.type==='reference');
   const ok=!todo.includes(k),candidate=rs.find(x=>x.active==='1'&&x.state==='正式通过')||rs[0];
   return '<div class="check4 '+(ok?'done4':'')+'">'+I(ok?'check':'clock')+'<span>'+E(k)+'</span>'+grow+(candidate?B(ok?'已采用':candidate.state,'asset4:'+candidate.id,'next',ok?'':'amber',candidate.id):'<small>'+(ok?'已采用':'待提供')+'</small>')+'</div>'
 }).join('');
 return '<details class="plan4" '+(!ids.length?'open':'')+'><summary>建模前参考　<small>'+E(required.length?required.length-todo.length+' / '+required.length+' 已采用':'按需准备')+'</small></summary>'+block+
  (s.optional?.length?'<p class="note">按需准备　'+E(s.optional.join('、'))+'</p>':'')+'</details>'
}
function assetBody4(r){
 const n=node4(r.id)||{},shots=r.shots.split(' | ').filter(Boolean),isModel=isBlend(r);
 const related=['inputs','outputs'].flatMap(k=>rel4(r.id,k));
 const visuals=[...new Set([r,...related].filter(media).map(t=>t.id))];
 return '<div class="pair4"><section>'+modelPreview4(r)+'</section><section class="meta4">'+
   '<small>'+E([...new Set([name4(r),n.role].filter(Boolean))].join('　/　'))+'</small><h1>'+E(title(r))+'</h1>'+
   '<div class="identifier4">'+badge(r)+'<small>'+E(r.id)+'</small></div>'+
   '<div class="flex wrap">'+B('导演审核','review:'+r.id,'check','primary')+(isModel?B('打开副本','blend4:'+r.id,'cube','soft','在 Blender 打开工程工作副本'):revise(r))+'</div>'+
   issuesFor4(r)+
   (n.meta?.layers?'<p class="note">分层方案　'+E(n.meta.layers)+'</p>':'')+
   (isModel?sceneDetails4(r):'')+
   '<details><summary>依据与审核记录</summary><p class="note">'+E(r.context||'暂无说明')+'</p><p>'+E(r.pre||'暂无预审记录')+'</p><p class="note">'+E(r.history)+'</p></details></section></div>'+
   (shots.length||visuals.length>1?'<div class="shotsList4">'+(shots.length?'<small>关联镜头</small>':'')+shots.map(k=>B(k,'read:'+k)).join('')+grow+(visuals.length>1?B('联看关联画面','lineup:'+visuals.join(','),'grid','soft'):'')+'</div>':'')+
   (related.length?'<div class="relations4">'+relations4(r,'inputs')+relations4(r,'outputs')+'</div>':'<p class="note">尚无关联版本。可在 Codex 中按版本指定设计参考、模型与回图。</p>')
}
function modeling4(){
 const cards=cat4().filter(t=>keytext(t)||rows4(t.ids).some(match));
 let s=cards.find(t=>t.family===subject)||cards.find(t=>t.ids?.length)||cards[0];
 if(!search&&modelVersion&&get(modelVersion)&&!node4(modelVersion)&&isBlend(get(modelVersion)))s=null;
 subject=s?.family||'';
 const versions=rows4(s?.ids||(!search&&modelVersion?[modelVersion]:[]));
 let r=versions.find(x=>x.id===modelVersion)||versions.find(x=>isBlend(x)&&x.active==='1')||versions.find(isBlend)||versions[0];
 if(search&&versions.some(match)&&!versions.filter(match).includes(r))r=versions.find(match);
 active=modelVersion=r?.id||'';pool=versions;
 const choice=t=>'<button class="navitem '+(t.family===subject?'on':'')+'" data-do="subject4:'+E(t.family)+'">'+E(t.name)+'<span>'+E(t.ids?.length||'')+'</span></button>';
 const left=briefRail('参考与建模',cards.filter(t=>t.ids?.length).map(choice).join('')+(cards.some(t=>!t.ids?.length)?'<h3>待准备</h3>'+cards.filter(t=>!t.ids?.length).map(choice).join(''):''));
 const actions=(s&&s.kind==='场景'&&currentRoute4('scene',s.family)?B('制作路线','scene4:'+s.family,'route'):B('制作路线','tab:routes','route'));
 let result=left+'<main><div class="tools">'+B('','tree','folder2','','资产列表')+'<h2 class="clip">'+E(s?s.kind+'　/　'+s.name:'参考与建模')+'</h2>'+grow+actions+'</div><div class="scroll"><div class="studio4">';
 if(!s&&!r)return result+empty(search?'没有匹配资产':'尚无建模对象','可在 Codex 中核对资产清单，再为指定对象准备参考图。')+'</div></div></main>';
 const pending=s?.missing||[];
 const hint= pending.length ? '<p class="dim todo4">待补齐或采用　'+E(pending.join('、'))+'</p>':'';
 result+=hint+checklist4(s);
 result+=r?assetBody4(r):'<div class="initial4"><p>'+E(D.breakdown.rows.find(v=>v.family===subject)?.brief||'')+'</p><small>在 Codex 中为「'+E(s.name)+'」准备参考图。空间草模可以提前试验。</small></div>';
 if(versions.length>1){
   const associated=new Set([r.id,...rel4(r.id,'inputs').map(x=>x.id),...rel4(r.id,'outputs').map(x=>x.id)]);
   const rest=versions.filter(t=>!associated.has(t.id));
   if(rest.length)result+='<h3>同一资产的其他版本</h3><div class="others4">'+rest.map(t=>assetRow4(t)).join('')+'</div>'
 }
 return result+'</div></div></main>'
}
