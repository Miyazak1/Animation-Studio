"""Temporary project. Fake transport only. No external API or real credentials."""
import tempfile,os,shutil,json
from pathlib import Path
import studio as s,cloud
def run(op,**a):return s.run(dict(op=op,**a))
def reject(op,**a):
    try:run(op,**a)
    except ValueError:return
    raise AssertionError('unexpected success: '+op)
root=s.ROOT
with tempfile.TemporaryDirectory(dir=root/'local-tools') as tmp:
    os.environ['LOCALAPPDATA']=tmp
    s.ROOT=Path(tmp);s.BASE=s.ROOT/'制作总控';s.BASE.mkdir();s.DB=s.BASE/'studio.sqlite3'
    shutil.copy(root/s.cfg['shots'],s.ROOT)
    s.cfg.update(script='sample.txt',master='mock.jpg')
    (s.ROOT/'sample.txt').write_text('test')
    shutil.copy(root/'剧情试镜/P12-A.png',s.ROOT/'mock.jpg')
    run('init')
    count=0
    def mock(c,method,url,body=None,dest=None):
        global count
        if dest:
            assert url=='https://media.example/test'
            shutil.copy(root/'studio-ui/smoke.mp4',dest);return
        if '?' in url:return {'code':0,'items':[]}
        if method=='POST':
            count+=1
            if c['provider']=='kling':
                assert url.endswith('/image2video') and not body['image'].startswith('data:') and body['duration']=='5'
                return {'data':{'task_id':'kt-123'}}
            if c['provider']=='ark':assert body['content'][1]['role']=='first_frame'
            else:assert body['images'][0]['role']=='首帧'
            return {'id':'rt-123'}
        if method=='DELETE':return {}
        if c['provider']=='kling':return {'data':{'task_status':'succeed','task_result':{'videos':[{'url':'https://media.example/test'}]}}}
        return dict(status='succeeded',content={'video_url':'https://media.example/test'},video_url='https://media.example/test')
    cloud.request=mock
    reject('saveprovider',base='http://bad.example',key='test',limit='2')
    confirm='同意上传并计费'
    for i,kind in enumerate(('kling','ark','custom')):
        cfg=dict(provider=kind,base='https://'+kind+'.example',quality='pro' if not i else '720p',key='FAKE_PRIVATE_TEST',limit='8',model='demo')
        if not i:cfg.update(auth='jwt',secret='FAKE_PRIVATE_SK')
        c=run('saveprovider',**cfg)
        assert c['configured'] and 'key' not in c and b'FAKE_PRIVATE' not in cloud.configpath(s).read_bytes()
        if not i:assert cloud.bearer(cloud.load(s)).count('.')==2
        run('testprovider')
        reject('saveprovider',base='https://different.example',limit='1')
        args=dict(shot='P12-01',segment=str(i+1),intent='demo',motion='still',zh='test',refs=[dict(id='G02@v01',role='首帧')])
        if not i:
            wrong=run('packet',**dict(args,refs=[dict(id='G02@v01',role='造型')]))
            reject('quote',packet=wrong,estimate='1')
        packet=run('packet',**args)
        reject('quote',packet=packet,estimate='9')
        quote=run('quote',packet=packet,estimate='1')
        reject('generate',token=quote['token'])
        run('saveprovider',**cfg)
        reject('generate',token=quote['token'],confirm=confirm)
        q=run('quote',packet=packet,estimate='2')
        t=run('generate',token=q['token'],confirm=confirm)
        reject('generate',token=q['token'],confirm=confirm)
        assert t['state']=='排队中',t
        result=run('pollvideo',job=t['job'])
        assert result['state']=='已回库',result
        assert run('pollvideo',job=t['job'])['asset']==result['asset']
        assert run('show',id=result['asset'])['state']=='待审核'
        run('annotation',id=result['asset'],sec=.2,end=.4,note='test')
        assert 'FAKE_PRIVATE' not in json.dumps(run('desktop'))
        print('PASS',kind, 'quote, revision, duplicate, download, review, annotation')
    assert count==3
    q=run('quote',packet=packet,estimate='1')
    def fail(*args,**kwargs):raise TimeoutError()
    cloud.request=fail
    t=run('generate',token=q['token'],confirm=confirm)
    assert t['state']=='提交待核实'
    run('reconcile',job=t['job'],remote='task-old',confirm='已核对')
    cloud.request=mock
    assert run('cancelvideo',job=t['job'],confirm='cancel')['state']=='取消待核实'
    assert not run('forgetprovider',confirm='forget')['configured']
    assert b'FAKE_PRIVATE' not in s.DB.read_bytes()
    print('PASS uncertain delivery, reconciliation, cancel request and encrypted storage')
