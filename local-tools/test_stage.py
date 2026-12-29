"""Isolated V3.1 stage selection, optional resources and approval separation."""
from pathlib import Path
import tempfile,shutil
import studio as s

def run(op,**a):return s.run(dict(op=op,**a))
with tempfile.TemporaryDirectory(dir=s.ROOT/'local-tools') as tmp:
    src=s.ROOT
    s.ROOT=Path(tmp)
    s.BASE=s.ROOT/'制作总控'
    s.BASE.mkdir()
    s.DB=s.BASE/'studio.sqlite3'
    s.cfg.update(currentStage=1,novel='novel.txt')
    (s.ROOT/'novel.txt').write_text('story')
    run('init')
    d=run('desktop')
    assert d['phase']['home']=='writing' and not d['shots'] and not d['lines']
    assert d['reading']=={'novel':0}
    before=run('status')
    for view in ['samples','wall','production','cuts','workspace']:
        run('focus',view=view)
        assert run('status')==before
    task=run('plan',stage=5,name='试做')[0]
    run('task',num=task['num'],state='制作中',rev=task['rev'],primary=False)
    assert run('stage')['stage']==1
    shutil.copy(src/s.cfg['shots'],s.ROOT)
    homes='writing writing shots visual breakdown worlds design space keyframes wall animatic samples acting prompts samples sequence production rework finishing cuts sound delivery'.split()
    for number,home in enumerate(homes,1):
        result=run('setstage',stage=number,rev=run('stage')['rev'],note='test')
        assert result['home']==home and run('desktop')['phase']==result
    try:run('setstage',stage=5,rev=0,note='stale')
    except ValueError:pass
    else:raise AssertionError('stale write')
    for key in ('counts','current','gates'):assert before[key]==run('status')[key]
    print('PASS 22 stages, no shots, temporary tools, parallel task, stale write, unchanged human decisions')
