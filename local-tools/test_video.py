"""Local-only integration exercise with generated test pattern and separate project."""
from pathlib import Path
import tempfile,sys,sqlite3,shutil,subprocess
import studio as s
def run(op,**kwargs):return s.run(dict(op=op,**kwargs))
def deny(op,**args):
    try:run(op,**args)
    except ValueError:return
    raise AssertionError(op)
with tempfile.TemporaryDirectory(dir=s.ROOT/'local-tools') as tmp:
    src=s.ROOT
    s.ROOT=Path(tmp);s.BASE=s.ROOT/'制作总控';s.BASE.mkdir()
    s.DB=s.BASE/'studio.sqlite3'
    shutil.copy(src/s.cfg['shots'],s.ROOT)
    (s.ROOT/'剧情试镜').mkdir()
    (s.ROOT/'fixture.txt').write_text('fixture')
    s.cfg['script']='fixture.txt'
    s.cfg['master']='mock.jpg'
    shutil.copy(src/'剧情试镜/P12-A.png',s.ROOT/'mock.jpg')
    run('init')
    assert run('status')['shots']==3
    obj=dict(shot='P12-01',intent='测试',motion='静止',zh='示例',refs=[dict(id='G02@v01',role='造型')])
    k=run('packet',**obj)
    k2=run('packet',**obj,changes='测试第二个版本')
    assert k!=k2
    deny('packet',**obj,mode='正式')
    deny('handoff',packet=k,route='cloud')
    deny('handoff',packet=k,route='local')
    j=run('handoff',packet=k)
    assert (s.ROOT/j['folder']/'manifest.json').exists()
    assert len(list((s.ROOT/j['folder']/'references').iterdir()))==1
    clip=s.ROOT/j['folder']/'results/test.mp4'
    subprocess.run([sys.argv[1],'-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=25:duration=1','-c:v','libx264',str(clip)],check=True)
    take=run('take',job=j['job'],path=str(clip));key=take['asset']
    assert take['frames']==take['fps']==25 and take['duration']==1
    deny('take',job=j['job'],path=str(clip))
    run('annotation',id=key,sec=.32,note='第八帧')
    run('annotation',id=key,sec=.32,end=.72,note='片段返工')
    assert run('production')['notes'][0]['end_sec']==.72
    deny('annotation',id=key,sec=.4,end=.2,note='反向区间')
    deny('annotation',id=key,sec=2,note='越界')
    run('cut',shot='P12-01',parts=[{'id':key,'in':.32,'out':.88}])
    assert len(run('production')['cuts'])==1
    assert not run('status')['current']
    run('plan',name='视频正式制作',stage=17,formal=True)
    assert 'S03' in str(run('tasks'))
    deny('task',num=1,rev=1,state='制作中')
    print('PASS offline sample, prompts, external package, take, source 25 vs timeline 24, notes, cuts, approval barrier, disabled routes')
