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
    fixture='--fixture' in sys.argv
    if fixture:
        (work/'Fake.cs').write_text('using System;using System.Windows.Forms;class Fake{[STAThread] static void Main(){var w=new Form{Width=720,Height=680,Opacity=0,ShowInTaskbar=true,Text="Studio fixture"};var t=new Timer{Interval=11000};t.Tick+=(s,e)=>w.Close();t.Start();Application.Run(w);}}')
        subprocess.run([os.environ['WINDIR']+'/Microsoft.NET/Framework64/v4.0.30319/csc.exe','/nologo','/target:winexe','/out:StudioFixture.exe','/r:System.Windows.Forms.dll','/r:System.Drawing.dll','Fake.cs'],cwd=work,check=True)
        target=subprocess.Popen([work/'StudioFixture.exe'],cwd=work)
        time.sleep(.6)
    cs=(root/'studio-host/Studio.cs').read_text(encoding='utf8')
    cs=cs.replace('ReadLayout();FormClosing+=(o,e)=>FinishLayout();','')
    cs=cs.replace('if(test){ShowInTaskbar=false;','if(true){ShowInTaskbar=false;').replace('Local\\\\AnimationStudio-','Local\\\\AnimationStudioFacadeTest-').replace('var dataDir=test?', 'var dataDir=true?')

    cs=cs.replace('if(op=="selection"){', 'if(op=="selection"){if(a.ContainsKey("probe")){a["studio"]=Bounds.ToString();var b=VisibleRect(probeHandle);a["peer"]=new int[]{b.L,b.T,b.R,b.B};a["show"]=CapturePlace(probeHandle).show;File.AppendAllText("probe.log",json.Serialize(a)+Environment.NewLine);return;}')
    cs=cs.replace(' public Studio(){',' IntPtr probeHandle; public Studio(){probeHandle=FindPartner();if(probeHandle==IntPtr.Zero)throw new Exception("Codex not found");')
    if fixture:cs=cs.replace('else MessageBox.Show(e.Message,"Animation Studio 4.1");','else File.AppendAllText("probe.log",e.ToString());')
    if fixture:cs=cs.replace('probeHandle=FindPartner();','probeHandle=FindPartner("workbuddy");')
    cs=cs.replace('Shown+=','FormClosing+=(o,e)=>{EndFull();EndPair();};Shown+=')
    (work/'studio-host/Studio.cs').write_text(cs,encoding='utf8')


    for f in ('build.ps1','host.config','Layout.cs'):shutil.copy(root/'studio-host'/f,work/'studio-host')
    if fixture:
        layout=work/'studio-host/Layout.cs'
        source=layout.read_text(encoding='utf8').replace('name=p.ProcessName;', 'name=p.ProcessName;if(pid!='+str(target.pid)+')return "";if(name=="StudioFixture")name="WorkBuddy";')
        layout.write_text(source,encoding='utf8')
    subprocess.run(['pwsh','-NoProfile','-File','studio-host/build.ps1'],cwd=work,check=True)
    order=invoke(op='focus',view='layout',layout='pair',agent='workbuddy' if fixture else 'codex',ratio=33)
    with (work/'studio-ui/app.js').open('a',encoding='utf8') as f:
        f.write("""
(async()=>{
 const wait=ms=>new Promise(ok=>setTimeout(ok,ms));
 while(!window.ready)await wait(100);
 const sample=async name=>{await wait(550);post('selection',{probe:name,paired,full,view,err:$('toast').textContent,errors:errorLog,agent:activeAgent})};
 post('selection',{probe:'start',paired,full,view});
 try{
 for(let n=0;!paired&&n<45;n++)await wait(100);await sample('pair');
 requestLayout('immersive');await sample('immersive');
 requestLayout('return');await sample('pair2');
 }finally{
 requestLayout('solo');await sample('solo');await wait(250);post('window',{cmd:'exit'})
 }
})();
""")
    subprocess.run([work/'Studio3.exe'],cwd=work,timeout=20,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    if fixture:target.wait(timeout=20)
    print((work/'probe.log').read_text(encoding='utf8'))
    ack=json.loads((work/'制作总控/focus-ack.json').read_text())
    assert ack['token']==order['token'] and ack['layout']=='pair' and not ack['error'],ack
    assert ack['agent']==('workbuddy' if fixture else 'codex')
    a,b,c,d,e=[json.loads(l) for l in (work/'probe.log').read_text(encoding='utf8').splitlines()]
    assert a['peer']==e['peer'] and a['show']==e['show'] and a['studio']==e['studio']
    assert b['paired'] and b['view']=='viewer' and c['full'] and d['paired'] and not d['full'] and not e['paired']
    assert b['studio']==d['studio'] and 'X='+str(b['peer'][2])+',' in b['studio']
    print('PASS pair, immersive, pair, restore')
