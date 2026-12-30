'use strict';
let paired=false,splitRatio=33,layoutToken='',openMonitor=false;
const agentNames={codex:'Codex',workbuddy:'WorkBuddy',claude:'Claude',cursor:'Cursor',trae:'TRAE',windsurf:'Windsurf',vscode:'VS Code / Copilot',antigravity:'Antigravity',qoder:'Qoder',kiro:'Kiro',opencode:'OpenCode',chatgpt:'ChatGPT',copilot:'Copilot',manual:'浏览器或终端'};
let activeAgent='codex',agentKey='',preferredAgent=localStorage.preferredAgent||'codex';
function agentName(){return agentNames[paired?activeAgent:preferredAgent]||'Codex'}
async function layoutMenu(){
 const d=$('modal');
 const current=paired?activeAgent:preferredAgent;
 d.innerHTML='<div class="flex"><h2>窗口模式</h2>'+grow+B('','cancel','exit','','关闭')+'</div>'+
 [['solo','独立窗口','grid','恢复原来的大小和位置'],['pair','与 Agent 协作','compare','左侧对话，右侧审阅　Ctrl Shift D'],['immersive','沉浸审阅','full','全屏查看，Esc 返回　F11']].map(([cmd,t,ic,desc])=>'<button class="layoutMode '+(cmd===(full?'immersive':paired?'pair':'solo')?'on':'')+'" data-do="layout:'+cmd+'">'+I(ic)+'<span>'+t+'<small>'+desc+'</small></span></button>').join('')+
 '<div class="videoForm"><label>左侧应用<select id="agentPicker">'+Object.entries(agentNames).map(([k,t])=>'<option value="'+k+'" '+(k===current?'selected':'')+'>'+E(t)+'</option>').join('')+'</select></label><label id="windowLabel" hidden>选择窗口<select id="windowPicker"></select></label></div>'+
 '<div class="flex">'+[30,33,40,50].map(n=>B(n===33?'约 ⅓':n+'%','layout:pair:'+n,'',n===splitRatio?'on':'')).join('')+grow+B('并排打开','layout:pair','','primary')+'</div>'+
 '<details><summary>与其他 Agent 共享上下文</summary><p>并排只调整窗口。可手动复制选中版本及本地路径，或在支持 MCP 的客户端导入本地配置。不会自动发送文件。</p>'+B('复制当前上下文','copyContext','doc')+B('复制 MCP 配置','copyMcp','link')+'</details>';
 d.showModal();
 const picker=$('agentPicker'),list=$('windowPicker');
 const choices=await ask('partners')||[];if(!picker.isConnected)return;
 function refresh(){
  let rows=choices.filter(r=>r.kind===picker.value);
  $('windowLabel').hidden=rows.length<2&&picker.value!=='manual';
  list.innerHTML=(rows.length>1||picker.value==='manual'?'<option value="">请选择具体窗口</option>':'')+rows.map(r=>'<option value="'+r.key+'">'+E((r.process||agentName())+' · '+r.title)+'</option>').join('');
 }
 picker.onchange=refresh;refresh()
}
function chooseLayout(cmd,ratio){
 if(cmd!=='pair')return requestLayout(cmd,ratio);
 const k=$('agentPicker').value,key=$('windowPicker').value;
 if((k==='manual'||!$('windowLabel').hidden)&&!key){$('windowPicker').focus();return toast('请先选择具体窗口')}
 requestLayout(cmd,ratio,'',false,k,key)
}
async function copyContext(){
 const keys=[...new Set([...marks,...(['viewer','compare','board','review','library','visual','modeling','routes'].includes(view)?[active]:[]),...(view==='compare'?[compare]:[])])];
 const context={project:D.cfg.title,stage:D.phase.name,view,shot:view==='routes'&&routeScope==='shot'?routeKey:['shots','wall','production','acting','prompts','generate'].includes(view)?page:'',subject:['breakdown','worlds','design','space','modeling','routes'].includes(view)?subject:'',route:view==='routes'?currentRoute4()?.route||'':'',document:view==='docs'?D.docs[doc]:'',compare:view==='compare'?[compare,active]:[],seconds:isVid(get())?videoSec:undefined,materials:keys.map(k=>get(k)).filter(Boolean).map(r=>({id:r.id,name:r.name,state:r.state,path:r.path,shots:r.shots}))};
 await ask('clipboard',{text:JSON.stringify(context,null,2)});toast('已复制项目上下文与相对路径，不含文件')
}
function showMonitor(){
 if(['viewer','compare','board'].includes(view))return true;
 if(view==='modeling'||view==='routes'){
   const pic=preview4(get());
   if(!pic)return false;
   openAsset(pic.id);return true
 }
 const row=[...marks].reverse().map(k=>get(k)).find(media)||
 (['library','visual','review'].includes(view)&&media(get())?get():null)||
 (['shots','production','wall','prompts'].includes(view)?shotItems(page).find(media):null)||
 (view==='breakdown'||view==='design'||view==='worlds'||view==='space'?get(document.querySelector('.sheet [data-id]')?.dataset.id||''):null)||
 items.find(media);
 if(!row)return false;
 openAsset(row.id);return true
}
function requestLayout(cmd,ratio=0,token='',direct=false,agent='',windowKey=''){
 if($('modal').open)$('modal').close();
 if(cmd==='return')cmd=full?'full':'solo';
 if(cmd==='immersive'){
  if(!showMonitor()){toast('暂无可审阅的画面');if(token)post('ack',{token,error:'暂无可审阅的画面'});return}
  if(full){if(token)post('ack',{token});return}
  cmd='full'
 }
 layoutToken=token;openMonitor=cmd==='pair'&&(!token||direct)&&!paired;
 post('window',{cmd,ratio,agent:agent||(paired?activeAgent:preferredAgent),windowKey})
}
function layoutChanged(x){
 const changed=paired!==x.paired||activeAgent!==x.agent;
 activeAgent=x.agent||'codex';
 if(x.paired&&!x.message&&activeAgent!=='manual'&&!smoke){preferredAgent=activeAgent;localStorage.preferredAgent=activeAgent}
 paired=x.paired;full=x.full;splitRatio=x.ratio;
 document.body.classList.toggle('paired',paired);
 document.body.classList.toggle('full',full);
 document.body.classList.remove('idle');
 if(full)later('idle',()=>document.body.classList.add('idle'),2800);
 if(D){
 if(openMonitor&&paired&&!x.message&&!['writing','docs','settings','generate','modeling','routes'].includes(view))showMonitor();
 if(changed)topbar();
 status();requestAnimationFrame(paintPins)
 }
 openMonitor=false;
 if(x.message)toast(x.message);
 if(layoutToken){post('ack',{token:layoutToken,agent:paired?activeAgent:'',error:x.message||'',layout:full?'immersive':paired?'pair':'solo'});layoutToken=''}
}
function layoutFooter(){
 const monitor=paired&&['viewer','compare','board'].includes(view);
 document.body.classList.toggle('monitor',monitor);
 if(!monitor)return;
 $('status').innerHTML=I('link')+'<span>'+(marks.length?'已选 '+marks.length+' 项':'当前画面')+'</span> · <span id="saved">正在记录选择</span>'+grow+
 B('复制上下文','copyContext','doc')+(marks.length>=2?B(marks.length===2?'对比':'联看',marks.length===2?'compare':'board','compare'):'')+
 (marks.length?B('清除选择','clear'):'');
 if(smoke)$('saved').textContent='预览模式'
}
