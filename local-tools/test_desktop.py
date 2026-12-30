"""Isolated, invisible desktop roundtrip with synthetic IDs. Requires a normal desktop session."""
import json,tempfile,subprocess,shutil,sys,time,os
os.environ['ANIMATION_PYTHON']=sys.executable
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    work=Path(td)
    for d in ('studio-ui','studio-host/bin','animation-production-control'):
        shutil.copytree(root/d,work/d)
    for d in ('制作总控','local-tools','剧情试镜'):(work/d).mkdir()
    for f in ('studio.py','production.py','video_adapter.py','cloud.py','cloud_jobs.py','spatial.py','routes.py','editing.py'):shutil.copy(root/'local-tools'/f,work/'local-tools')
    cfg=json.loads((root/'制作总控/project.json').read_text(encoding='utf-8'))
    cfg.update(novel='none',script='fixture.txt',master='fixture.jpg')
    (work/'制作总控/project.json').write_text(json.dumps(cfg),encoding='utf-8')
    (work/'fixture.txt').write_text('test')
    for name in ('fixture.jpg','剧情试镜/P12-test-A.png','剧情试镜/P12-test-B.png'):
        shutil.copy(root/'剧情试镜/P12-A.png',work/name)
    for name in (cfg['shots'],cfg['dialogue']):shutil.copy(root/name,work)
    def invoke(**a):
        return json.loads(subprocess.check_output([sys.executable,'-B','local-tools/studio.py'],cwd=work,input=json.dumps(a).encode()))['data']
    shutil.copy(root/'制作总控/资产拆解.json',work/'制作总控')
    invoke(op='init')
    invoke(op='designplan',subject='LAB',name='隔离样本',kind='场景',required=['概念图'],rev=0,note='隔离验证')
    (work/'test.blend').write_bytes(b'placeholder for UI test only')
    model=invoke(op='designadd',subject='LAB',type='blockout',family='LAB-MODEL',path='test.blend',name='空间草模')['id']
    img=next((work/'剧情试镜').glob('*.png'))
    image=invoke(op='designadd',subject='LAB',type='output',family='LAB-IMAGE',role='灰模',deps=[model],name='大门',path=str(img),shots=['P01-01'])['id']
    invoke(op='setroute',scope='shot',key='P01-01',route='C',rev=0,note='隔离验证')
    keys=['TEST-P12@v02','TEST-P12@v01']
    assert invoke(op='stage')['stage']==5
    cs=(root/'studio-host/Studio.cs').read_text(encoding='utf8')
    cs=cs.replace('ReadLayout();FormClosing+=(o,e)=>FinishLayout();','')
    cs=cs.replace('if(test){ShowInTaskbar=false;','if(true){ShowInTaskbar=false;').replace('Local\\\\AnimationStudio-','Local\\\\AnimationStudioFacadeTest-').replace('var dataDir=test?', 'var dataDir=true?')
    (work/'studio-host/Studio.cs').write_text(cs,encoding='utf8')


    for f in ('build.ps1','host.config','Layout.cs'):shutil.copy(root/'studio-host'/f,work/'studio-host')
    subprocess.run(['pwsh','-NoProfile','-File','studio-host/build.ps1'],cwd=work,check=True)
    with (work/'studio-ui/app.js').open('a',encoding='utf8') as f:
        f.write("""
let once=false,cardTest=false;
let automation=setInterval(()=>{
 if(view==='overview'&&!cardTest){
 cardTest=true;
 const click=n=>document.querySelector('[data-do="visit:'+n+'"]').click();
 click(4);
 if(view!=='visual'||!temporary()||visiting!==4)return;
 tab('overview');click(6);
 if(view!=='worlds'||!temporary()||visiting!==6)return;
 tab('overview');click(5);
 if(view==='breakdown'&&!temporary()&&D.phase.stage===5)act('subject:PILOT')
 }
 if(view==='viewer'&&!once&&document.querySelector('.screen img')?.naturalWidth){
 once=true;document.querySelector('[data-do="pin"]').click();
 const im=document.querySelector('.screen img'),b=im.getBoundingClientRect();
 im.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:b.x+b.width/2,clientY:b.y+b.height/2}));
 $('pinText').value='隔离项目中心标记';
 $('modal').querySelector('form').requestSubmit()
 }
 if(view==='compare'){
 clearInterval(automation);
 setTimeout(()=>{
 document.querySelector('.primary[data-do^="review:"]').click();
 $('decision').value='局部修改';$('decision').onchange();$('note').value='仅供隔离测试';
 $('modal').querySelector('form').requestSubmit();
 },500);
 }
},150);
setTimeout(()=>post('window',{cmd:'exit'}),27000);
""")
    def wait_view(view,stage,temp=False):
        for _ in range(60):
            if (work/'制作总控/selection.json').exists():
                sel=invoke(op='selection')
                if (sel.get('view'),sel.get('stage'),sel.get('temporary'))==(view,stage,temp):return
            time.sleep(.08)
        raise AssertionError(view)
    with subprocess.Popen([work/'Studio3.exe'],cwd=work,creationflags=subprocess.CREATE_NO_WINDOW) as app:
        wait_view('breakdown',5)
        before=invoke(op='stage')
        invoke(op='focus',view='overview')
        for _ in range(35):
            if invoke(op='selection').get('subject')=='PILOT':break
            time.sleep(.12)
        else:raise AssertionError('stage cards')
        assert invoke(op='stage')==before
        print('PASS clickable stage cards 04, 06, 05 without progress change')
        invoke(op='focus',view='modeling',subject='LAB',ids=[model])
        wait_view('modeling',5,True)
        assert invoke(op='selection')['current']==model
        invoke(op='focus',view='routes',shot='P01-01')
        wait_view('routes',5,True)
        route=invoke(op='selection')
        assert route['route']=='C' and route['shot']=='P01-01', route
        invoke(op='focus',view='modeling',ids=[image])
        wait_view('modeling',5,True)
        assert invoke(op='selection')['current']==image and invoke(op='selection')['subject']=='LAB'
        assert invoke(op='stage')==before
        print('PASS V4 model, route and image navigation, selection and unchanged stage')
        task=invoke(op='plan',stage=2,name='主任务')[0]
        invoke(op='task',num=task['num'],rev=task['rev'],state='制作中')
        wait_view('writing',2)
        invoke(op='focus',view='samples')
        wait_view('samples',2,True)
        invoke(op='focus',view='workspace')
        wait_view('writing',2)
        invoke(op='setstage',stage=5,rev=invoke(op='stage')['rev'],note='隔离测试')
        wait_view('breakdown',5)
        invoke(op='focus',view='breakdown',subject='ROBOT')
        for _ in range(35):
            if invoke(op='selection').get('subject')=='ROBOT':break
            time.sleep(.12)
        else:raise AssertionError('subject focus')
        invoke(op='focus',view='board',ids=keys+['G02@v01'])
        wait_view('board',5,True)
        assert invoke(op='selection')['ids']==keys+['G02@v01']
        invoke(op='focus',view='workspace')
        wait_view('breakdown',5)
        assert invoke(op='selection')['subject']=='ROBOT'
        invoke(op='focus',view='viewer',ids=[keys[0]])
        for _ in range(35):
            pins=invoke(op='pins',id=keys[0])
            if pins:break
            time.sleep(.12)
        assert len(pins)==1 and abs(pins[0]['x']-.5)<.01 and abs(pins[0]['y']-.5)<.01,pins
        print('PASS subject -> board -> restore -> center pin')
        t=invoke(op='focus',view='compare',ids=keys)
        wait_view('compare',5)
        assert app.wait(timeout=34)==0
    print('PASS live stage 05 -> 02 -> temporary samples -> workspace 02 -> 05')
    sel=invoke(op='selection')
    assert sel['ids']==keys and sel['compareA']==keys[0] and sel['compareB']==sel['current']==keys[1],sel
    assert invoke(op='show',id=keys[1])['state']=='局部修改'
    assert invoke(op='show',id=keys[0])['state']=='待审核'
    assert json.loads((work/'制作总控/focus-ack.json').read_text())['token']==t['token']
    print('PASS focus -> ordered A/B -> Chinese director review of B only -> selection readback')
