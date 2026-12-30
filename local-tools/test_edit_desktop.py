"""V4.1 live WebView2 test. Run in a normal Windows desktop session, never in a sandbox.

The temporary app, profile, project, images and test-only UI probes are isolated.
Use --screenshots DIR to retain PNG captures of the fixture outside the temp directory.
Use --reopen for a completed offline edit, delivery on startup, and a second cold launch.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]

# Pause the copied window at deterministic checkpoints while Python exercises the
# real local CLI. No test code writes selection.json or fabricates an A/B receipt.
PROBE = r'''
 if(op=="probe41"){
   q=Convert.ToInt32(a["q"]);
   var step=(string)a["step"];
   if(step=="scenario"){
     var scenario=File.Exists("restart.flag")?"restart":File.Exists("offline.flag")?"offline":"live";
     view.PostWebMessageAsJson(json.Serialize(new{q=a["q"],result=new{ok=true,data=scenario}}));
     return;
   }
   if(!new[]{"saved","locked","browse","dialog","held","compare","home","multi","released","failed"}.Contains(step))
     throw new Exception("Unknown test step");
   if((step=="locked"||step=="compare"||step=="multi")&&File.Exists("capture.flag")){
     await Task.Delay(150);
     using(var stream=File.Create(step+".png"))
       await view.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,stream);
   }
   File.WriteAllText(step+".json",json.Serialize(a),new UTF8Encoding(false));
   for(int i=0;i<350&&!File.Exists(step+".go");i++)await Task.Delay(50);
   if(!IsDisposed)view.PostWebMessageAsJson(json.Serialize(new{q=a["q"],result=new{ok=true,data=true}}));
   return;
 }
'''

DRIVER = r'''
;(async()=>{
 const find=s=>document.querySelector(s), pause=n=>new Promise(done=>setTimeout(done,n));
 const expect=(condition,msg)=>{if(!condition)throw Error(msg)};
 const wait=async(fn,msg)=>{
   for(let i=0;i<180;i++){if(fn())return;await pause(100)}
   throw Error(msg);
 };
 const probe=(step,message='')=>ask('probe41',{step,message,view,active,compare,
   bar:$('status')?.innerText||'',toast:$('toast')?.innerText||'',errors:errorLog.slice()});
 const saved=()=>find('#saved[data-state="saved"]');
 const locked=()=>find('#status [data-do="editlocate"][data-state="locked"]');
 const loaded=()=>find('.screen img')?.naturalWidth>0;
 async function liveEdit(){
   await wait(()=>view==='viewer'&&active==='ART@v01'&&loaded()&&saved(),
              'Viewer did not load');
   find('.strip [data-do="open:ART@v01"]').click();
   await wait(()=>active==='ART@v01'&&loaded()&&saved()&&find('#status [data-do="editlock"]'),
              'Selection was not confirmed');
   await probe('saved');
   find('#status [data-do="editlock"]').click();
   await wait(()=>locked()||$('modal').open,'No lock or confirmation appeared');
   if($('modal').open){
     const confirm=find('#modal button.primary');
     expect(document.querySelectorAll('#modal .target41').length===1&&
            find('#modal .target41 small')?.textContent==='ART@v01'&&
            confirm?.textContent==='确认锁定','Unexpected lock confirmation');
     confirm.click();
   }
   await wait(()=>locked()&&saved(),'Lock not displayed');
   await probe('locked');
   find('.strip [data-do="open:OTHER@v01"]').click();
   await wait(()=>active==='OTHER@v01'&&loaded()&&locked()&&saved(),'Browsing lost the lock');
   expect(locked().textContent.includes('ART@v01'),'Wrong locked target');
   await probe('browse');
   await wait(()=>find('#status [data-do="editlocate"][data-state="working"]')&&saved(),
              'Working state not displayed');
   find('.controls [data-do="review:OTHER@v01"]').click();
   expect($('modal').open&&$('note'),'Review dialog did not open');
   $('note').value='未提交意见';
   await probe('dialog');
   await pause(1900); // let the real db watcher notice the completed revision
   expect(view==='viewer'&&active==='OTHER@v01'&&$('modal').open&&$('note').value==='未提交意见',
          'Automatic comparison interrupted an open review');
   await probe('held');
   find('#modal [data-do="cancel"]').click();
 }
 async function verifyComparison(){
   await wait(()=>view==='compare'&&compare==='ART@v01'&&active==='ART@v02'&&
     !D.edit?.last?.pending&&saved()&&find('#status [data-do="editlast"]')&&
     find('.controls [data-do="review:ART@v02"]'),'The new A/B was not displayed and acknowledged');
   const photos=Array.from(document.querySelectorAll('.screen img'));
   expect(photos.length===2&&photos.every(p=>p.complete&&p.naturalWidth>0)&&
          photos[0].src===src(get(compare))&&photos[1].src===src(get(active)),'Incorrect A/B images');
   await probe('compare');
 }
 async function verifyRestart(){
   await wait(()=>window.ready&&D?.edit?.last?.delivered,'Restart did not load the delivered result');
   await pause(1900);
   expect(view===D.phase.home&&!D.edit.last.pending,'A delivered edit took over the next session');
   await probe('home');
   await act('open:OTHER@v01');
   await wait(()=>view==='viewer'&&active==='OTHER@v01'&&loaded()&&saved(),'Other image did not load');
   for(const k of ['OTHER@v01','ART@v02']){
     find('.strip [data-do="mark:'+k+'"]').click();
   }
   await wait(()=>marks.length===2&&saved(),'Multi-selection not recorded');
   find('#status [data-do="editlock"]').click();
   await wait(()=>$('modal').open&&find('#modal .edits41'),'No main-image chooser');
   const rows=Array.from(document.querySelectorAll('#modal .target41'));
   const row=k=>rows.find(el=>el.querySelector('small').textContent===k);
   const main=row('ART@v02').querySelector('input[type="radio"]');
   expect(rows.length===2&&!main.checked,'Expected the current image to be the initial target');
   main.click();
   const ref=row('OTHER@v01').querySelector('input[type="checkbox"]');
   if(!ref.checked)ref.click();
   find('#modal button.primary').click();
   await wait(()=>!$('modal').open&&locked()&&saved(),'Chosen lock not shown');
   expect(locked().textContent.includes('ART@v02'),'Multi-selection locked the wrong image');
   await probe('multi');
   find('#status [data-do="editunlock"]').click();
   await wait(()=>!locked()&&saved()&&find('#status [data-do="editlock"]'),'Unlock not reflected');
   await probe('released');
 }
 try{
   const scenario=await probe('scenario');
   if(scenario==='restart')await verifyRestart();
   else{
     if(scenario==='live')await liveEdit();
     await verifyComparison();
   }
 }catch(e){await probe('failed',String(e))}
 post('window',{cmd:'exit'});
})();
'''


def copy_app(work, width):
    for folder in ('studio-ui', 'animation-production-control', 'studio-host/bin'):
        shutil.copytree(ROOT / folder, work / folder)
    (work / 'local-tools').mkdir()
    for source in (ROOT / 'local-tools').glob('*.py'):
        if not source.name.startswith('test_'):
            shutil.copy2(source, work / 'local-tools')
    for name in ('build.ps1', 'host.config', 'Layout.cs'):
        shutil.copy2(ROOT / 'studio-host' / name, work / 'studio-host')
    icon = Path('制作总控/V3视觉提案/Animation-Studio.ico')
    if not (work / 'studio-ui/Animation-Studio.ico').exists():
        (work / icon.parent).mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / icon, work / icon)
    host = (ROOT / 'studio-host/Studio.cs').read_text(encoding='utf-8-sig')
    hook = 'var op=(string)a["op"];'
    for old, new in (
        ('ReadLayout();FormClosing+=(o,e)=>FinishLayout();', ''),
        (r'Local\\AnimationStudio-', r'Local\\TestEdit-' + uuid.uuid4().hex),
        ('if(test){ShowInTaskbar=false;Opacity=0;Size=new Size(1520,895);}',
         'ShowInTaskbar=false;Opacity=0;Size=new Size(' + str(width) + ',895);'),
        ('var dataDir=test?', 'var dataDir=true?'),
        (hook, hook + PROBE),
    ):
        if host.count(old) != 1:
            raise RuntimeError('Check isolated host setup: ' + old)
        host = host.replace(old, new)
    (work / 'studio-host/Studio.cs').write_text(host, encoding='utf8')
    with (work / 'studio-ui/app.js').open('a', encoding='utf8') as js:
        js.write(DRIVER)
    subprocess.run(['pwsh', '-NoProfile', '-File', 'studio-host/build.ps1'], cwd=work, check=True)


def fixture(work):
    base = work / '制作总控'
    base.mkdir()
    cfg = dict(id='fixture41', currentStage=5, title='轨道站', edition='测试稿', fps='24',
               aspect='2:1', shots='shots.csv', dialogue='dialogue.csv', novel='novel.txt',
               script='script.txt', master='reference.png', gates=['节点'+str(i) for i in range(1, 9)])
    (base / 'project.json').write_text(json.dumps(cfg), encoding='utf8')
    (work / 'shots.csv').write_text('镜号,页题\nP01-01,信号\n', encoding='utf8')
    for file, x, color in [('before', 610, '#d99056'), ('other', 140, '#7e86b5'), ('after', 610, '#648c9f')]:
        image = Image.new('RGB', (1000, 500), '#151d2b')
        draw = ImageDraw.Draw(image)
        for i in range(300):
            draw.point((i*83 % 1000, i*i*31 % 500), '#ecebe9')
        draw.ellipse((x-220, -85, x+220, 355), fill=color)
        draw.polygon([(0, 420), (260, 360), (750, 411), (1000, 312), (1000, 500), (0, 500)], '#273447')
        image.save(work / (file + '.png'))


def exercise(work, args):
    def call(op, **params):
        p = subprocess.run([sys.executable, '-B', 'local-tools/studio.py'], cwd=work,
                           input=json.dumps(dict(op=op, **params)).encode(), stdout=subprocess.PIPE,
                           creationflags=subprocess.CREATE_NO_WINDOW, timeout=12)
        result = json.loads(p.stdout)
        if p.returncode or not result['ok']:
            raise AssertionError((op, result))
        return result['data']

    fixture(work)
    copy_app(work, args.width)
    call('init')
    for family, name, image in [('ART', '舷窗外的星球', 'before'), ('OTHER', '返回轨道站', 'other')]:
        call('add', family=family, name=name, path=image+'.png', shots=['P01-01'])
    source = call('show', id='ART@v01')
    stage = call('stage')
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
        (work / 'capture.flag').touch()
    env = dict(os.environ, ANIMATION_PYTHON=sys.executable, TEMP=str(work), TMP=str(work))
    def launch():
        return subprocess.Popen([work / 'Studio3.exe'], cwd=work, env=env,
                                creationflags=subprocess.CREATE_NO_WINDOW)

    def checkpoint(name):
        until = time.monotonic() + 25
        while time.monotonic() < until:
            for key in ('failed', name):
                try:
                    event = json.loads((work / (key+'.json')).read_text(encoding='utf8'))
                except (FileNotFoundError, json.JSONDecodeError):
                    continue
                assert key == name and not event['errors'], event
                if args.screenshots and key in ('locked', 'compare', 'multi'):
                    shutil.copyfile(work / (key+'.png'), args.screenshots / ('V41-'+key+'.png'))
                return event
            if proc.poll() is not None:
                raise AssertionError(('Desktop exited before '+name, proc.returncode))
            time.sleep(.1)
        raise AssertionError(('UI timeout: '+name, call('selection')))

    def resume(step):
        (work / (step+'.go')).touch()

    def live_edit():
        call('focus', view='viewer', ids=['ART@v01'])
        checkpoint('saved')
        sel = call('selection')
        assert sel['current'] == source['id'] and sel['fresh'] and sel['requestId'] and sel['explicitCurrent'], sel
        resume('saved')
        checkpoint('locked')
        lock = call('editstatus')['lock']
        assert lock['id'] == source['id'] and lock['status'] == 'locked', lock
        resume('locked')
        checkpoint('browse')
        sel = call('selection')
        assert sel['current'] == 'OTHER@v01' and sel['edit']['lock']['token'] == lock['token'], sel
        call('editstart', token=lock['token'], note='只调整星球的颜色')
        assert call('editstatus')['lock']['status'] == 'working'
        resume('browse')
        print('PASS saved selection, locked source, browsing another image and working indicator')
        checkpoint('dialog')
        result = call('editfinish', token=lock['token'], path='after.png')
        assert (result['id'], result['compareA'], result['compareB']) == ('ART@v02', 'ART@v01', 'ART@v02')
        resume('dialog')
        checkpoint('held')
        assert call('editstatus')['last']['pending']
        resume('held')
        return lock, result

    if args.reopen:
        (work / 'offline.flag').touch()
        lock = call('editlock', id=source['id'], rev=int(source['rev']), refs=['OTHER@v01'])['lock']
        call('editstart', token=lock['token'], note='离线修改测试')
        result = call('editfinish', token=lock['token'], path='after.png')
        assert result['pending'] and call('editstatus')['last']['pending']
        assert not call('selection')['live']
    proc = launch()
    try:
        if not args.reopen:
            lock, result = live_edit()
        checkpoint('compare')
        sel = call('selection')
        assert (sel['view'], sel['compareA'], sel['compareB'], sel['current']) == (
            'compare', source['id'], result['id'], result['id']), sel
        edit = call('editstatus')
        assert not edit['lock'] and not edit['last']['pending'] and edit['last']['token'] == lock['token']
        resume('compare')
        assert proc.wait(timeout=12) == 0
        print('PASS A/B rendered in order, B targeted, acknowledgement delivered')
        if args.reopen:
            assert not call('selection')['live']
            (work / 'restart.flag').touch()
            proc = launch()
            checkpoint('home')
            home = call('selection')
            assert home['fresh'] and home['view'] == stage['home'] and home['window'] != sel['window'], home
            assert not (work / '制作总控/focus.json').exists()
            resume('home')
            checkpoint('multi')
            multi = call('selection')
            chosen = multi['edit']['lock']
            assert multi['current'] == 'OTHER@v01' and chosen['id'] == 'ART@v02', multi
            assert chosen['refs'] == ['OTHER@v01'] and chosen['status'] == 'locked', chosen
            resume('multi')
            checkpoint('released')
            state = call('editstatus')
            assert not state['lock'] and state['last']['delivered'] == edit['last']['delivered']
            resume('released')
            assert proc.wait(timeout=12) == 0
            print('PASS offline completion, one-time startup delivery, explicit multi-select target and unlock')
        else:
            print('PASS review draft preserved until dismissed')
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)
    current = call('show', id=source['id'])
    assert all(current[k] == source[k] for k in ('state', 'rev', 'sha', 'active'))
    assert call('show', id='OTHER@v01')['state'] == '待审核'
    assert call('show', id='ART@v02')['state'] == '待审核'
    assert call('stage') == stage and not call('selection')['live']
    print('PASS unchanged source, review decisions, stage and stale selection after closing')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screenshots', type=Path)
    parser.add_argument('--reopen', action='store_true')
    parser.add_argument('--width', type=int, choices=[530, 662, 1110, 1520], default=1520)
    with tempfile.TemporaryDirectory(prefix='studio-edit41-', ignore_cleanup_errors=True) as folder:
        exercise(Path(folder), parser.parse_args())
