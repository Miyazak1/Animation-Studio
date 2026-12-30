"""V4 routing integration in an isolated temporary project, with no network or Blender."""
import hashlib,shutil
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import studio as s


def request(op, **kwargs):
    return s.run(dict(op=op, **kwargs))


class RoutingTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        root = Path(sandbox.name).resolve()
        base = root / '制作总控'
        base.mkdir()
        cfg = dict(s.cfg, shots='shots.csv', script='script.txt', master='art.png',
                   novel='novel.txt', dialogue='lines.csv')
        patched = patch.multiple(s, ROOT=root, BASE=base, DB=base/'studio.sqlite3', cfg=cfg)
        patched.start()
        self.addCleanup(patched.stop)
        Image.new('RGB', (32, 16)).save(root/'art.png')
        path = root/'shots.csv'
        path.write_text('镜号\nP01-01\nP01-02\nP02-01\nP02-02\n', encoding='utf8')
        rows = [dict(kind='场景', family='NORTH', name='北部', shots=['P01-01', 'P01-02']),
                dict(kind='场景', family='SOUTH', name='南部', shots=['P02-01', 'P01-02']),
                dict(kind='道具', family='BAG', name='背包', shots=['P02-01'])]
        data = dict(rows=rows, sha=hashlib.sha256(path.read_bytes()).hexdigest())
        (base/'资产拆解.json').write_text(json.dumps(data), encoding='utf8')
        request('init')
        self.assertEqual(request('routing')['rev'], 0)

    def change(self, op='setroute', **args):
        args.setdefault('rev', request('routing')['rev'])
        return request(op, note='隔离测试', **args)

    def status(self, shot='P01-01'):
        return request('routing', shot=shot)

    def approve(self, key, decision='正式通过'):
        r = request('show', id=key)
        return request('review', id=key, rev=r['rev'], seq=r['seq'], decision=decision,
                       confirm=key, note='仅测试库', source='导演·对话')

    def sample(self, dep, layers=''):
        return request('designadd', subject='NORTH', family='ROUTE-DEMO', name='测试样片',
                       type='sample', role='参考', path='art.png', shots=['P01-01'],
                       layers=layers, deps=[dep])['id']

    def test_inheritance(self):
        before = self.status()
        self.assertEqual((before['route'], before['issues']), ('', []))
        self.assertIn('external', request('routes'))
        self.change(scope='project', route='A')
        with self.assertRaises(ValueError):
            self.change(scope='project', route='B', rev=0)
        with self.assertRaises(ValueError):
            self.change(scope='scene', key='BAG', route='C')
        with self.assertRaises(ValueError):
            self.change(scope='shot', key='P02-01', route='Z')
        self.assertEqual(self.status('P02-01')['source'], 'project')
        self.change(scope='scene', key='NORTH', route='B')
        self.assertEqual(self.status()['source'], 'scene')
        self.assertIn('多个场景', str(self.status('P01-02')['issues']))
        self.change('bindscene', shot='P01-02', scene='NORTH')
        self.assertEqual(self.status('P01-02')['route'], 'B')
        self.change(scope='shot', key='P01-02', route='C')
        stamp = self.status('P01-02')['stamp']
        self.change(scope='project', route='AI')
        self.assertEqual(self.status('P01-02')['stamp'], stamp)
        self.change(scope='shot', key='P01-02', route='')
        self.assertEqual(self.status('P01-02')['route'], 'B')
        self.change('bindscene', shot='P01-02', scene='')
        self.assertEqual(self.status('P01-02')['source'], 'project')
        self.change(scope='scene', key='NORTH', route='')
        self.assertEqual(self.status()['route'], 'AI')
        self.assertEqual(len(request('routing')['history']), 8)
        self.assertEqual(request('desktop')['v4']['routes']['project']['route'], 'AI')
        self.assertEqual(request('stage')['rev'], 0)

    def test_approval_and_version(self):
        self.change(scope='project', route='AI')
        self.assertTrue(self.status()['issues'])
        # Samples may be tested while the route has no approved exemplar.
        request('packet', shot='P01-01', intent='测试', motion='固定', zh='参考')
        ref = request('add', family='SOURCE', path='art.png', name='独立原图')['id']
        self.approve(ref)
        key = self.sample(ref)
        self.change('routesample', scope='project', id=key)
        self.approve(key, '方向通过')
        self.assertTrue(self.status()['issues'])
        self.approve(key)
        self.assertEqual(self.status()['issues'], [])
        old_stamp = self.status()['stamp']
        replacement = request('add', family='SOURCE', path='art.png', name='新版')['id']
        self.approve(replacement)
        self.assertEqual(self.status()['sampleState'], '需复核')
        self.assertTrue(self.status()['issues'])
        self.change(scope='project', route='A')
        self.assertFalse(self.status()['sample'])
        with self.assertRaises(ValueError):
            self.change('routesample', scope='project', id=key)
        self.change(scope='project', route='AI')
        self.assertNotEqual(self.status()['stamp'], old_stamp)
        new = self.sample(replacement)
        self.change('routesample', scope='project', id=new)
        self.approve(new)
        self.assertFalse(self.status()['issues'])
        (s.ROOT / request('show', id=new)['path']).write_bytes(b'corrupt fixture')
        self.assertIn('原件异常', str(self.status()['issues']))

    def test_local_and_hybrid(self):
        ref = request('add', family='SOURCE', path='art.png', name='来源')['id']
        self.approve(ref)
        self.change(scope='scene', key='NORTH', route='B')
        key = self.sample(ref)
        self.change('routesample', scope='scene', key='NORTH', id=key)
        self.approve(key)
        self.assertIn('生产模型', str(self.status()['issues']))
        self.change(scope='shot', key='P01-01', route='C')
        self.change(scope='shot', key='P02-02', route='C')
        key = self.sample(ref)
        with self.assertRaises(ValueError):
            self.change('routesample', scope='shot', key='P02-02', id=key)
        self.change('routesample', scope='shot', key='P01-01', id=key)
        self.approve(key)
        self.assertIn('各层', str(self.status()['issues']))
        layered = self.sample(ref, '三维底图 + 手绘角色 + 合成')
        self.change('routesample', scope='shot', key='P01-01', id=layered)
        self.approve(layered)
        self.assertIn('生产模型', str(self.status()['issues']))

    def test_packet_dependencies_and_replaced_route(self):
        import production
        request('designplan', subject='NORTH', required=['概念图'], rev=0, note='独立测试')
        def add(f, t, role, deps=(), path='art.png'):
            return request('designadd', family=f, name='测试', type=t, deps=list(deps), role=role,
                           subject='NORTH',path=path,shots=['P01-01'])['id']
        (s.ROOT/'model.blend').write_bytes(b'test')
        ref=add('LOOK','reference','概念图')
        self.approve(ref)
        model=add('LAYOUT','layout','设计灰模',[ref],'model.blend')
        with patch('blender_bridge.run',return_value=dict(blender='test',scenes=[dict(name='A')])):
            request('blendinspect',id=model)
        cover=add('COVER','output','机位',[model])
        self.approve(model)
        self.approve(cover)
        self.change(scope='shot',key='P01-01',route='A')
        args=dict(shot='P01-01',intent='测试',motion='静止',zh='构图',refs=[dict(id=cover,role='机位')])
        sample=request('packet',**args)
        job=request('handoff',packet=sample)
        movie=s.ROOT/'movie.mp4'
        shutil.copyfile(Path(__file__).resolve().parents[1]/'studio-ui/smoke.mp4',movie)
        take=request('take',job=job['job'],path='movie.mp4')['asset']
        self.assertIn(take,request('trace',id=model)['downstream'])
        self.assertIn(sample,request('trace',id=cover)['versions'][cover]['packets'])
        self.change('routesample',scope='shot',key='P01-01',id=take)
        self.approve(take)
        self.assertFalse(self.status()['issues'])
        deps=[]
        for gate in production.needed(17):
            k=request('add',family=gate,path='art.png',deps=deps[-1:])['id']
            self.approve(k)
            deps.append(k)
        with self.assertRaisesRegex(ValueError,'回图'):
            request('packet',**dict(args,refs=[dict(id=ref,role='参考')]),mode='正式',deps=deps)
        pack=request('packet',**args,mode='正式',deps=deps)
        job=request('handoff',packet=pack)
        self.change(scope='shot',key='P01-01',route='B')
        with self.assertRaisesRegex(ValueError,'路线'):
            request('handoff',packet=pack)
        old=request('take',job=job['job'],path='movie.mp4')['asset']
        with self.assertRaisesRegex(ValueError,'路线'):
            self.approve(old)

    def test_approved_models_and_layers(self):
        # Only the external Blender subprocess is stubbed. All dependencies,
        # image snapshots, review decisions and formal checks use real code.
        request('designplan', subject='NORTH', required=['概念图'], rev=0, note='测试最小清单')
        def add(family, kind, path, deps, role=''):
            return request('designadd', family=family, name='单元测试', type=kind, deps=deps,
                           subject='NORTH', role=role, path=path, shots=['P01-01'])['id']
        ref = add('DESIGN', 'reference', 'art.png', [], '概念图')
        self.approve(ref)
        (s.ROOT/'demo.blend').write_bytes(b'isolated test fixture')
        deps = [ref]
        status = dict(blender='test', scenes=['P01-01'], missing=[], external=[])
        for level in ('layout', 'production'):
            model = add(level.upper(), level, 'demo.blend', deps)
            with patch('blender_bridge.run', return_value=status):
                request('blendinspect', id=model)
            add('IMAGE-' + level.upper(), 'output', 'art.png', [model], '正面')
            self.approve(model)
            deps.append(model)
        self.change(scope='project', route='B')
        local = self.sample(model)
        self.change('routesample', scope='project', id=local)
        self.approve(local)
        self.assertFalse(self.status()['issues'])
        self.change(scope='project', route='C')
        incomplete = self.sample(model)
        self.change('routesample', scope='project', id=incomplete)
        self.approve(incomplete)
        self.assertIn('各层', str(self.status()['issues']))
        hybrid = self.sample(model, '环境渲染，AI 角色，遮罩合成')
        self.change('routesample', scope='project', id=hybrid)
        self.approve(hybrid)
        self.assertFalse(self.status()['issues'])
        self.approve(add('DESIGN', 'reference', 'art.png', [], '概念图'))
        self.assertIn('需复核', str(self.status()['issues']))


if __name__ == '__main__':
    unittest.main()
