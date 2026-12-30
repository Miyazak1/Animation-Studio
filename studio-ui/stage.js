'use strict';
let visiting=0;
function shownStage(){return visiting||D.phase.stage}
function stageHome(){return visiting?D.stageHomes[visiting-1]:D.phase.home}
function visitStage(n){
 if(n===D.phase.stage)return tab('workspace');
 if(!D.stageHomes[n-1])return;
 enter(D.stageHomes[n-1]);visiting=n;render()
}
function rail(){
 const home=D.phase.home;
 const actions=[['overview','项目','home'],['workspace','工作区',tabs[home][1]],['library','资产','grid'],['review','审核','check']];
 return '<nav class="rail">'+actions.map(([k,t,i])=>B(t,'tab:'+k,i,'primaryNav '+(view===(k==='workspace'?home:k)?'on':''),k==='workspace'?D.phase.name:t)).join('')+grow+B('','more','list','','全部工作区')+B('','reload','reload','','刷新 F5')+B('','theme','sun','','切换主题')+'</nav>'
}
function allViews(){
 const d=$('modal');
 d.innerHTML='<div class="flex"><h2>全部工作区</h2><small>V4.0</small>'+grow+B('','cancel','exit','','关闭')+'</div><p>临时查看不会改变制作阶段。</p>'+B('回到 '+D.phase.name,'tab:workspace','back','navitem on')+'<hr><div class="destinations">'+Object.entries(tabs).filter(([k])=>k!=='board').map(([k,[t,i]])=>B(t,'tab:'+k,i,'navitem')).join('')+'</div>';
 d.showModal()
}
function temporary(){
 if(visiting)return true;
 const source=['viewer','compare'].includes(view)?from:view;
 return !['overview','library','review',D.phase.home].includes(source)
}
function stageLinks(){
 const n=shownStage();
 let links=n<=2?['docs']:n===3?['writing','docs']:n<=8?['writing','shots','docs']:n<=11?['shots','visual',...(n>=10?['wall']:[])]:n<=16?['shots','wall','samples',...(n>=14?['production','generate']:[])]:n<=19?['shots','wall','samples']:['production','samples'];
 if(n>=5&&n<=11)links.push('modeling');
 if(n>=5&&n<=19)links.push('routes');
 if((n>=12&&n<=19)&&(currentRoute4('shot',page)||currentRoute4('project'))?.route==='B')links=links.filter(t=>t!=='generate');
 return links.filter(k=>k!==view&&(D.shots.length||!['wall','shots','production'].includes(k))).map(k=>B(tabs[k][0],'tab:'+k,tabs[k][1],'navitem')).join('')
}
function collection(){return view==='visual'?items.filter(isImg):items}
function tree(){
 const visual=view==='visual';
 const cats=[...new Set(collection().map(group))];
 return '<aside class="tree">'+(visual?'<h2>视觉开发</h2>'+stageLinks()+'<hr>':'<h2>资产库</h2>')+
 nav('全部资产','stack')+nav('最近添加','clock')+(collection().some(t=>t.state==='待审核')?nav('待审核','check'):'')+(marks.length?nav('已选中','link'):'')+
 (cats.length?'<hr><h3>分类</h3>'+cats.map(t=>nav(t,'folder')).join(''):'')+'<hr>'+B('检查待入库','scan','plus','outline')+'</aside><div class="grip" data-grip="bar"></div>'
}
function overview(){
 const n=D.phase.stage,cur=D.stages[n-1],todo=D.tasks.filter(t=>t.stage===n&&t.state!=='已完成');
 const near=[-1,0,1].filter(i=>D.stages[n-1+i]).map(i=>{
   const name=E(D.stages[n-1+i][0]),label=['上一阶段','当前阶段','下一阶段'][i+1];
   return '<button type="button" class="'+(!i?'now':'')+'" data-do="visit:'+(n+i)+'" title="'+(i?'临时查看 ':'回到 ')+name+'"><small>'+label+'</small><strong>'+name+'</strong>'+I(i<0?'back':'next')+'</button>'
 }).join('');
 return rail()+paper('<h1>'+E(D.cfg.title)+'　<small>'+E(D.cfg.edition)+'　·　'+E(D.cfg.aspect)+'</small></h1><div class="near">'+near+'</div><h2>'+E(cur[1])+'</h2><p class="note">'+E(cur[2])+'</p>'+B('进入'+tabs[D.phase.home][0],'tab:workspace','next','primary')+
 (n>=5&&n<=19?'<div class="sroute4">'+(n<=11?B('参考与建模','tab:modeling','cube'):'')+B('制作路线','tab:routes','route')+'</div>':'')+
 (todo.length?'<h2>当前任务</h2>'+todo.map(t=>'<article>'+E(t.name)+'　'+E(t.state)+'<p>'+E(t.issues.join(' · '))+'</p></article>').join(''):'')+
 '<hr><details '+(search?'open':'')+'><summary>完整制作流程</summary>'+D.stages.filter(keytext).map(t=>'<article><strong>'+E(t[0])+'</strong><p>'+E(t[1])+'</p><p class="note">'+E(t[2])+'</p></article>').join('')+'</details><details><summary>全部人工审核节点</summary>'+gates()+'</details>'+(D.tasks.length?'<details><summary>全部制作任务</summary>'+D.tasks.map(t=>'<article>#'+t.num+'　'+E(t.name)+'　'+E(t.state)+'<p>'+E(t.issues.join(' · '))+'</p></article>').join('')+'</details>':''))
}
function writing(){
 const pairs=Object.entries(D.reading).filter(([k])=>shownStage()!==1||k==='novel'||D.reading.novel==null);
 return rail()+'<main><div class="tools"><h2>'+(shownStage()===1?'原著研究':'剧本阅读')+'</h2>'+grow+B('项目文档','tab:docs','stack')+'</div>'+(pairs.length?'<div class="reading">'+pairs.map(([role,i])=>'<section><div class="tools"><b class="amber">'+(role==='novel'?'原著':'剧本')+'</b><span class="clip">'+E(D.docs[i])+'</span>'+grow+B('','source:'+i,'doc','','打开原文件')+'</div><div class="scroll"><div class="copy" data-text="'+i+'">读取中…</div></div></section>').join('')+'</div>':empty('暂无原著或剧本','可以在 Codex 中指定文稿。'))+'</main>'
}
function fillTexts(){
 for(const node of all('[data-text]'))ask('document',{index:+node.dataset.text}).then(t=>{
   t=t.replace(/[ \t]{3,}/g,'  ').replace(/\n{3,}/g,'\n\n');
   node.textContent=search?t.split(/\n+/).filter(keytext).join('\n\n')||'没有匹配的段落':t
 }).catch(e=>node.textContent=e.message)
}
function enter(v){
 visiting=0;
 if(full)toggleFull();
 from=D.phase.home;search='';compare='';
 view=v==='workspace'?D.phase.home:v;
 if(v!=='board'&&['breakdown','worlds','design','space'].includes(view)){category='';subject=''}
 if(v==='modeling'||v==='routes'){focusV4({view:v});marks=[]}
 if(v==='workspace'||v==='library'||v==='visual')filter='全部资产';
 if(innerWidth<=800)openTree=false;
 else if(v==='workspace')openTree=true;
}
function relevant(r){
 if(r.kind!=='审核节点'||r.path)return true;
 const n=D.phase.stage;
 return n>=({G01:1,G02:4,G03:6,G04:7,G05:8,G06:9,G07:10,S01:12,S02:15,S03:16,G08:22}[r.family]||1)
}
