'use strict';
const rooms={breakdown:['资产拆解','list'],worlds:['场景与氛围','image'],design:['造型与三视图','grid'],space:['空间与色彩','image'],keyframes:['关键试镜','film'],animatic:['动态分镜','play'],acting:['动作与表演','film'],prompts:['生成方案','doc'],sequence:['连续样片','play'],rework:['返工','reload'],finishing:['修复与合成','video'],sound:['声音与调色','timeline'],delivery:['终审与归档','check']};
let holding=false,category='',subject='',board=[],boardPos=0,bookmark=null,pinning=false,showPins=false;
const families=r=>D.items.filter(v=>v.family===r.family&&v.path);
const selectedGroup=()=>D.breakdown.rows.find(t=>t.family===subject);
const packTitle=k=>tabs[k]?.[0]||'';
function remember(){
 if(visiting||view!==D.phase.home||holding)return;
 bookmark={view,search,filter,page,active,marks:[...marks],category,subject,openTree,openInfo,scroll:all('.scroll,.tree').map(el=>el.scrollTop)};
}
function resume(){
 const b=bookmark;
 if(!b||b.view!==D.phase.home)return false;
 enter('workspace');
 ({search,filter,page,active,marks,category,subject,openTree,openInfo}=b);
 marks=[...marks];render();
 all('.scroll,.tree').forEach((el,i)=>el.scrollTop=b.scroll[i]||0);return true
}
function impact(r){
 let old=D.items.find(t=>t.family===r.family&&t.active==='1')||r;
 let found=new Set([old.id]),links=[];
 for(let change=true;change;){
   change=false;
   for(let x of D.items)if(!found.has(x.id)&&x.deps.split(' | ').some(d=>found.has(d))){found.add(x.id);links.push(x);change=true}
 }
 let shots=[...new Set([old,r,...links].flatMap(x=>x.shots.split(' | ').filter(Boolean)))];
 return '<details class="impact" '+(links.length?'open':'')+'><summary>替换或撤回影响 · '+links.length+' 个下游版本 / '+shots.length+' 个已关联镜头</summary><p>'+E(links.map(t=>t.id).join('、')||'未登记下游依赖')+'</p><p>'+E(shots.join('、'))+'</p></details>'
}
function gateCard(key){
 let r=D.items.find(x=>x.family===key);
 return r?'<div class="gate flex">'+B(r.name,'inspect:'+r.id,'check')+grow+badge(r)+'</div>':''
}
function briefRail(title,content){
 return rail()+(openTree?'<aside class="tree"><h2>'+E(title)+'</h2>'+content+'</aside>':'')
}
function lane(ids,caption=''){
 let rows=ids.filter(media);
 return (caption?'<h3>'+E(caption)+'</h3>':'')+(rows.length>1?B('联看 '+rows.length+' 项','lineup:'+rows.map(r=>r.id).join(','),'grid','soft'):'')+'<div class="grid shelf">'+rows.map(tile).join('')+'</div>'
}
function inventory(){
 const plan=D.breakdown,n=D.phase.stage,groupMap={worlds:['场景'],design:['人物','生物','服装','道具'],space:['场景','图文']};
 const visible=plan.rows.filter(t=>!groupMap[view]||groupMap[view].includes(t.kind)),cats=[...new Set(visible.map(t=>t.kind))];
 if(!cats.includes(category))category='';
 const rows=visible.filter(r=>(!category||r.kind===category)&&keytext(r));
 let row=rows.find(r=>r.family===subject)||rows[0];subject=row?.family||'';
 let nav=['',...cats].map(k=>B(k||'全部线索','cat:'+k,'','navitem '+(k===category?'on':''))).join('');
 let head=briefRail(packTitle(view),nav+'<hr>'+B('参考与建模','tab:modeling','cube','navitem')+B('制作路线','tab:routes','route','navitem')+B('文字分镜','tab:shots','doc','navitem')+B('视觉参考','tab:visual','image','navitem')+B('原著与剧本','tab:writing','stack','navitem'));
 if(!plan.rows.length)return head+'<main>'+tools(packTitle(view))+empty(plan.stale?'逐镜表已变化，请重新核对清单':'尚未登记资产线索','在 Codex 中按逐镜表整理本阶段资产。')+'</main>';
 const titles={breakdown:'逐镜清单',worlds:'氛围与尺度',design:'造型与结构',space:'空间与光色'};
 const status=r=>{let vs=families(r);return r.evidence!=='画面线索'?r.evidence:vs.some(t=>t.state==='需复核')?'需复核':vs.some(t=>t.active==='1'&&t.state==='正式通过')?'已采用':vs.some(t=>t.state==='待审核')?'待审核':vs.length?'有版本':'待设计'};
 let list=rows.map(r=>'<button class="assetRow '+(subject===r.family?'on':'')+'" data-do="subject:'+E(r.family)+'"><span>'+E(r.kind)+'</span><b>'+E(r.name)+'</b><small>'+r.shots.length+' 镜</small><small>'+E(status(r))+'</small></button>').join('');
 let body=head+'<main>'+tools(titles[view]+'　'+rows.length)+'<div class="scroll"><p class="dim">'+(view==='breakdown'?'拆解草案 · '+(D.shots.length-plan.missing.length)+' / '+D.shots.length+' 镜含线索，待逐镜核对':view==='design'?'核对正面、侧面、背面及使用状态':view==='worlds'?'核对环境光、地貌与人物尺度':'核对轴线、进出口、走位与时段变化')+'</p>'+list+'</div></main>';
 if(!row)return body;
 const versions=families(row).filter(media),evidence=D.shots.filter(t=>row.shots.includes(t.镜号)),pages=new Set(row.shots.map(s=>s.split('-')[0]));
 const refs=items.filter(t=>isImg(t)&&pages.has(t.page)&&!t.shots);
 const actual=items.filter(t=>media(t)&&t.shots.split(' | ').some(k=>row.shots.includes(k))&&!versions.includes(t));
 return body+'<aside class="sheet scroll"><h2>'+E(row.name)+'</h2><p>'+E(row.brief)+'</p>'+(subject4(row.family)?'<div class="sroute4">'+B('参考与建模','subject4:'+row.family,'cube','soft')+(row.kind==='场景'?B('制作路线','scene4:'+row.family,'route'):'')+'</div>':'')+
 (versions.length?lane(versions,'设计版本'):'')+(actual.length?lane(actual,'关联镜头素材'):'')+
 (refs.length?'<details open><summary>同页试镜 · 仅供参考</summary>'+lane(refs)+'</details>':'')+
 '<h3>逐镜依据</h3>'+evidence.map(t=>'<button class="evidence" data-do="read:'+E(t.镜号)+'"><small>'+E(t.镜号)+'　'+E(t.机位)+'</small>'+E(t.画面)+'</button>').join('')+'</aside>'
}
function showBoard(ids){
 let rows=ids.map(id=>get(id)).filter(media);
 if(rows.length<2)return toast('请选中至少两个画面版本');
 remember();board=rows.map(x=>x.id);marks=[...board];boardPos=0;active=board[0];search='';enter('board');render()
}
function screening(){
 pool=board.map(id=>get(id)).filter(media);
 if(!board.includes(active))active=board[0];
 const group=pool.slice(boardPos,boardPos+4);
 return '<main class="screening"><div class="tools">'+'<h2>联看　'+pool.length+'</h2>'+grow+
 (pool.length===2&&isVid(pool[0])===isVid(pool[1])?B('精细对比','compare','compare'):'')+
 (boardPos?B('上一组','bp:-4','back'):'')+(boardPos+4<pool.length?B('下一组','bp:4','next'):'')+'</div><div class="montage '+(group.length<=2?'two':'')+'">'+group.map((r,i)=>'<section class="'+(r.id===active?'chosen':'')+'"><button class="frame" data-do="choose:'+r.id+'">'+img(r)+'</button><div class="flex"><small>'+String.fromCharCode(65+i)+'</small><span class="clip">'+label(r)+'</span>'+grow+B('放大','open:'+r.id,'lens')+B('审核','review:'+r.id,'check')+'</div></section>').join('')+'</div></main>'
}
function chain(){
 const i=D.shots.findIndex(t=>t.镜号===page);
 if(i<0)return '';
 let rows=D.shots.slice(Math.max(0,i-1),i+2);
 const images=rows.map(t=>shotItems(t.镜号).filter(isImg).sort((a,b)=>Number(b.active)-Number(a.active))[0]);
 return '<details class="chain"><summary>前后镜头 · 连续性</summary><div class="neighbors">'+rows.map((t,i)=>'<section>'+B(t.镜号,'read:'+t.镜号,'',t.镜号===page?'on':'')+(images[i]?tile(images[i])+badge(images[i]):'<p>'+E(t.画面)+'</p>')+'</section>').join('')+'</div>'+(new Set(images.filter(Boolean)).size>1?B('联看画面','lineup:'+[...new Set(images.filter(Boolean).map(x=>x.id))].join(','),'grid'):'')+'</details>'
}
function revise(r){
 const older=items.filter(t=>media(t)&&isVid(t)===isVid(r)&&t.family===r.family&&+t.v<+r.v).sort((a,b)=>+b.v-+a.v)[0];
 return older?B('改前 / 改后','pair:'+older.id+','+r.id,'compare','soft'):''
}
function rushes(k){
 const videos=items.filter(t=>isVid(t)&&match(t));
 let rows=videos.filter(t=>k==='sequence'?t.family==='S03'||/连续|段落/.test(t.name+' '+t.kind):k==='animatic'?/动态分镜|G07/.test(t.kind+t.name+t.family):k==='delivery'?t.family==='G08'||/成片/.test(t.kind):true);
 if(k==='rework')rows=items.filter(t=>media(t)&&match(t)&&(/退回|复核|修改|综合改进|重新创作|完全否定/.test(t.state)||D.pins.some(p=>p.id===t.id)||D.video.notes.some(p=>p.asset===t.id)));
 const info={keyframes:['G06','跨景别核对造型、构图与空间关系'],animatic:['G07','按剪辑版检查对白、停顿与切点'],sequence:['S03','复看连续段落的动作、声画与节奏'],rework:['','按版本核对批注和修改前后的差异'],finishing:['','核对接缝、边缘、闪烁与合成结果'],sound:['','按选段复核声音、色彩和转场'],delivery:['G08','核对成片、采用版本和未决意见']};
 if(k==='keyframes')rows=items.filter(t=>isImg(t)&&match(t)&&t.origin!==D.master);
 let [gate,hint]=info[k];
 let out='<h1>'+packTitle(k)+'</h1><p class="dim">'+hint+'</p>'+(gate?gateCard(gate):'');
 if(k==='sound'||k==='sequence')out+=B('查看剪辑选段','tab:cuts','timeline');
 if(k==='animatic'||k==='keyframes')out+=B('文字分镜','tab:shots','doc')+B('参考与建模','tab:modeling','cube')+B('制作路线','tab:routes','route');
 if(k==='delivery')out+='<p>'+D.items.filter(r=>r.state==='需复核').length+' 项需复核　·　'+D.items.filter(r=>r.state==='待审核').length+' 项待审核</p>'+'<details><summary>核对审核节点</summary>'+gates()+'</details>'+B('查看项目文档','tab:docs','doc');
 if(k==='keyframes')out+=lane(rows,'试镜与参考 · 含历史探索');
 else out+=rows.map(r=>'<article class="flex wrap">'+B(title(r),'open:'+r.id,isVid(r)?'play':'image')+badge(r)+grow+revise(r)+B('审核','review:'+r.id,'check')+notesFor(r)+'</article>').join('')||empty('暂无匹配的材料','');
 return rail()+paper(out)
}
function notesFor(r){
 return '<div class="feedback">'+D.pins.filter(p=>p.id===r.id).map(p=>B(p.note,'locate:'+r.id,'lens')).join('')+D.video.notes.filter(p=>p.asset===r.id).map(p=>B(p.sec+' s  '+p.note,'part:'+r.id+':'+p.sec+':'+(p.end_sec>p.sec?p.end_sec:D.video.takes.find(t=>t.asset===r.id)?.meta.duration),'play')).join('')+'</div>'
}
function proposals(){
 const packs=D.video.packets.filter(p=>p.shot===page);
 const videos=D.video.takes.filter(t=>packs.some(p=>D.video.jobs.some(j=>j.id===t.job&&j.packet===p.id))).map(t=>get(t.asset)).filter(Boolean);
 const header=(videos.length>1?B('联看输出','lineup:'+videos.map(t=>t.id).join(','),'grid','soft'):'');
 return header+(packs.length>1?'<div class="plans">':'')+(packs.map(p=>{
  const results=D.video.takes.filter(t=>D.video.jobs.some(j=>j.id===t.job&&j.packet===p.id)).map(t=>get(t.asset)).filter(Boolean);
  return '<article>'+B('生成或导出','prepareVideo:'+p.id,'video')+'<b>'+E(p.segment)+' / '+E(p.plan)+' · V'+p.prompt_rev+'</b>　'+E(p.body.model)+'<p>'+E(p.body.changes||p.body.intent)+'</p><details><summary>提示词与输入</summary><p class="copy">'+E([p.body.zh,p.body.en,p.body.motion,p.body.negative,JSON.stringify(p.body.params)].filter(Boolean).join('\n'))+'</p>'+p.body.refs.map(t=>B(t.role+' · '+t.id,'open:'+t.id)).join('')+'</details>'+results.map(t=>'<div class="result">'+tile(t)+badge(t)+revise(t)+notesFor(t)+'</div>').join('')+'</article>'
 }).join('')||empty('暂无生成方案','在 Codex 中指定镜头、参考图和动作要求。'))+(packs.length>1?'</div>':'')
}
