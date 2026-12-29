'use strict';
function pictureBox(el){
 const im=el.querySelector('img');if(!im?.naturalWidth)return null;
 const box=im.getBoundingClientRect(),s=Math.min(box.width/im.naturalWidth,box.height/im.naturalHeight);
 const w=im.naturalWidth*s,h=im.naturalHeight*s;
 return {w,h,left:box.x+(box.width-w)/2,top:box.y+(box.height-h)/2}
}
function paintPins(){
 const el=document.querySelector('.screen');
 if(!el||view!=='viewer'||!isImg(get()))return;
 all('.pinDot').forEach(n=>n.remove());
 el.classList.toggle('marking',pinning);
 if(!showPins)return;
 const box=pictureBox(el);if(!box)return;
 const b=el.getBoundingClientRect();
 D.pins.filter(p=>p.id===active).forEach((p,i)=>{
  let dot=document.createElement('button');dot.className='pinDot';dot.textContent=i+1;
  dot.style.left=box.left-b.x+p.x*box.w+'px';dot.style.top=box.top-b.y+p.y*box.h+'px';
  dot.title=p.note;dot.onpointerdown=e=>e.stopPropagation();
  dot.onclick=()=>{const d=$('modal');d.innerHTML='<h2>画面批注　'+(i+1)+'</h2><p class="copy">'+E(p.note)+'</p>'+B('关闭','cancel');d.showModal()};
  el.appendChild(dot)
 })
}
function armPins(){
 if(view!=='viewer'||!isImg(get()))return;
 const el=document.querySelector('.screen');
 el.querySelector('img').addEventListener('load',paintPins);
 el.onclick=e=>{
  if(!pinning||e.target.tagName!=='IMG')return;
  const b=pictureBox(el);if(!b)return;
  const x=(e.clientX-b.left)/b.w,y=(e.clientY-b.top)/b.h;
  if(x<0||x>1||y<0||y>1)return toast('请在画面内选点');
  const r=get();pinning=false;showPins=true;paintPins();
  modal('<h2>画面批注</h2><p>'+label(r)+'</p><textarea id="pinText" required placeholder="这里需要调整什么？"></textarea>',async()=>{
   await ask('pin',{id:r.id,rev:r.rev,x,y,note:$('pinText').value});toast('已保存批注，审核状态不变')
  });$('pinText').focus()
 };
 paintPins()
}
function pinActions(r){
 const count=D.pins.filter(p=>p.id===r.id).length;
 return (count?B('批注 '+count,'dots','lens',showPins?'on':''):'')+B('标记','pin','plus')
}
function setPoint(){
 pinning=!pinning;showPins=true;paintPins();toast(pinning?'点击需要调整的位置':'已退出标记')
}
window.addEventListener('resize',()=>requestAnimationFrame(paintPins))
