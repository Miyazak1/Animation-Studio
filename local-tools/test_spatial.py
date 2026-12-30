"""Isolated V4 approval and lineage tests. --real exercises Studio → Blender → Studio."""
import sys,tempfile,shutil,subprocess,os,hashlib,json
from pathlib import Path
import studio as s

def run(op,**kw):return s.run(dict(op=op,**kw))
def deny(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('request should have failed')
def vote(k,d='正式通过'):
    r=run('show',id=k)
    run('review',id=k,seq=r['seq'],rev=r['rev'],source='导演·对话',confirm=k,note='隔离测试',decision=d)
def item(family,t,role,path,parents=()):
    return run('designadd',subject='STATION',family=family,name=family,type=t,role=role,path=path,deps=list(parents),shots=['P01-01'])['id']

def test(real):
    import blender_bridge
    from PIL import Image
    source=s.ROOT
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory).resolve()
        s.ROOT=root;s.BASE=root/'制作总控';s.DB=s.BASE/'studio.sqlite3';s.BASE.mkdir()
        s.cfg=dict(s.cfg,shots='shots.csv',script='story.txt',novel='',master='x.png',dialogue='')
        (root/'shots.csv').write_text('镜号\nP01-01\n',encoding='utf-8')
        (root/'dims.txt').write_text('2m')
        Image.new('RGB',(192,128),'grey').save(root/'ref.png')
        if real:
            env=dict(os.environ,TEMP=directory,TMP=directory,BLENDER_USER_RESOURCES=str(root/'resources'))
            subprocess.run([str(blender_bridge._binary()),'-b','--factory-startup','--disable-autoexec','--offline-mode',
               '--python-exit-code','1','--python',str(source/'local-tools/test_blender_bridge.py'),'--','fixture'],
               cwd=root,env=env,check=True,timeout=60)
        else:(root/'trusted.blend').write_bytes(b'fake')
        run('init')
        state=run('stage')
        run('designplan',subject='STATION',kind='场景',name='轨道站',required=['概念图','尺度'],optional=['三视图'],rev=0,note='test')
        a=item('LOOK','reference','概念图','ref.png')
        b=item('SIZE','reference','尺度','dims.txt')
        vote(a,'方向通过');vote(b)
        chk=lambda:run('modelcheck',type='layout',subject='STATION',deps=[a,b])
        assert not chk()['ready']
        create=lambda:item('MODULE','layout','设计灰模','trusted.blend',[a,b])
        deny(create);vote(a);assert chk()['ready']
        deny(lambda:run('designplan',subject='STATION',kind='场景',name='轨道站',required=['已审设计灰模'],rev=1,note='test'))
        pack=run('designpack',subject='STATION',type='layout',brief='两米为尺度',deps=[a,b],shots=['P01-01'])
        manifest=json.loads((root/pack['folder']/'manifest.json').read_text('utf8'))
        assert manifest['deps']==[a,b] and len(manifest['files'])==2
        assert not run('modelcheck',type='production',subject='STATION',deps=[a,b])['ready']
        model=create()
        deny(lambda:vote(model))
        if real:
            meta=run('blendinspect',id=model)
            assert meta['scenes'][0]['name']=='场景 01'
            deny(lambda:vote(model))
            req=dict(id=model,scene='场景 01',width=192,height=128,samples=1,mode='ortho',object='Cube',shot='P01-01')
            deny(lambda:run('blendrender',**req,purpose='正式'))
            fr=run('blendrender',**req)
            assert len(fr['outputs'])==4 and len(set(fr['outputs']))==4
            thumb=fr['outputs'][0]
            assert not (root/'do-not-write.png').exists()
            assert s.digest(root/'trusted.blend')==run('show',id=model)['sha']
        else:
            from unittest.mock import patch
            with patch('blender_bridge.run',return_value=dict(blender='test',scenes=[dict(name='A')])):
                run('blendinspect',id=model)
            thumb=item('ORTHO','output','模型回图','ref.png',[model])
        deny(lambda:vote(thumb))
        vote(model);vote(thumb)
        ref2=item('MULTI','reference','三视图',run('show',id=thumb)['origin'],[thumb])
        vote(ref2)
        assert set(run('trace',id=ref2)['upstream'])=={thumb,model,a,b}
        assert ref2 in run('trace',id=a)['downstream']
        assert not run('modeling',subject='STATION')['subjects'][0]['missing']
        deny(lambda:run('focus',view='viewer',ids=[model]))
        run('focus',view='modeling',ids=[model],subject='STATION')
        assert run('desktop')['v4']['nodes'][model]['preview']
        assert run('ready',ids=[ref2])['ready']
        if real:
            # A complete local lane in the temporary project, with an actual two-frame render.
            import production
            mesh=item('MASTER','production','生产模型','trusted.blend',[a,b,model])
            run('blendinspect',id=mesh)
            args=dict(id=mesh,shot='P01-01',mode='render',scene='场景 01',width=192,height=128,samples=1)
            prev=run('blendrender',**args,purpose='样片')['outputs'][0]
            vote(mesh);vote(prev)
            run('setroute',scope='scene',key='STATION',route='B',rev=0,note='test')
            run('bindscene',scene='STATION',shot='P01-01',rev=run('routing')['rev'],note='test')
            sample=item('EXAMPLE','sample','机位试验',run('show',id=prev)['origin'],[prev])
            run('routesample',scope='scene',key='STATION',id=sample,rev=run('routing')['rev'],note='test')
            vote(sample)
            assert run('routing',shot='P01-01')['issues']==[]
            deny(lambda:run('blendrender',**args,purpose='正式'))
            gates=[]
            for family in production.needed(17):
                gate=run('add',family=family,path='ref.png',deps=gates[-1:])['id']
                vote(gate);gates.append(gate)
            fx=run('blendrender',**args,purpose='正式',start=1,end=2,deps=gates)
            assert len(fx['outputs'])==2
            vote(fx['outputs'][0])
            assert run('ready',ids=fx['outputs'][:1])['ready']
            run('setroute',scope='shot',key='P01-01',route='C',rev=run('routing')['rev'],note='test')
            assert not run('ready',ids=fx['outputs'][:1])['ready']
            deny(lambda:vote(fx['outputs'][1]))
            print('PASS approved B route → two real frames → C overlay blocks stale render')
        newer=item('LOOK','reference','概念图','ref.png')
        assert run('ready',ids=[ref2])['ready']
        vote(newer)
        assert all(run('show',id=k)['state']=='需复核' for k in [model,thumb,ref2])
        assert not run('ready',ids=[ref2])['ready']
        deny(lambda:vote(ref2))
        assert run('verify')['missing_or_changed']==[]
        assert run('stage')==state
        print('PASS reference adoption, review gates, model -> output -> reference, revision impact, real Blender:',real)
if __name__=='__main__':test('--real' in sys.argv)
