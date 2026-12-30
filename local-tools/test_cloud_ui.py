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
    keys=['TEST-P12@v02','TEST-P12@v01']
    assert invoke(op='stage')['stage']==5
    cs=(root/'studio-host/Studio.cs').read_text(encoding='utf8')
    cs=cs.replace('ReadLayout();FormClosing+=(o,e)=>FinishLayout();','')
    cs=cs.replace('if(test){ShowInTaskbar=false;','if(true){ShowInTaskbar=false;').replace('Local\\\\AnimationStudio-','Local\\\\AnimationStudioFacadeTest-').replace('var dataDir=test?', 'var dataDir=true?')
    (work/'studio-host/Studio.cs').write_text(cs,encoding='utf8')


    for f in ('build.ps1','host.config','Layout.cs'):shutil.copy(root/'studio-host'/f,work/'studio-host')
    subprocess.run(['pwsh','-NoProfile','-File','studio-host/build.ps1'],cwd=work,check=True)
    with (work/'local-tools/cloud.py').open('a',encoding='utf8') as f:
        f.write("""
def configpath(s):return s.BASE/'fake.bin'
def request(c,method,url,body=None,dest=None):
    if dest:
        import shutil
        shutil.copy('studio-ui/smoke.mp4',dest);return
    if method=='POST':
        assert body['image'] and body['prompt']=='test'
        return {'data':{'task_id':'kt-123'}}
    return {'code':0,'data':{'task_status':'succeed','task_result':{'videos':[{'url':'https://test.invalid/mock'}]}}}
""")
    with (work/'studio-ui/app.js').open('a',encoding='utf8') as f:
        f.write("""
(async()=>{
 const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));
 async function until(fn){for(let i=0;i<120;i++){if(fn())return;await sleep(100)}throw Error('timeout '+String(fn))}
 const submit=()=> $('modal').querySelector('form').requestSubmit();
 try{
 await until(()=>window.ready);tab('settings');await until(()=>$('apiKey'));
 $('apiKey').value='MOCK_TEST';$('limit').value='1.25';await videoAct('providerSave');
 await videoAct('providerTest');tab('generate');await until(()=>$('cloudShot'));
 editor();$('intent').value='test';$('motion').value='still';$('promptText').value='test';
 $('addRef').click();document.querySelector('.refLine select').value='G02@v01';submit();
 await until(()=>!$('modal').open&&$('cloudPlan'));showQuote();$('estimate').value='0.5';submit();
 await until(()=>$('modal').querySelector('[type=checkbox]'));$('modal').querySelector('[type=checkbox]').checked=true;submit();
 await until(()=>!$('modal').open&&D.video.cloud.length&&$('cloudRows'));
 await videoAct('pollVideo',D.video.cloud[0].job);
 await until(()=>D.video.cloud[0].asset&&$('cloudRows'));
 const id=D.video.cloud[0].asset;openAsset(id);
 await until(()=>videos()[0]?.readyState>=2);seek(.25);await sleep(250);
 await act('note');$('note').value='模拟返工';submit();
 await until(()=>D.video.notes.length);tab('generate');await until(()=>$('cloudRows'));
 editor(D.video.cloud[0].options.packet);$('changes').value='调整动作';$('promptText').value='test2';submit();
 await until(()=>D.video.packets.length===2);
 post('selection',{test:'pass',errors:errorLog})
 }catch(e){post('selection',{test:'failed',reason:e.message,warn:$('warn')?.innerText,errors:errorLog})}
 await sleep(400);post('window',{cmd:'exit'})
})();
""")
    subprocess.run([work/'Studio3.exe'],cwd=work,timeout=26,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    data=invoke(op='production')
    print(len(data['packets']),len(data['takes']),len(data['notes']),invoke(op='selection').get('reason'))
    assert len(data['packets'])==2 and len(data['notes'])==1 and len(data['takes'])==1,invoke(op='selection')
    print('PASS desktop mock settings -> plan -> paid confirmation -> download -> viewer -> annotation -> revised packet')
