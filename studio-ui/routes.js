'use strict';
const routesData4=()=>D.v4?.routes||{};
function currentRoute4(scope=routeScope,key=routeKey){
 const d=routesData4();
 return scope==='project'?d.project:(scope==='scene'?d.scenes:d.shots)?.find(t=>t.key===key)
}
const routeLabel4=code=>code?(code==='AI'?'':code+' · ')+(routesData4().labels?.[code]||v4Routes[code]?.[0]||code):'待选择';
function routeSource4(t){
 if(!t?.source)return '尚未指定';
 if(t.source===t.scope)return t.scope==='project'?'项目默认':'单独指定';
 const src=currentRoute4(t.source,t.sourceKey);
 return '继承'+v4Scope[t.source]+(src?.scope==='scene'?' · '+src.name:'')
}
function routeLink4(t){
 const key=t.key||'',name=t.scope==='project'?'项目默认':t.scope==='scene'?t.name:key;
 return '<button class="navitem clip '+(t.scope===routeScope&&key===routeKey?'on':'')+'" data-do="'+E('route4:'+t.scope+':'+key)+'" title="'+E(name+' · '+routeLabel4(t.route))+'">'+E(name)+'<span>'+E(t.route||'—')+'</span></button>'
}
function shotRoute4(id){
 const t=currentRoute4('shot',id);
 if(!t)return '';
 return '<div class="sroute4">'+B(routeLabel4(t.route),'route4:shot:'+id,'route','soft','查看镜头路线')+'<small>'+E(routeSource4(t))+'</small>'+(t.issues?.length?'<small class="amber">有 '+t.issues.length+' 项待核对</small>':'')+'</div>'
}
function localShot4(id){
 const linked=shotItems(id).filter(isBlend),family=currentRoute4('shot',id)?.scene;
 const rows=linked.length?linked:rows4(subject4(family)?.ids).filter(isBlend);
 return '<h3>本机渲染</h3>'+(rows.length?'<p class="dim">'+(linked.length?'已关联此镜头的工程':'场景工程 · 尚未精确绑定此镜')+'</p>'+rows.map(t=>assetRow4(t)).join(''):'<p class="note">在 Codex 中关联工程版本并指定场景、摄影机和帧范围。</p>')+B('参考与建模','subject4:'+(family||''),'cube','soft')
}
function routes4(){
 const d=routesData4();
 const scenes=d.scenes||[],shots=d.shots||[],allChoices=[d.project,...scenes,...shots].filter(Boolean);
 const filtered=allChoices.filter(t=>keytext([t.name,t.key,t.scene,t.route,routeLabel4(t.route),t.sample,t.scope==='shot'?D.shots.find(x=>x.镜号===t.key)?.页题:'']));
 let t=filtered.find(x=>x.scope===routeScope&&x.key===routeKey)||filtered[0];
 routeScope=t?.scope||'project';routeKey=t?.key||'';
 subject=t?.scene||(routeScope==='scene'?routeKey:'');
 if(t?.shot)page=t.shot;
 active=t?.sample||'';
 const nav=Object.entries(v4Scope).map(([scope,label])=>{
   const group=filtered.filter(v=>v.scope===scope);
   return group.length?(scope!=='project'?'<h3>'+label+'</h3>':'')+group.map(routeLink4).join(''):''
 }).join('');
 const name=!t?'制作路线':routeScope==='project'?'全片':routeScope==='shot'?t.key+'　'+(D.shots.find(v=>v.镜号===t.key)?.页题||''):t.name;
 let html=briefRail('制作路线',nav)+'<main><div class="tools">'+B('','tree','folder2','','范围')+'<h2 class="clip">制作路线　/　'+E(name)+'</h2>'+grow+(t?.shot?B('文字分镜','read:'+t.shot,'doc'):'')+'</div><div class="scroll"><div class="studio4 routes4">';
 if(!t)return html+empty('未找到制作路线',search?'请调整搜索条件。':'在 Codex 中指定全片、场景或镜头路线。')+'</div></div></main>';
 const sc=currentRoute4('scene',t.scene||''),multi=t.candidates?.length>1&&!t.scene;
 if(routeScope!=='project')html+='<div class="trail4">'+B('全片','route4:project:')+(sc&&routeScope==='shot'?I('next')+B(sc.name,'route4:scene:'+sc.key):'')+I('next')+'<span>'+E(t.name||t.key)+'</span></div>';
 html+='<div class="route4"><div><h1>'+E(routeLabel4(t.route))+'</h1><p class="note">'+E(routeSource4(t))+
   (routeScope==='shot'&&t.scene?'　·　'+(t.sceneSource==='explicit'?'已指定场景':'依据资产清单匹配'):'')+'</p></div>'+grow+B('复制给 Codex','routePrompt4','doc','soft','复制路线调整请求，由你补充目标，不会自动发送')+'</div>';
 if(multi)html+='<p class="amber">匹配多个场景，需在 Codex 中指定归属。</p><div class="flex wrap">'+t.candidates.map(k=>B(currentRoute4('scene',k)?.name||k,'route4:scene:'+k,'folder')).join('')+'</div>';
 const def=v4Routes[t.route];
 if(def)html+='<p>'+E(def[1])+'</p><p class="note">'+E(def[2])+'</p>';
 else html+='<p>在 Codex 中指定制作路线。镜头优先使用单镜设置，其次查找所属场景，再沿用项目默认。</p>';
 html+=issues4(t.issues);
 const sample=get(t.sample||'');
 if(sample){
   pool=[sample];
   html+='<section class="sample4">'+(media(sample)?'<button class="mini4" data-do="open:'+sample.id+'">'+img(sample)+'</button>':'')+'<div><small>样片　'+E(sample.id)+'</small><h3>'+E(sample.name)+'</h3>'+badge(sample)+'</div>'+grow+B('审核样片','inspect:'+sample.id,'check','soft')+'</section>'
 }
 const scopeSubject=routeScope==='scene'?t.key:t.scene;
 if(t.route)html+='<div class="flex wrap routeActions4">'+
   (t.route!=='AI'?B('参考与建模','subject4:'+(scopeSubject||''),'cube','soft'):'')+
   (t.route==='AI'?B('视觉参考','tab:visual','image','soft'):'')+
   (t.shot&&t.route!=='B'&&shownStage()>=12?B('生成方案','tab:prompts','doc','soft'):'')+
   (t.shot&&['B','C'].includes(t.route)?B('镜头生产','tab:production','film','soft'):'')+
   (shownStage()>=12?B('样片中心','tab:samples','play'):'')+'</div>';
 html+='<details '+(!def?'open':'')+'><summary>可选路线</summary>'+Object.entries(v4Routes).map(([code,row])=>'<div class="option4"><strong>'+E(routeLabel4(code))+'</strong><span>'+E(row[1])+'</span></div>').join('')+'</details>';
 const children=t.scope==='project'?scenes:t.scope==='scene'?shots.filter(x=>x.scene===t.key):[];
 if(children.length)html+='<h3>'+(t.scope==='project'?'各场景':'所属镜头')+'　<small>'+children.length+'</small></h3>'+children.map(x=>'<button class="routeItem4" data-do="'+E('route4:'+x.scope+':'+x.key)+'"><strong>'+E(x.name)+'</strong><span>'+E(routeLabel4(x.route))+'</span><small>'+E(routeSource4(x))+'</small>'+I('next')+'</button>').join('');
 const history=(d.history||[]).filter(h=>h.scope===routeScope&&h.key===routeKey);
 if(history.length)html+='<details><summary>变更记录</summary>'+history.map(h=>'<div class="history4"><small>'+E(h.at)+'</small>　'+E(h.op==='bindscene'?'指定场景 '+(h.scene||'自动匹配'):h.op==='routesample'?'样片 '+(h.sample||'取消绑定'):h.route?routeLabel4(h.route):'清除单独设置')+'<p class="note">'+E(h.note)+'</p></div>').join('')+'</details>';
 return html+'</div></div></main>'
}
function focusV4(x){
 if(x.view==='modeling'){
   modelVersion=x.ids?.at(-1)||'';
   const k=x.subject||node4(modelVersion)?.subject||'';
   if(!modelVersion&&x.shot)modelVersion=shotItems(x.shot).find(t=>node4(t.id)&&(!k||node4(t.id).subject===k))?.id||'';
   subject=k||node4(modelVersion)?.subject||''
 }else if(x.view==='routes'){
   const record=x.ids?.length?get(x.ids.at(-1)):null;
   routeKey=x.shot||x.subject||'';
   routeScope=x.shot?'shot':x.subject?'scene':'project';
   if(!routeKey&&record){
     const t=[...(routesData4().shots||[]),...(routesData4().scenes||[]),routesData4().project].find(v=>v?.sample===record.id);
     if(t){routeKey=t.key;routeScope=t.scope}
   }
 }
}
function jumpV4(x){
 if(x.view!==view)remember();
 enter(x.view);marks=[];focusV4(x);render();
 if(openTree)document.querySelector('.tree .navitem.on')?.scrollIntoView({block:'nearest'})
}
async function actV4(k,a,b){
 if(k==='asset4'){
   if(!get(a))return toast('未找到这个版本，请刷新。');
   if(!node4(a)&&!isBlend(get(a)))return act('inspect:'+a);
   return jumpV4({view:'modeling',ids:[a]})
 }
 if(k==='subject4')return jumpV4({view:'modeling',subject:a});
 if(k==='scene4')return jumpV4({view:'routes',subject:a});
 if(k==='route4')return jumpV4({view:'routes',shot:a==='shot'?b:'',subject:a==='scene'?b:''});
 if(k==='blend4'){
    if(!isBlend(get(a)))throw Error('未找到 Blender 工程');
    const result=await ask('openblend',{id:a});
    toast('已打开工作副本　'+result.path);
    return
 }
 if(k==='routePrompt4'){
    const t=currentRoute4();if(!t)return;
    const prompt='检查《'+D.cfg.title+'》'+v4Scope[routeScope]+'「'+t.name+'」的制作路线。当前为'+routeLabel4(t.route)+'（'+routeSource4(t)+'）。请先列出对关联镜头与样片的影响，保留已有审核。希望调整为';
    await ask('clipboard',{text:prompt});toast('已复制，请在对话中补充目标路线。')
 }
}
