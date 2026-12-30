"""Use an isolated project with synthetic material. No writes to the live project."""
import tempfile, sqlite3
from pathlib import Path
import studio as s
def go(op,**kw):return s.run(dict(op=op,**kw))
def no(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('action was unexpectedly allowed')
def show(k):return go('show',id=k)
def new(f,*deps):
    return go('add',family=f,name=f,path='fixture.txt',deps=list(deps),shots=['P01-01'])['id']
def vote(k,decision="正式通过",**kw):
    row=show(k)
    a=dict(id=k,rev=row['rev'],seq=row['seq'],source='导演·桌面',note='测试导演决定',decision=decision,confirm=k)
    a.update(kw)
    return go('review',**a)
with tempfile.TemporaryDirectory(dir=s.ROOT/'local-tools') as folder:
    s.ROOT=Path(folder)
    s.BASE=s.ROOT/'制作总控'
    s.BASE.mkdir()
    s.DB=s.BASE/'studio.sqlite3'
    s.cfg['shots']='shots.csv'
    (s.ROOT/'shots.csv').write_text('镜号\nP01-01\n',encoding='utf8')
    (s.ROOT/'fixture.txt').write_text('fixture')
    con=sqlite3.connect(s.DB);con.executescript(s.schema);con.close()
    assert go('migrate')['version']==5
    a=new('CHAR')
    stale=show(a)
    go('precheck',id=a,rev=1,note='技术检查通过')
    assert not go('status')['current']
    no(lambda:vote(a,source='AI'))
    no(lambda:vote(a,rev=1))
    no(lambda:vote(a,seq=stale['seq']))
    no(lambda:vote(a,confirm=''))
    vote(a,'方向通过')
    assert not go('ready',ids=[a])['ready']
    b=new('COST',a)
    no(lambda:vote(b))
    vote(a,source='导演·对话')
    vote(b)
    child=new('SHOT',b);vote(child)
    assert go('ready',ids=[child])['ready']
    alt=new('CHAR')
    for decision in s.choices[1:]:
        vote(alt,decision)
        assert go('ready',ids=[a,child])['ready']
    assert len(show(a)['downstream'])==2
    vote(alt)
    assert go('status')['current']==[alt]
    assert show(b)['state']==show(child)['state']=='需复核'
    assert show(a)['state']=='已替代'
    no(lambda:vote(child))
    no(lambda:go('link',id=a,rev=show(a)['rev'],shots=['P99-09']))
    no(lambda:vote(new('G08')))
    go('plan',name='测试正式分镜',stage=10,formal=True)
    no(lambda:go('task',num=1,rev=1,state='制作中'))
    go('plan',name='探索',stage=4)
    go('task',num=2,rev=1,state='制作中')
    go('task',num=2,rev=2,state='已暂停')
    assert go('tasks')[1]['state']=='已暂停'
    (s.ROOT/show(alt)['path']).write_text('modified')
    no(lambda:vote(alt))
    assert go('verify')['missing_or_changed']==[alt]
    saved=sqlite3.connect(go('backup'))
    assert saved.execute("select count(*) from events").fetchone()[0]==go('status')['seq']
    saved.close()
    print("OK: precheck, human source, stale writes, direction, current version, all 8 decisions, direct/indirect impact, task gates, pause, file integrity, backup")
