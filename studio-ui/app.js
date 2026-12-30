'use strict';
const $=id=>document.getElementById(id),wv=window.chrome.webview;
const paths={
 lock:'M6 10H18Q20 10 20 12V20Q20 22 18 22H6Q4 22 4 20V12Q4 10 6 10M7 10V7a5 5 0 0 1 10 0v3M12 15v2',
 cube:'M12 2 2.8 7.2V17L12 22l9.2-5V7.2L12 2M2.8 7.2l9.2 5 9.2-5M12 12.2V22',route:'M5 3a2 2 0 1 0 0 4A2 2 0 0 0 5 3M5 17a2 2 0 1 0 0 4A2 2 0 0 0 5 17M19 3a2 2 0 1 0 0 4A2 2 0 0 0 19 3M5 7v10m0 0c0-8 14 0 14-10',
 home:'M3 10L12 3l9 7v11h-6v-7H9v7H3z',grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 doc:'M5 2h9l5 5v15H5z M14 2v6h5 M9 12h6 M9 16h6',film:'M2 4h20v16H2zM6 4v16m12-16v16M2 9h4m-4 6h4M18 9h4m-4 6h4',
 check:'M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M8 12l3 3 6-6',folder:'M2 6a2 2 0 0 1 2-2h5l3 3h8a2 2 0 0 1 2 2v10H2z',search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
 min:'M5 12h14',max:'M4 4h16v16H4z',exit:'M5 5l14 14M5 19 19 5',down:'M6 9l6 6 6-6',back:'M14 5l-7 7 7 7',next:'M10 5l7 7-7 7',
 folder2:'M3 4h18v16H3zM9 4v16',panel:'M3 4h18v16H3zM15 4v16',stack:'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',clock:'M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9 M12 7v5l4 2',
 list:'M8 5h13M8 12h13M8 19h13M3 5h1M3 12h1M3 19h1',sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0 M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2',
 video:'M2 6h14v12H2zM16 10l6-4v12l-6-4',play:'M6 4l14 8-14 8z',pause:'M8 4v16M16 4v16',image:'M2 4h20v16H2zM2 16l5-5 4 4 4-5 7 7M9 8h.1',
 compare:'M3 4h7v16H3zM14 4h7v16h-7z',link:'M10 14l4-4M9 9l4-4a5 5 0 0 1 7 7l-4 4M15 15l-4 4a5 5 0 0 1-7-7l4-4',
 full:'M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6',plus:'M12 5v14M5 12h14',reload:'M20 11a8 8 0 1 0-2 7M20 5v6h-6',
 swap:'M3 8h18l-5-5M21 16H3l5 5',lens:'M12 3a9 9 0 1 1-9 9 9 9 0 0 1 9-9M8 12h8M12 8v8',timeline:'M4 4v16M8 6h13v5H8zM8 15h8v4H8z'};
const I=k=>k?'<svg viewBox="0 0 24 24"><path d="'+paths[k]+'"/></svg>':'';
const E=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const B=(text,action,icon='',cls='',title='')=>'<button class="'+cls+'" data-do="'+E(action)+'" title="'+E(title||text)+'" aria-label="'+E(title||text)+'">'+I(icon)+E(text)+'</button>';
const grow='<div class="grow"></div>',sep='<i class="divider"></i>';
let q=0,pending=new Map(),D,items=[],pool=[],active='',marks=[],view='library',filter='全部资产',search='',page='P01-01',doc=0,openTree=innerWidth>800,openInfo=innerWidth>1050,list=false,sort='按分镜',compare='',mode='并排',sync=true,blend=50,full=false,from='library',scales=[],timers={},refreshPending=false,smoke=false,rangeIn=null,rangeEnd=null,videoSec=0;
const errorLog=[];window.onerror=m=>errorLog.push(m);window.onunhandledrejection=e=>{errorLog.push(String(e.reason));toast(e.reason.message)};
function post(op,x={}){wv.postMessage({op,...x})}
function ask(op,x={}){return new Promise((ok,no)=>{pending.set(++q,{ok,no});post(op,{q,...x})})}
function toast(msg){$('toast').textContent=msg;$('toast').className='pop';later('toast',()=>{$('toast').className=''},3600)}
function later(k,f,ms=100){clearTimeout(timers[k]);timers[k]=setTimeout(f,ms)}
function get(k=active){return D.items.find(x=>x.id===k)}
function isImg(r){return /\.(png|jpg|jpeg|bmp)$/i.test(r?.path)}
function isVid(r){return /\.(mp4|mov)$/i.test(r?.path)}
const media=r=>isImg(r)||isVid(r);
function src(r){return 'https://media.local/'+r.path.split('/').slice(2).map(encodeURIComponent).join('/')}
function title(r){return r.name.replace('2比1','宽银幕').replaceAll('-',' · ')}
function badge(r){return '<span class="badge" style="--tone:'+({'正式通过':'#72b997','方向通过':'#849ac8','待审核':'#edac64','需复核':'#e67b75','已退回':'#e67b75','完全否定':'#e67b75'}[r.state]||'#999')+'">'+E(r.state)+'</span>'}
function label(r){return E(title(r))+' · V'+r.v.padStart(2,'0')}
function img(r,cls=''){return isBlend(r)?cover4(r,cls):isImg(r)?'<img draggable="false" class="'+cls+'" src="'+E(src(r))+'">':isVid(r)?'<video muted preload="metadata" src="'+E(src(r))+'"></video>':I('doc')}
function pick(r){let n=marks.indexOf(r.id);return '<span role="button" class="pick '+(n<0?'':'chosen')+'" data-do="mark:'+r.id+'">'+(n<0?'+':n+1)+'</span>'}
function tile(r){return '<div class="tile '+(r.id===active||marks.includes(r.id)?'selected':'')+'" data-id="'+r.id+'"><div class="pic">'+img(r)+pick(r)+'</div><div><strong>'+E(title(r))+'</strong><small>V'+r.v.padStart(2,'0')+'　'+E(r.state)+'</small></div></div>'}
function match(r){return !search||[r.name,r.id,r.kind,r.shots,r.state,r.context,r.origin].join(' ').toLowerCase().includes(search.toLowerCase())}
function group(r){return r.origin===D.master?'参考图':r.kind==='早期探索'?'剧情试镜':r.kind}
function subset(){
 let arr=collection().filter(r=>match(r)&&(filter==='全部资产'||filter==='最近添加'||r.state===filter||filter==='已选中'&&marks.includes(r.id)||group(r)===filter));
 if(sort==='按名称')arr.sort((a,b)=>a.name.localeCompare(b.name,'zh-CN'));
 if(sort==='按添加时间'||filter==='最近添加')arr.sort((a,b)=>+b.ord-+a.ord);
 if(filter==='已选中')arr.sort((a,b)=>marks.indexOf(a.id)-marks.indexOf(b.id));
 return arr
}
const tabs={modeling:['参考与建模','cube'],routes:['制作路线','route'],generate:['视频生成','video'],settings:['视频服务设置','link'],...rooms,board:['联看','grid'],writing:['原著与剧本','doc'],visual:['视觉开发','image'],overview:['项目总览','home'],library:['资产库','grid'],shots:['分镜与台词','doc'],wall:['分镜墙','film'],review:['审核中心','check'],production:['镜头生产','video'],samples:['样片中心','play'],cuts:['剪辑预览','timeline'],docs:['项目文档','stack']};
function topbar(){
 const modes='<button id="layoutKey" data-do="modes" title="窗口模式 · Ctrl Shift D">'+I('compare')+'<span>'+(paired?agentName():'窗口模式')+'</span></button>';
 if(paired&&['viewer','compare','board'].includes(view)){
 $('top').innerHTML='<img src="Animation-Studio.ico"><strong>Animation Studio</strong>'+grow+modes+'<div class="win">'+B('','win:min','min','','最小化')+B('','win:max','max','','恢复独立窗口')+B('','win:exit','exit','','关闭')+'</div>';return
 }
 $('top').innerHTML='<img src="Animation-Studio.ico">'+B(D.cfg.title,'tab:overview','','project')+(visiting?'<span class="hideSmall">'+E(D.stages[visiting-1][0])+'</span>':'')+B((temporary()?'返回 · ':'')+D.phase.name,'tab:workspace',temporary()?'back':'','phase','回到当前阶段')+grow+
 (['settings','generate'].includes(view)?'':['viewer','compare','board'].includes(view)?'<span class="hideSmall">'+E(D.cfg.title)+'　 /　'+E(get()?.page||'审图')+'</span>'+grow:'<label class="search">'+I('search')+'<input id="search" value="'+E(search)+'" placeholder="搜索'+tabs[view][0]+'"><span class="keys">Ctrl K</span></label>')+
 (paired?B('','more','list','','全部工作区'):'')+modes+'<div class="win">'+B('','win:min','min','','最小化')+B('','win:max','max','','最大化或还原')+B('','win:exit','exit','','关闭')+'</div>';
 if($('search'))$('search').oninput=e=>{search=e.target.value;later('search',()=>render(false),140)};
}

function nav(t,i){let n=t==='全部资产'?collection().length:t==='已选中'?marks.length:t==='最近添加'?'':collection().filter(r=>r.state===t||group(r)===t).length;return '<button data-do="filter:'+E(t)+'" class="navitem '+(filter===t?'on':'')+'">'+I(i)+E(t)+'<span>'+(n||'')+'</span></button>'}

function row(a,b){return '<div class="row"><span>'+a+'</span><span>'+E(b||'—')+'</span></div>'}
function dim(r){let d=D.dimensions[r.id];return d?d.join(' × '):''}
function aspect(r){let d=D.dimensions[r.id];if(!d)return '';let gcd=(a,b)=>b?gcd(b,a%b):a,g=gcd(...d);return d[0]/g+':'+d[1]/g}
function details(r){if(!r)return '';let group=D.items.filter(t=>t.family===r.family&&t.path);
 return '<div class="grip" data-grip="info"></div><aside class="info"><div class="flex"><h2>详情</h2>'+grow+B('','info','panel','','收起')+'</div>'+
 (isImg(r)?'<div data-do="open:'+r.id+'">'+img(r,'hero')+'</div>':'')+'<h2>'+E(title(r))+'</h2>'+badge(r)+entry4(r,'wide soft')+notesFor(r)+'<details><summary>文件与关联</summary><small>'+r.id+'</small>'+
 (isImg(r)?row('尺寸',dim(r))+row('画幅',aspect(r)):'')+row('关联页',r.page)+row('精确关联',r.shots)+'</details>'+
 (group.length>1?'<hr><h3>同组版本</h3>'+group.map(t=>'<button class="ver" data-do="select:'+t.id+'">'+img(t)+'<div>V'+t.v.padStart(2,'0')+'<br><small>'+E(t.state)+'</small></div></button>').join('')+(media(r)?B('版本对比','compare','compare','outline wide'):''):'')+
 (r.path?B('导演审核','review:'+r.id,'check','wide soft')+B(marks.includes(r.id)?'取消选中':'加入多选','mark:'+r.id,'plus','wide'):'')+
 '<details><summary>预审与审核记录</summary><h3>AI 预审</h3><p>'+E(r.pre||'暂无记录')+'</p><h3>审核记录</h3><p>'+E(r.history)+'</p></details></aside>'
}
function library(){
 pool=subset();if(!pool.some(r=>r.id===active))active=pool[0]?.id||'';
 return rail()+(openTree?tree():'')+'<main><div class="tools">'+B('','tree','folder2','','显示或收起分类')+'<h2>'+E(filter)+'　'+pool.length+'</h2>'+grow+
 (marks.length===2&&marks.every(x=>media(get(x)))?B('对比','compare','compare','on'):'')+'<select id="sort">'+['按分镜','按添加时间','按名称'].map(t=>'<option '+(sort===t?'selected':'')+'>'+t+'</option>').join('')+'</select><input class="hideSmall" id="size" type="range" min="160" max="460" value="'+(localStorage.thumb||278)+'" title="缩略图大小">'+B('','grid','grid',!list?'on':'','网格')+B('','list','list',list?'on':'','列表')+B('','info','panel','','详情')+'</div><div class="scroll" id="tiles"><div class="'+(list?'list':'grid')+'">'+pool.map(tile).join('')+'</div>'+(!pool.length?empty('没有匹配的资产','可切换分类，或在 Codex 登记新版本。'):'')+'</div></main>'+(openInfo?details(get()):'');
}
function empty(t,h){return '<div class="empty">'+I('stack')+'<h2>'+t+'</h2>'+h+'</div>'}
function screen(r,i){return '<div class="screen" data-idx="'+i+'">'+(isVid(r)?'<video playsinline preload="metadata" src="'+E(src(r))+'"></video>':img(r))+'</div>'}
function strip(){return '<div class="strip">'+pool.filter(media).map(r=>'<button title="'+E(title(r))+'" class="'+(r.id===active||marks.includes(r.id)?'selected':'')+'" data-do="open:'+r.id+'">'+img(r)+pick(r)+'</button>').join('')+'</div>'}
function videoBar(){return '<div class="controls">'+B('','step:-1','back','','前一帧')+B('','play','play','','播放 / 暂停')+B('','step:1','next','','后一帧')+'<input type="range" id="seek" class="grow" step="0.001" min="0" max="1" value="0"><span id="clock" class="mono">0.000 s</span><select id="rate"><option>1×</option><option>0.5×</option><option>0.25×</option></select>'+B('入点','in')+B('出点','out')+B('批注','note')+B('保存选段','cut')+'</div>'}
function viewer(){
 let r=get(),a=get(compare),dual=view==='compare'&&a,video=isVid(r);
 let controls='<div class="controls">'+B('','zoom:-1','min','','缩小')+B('','zoom:1','plus','','放大')+'<input type="range" min="1" max="8" value="1" step=".1" id="zoom">'+B('适应窗口','fit')+grow+(!dual&&!video?pinActions(r):'')+B('','original','image','','系统查看原件')+badge(r)+B(dual?'审核 B':'审核','review:'+r.id,'down',dual?'primary':'soft')+'</div>';
 if(!dual)return '<main class="view"><div class="tools">'+B('','back','back','','返回')+'<h2 class="clip">'+E(D.cfg.title)+'　 /　'+E(title(r))+'</h2>'+grow+(marks.length===2||items.some(t=>t.id!==r.id&&t.family===r.family&&media(t)&&isVid(t)===video)?B('','compare','compare','','版本对比'):'')+B('','full','full','','全屏 F11')+'</div>'+screen(r,0)+(video?videoBar():'')+controls+strip()+'</main>';
 const edited=D.edit?.last?.id===a.id&&D.edit.last.result===r.id;
 let pane=(t,i)=>'<div class="pane '+(i?'current':'')+'"><div class="flex"><b class="keys">'+(edited?(i?'B 新版':'A 原图'):(i?'B':'A'))+'</b>'+label(t)+grow+(i?'<span style="color:#efb16f">● 当前审核</span>':'')+'</div>'+screen(t,i)+'<small>'+dim(t)+'　'+aspect(t)+'</small></div>';
 return '<main class="view"><div class="segment">'+B('','back','back','','退出对比')+['并排','叠化','滑动'].map(m=>B(m,'mode:'+m,'',mode===m?'active':'')).join('')+sep+B('同步缩放','sync','link',sync?'on':'')+B('','swap','swap','','交换 A / B')+B('','full','full','','全屏')+'</div>'+
 (mode==='并排'?'<div class="pair">'+pane(a,0)+pane(r,1)+'</div>':'<div class="flex" style="padding:8px 20px">A　'+label(a)+grow+'B　'+label(r)+'</div><div class="overlay">'+screen(a,0)+screen(r,1)+'</div><input id="blend" style="width:65%;margin:14px auto" type="range" min="0" max="100" value="'+blend+'">')+(video?videoBar():'')+controls+'</main>'
}
function tools(t){return '<div class="tools">'+B('','tree','folder2','','目录')+'<h2 class="clip">'+E(t)+'</h2>'+grow+'</div>'}
function paper(content){return '<main><div class="scroll"><div class="read">'+content+'</div></div></main>'}
function shotItems(n){return items.filter(t=>t.shots.split(' | ').includes(n))}
function keytext(x){return !search||JSON.stringify(x).toLowerCase().includes(search.toLowerCase())}
function pages(){
 let rows=D.shots.filter(t=>keytext(t)||D.lines.some(l=>l.镜号===t.镜号&&keytext(l)));
 let cur=rows.find(t=>t.镜号===page)||rows[0];page=cur?.镜号||page;
 let left=openTree?'<aside class="tree"><h2>'+tabs[view][0]+' · '+rows.length+'</h2>'+(stageHome()===view?stageLinks()+'<hr>':'')+rows.map(t=>B(t.镜号+'   '+t.页题,'shot:'+t.镜号,'','navitem '+(page===t.镜号?'on':''))).join('')+'</aside>':'';
 let html=rail()+left+'<main>'+tools(cur?page+'   /   '+cur.话次+'    ·    '+cur.页题:'没有匹配的镜头')+'<div class="scroll"><div class="read">';
 if(!cur)return html+'</div></div></main>';
 if(view==='wall'){
 html+='<p class="dim">仅展示导演采用且已关联镜号的正式分镜</p><br><div class="grid">'+rows.map(t=>{
 let r=shotItems(t.镜号).find(x=>x.kind==='正式分镜'&&x.state==='正式通过');
 return '<button class="block" data-do="read:'+t.镜号+'"><div class="pic">'+(r?img(r):I('film'))+'</div><h3>'+t.镜号+'   ·   '+t.时长秒+' 秒</h3><small>'+E(t.机位)+'</small><p>'+E(t.画面)+'</p></button>'}).join('')+'</div>'
 }else{
 let t=cur,ls=D.lines.filter(x=>x.镜号===page),exact=shotItems(page),same=items.filter(x=>x.page===page.split('-')[0]&&!x.shots);
 html+='<div class="flex wrap"><span class="amber">'+E(t.机位)+'</span> · '+E(t.时间与地点)+' '+grow+'<small>'+E(t.入点24fps)+' — '+E(t.出点不含)+'　'+t.时长秒+' 秒</small></div><article class="copy">'+E(t.画面)+'</article><article>'+E(t.声音与文字)+'</article><p class="dim">'+E(t.本页导演提示)+'</p>';
 const route=currentRoute4('shot',page)?.route;
 if(shownStage()>=5||route||view==='production'||view==='prompts')html+=shotRoute4(page);
 if(view==='shots'||view==='acting')html+=chain();
 if(view==='acting')html+='<h2>动作与表演</h2><p>核对起势、接触点、重心变化与动作落点</p>'+D.video.packets.filter(p=>p.shot===page).map(p=>'<article>'+E(p.body.motion)+'</article>').join('');
 else if(view==='prompts')html+=route==='B'?localShot4(page):B('视频生成','prepareVideo','video','soft')+proposals();
 else if(view==='shots'){
 html+='<h3>原文与成稿　'+ls.length+'</h3>'+ls.map(l=>'<article><small>'+E(l.呈现方式)+' · '+E(l.处理)+'</small><h3>'+E(l.成稿文字)+'</h3><p class="copy">'+E(l.原段全文)+'</p></article>').join('')+(shownStage()>=14?B('查看镜头生产','tab:production','video','outline'):'')
 }else{
 let packets=D.video.packets.filter(p=>p.shot===page);
 if(route==='B'||route==='C')html+=localShot4(page);
 if(route!=='B')
 html+='<h2>提示词与生成方案</h2><p class="dim">手动导出或确认后提交云端</p>'+B('视频生成','prepareVideo','video','soft')+
 (packets.map(p=>'<article><strong>'+p.id+'   /   '+p.body.mode+'</strong><p class="note">'+E([p.body.intent,p.body.motion,p.body.zh,p.body.en,p.body.negative,p.body.changes].filter(Boolean).join('\n'))+'</p><div class="copy">'+E(p.body.model+' '+JSON.stringify(p.body.params))+'</div>'+p.body.refs.map(x=>B(x.role+' · '+x.id,'open:'+x.id,'','soft')).join('')+D.video.jobs.filter(j=>j.packet===p.id).map(j=>'<p class="note">'+E(j.folder)+'</p>').join('')+'</article>').join('')||empty('尚无生成方案','在 Codex 中说「为 '+page+' 准备样片提示词和外部任务包」。'))
 }
 if(view==='production'&&route!=='B'&&D.video.packets.some(p=>p.shot===page))html+=B('对照提示词与结果','tab:prompts','compare','soft');
 if(view==='production')for(const t of D.video.takes.filter(t=>exact.some(r=>r.id===t.asset))){
 let m=t.meta;html+='<article><h3>'+E(t.asset)+'　'+E(t.job)+'</h3><p>'+E([m.model,m.width+' × '+m.height,m.fps.toFixed(3)+' fps',m.duration.toFixed(3)+' s',m.variable?'变帧率':'恒定帧率',m.cost!=null?m.cost+' '+m.currency:'成本未录入'].join('  ·  '))+'</p>'+notesFor(get(t.asset))+'</article>'}
 if(exact.length)html+='<h2>关联版本</h2><div class="grid">'+exact.map(tile).join('')+'</div>';
 if(same.length)html+='<h2>同页试镜　<small>尚未精确关联</small></h2><div class="grid">'+same.map(tile).join('')+'</div>';
 }
 return html+'</div></div></main>'
}
function gates(){return '<div class="grid">'+D.gates.map(f=>{let r=D.items.find(x=>x.family===f),live=D.items.find(x=>x.family===f&&x.state==='正式通过');return '<button class="block" data-do="inspect:'+r.id+'"><h3>'+f+'　'+E(r.name)+'</h3>'+badge(r)+(live&&live.id!==r.id?' · 采用 V'+live.v:'')+'</button>'}).join('')+'</div>'}
function inspect(r){let group=items.filter(t=>t.family===r.family&&media(t));return '<article>'+(isBlend(r)?modelPreview4(r)+modelReview4(r):isImg(r)?'<button class="proof" data-do="open:'+r.id+'">'+img(r)+'</button>':'')+(group.length>1?revise(r)+B('同组联看','lineup:'+group.map(t=>t.id).join(','),'grid'):'')+notesFor(r)+'<div class="flex wrap"><h2>'+label(r)+'</h2>'+badge(r)+grow+entry4(r,'soft')+(r.path?(isBlend(r)?B('打开副本','blend4:'+r.id,'cube','outline'):B('查看材料','open:'+r.id,'','outline'))+B('导演审核','review:'+r.id,'check','primary'):'')+'</div><p class="note">'+E(r.context)+'</p><h3>AI 预审</h3><p class="copy">'+E(r.pre||'暂无记录')+'</p><h3>审核历史</h3><p class="note">'+E(r.history)+'</p></article>'}
let reviewFilter='待审核';
function other(){
 if(view==='modeling')return modeling4();
 if(view==='routes')return routes4();
 if(view==='generate'||view==='settings')return cloudPage();
 if(view==='writing')return writing();
 if(view==='docs')return rail()+(openTree?'<aside class="tree"><h2>项目文档</h2>'+D.docs.map((t,i)=>keytext(t)?B(t,'doc:'+i,'','navitem '+(doc===i?'on':'')):'').join('')+'</aside>':'')+'<main>'+tools(D.docs[doc])+'<div class="scroll"><div class="read">'+B('打开源文件','external','doc','outline')+'<article id="text" class="copy">读取中…</article></div></div></main>';
 if(view==='overview')return overview();
 if(view==='review'){
 let rows=D.items.filter(t=>(reviewFilter==='全部'||relevant(t))&&(reviewFilter==='全部'||t.state===reviewFilter)&&match(t));
 if(!rows.some(t=>t.id===active))active=rows[0]?.id||'';
 return rail()+(openTree?'<aside class="tree"><h2>审核中心</h2>'+['待审核','需复核','局部修改','正式通过','方向通过','已退回','全部'].filter(t=>t==='全部'||t===reviewFilter||D.items.some(r=>r.state===t&&relevant(r))).map(t=>B(t,'rf:'+t,'','navitem '+(reviewFilter===t?'on':''))).join('')+'<hr>'+rows.map(t=>B(t.name,'select:'+t.id,'','navitem '+(active===t.id?'on':''))).join('')+'</aside>':'')+'<main>'+tools('导演审核　'+rows.length)+'<div class="scroll"><div class="read">'+(get()?inspect(get()):empty('没有匹配记录',''))+'<details><summary>全部审核节点</summary>'+gates()+'</details>'+'</div></div></main>'
 }
 let videos=items.filter(r=>isVid(r)&&match(r)&&(view!=='samples'||r.family.startsWith('SAMPLE-')||/^S0[123]$/.test(r.family)||r.kind.includes('样片'))),cuts=D.video.cuts;
 return rail()+paper('<h1>'+tabs[view][0]+'</h1>'+(view===stageHome()?'<div class="flex">'+stageLinks()+'</div>':'')+(view==='samples'?((!currentRoute4('project')||routesData4().shots?.some(x=>x.route!=='B')||currentRoute4('project').route!=='B')?B('视频生成','prepareVideo','video','soft'):B('本机渲染','tab:modeling','cube','soft'))+'<h2>'+(stageHome()==='samples'?(shownStage()===12?'运动能力测试':'单镜样片'):'样片审核')+'</h2><div class="grid">'+D.gates.filter(x=>x.startsWith('S')&&(stageHome()!=='samples'||x===(shownStage()===12?'S01':'S02'))).map(k=>{let t=D.items.find(x=>x.family===k);return B(k+' '+t.name+' · '+t.state,'inspect:'+t.id,'','block')}).join('')+'</div>':'<h2>选段与剪辑草案</h2>'+cuts.map(t=>'<article>'+E(t.shot)+'　#'+t.num+'　'+t.parts.map(p=>B(p.id+'　'+p.in+' – '+p.out+' s','part:'+p.id+':'+p.in+':'+p.out,'play','outline')).join('')+'</article>').join(''))+
 (videos.length?lane(videos,'视频候选'):empty('暂无本地视频','在 Codex 里指定外部返回的 MP4 或 MOV 和任务编号，登记后在这里审阅。')))
}
function status(){
 let id=['viewer','compare','board','visual','library','review','modeling','routes'].includes(view)?active:'',ss=view==='routes'&&routeScope==='shot'?routeKey:['shots','wall','production','acting','prompts','generate'].includes(view)?page:'';
 selection41(id,ss)
}
function save(id,ss,requestId,explicitCurrent){
 if(smoke||!D)return;
 post('selection',{requestId,explicitCurrent,layout:full?'immersive':paired?'pair':'solo',paired,agent:paired?activeAgent:'',splitRatio,project:D.project,packet:view==='generate'?currentPacket:'',stage:D.phase.stage,previewStage:visiting||null,temporary:temporary(),subject:['breakdown','worlds','design','space','modeling','routes'].includes(view)?subject:'',routeScope:view==='routes'?routeScope:'',routeKey:view==='routes'?routeKey:'',route:view==='routes'?currentRoute4()?.route||'':'',view,seq:D.seq,section:tabs[view]?.[0]||view,current:id,revision:get(id)?.rev||'',ids:marks,visible:pool.map(x=>x.id),compareA:view==='compare'?compare:'',compareB:view==='compare'?id:'',shot:ss,page:ss.split('-')[0],sec:videoSec,in:rangeIn,out:rangeEnd,document:view==='docs'?D.docs[doc]:view==='writing'?Object.values(D.reading).map(i=>D.docs[i]).join(' / '):''})
}
function render(updateTop=true,keep=false){
 let right=document.querySelector('.sheet')?.scrollTop||0,left=document.querySelector('.tree')?.scrollTop||0,sc=document.querySelector('.scroll')?.scrollTop||0;
 if(updateTop)topbar();
 if(!['viewer','compare'].includes(view)){pool=[];videoSec=0;rangeIn=rangeEnd=null}
 $('area').innerHTML=view==='board'?screening():['breakdown','worlds','design','space'].includes(view)?inventory():['visual','library'].includes(view)?library():['viewer','compare'].includes(view)?viewer():['shots','wall','production','acting','prompts'].includes(view)?pages():rooms[view]?rushes(view):other();
 if(view==='docs'){let node=$('text');ask('document',{index:doc}).then(t=>node.textContent=t).catch(e=>node.textContent=e.message)}
 if(view==='writing')fillTexts();
 if(view==='generate'||view==='settings')fillCloud();
 if(['visual','library'].includes(view)){
 $('sort').onchange=e=>{sort=e.target.value;render()};$('size').oninput=e=>{localStorage.thumb=e.target.value;document.documentElement.style.setProperty('--thumb',e.target.value+'px')}}
 if(view==='viewer'||view==='compare'){bindViewer();if(isImg(get()))requestAnimationFrame(paintPins)}
 if(keep){if(document.querySelector('.sheet'))document.querySelector('.sheet').scrollTop=right;if(document.querySelector('.tree'))document.querySelector('.tree').scrollTop=left;if(document.querySelector('.scroll'))document.querySelector('.scroll').scrollTop=sc}
 status()
}
function tab(v,target=''){if(v==='workspace'&&(visiting||view!==D.phase.home)&&resume())return;if(v!=='workspace')remember();enter(v);if(target)subject=target;render()}
function openAsset(id,explicit=true){
 chosen41=explicit?id:'';
 pinning=false;remember();
 let r=get(id);if(!r)return;
 if(isBlend(r))return jumpV4({view:'modeling',ids:[id]});
 if(!media(r)){if(r.path)ask('document',{id,external:true});else act('inspect:'+id);return}
 if(!['viewer','compare'].includes(view))from=view;
 if(!pool.some(t=>t.id===id))pool=items.filter(media);pool=pool.filter(t=>isVid(r)?isVid(t):isImg(t));
 view='viewer';active=id;compare='';rangeIn=rangeEnd=null;videoSec=0;render()
}
function startCompare(ids,explicit=true){
 remember();pinning=false;
 let pair=ids|| (marks.length===2?marks:[active,...items.filter(t=>t.id!==active&&t.family===get()?.family).map(t=>t.id)].slice(0,2));
 if(pair.length!==2||!pair.every(x=>media(get(x)))||isVid(get(pair[0]))!==isVid(get(pair[1])))return toast('请依次多选两张图片或两个视频');
 if(!['viewer','compare'].includes(view))from=view;
 chosen41=explicit?pair[1]:'';compare=pair[0];active=pair[1];view='compare';mode='并排';rangeIn=rangeEnd=null;videoSec=0;render()
}
function toggleFull(){requestLayout('full')}
function modal(html,submit){
 let d=$('modal');d.innerHTML='<form><div id="contents">'+html+'</div><p id="warn" class="amber"></p><div class="flex">'+grow+'<button type="button" data-do="cancel">取消</button><button class="primary">确认提交</button></div></form>';
 d.querySelector('form').onsubmit=async e=>{e.preventDefault();let b=d.querySelector('.primary');b.disabled=true;try{const after=await submit();d.close();if(typeof after==='function'){after();return}await reload()}catch(x){$('warn').textContent=x.message}finally{b.disabled=false}};
 d.showModal()
}
function review(r){
 const seq=D.seq;
 modal('<small>'+r.grade+' 级　/　'+r.id+'</small><h1>'+E(r.name)+'</h1>'+modelReview4(r)+impact(r)+'<p>'+E(r.pre||'暂无 AI 预审记录')+'</p><select id="decision" required><option value="">请选择导演决定</option>'+D.choices.map(t=>'<option>'+t+'</option>').join('')+'</select><textarea id="note" placeholder="写下你的感受或修改意见"></textarea><p id="impact">此决定仅针对所选版本。</p><label id="confirm" hidden><input type="checkbox" id="sure"> 我确认更改采用状态，并复核相关下游</label>',async()=>{
 let decision=$('decision').value;
 await ask('review',{seq,id:r.id,rev:r.rev,decision,confirm:$('sure').checked?r.id:'',note:$('note').value.trim()||'导演选择「'+decision+'」'});toast('已记录 '+r.id+' · '+decision)});
 $('decision').onchange=()=>{let adopt=$('decision').value==='正式通过',change=adopt||r.active==='1';$('sure').checked=false;$('sure').required=change;$('confirm').hidden=!change;$('impact').textContent=adopt?'正式采用此版本，替代同组旧版。':change?'此操作会撤下现有采用版。':'不改变同组已有采用版。'}
}
const all=s=>[...document.querySelectorAll(s)];
function transform(){all('.screen').forEach((el,i)=>{let t=scales[i];el.firstElementChild.style.transform='translate('+t.x+'px,'+t.y+'px) scale('+t.z+')'});paintPins();if($('zoom'))$('zoom').value=scales.at(-1)?.z||1}
function zoom(value,index=scales.length-1){scales.forEach((t,i)=>{if(sync||i===index){t.z=Math.max(1,Math.min(8,value));if(t.z===1)t.x=t.y=0}});transform()}
function applyBlend(){let el=document.querySelector('.overlay .screen:last-child');if(el){el.style.opacity=mode==='叠化'?blend/100:1;el.style.clipPath=mode==='滑动'?'inset(0 0 0 '+blend+'%)':''}}
function videos(){return all('.screen video')}
function seek(n){videos().forEach(v=>{if(v.readyState)v.currentTime=Math.min(Math.max(0,n),v.duration)})}
function fps(){return D.video.takes.find(t=>t.asset===active)?.meta.fps||Number(D.cfg.fps)}
function bindViewer(){
 scales=all('.screen').map(()=>({x:0,y:0,z:1}));
 all('.screen').forEach((el,i)=>{
 el.onwheel=e=>{e.preventDefault();zoom(scales[i].z*(e.deltaY>0?.88:1.14),i)};
 el.onpointerdown=e=>{if(pinning)return;el.setPointerCapture(e.pointerId);let x=e.clientX,y=e.clientY;
 el.onpointermove=ev=>{if(!ev.buttons)return;scales.forEach((t,j)=>{if((sync||j===i)&&t.z>1){t.x+=ev.clientX-x;t.y+=ev.clientY-y}});x=ev.clientX;y=ev.clientY;transform()};
 el.onpointerup=()=>el.onpointermove=null};
 el.ondblclick=toggleFull;
 });
 armPins();$('zoom').oninput=e=>zoom(+e.target.value);
 if($('blend')){$('blend').oninput=e=>{blend=e.target.value;applyBlend()};applyBlend()}
 document.querySelector('.strip .selected')?.scrollIntoView({block:'nearest',inline:'center'});
 const vs=videos(),v=vs.at(-1);if(!v)return;
 vs.forEach(u=>{u.muted=u!==v;u.onloadedmetadata=()=>{u.currentTime=Math.min(videoSec,u.duration)};u.onerror=()=>toast('无法预览此编码，请用系统播放器查看原件')});
 v.onloadeddata=()=>{$('seek').max=v.duration};
 v.ontimeupdate=()=>{if(!v.isConnected)return;videoSec=v.currentTime;$('seek').value=videoSec;
 if(rangeEnd!=null&&videoSec>=rangeEnd&&!v.paused)seek(rangeIn||0);
 if(vs.length===2&&sync&&Math.abs(vs[0].currentTime-videoSec)>.15&&videoSec<vs[0].duration)vs[0].currentTime=videoSec;
 $('clock').textContent=videoSec.toFixed(3)+' s   /   '+Math.round(videoSec*fps())+' f '+(rangeIn!=null?'  ['+rangeIn.toFixed(2)+' – '+(rangeEnd?.toFixed(2)||'…')+']':'');
 if(v.paused)status();else later('time',()=>{if(v.isConnected&&!v.paused)status()},40)};
 v.onpause=()=>{if(v.isConnected){status();if(vs.length>1)vs[0].pause()}};v.onended=()=>{if(v.isConnected)status()};
 $('seek').oninput=e=>seek(+e.target.value);$('rate').onchange=e=>vs.forEach(u=>u.playbackRate=parseFloat(e.target.value));
}
function move(by){let a=pool.filter(media),i=a.findIndex(r=>r.id===active);if(a[i+by])openAsset(a[i+by].id)}
async function act(key){
 let [k,a,b,c]=key.split(':'),r=get(),v=videos().at(-1);
 switch(k){
 case 'editlock':case 'editunlock':case 'editlocate':case 'editretry':case 'editlast':await editAction41(k);break;
 case 'prepareVideo':case 'providerSave':case 'providerTest':case 'providerForget':case 'editPlan':case 'quoteVideo':case 'pollVideo':case 'recoverVideo':case 'cancelVideo':case 'exportVideo':await videoAct(k,a);break;
 case 'asset4':case 'subject4':case 'scene4':case 'route4':case 'blend4':case 'routePrompt4':await actV4(k,a,b);break;
 case 'modes':await layoutMenu();break;
 case 'copyContext':await copyContext();break;
 case 'copyMcp':await ask('copyMcp');toast('已复制本地 MCP 配置');break;
 case 'layout':chooseLayout(a,+b||0);break;
 case 'visit':visitStage(Number(a));break;
 case 'subject':subject=a;render(false,true);document.querySelector('.sheet')?.scrollTo(0,0);break;
 case 'cat':category=a;subject='';render();break;
 case 'bp':boardPos+=Number(a);active=board[boardPos];render();break;
 case 'choose':chosen41=active=a;render(false,true);break;
 case 'board':showBoard(marks);break;
 case 'lineup':showBoard(a.split(','));break;
 case 'pair':marks=a.split(',');startCompare(marks);break;
 case 'pin':setPoint();break;
 case 'dots':showPins=!showPins;pinning=false;render();break;
 case 'locate':showPins=true;openAsset(a);break;
 case 'cancel':$('modal').close();break;
 case 'win':post('window',{cmd:a});break;
 case 'more':allViews();break;
 case 'source':await ask('document',{index:+a,external:true});break;
 case 'tab':if($('modal').open)$('modal').close();tab(a);break;
 case 'reload':await reload();toast('已刷新');break;
 case 'theme':localStorage.light=document.body.classList.toggle('light')?'1':'0';break;
 case 'grid':case 'list':list=k==='list';render();break;
 case 'tree':openTree=!openTree;render(true,true);break;
 case 'info':openInfo=!openInfo;render(true,true);break;
 case 'filter':filter=a;search='';if(innerWidth<801)openTree=false;render();break;
 case 'select':chosen41=active=a;render(false,true);break;
 case 'open':openAsset(a);break;
 case 'mark':case 'clear':
 if(k==='clear'){marks=[];if(filter==='已选中')filter='全部资产'}else if(marks.includes(a))marks=marks.filter(x=>x!==a);else marks.push(a);
 if(view==='viewer'){let el=document.querySelector('.strip'),x=el.scrollLeft;el.outerHTML=strip();document.querySelector('.strip').scrollLeft=x;status()}else render(false,true);break;
 case 'back':if(full)toggleFull();if(['viewer','compare'].includes(view)&&from==='modeling'){compare='';marks=[];view=from;render()}else if(view==='compare')openAsset(active);else if(!visiting&&from===D.phase.home&&resume())return;else{view=from;render();document.querySelector('.tile.selected')?.scrollIntoView({block:'nearest'})}break;
 case 'compare':startCompare();break;
 case 'swap':startCompare([active,compare]);break;
 case 'mode':mode=a;render();break;
 case 'sync':sync=!sync;render();break;
 case 'fit':scales.forEach(t=>Object.assign(t,{x:0,y:0,z:1}));transform();break;
 case 'zoom':zoom(scales.at(-1).z+.5*Number(a));break;
 case 'full':toggleFull();break;
 case 'review':videos().forEach(u=>u.pause());review(get(a));break;
 case 'rf':reviewFilter=a;search='';render();break;
 case 'inspect':reviewFilter='全部';chosen41=active=a;tab('review');break;
 case 'read':page=a;tab('shots');break;
 case 'doc':case 'shot':if(k==='doc')doc=+a;else page=a;if(innerWidth<=800)openTree=false;render(false,true);document.querySelector('.scroll')?.scrollTo(0,0);if(view==='wall')all('.block').find(x=>x.dataset.do==='read:'+a)?.scrollIntoView({block:'center'});break;
 case 'original':await ask('document',{id:active,external:true});break;
 case 'external':await ask('document',{index:doc,external:true});break;
 case 'scan':{let names=await ask('newfiles');if(!names.length)return toast('剧情试镜与待入库目录没有新图片');modal('<h2>登记新图片</h2>'+names.map((n,i)=>'<p><label><input type="checkbox" name="file" value="'+i+'" checked>'+E(n)+'</label></p>').join(''),()=>ask('scanadd',{paths:all('[name=file]:checked').map(n=>names[n.value])}));break}
 case 'play':if(v.paused){if(v.ended)seek(rangeIn||0);videos().forEach(u=>u.play());document.querySelector('[data-do=play]').innerHTML=I('pause')}else{videos().forEach(u=>u.pause());document.querySelector('[data-do=play]').innerHTML=I('play')}break;
 case 'step':videos().forEach(u=>u.pause());seek(v.currentTime+Number(a)/fps());break;
 case 'part':openAsset(a);rangeIn=videoSec=+b;rangeEnd=+c;break;
 case 'in':rangeIn=v.currentTime;rangeEnd=null;status();toast('入点 '+rangeIn.toFixed(3)+' s');break;
 case 'out':if(v.currentTime<=(rangeIn||0))return toast('出点应在入点之后');rangeEnd=v.currentTime;status();toast('循环至 '+rangeEnd.toFixed(3)+' s');break;
 case 'note':case 'cut':{
 videos().forEach(u=>u.pause());let t=D.video.takes.find(x=>x.asset===active);
 if(!t)return toast('请在镜头的 Take 版本上记录选段和批注');
 if(k==='note'){let sec=rangeEnd!=null?rangeIn||0:v.currentTime,end=rangeEnd??sec;modal('<h2>时间点批注 · '+sec.toFixed(3)+(end>sec?' – '+end.toFixed(3):'')+' s</h2><textarea required id="note"></textarea>',()=>ask('annotation',{id:r.id,sec,end,note:$('note').value}))}
 else{if(!rangeEnd)return toast('请先选择出点');await ask('cut',{shot:r.shots,parts:[{id:r.id,in:rangeIn||0,out:rangeEnd}]});toast('选段已保存到剪辑草案')};break}
 }}
document.onclick=e=>{
 const btn=e.target.closest('[data-do]');if(btn){act(btn.dataset.do).catch(x=>toast(x.message));return}
 const tile=e.target.closest('[data-id]');if(!tile)return;
 const id=tile.dataset.id;
 if(e.ctrlKey||e.shiftKey)act('mark:'+id);
 else if(['visual','library'].includes(view)&&!paired&&openInfo&&active!==id)act('select:'+id);
 else openAsset(id)
};
document.ondblclick=e=>{if(e.target.closest('#top')&&!e.target.closest('input,button'))post('window',{cmd:'max'})};
document.onmousedown=e=>{
 if(e.target.closest('#top')&&!e.target.closest('input,button,label')&&e.button===0)post('window',{cmd:'drag'});
 let el=e.target.closest('[data-grip]');if(el){let k=el.dataset.grip;document.onmousemove=t=>document.documentElement.style.setProperty('--'+k,Math.max(166,Math.min(450,k==='bar'?t.clientX-62:innerWidth-t.clientX))+'px');document.onmouseup=()=>document.onmousemove=null}
};
document.onkeydown=e=>{
 if($('modal').open)return;
 if(e.ctrlKey&&['k','f'].includes(e.key)){e.preventDefault();$('search')?.focus();return}
 if(e.key==='F5'){e.preventDefault();reload();return}
 if(e.target.matches('input,textarea,select')){if(e.key==='Escape')e.target.blur();return}
 if(e.ctrlKey&&e.shiftKey&&e.code==='KeyD'){e.preventDefault();requestLayout(paired?'solo':'pair');return}
 if(e.key==='Escape'&&full){e.preventDefault();toggleFull();return}
 if(e.key==='Escape'){if(pinning){pinning=false;paintPins();return}if(view==='board'){tab('workspace');return}if(full)toggleFull();else if(['viewer','compare'].includes(view))act('back');return}
 if(e.key==='F11'){e.preventDefault();requestLayout(full?'full':'immersive')}
 if(view==='viewer'&&['ArrowLeft','ArrowRight'].includes(e.key)){let dir=e.key==='ArrowLeft'?-1:1;if(isVid(get()))act('step:'+dir);else move(dir)}
 if(e.code==='Space'&&videos().length){e.preventDefault();act('play')}
};
document.addEventListener('wheel',e=>{
 const bar=e.target.closest('.strip');
 if(bar&&paired&&Math.abs(e.deltaY)>Math.abs(e.deltaX)){e.preventDefault();bar.scrollLeft+=e.deltaY}
},{passive:false});
document.addEventListener('mousemove',()=>{document.body.classList.remove('idle');if(full)later('idle',()=>document.body.classList.add('idle'),2800)});
$('modal').onclose=()=>{if(refreshPending){refreshPending=false;reload()}else if(D){scheduleReturn41();if($('saved')?.dataset.state==='saved')confirmReturn41(latest41)}};
function edges(){
 const dir=['w','e','n','nw','ne','s','sw','se'];
 dir.forEach((p,i)=>{let el=document.createElement('i');el.style.cssText='cursor:'+p+'-resize;'+(p.includes('w')?'left:0;':p.includes('e')?'right:0;':'left:0;')+(p.includes('s')?'bottom:0;':'top:0;')+'width:'+(p==='s'||p==='n'?'100%':'5px')+';height:'+(p==='w'||p==='e'?'100%':'5px');el.onmousedown=()=>{if(!full)post('window',{cmd:'edge'+(10+i)})};$('edges').append(el)})
}
let calls=0;
async function reload(background=false){
 const n=++calls,old=D;let data=await ask('desktop');if(n!==calls)return;
 if(background&&$('modal').open){refreshPending=true;return}
 D=data;
 items=D.items.filter(t=>t.path&&(t.kind!=='审核节点'||media(t)));
 const pref=[];
 const rank=r=>pref.includes(r.name)?pref.indexOf(r.name):99;
 items.sort((a,b)=>rank(a)-rank(b)||a.id.localeCompare(b.id));
 if(old&&view==='settings'&&background){status();return}
 if(!old||old.phase.rev!==D.phase.rev||old.phase.home!==D.phase.home){bookmark=null;category=subject='';enter('workspace');marks=[];active='';render();window.ready=true;return}
 if(old&&D.seq===old.seq&&['viewer','compare'].includes(view)){status();return}
 if(old&&['viewer','compare'].includes(view)&&get()){pool=items.filter(t=>isVid(get())?isVid(t):isImg(t));paintPins();let counter=document.querySelector('[data-do="pin"]');if(counter){document.querySelector('[data-do="dots"]')?.remove();counter.outerHTML=pinActions(get())}let badgeNode=document.querySelector('.controls .badge');if(badgeNode)badgeNode.outerHTML=badge(get());if(view==='viewer'){let stripNode=document.querySelector('.strip');let x=stripNode.scrollLeft;stripNode.outerHTML=strip();document.querySelector('.strip').scrollLeft=x}status();return}
 render(true,!!old);window.ready=true;
}
wv.addEventListener('message',receive);async function receive(e){
 let x=e.data;
 if(x.type==='layout'){layoutChanged(x);return}
 if(x.type==='synced'){sync41(x);return}
 if(x.type==='refresh'){if($('modal').open)refreshPending=true;else later('reload',()=>reload(true),300);return}
 if(x.type==='focus'){
 if($('modal').open&&$('modal').querySelector('.destinations'))$('modal').close();
 if(!D?.project||$('modal').open){later('focus',()=>receive({data:x}),500);return}if(x.project!==D.project)return;
 if(x.view==='layout'){requestLayout(x.layout,x.ratio,x.token,true,x.agent||'codex');return}
 await reload();if(x.view==='workspace'){if(visiting||view!==D.phase.home)tab('workspace');if(x.layout){requestLayout(x.layout,x.ratio,x.token,false,x.agent||'');return}post('ack',{token:x.token});return}remember();holding=true;try{marks=x.ids;search='';filter='全部资产';if(x.shot)page=x.shot;if(x.view==='generate')currentPacket=x.packet||'';if(marks.length)active=marks.at(-1);chosen41=marks.length?active:'';pool=items;
 if(['compare','viewer'].includes(x.view)&&['compare','viewer'].includes(view))from=D.phase.home;
 if(['modeling','routes'].includes(x.view)){enter(x.view);marks=x.ids||[];focusV4(x);render();document.querySelector('.tree .navitem.on')?.scrollIntoView({block:'nearest'})}else if(x.view==='board')showBoard(x.ids);else if(x.view==='compare')startCompare(marks);else if(x.view==='viewer'&&active){openAsset(active);videoSec=x.sec||0}else if(x.view==='review'&&marks.length)act('inspect:'+active);else tab(x.view,x.subject)}finally{holding=false}
 if(x.layout){requestLayout(x.layout,x.ratio,x.token,false,x.agent||'');return}post('ack',{token:x.token});return}
 let ctx=pending.get(x.q);if(ctx){pending.delete(x.q);x.result.ok?ctx.ok(x.result.data):ctx.no(Error(x.result.error))}
}
let narrow=innerWidth<=800;
window.onresize=()=>later('width',()=>{if(narrow!==(innerWidth<=800)){narrow=!narrow;openTree=!narrow;openInfo=innerWidth>1050;if(D&&!['viewer','compare'].includes(view))render(true,true)}});
window.preview=name=>{smoke=true;let pair=items.filter(t=>isImg(t)).map(t=>t.id).slice(0,2);marks=[];page='P12-01';$('modal').close();layoutChanged({paired:name==='collab',full:false,ratio:33});if(name==='partners'){tab('workspace');layoutMenu()}else if(name==='collab'){marks=pair;pool=items;openAsset(pair[0])}else if(name==='board'){showBoard(items.filter(isImg).slice(0,4).map(r=>r.id))}else if(name==='viewer'){marks=pair;pool=items;openAsset(pair[0])}else if(name==='compare')startCompare(pair);else if(name==='dialog'){openAsset(pair[0]);review(get())}else tab(name)};
window.transportTest=()=>{window.smokeTransport='pending';let v=document.createElement('video');v.muted=true;v.src='smoke.mp4';v.onloadeddata=()=>{v.currentTime=.32};v.onseeked=()=>{window.smokeTransport=[v.videoWidth,v.videoHeight,v.duration,v.currentTime]};v.onerror=()=>window.smokeTransport=v.error?.message;document.body.appendChild(v);v.style.display='none'};
window.testInfo=()=>({errors:errorLog,media:window.smokeTransport,view,loaded:all('img').filter(i=>i.naturalWidth).length,failed:all('img').filter(i=>i.complete&&!i.naturalWidth).length,wide:document.body.scrollWidth>innerWidth,heading:document.querySelector('h2')?.textContent});
document.body.classList.toggle('light',localStorage.light==='1');if(localStorage.thumb)document.documentElement.style.setProperty('--thumb',localStorage.thumb+'px');
edges();reload().catch(e=>$('area').textContent=e.message);
