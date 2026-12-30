"""Isolated V4.1 state, recovery and image lineage tests, without a live desktop."""
import json
import os
import sqlite3
from contextlib import closing
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import studio as s


def run(op,**kw):
    return s.run(dict(op=op,**kw))


class Edits(unittest.TestCase):
    def setUp(self):
        sandbox=tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        root=Path(sandbox.name).resolve()
        base=root/'制作总控'
        base.mkdir()
        cfg=dict(s.cfg,id='fixture-41',shots='test.csv',script='script.txt',novel='',master='a.png',dialogue='')
        m=patch.multiple(s,ROOT=root,BASE=base,DB=base/'studio.sqlite3',cfg=cfg)
        m.start()
        self.addCleanup(m.stop)
        for i,name in enumerate(('a','b','c','d','e')):
            Image.new('RGB',(180,90),(12,45,i*50)).save(root/(name+'.png'))
        (root/'test.csv').write_text('镜号\nP01-01\nP02-01\n',encoding='utf8')
        run('init')
        self.phase=run('stage')
        self.a=run('add',family='LOOK',path='a.png',name='甲',grade='A',kind='试镜',shots=['P01-01'])['id']
        self.b=run('add',family='LOOK',path='b.png',name='乙',grade='A',kind='试镜',shots=['P02-01'])['id']
        self.c=run('add',family='PROP',path='c.png',name='道具',kind='试镜')['id']
        self.sel=base/'selection.json'

    def select(self,k,**kw):
        sel=dict(project=s.cfg['id'],pid=os.getpid(),current=k,ids=[],requestId='s1',
                 explicitCurrent=True,revision=run('show',id=k)['rev'],view='viewer')
        sel.update(kw)
        self.sel.write_text(json.dumps(sel),encoding='utf8')

    def hold(self,**kw):
        req=dict(id=self.a,rev=int(run('show',id=self.a)['rev']))
        req.update(kw)
        return run('editlock',**req)['lock']['token']

    def start(self,token):
        return run('editstart',token=token,note='只改光向')

    def finish(self,token,path='d.png'):
        return run('editfinish',token=token,path=path)

    def approve(self,k):
        row=run('show',id=k)
        run('review',id=k,confirm=k,source='导演·对话',rev=row['rev'],seq=row['seq'],note='模拟',decision='正式通过')

    def test_lock_browse_result_and_ack(self):
        self.approve(self.a)
        before=run('show',id=self.a)
        self.select(self.a,ids=[self.a,self.c])
        token=self.hold(refs=[self.c])
        self.select(self.b,requestId='s2')
        state=run('selection')
        self.assertTrue(state['fresh'])
        self.assertEqual(state['current'],self.b)
        self.assertEqual(state['edit']['lock']['id'],self.a)
        self.assertEqual(state['edit']['lock']['refs'],[self.c])
        with self.assertRaises(ValueError):self.hold(id=self.b)
        with self.assertRaises(ValueError):self.finish(token)
        run('pin',id=self.a,rev=before['rev'],x=.3,y=.45,note='只改这里')
        work=self.start(token)
        with self.assertRaises(ValueError):run('editunlock',token=token,status='locked')
        self.assertEqual(work['pins'][0]['note'],'只改这里')
        self.assertEqual([i['id'] for i in work['images']],[self.a,self.c])
        self.assertEqual(run('desktop')['edit']['lock']['status'],'working')
        with self.assertRaises(ValueError):self.start(token)
        with self.assertRaises(ValueError):self.finish(token,'a.png')
        with self.assertRaises(ValueError):self.finish(token,'c.png')
        (s.ROOT/'bogus.png').write_text('invalid')
        with self.assertRaises((OSError,ValueError)):self.finish(token,'bogus.png')
        result=self.finish(token)
        self.assertEqual(result,self.finish(token))
        with self.assertRaises(ValueError):self.finish(token,'e.png')
        version=result['id']
        self.assertEqual((result['compareA'],result['compareB']),(self.a,version))
        self.assertEqual(version,'LOOK@v03')
        old=run('show',id=self.a)
        for key in ('state','rev','active','sha','path'):
            self.assertEqual(old[key],before[key])
        new=run('show',id=version)
        self.assertEqual((new['shots'],new['grade'],new['active'],new['state']),('P01-01','A','0','待审核'))
        self.assertIn(self.c,new['context'])
        self.assertEqual(run('stage'),self.phase)
        self.assertIsNone(run('editstatus')['lock'])
        self.assertTrue(run('desktop')['edit']['last']['pending'])
        ack=dict(token=token,id=self.a,result=version)
        with self.assertRaises(ValueError):run('editack',**ack)
        self.select(version,view='compare',compareA=self.a,compareB=version)
        self.assertFalse(run('editack',**ack)['last']['pending'])
        self.assertFalse(run('editack',**ack)['last']['pending'])
        self.assertFalse(run('desktop')['edit']['last']['pending'])
        self.assertEqual(run('verify')['missing_or_changed'],[])

    def test_old_task_and_concurrent_changes(self):
        t=self.hold()
        self.start(t)
        run('editunlock',token=t)
        other=self.hold(id=self.b)
        with self.assertRaises(ValueError):self.finish(t)
        with self.assertRaises(ValueError):run('editunlock',token=t)
        self.assertEqual(run('editstatus')['lock']['token'],other)
        self.start(other)
        run('precheck',id=self.b,rev=1,note='测试变更')
        with self.assertRaises(ValueError):self.finish(other)
        self.assertEqual(run('desktop')['edit']['lock']['stale'],[self.b])
        run('editunlock',token=other)
        lock=self.hold(refs=[self.c])
        self.start(lock)
        (s.ROOT/run('show',id=self.c)['path']).write_bytes(b'corrupt')
        with self.assertRaises(ValueError):self.finish(lock)
        self.assertEqual(run('editstatus')['lock']['status'],'working')

    def test_auto_from_desktop_requires_live_explicit_selection(self):
        self.assertFalse(run('selection')['fresh'])
        def auto():
            return run('editstart',id=self.a,rev=1,requestId='s1',note='调整')
        for kwargs in [dict(requestId='old'),dict(explicitCurrent=False),dict(pid=0),
                       dict(project='other'),dict(revision='88')]:
            self.select(self.a,**kwargs)
            with self.assertRaises(ValueError):auto()
        self.select(self.a)
        old=time.time()-400
        os.utime(self.sel,(old,old))
        with self.assertRaises(ValueError):auto()
        self.select(self.b)
        with self.assertRaises(ValueError):auto()
        self.select(self.a)
        work=auto()
        self.sel.unlink()
        self.assertEqual(run('selection')['edit']['lock']['token'],work['token'])
        self.assertTrue(self.finish(work['token'])['pending'])

    def test_model_returns_and_design_versions(self):
        run('designplan',subject='ENV',name='轨道站',kind='场景',required=['概念图'],rev=0,note='测试')
        (s.ROOT/'test.blend').write_bytes(b'not opened')
        def register(t,role,filename,parents):
            return run('designadd',name=role,family='ENV-'+t.upper(),subject='ENV',type=t,role=role,
                       shots=['P01-01'],path=filename,deps=parents)['id']
        concept=register('reference','概念图','a.png',[self.c])
        model=register('blockout','空间草模','test.blend',[])
        returned=register('output','机位','b.png',[model])
        for key in [model,'G02@v01']:
            with self.assertRaises(ValueError):self.hold(id=key)
        t=self.hold(id=concept)
        self.start(t)
        ref=self.finish(t)['id']
        info=run('trace',id=ref)['versions'][ref]
        self.assertEqual(info['info']['type'],'reference')
        self.assertEqual(info['inputs'],[self.c])
        with self.assertRaises(ValueError):self.hold(id=returned)
        self.select(ref,view='compare',compareA=concept,compareB=ref)
        run('editack',token=t,id=concept,result=ref)
        t=self.hold(id=returned)
        self.start(t)
        paint=self.finish(t,'e.png')['id']
        chain=run('trace',id=paint)
        self.assertEqual(set(chain['upstream']),{model,returned})
        self.assertEqual(chain['versions'][paint]['info']['type'],'composite')

    def test_upgrade_from_v4(self):
        with closing(sqlite3.connect(s.DB)) as db, db:
            db.execute('drop table image_edits')
            db.execute('pragma user_version=4')
        self.assertIsNone(run('desktop')['edit']['lock'])
        self.assertEqual(run('show',id=self.a)['name'],'甲')
        self.assertEqual(run('stage'),self.phase)
        self.assertEqual(run('migrate')['version'],5)


if __name__=='__main__':
    unittest.main()
