"""V4 shot routing. Changes are append-only and approvals stay in studio.review."""
from pathlib import Path

import production


labels = {'A': '灰模辅助 AI', 'B': '本机渲染', 'C': '混合制作', 'AI': '纯 AI'}
ops = {'routing', 'setroute', 'bindscene', 'routesample'}


def migrate(s):
    # Keep the existing video schema/version intact. rev is the action's event sequence.
    s.c.execute('''create table if not exists route_log(
        rev integer primary key references events(seq), op text not null,
        scope text not null, key text not null, route text not null,
        scene text not null, sample text references versions(id),
        note text not null, at text not null)''')


class Routing:
    def __init__(self, s, verify=True):
        self.s = s
        self.verify = verify
        self.history = [dict(row) for row in s.c.execute('select * from route_log order by rev desc')]
        self.rev = self.history[0]['rev'] if self.history else 0
        self.latest, self.bindings, self.quality = {}, {}, {}
        for row in self.history:
            row['sample'] = row['sample'] or ''
            if row['op'] == 'bindscene':
                self.bindings.setdefault(row['key'], row)
            else:
                self.latest.setdefault((row['scope'], row['key']), row)
        data = production.breakdown(s)
        self.stale = data['stale']
        self.scenes = {r['family']: r['name'] for r in data['rows'] if r['kind'] == '场景'}
        self.scenes.update(s.c.execute("select subject,name from design_plans where kind='场景'"))
        self.candidates = {shot: [] for shot in s.shots}
        for r in data['rows']:
            if r['kind'] == '场景':
                for shot in r['shots']:
                    if r['family'] not in self.candidates[shot]:
                        self.candidates[shot].append(r['family'])
        self.has_scene_routes = any(level == 'scene' and row['route']
                                    for (level, _), row in self.latest.items())

    def target(self, a):
        scope, key = a.get('scope'), a.get('key', '')
        self.s.require(scope in ('project', 'scene', 'shot'), '请指定 project、scene 或 shot')
        if scope == 'project':
            self.s.require(key == '', '全片路线不需要 key')
        elif scope == 'shot':
            self.s.require(key in self.candidates, '未知镜号')
        else:
            # A retired scene can still have its old override removed.
            clearing = a['op'] == 'setroute' and a.get('route') == '' and (scope, key) in self.latest
            self.s.require(key in self.scenes or clearing, '场景不在当前清单中，请先复核资产拆解')
        return scope, key

    def mapping(self, shot):
        explicit = self.bindings.get(shot, {}).get('scene', '')
        choices = self.candidates[shot]
        if explicit:
            return explicit, 'explicit'
        return (choices[0], 'breakdown') if len(choices) == 1 else ('', '')

    def validate_sample(self, scope, key, sample):
        import spatial
        s = self.s
        r = s.one(sample)
        node = spatial.node(s, sample)
        is_take = r['kind'] == '样片视频' and s.c.execute(
            'select 1 from takes where asset=?', (sample,)).fetchone()
        s.require((node and node['type'] == 'sample') or is_take, '请提交样片版本或已回库的样片视频')
        s.require(Path(r['path']).suffix.lower() in ('.png', '.jpeg', '.jpg', '.bmp', '.mp4', '.mov'),
                  '路线样片须为可审阅的图片或视频')
        shots = s.ids('select shot from links where id=?', sample)
        if scope == 'shot':
            s.require(key in shots, '样片未关联目标镜号')
        if scope == 'scene':
            s.require((node and node['subject'] == key) or
                      any(sh in self.candidates and self.mapping(sh)[0] == key for sh in shots),
                      '样片未关联目标场景或其镜号')
        return r, node

    def sample_status(self, row):
        import spatial
        if row['rev'] in self.quality:
            return self.quality[row['rev']]
        sample, route, s = row['sample'], row['route'], self.s
        if not sample:
            return '', ['待关联路线样片']
        problems = []
        state = s.one(sample)['state']
        try:
            _, node = self.validate_sample(row['scope'], row['key'], sample)
            if not s.c.execute("""select 1 from events where id=? and seq>?
                    and action='正式通过' and actor in ('导演·桌面','导演·对话')""",
                    (sample, row['rev'])).fetchone():
                problems.append('待导演正式通过路线样片 ' + sample)
            sources = s.ids('''with recursive upstream(id) as (
                select parent from deps where child=? union
                select d.parent from deps d join upstream u on u.id=d.child)
                select id from upstream''', sample)
            if self.verify:
                problems.extend(s.blockers([sample]))
            else:
                # UI refreshes may happen every few seconds. Do not rehash all
                # Blender projects and video masters unless a real check is run.
                for k in [sample] + sources:
                    r = s.one(k)
                    if not r['active'] or r['state'] != '正式通过':
                        problems.append(k + ' 未采用或需复核')
            if route == 'A' and not spatial.has_return(s, sources, row['key'] if row['scope']=='shot' else ''):
                problems.append('灰模辅助样片需引用设计灰模或生产模型回图')
            if route in ('B', 'C'):
                models = [k for k in sources if (spatial.node(s, k) or {}).get('type') == 'production']
                if not models:
                    problems.append('样片需绑定生产模型版本')
                for k in models:
                    problems.extend(spatial.issues(s, k, check=self.verify))
                layers = (node or {}).get('meta', {}).get('layers')
                if route == 'C' and not (isinstance(layers, str) and layers.strip()):
                    problems.append('混合样片需注明三维、生成与合成各层分工')
        except (OSError, ValueError) as exc:
            problems.append(str(exc))
        self.quality[row['rev']] = (state, list(dict.fromkeys(problems)))
        return self.quality[row['rev']]

    def resolve(self, scope, key):
        # Ignore changes above a selected override. Keep tombstones for removed
        # overrides so re-inheriting a route cannot resurrect a stale packet.
        shot, scene, via, candidates = '', '', '', []
        levels = [('project', '')]
        if scope == 'shot':
            shot = key
            scene, via = self.mapping(shot)
            candidates = self.candidates[shot]
        elif scope == 'scene':
            scene = key
        if scene:
            levels.append(('scene', scene))
        if shot:
            levels.append(('shot', shot))
        trail, source, source_key, sample, state, route, issues = [], '', '', '', '', '', []
        for level, target in reversed(levels):
            row = self.latest.get((level, target))
            if row:
                trail.append(str(row['rev']))
            if row and row['route']:
                source, source_key, route, sample = level, target, row['route'], row['sample']
                state, errors = self.sample_status(row)
                issues.extend(errors)
                break
        if shot and source != 'shot':
            if shot in self.bindings:
                trail.append('b' + str(self.bindings[shot]['rev']))
            if scene and scene not in self.scenes:
                issues.append('已指定场景不在有效清单中，请重新核实')
            elif self.stale and self.has_scene_routes:
                issues.append('资产拆解已过期，待核实场景路线')
            elif not scene and any(self.latest.get(('scene', k), {}).get('route') for k in candidates):
                issues.append('本镜涉及多个场景，请明确指定继承场景')
        return dict(scope=scope, key=key, shot=shot, scene=scene, sceneSource=via,
                    name=shot or self.scenes.get(scene, '全片'), candidates=candidates, route=route,
                    source=source, sourceKey=source_key, sample=sample, sampleState=state,
                    issues=issues, stamp='.'.join(trail), rev=self.rev)

    def summary(self):
        return dict(rev=self.rev, labels=labels, project=self.resolve('project', ''),
                    scenes=[self.resolve('scene', k) for k in self.scenes],
                    shots=[self.resolve('shot', sh) for sh in self.s.shots],
                    history=self.history)

    def change(self, a):
        s, op = self.s, a['op']
        s.require(type(a.get('rev')) is int and a['rev'] == self.rev, '路线记录已变化，请重新读取 routing.rev')
        note = a.get('note', '').strip()
        s.require(note, '请说明路线变更依据')
        scene, route, sample = '', '', None
        if op == 'bindscene':
            scope, key = 'shot', a['shot']
            s.require(key in self.candidates, '未知镜号')
            scene = a['scene']
            s.require(scene == '' or scene in self.scenes, '请指定有效场景，或用空字符串恢复自动匹配')
            s.require(scene != self.bindings.get(key, {}).get('scene', ''), '场景指定未变化')
            message = key + ' → ' + (scene or '自动匹配')
        else:
            scope, key = self.target(a)
            current = self.latest.get((scope, key), {}).get('route', '')
            if op == 'setroute':
                route = a['route']
                s.require(route in labels or route == '', '路线限 A、B、C、AI 或空字符串')
                s.require(route != current, '本级路线未变化')
                message = (key or '全片') + ' → ' + labels.get(route, '撤销指定')
            else:
                route, sample = current, a['id']
                s.require(route, '请先在此层级指定路线，继承时请在来源层级提交样片')
                r, _ = self.validate_sample(scope, key, sample)
                s.require(not r['active'] and r['state'] in ('待审核', '方向通过', '保留候选'),
                          '请先提交待审样片，再请导演审核本次范围')
                s.require(not s.c.execute('select 1 from route_log where sample=?', (sample,)).fetchone(),
                          '旧的路线样片不可重复绑定，请提交新版本')
                s.checkfile(r)
                message = (key or '全片') + ' · ' + labels[route] + ' · ' + sample
        s.event(sample, '总控', {'setroute':'制作路线', 'bindscene':'场景指定', 'routesample':'路线样片'}[op],
                message + ' · ' + note)
        seq = s.c.execute('select max(seq) from events').fetchone()[0]
        s.c.execute('insert into route_log values(?,?,?,?,?,?,?,?,?)',
                    (seq, op, scope, key, route, scene, sample, note, s.now()))
        return Routing(s).resolve(scope, key)


def desktop(s):
    return Routing(s, verify=False).summary()


def check(s, shot):
    s.require(shot in s.shots, '未知镜号')
    return Routing(s).resolve('shot', shot)


def run(s, a):
    if a['op'] == 'routing':
        if a.get('shot'):
            return check(s, a['shot'])
        view = Routing(s)
        return view.resolve(*view.target(a)) if 'scope' in a else view.summary()
    return Routing(s).change(a)
