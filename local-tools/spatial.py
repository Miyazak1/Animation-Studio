"""Animation Studio V4 · exact-version reference, Blender and render relationships."""
import hashlib, json, os, re, shutil, subprocess, uuid
from pathlib import Path
import production as prod

ops={'modeling','designpack','designplan','designadd','designbind','modelcheck','trace','blendinspect','blendrender','openblend'}
models={'blockout':'空间草模','layout':'设计灰模','production':'生产模型'}
labels={**models,'reference':'设计参考','output':'模型回图','sample':'路线样片','composite':'合成候选'}
pictures={'.jpg','.jpeg','.bmp','.png'}
profiles={
    '场景':('概念图 空间平面 尺度','剖面 地标设计 光照 立面 材质'),
    '人物':('概念图 三视图 比例','头部 表情 标准姿态 材质'),
    '生物':('概念图 多视图 生物结构','形变 动作 接触关系 尺度 材质'),
    '服装':('概念图 三视图 穿戴结构','部件 配色 材质'),
    '道具':('概念图 三视图 尺度','操作状态 拆解 材质'),
    '其他':('概念图 结构','尺度 材质'),
}
def migrate(s):
    s.c.execute("""create table if not exists design_items(
        id text primary key references versions,subject text not null,type text not null,
        role text not null,meta text not null)""")
    s.c.execute('create index if not exists subject_items on design_items(subject)')
    s.c.execute("""create table if not exists design_plans(
        subject text primary key,name text,kind text,required text,optional text,rev integer)""")
    s.c.execute("""create table if not exists render_jobs(
        job text primary key,model text references versions,params text,outputs text,created text)""")

def node(s,k):
    r=s.c.execute("select subject,type,role,meta from design_items where id=?",(k,)).fetchone()
    return dict(dict(r),meta=json.loads(r['meta'])) if r else None

def subjects(s):
    out={}
    for r in prod.breakdown(s)['rows']:
        if r['kind'] not in profiles or r['kind']=='其他':continue
        a,b=profiles[r['kind']]
        out[r['family']]=dict(family=r['family'],name=r['name'],kind=r['kind'],required=a.split(),optional=b.split(),rev=0)
    for row in s.c.execute('select * from design_plans'):
        out[row['subject']]=dict(family=row['subject'],name=row['name'],kind=row['kind'],
            required=json.loads(row['required']),optional=json.loads(row['optional']),rev=row['rev'])
    for f, in s.c.execute('select distinct subject from design_items'):
        if f not in out:
            out[f]=dict(family=f,name=f+' · 待核对清单',kind='其他',required=['概念图','结构'],optional=[],rev=0,orphan=True)
    return out

def subject(s,f):
    sub=subjects(s).get(f)
    s.require(sub and not sub.get('orphan'),'资产未在当前拆解清单内，请核对清单或使用 designplan 定义资产')
    return sub

def modelcheck(s,f,level,keys,check=True,sub=None):
    s.require(level in models,'模型等级无效')
    sub=sub or subject(s,f)
    req=sub['required'][:] if level!='blockout' else []
    have=set();problems=[];has_layout=False
    if sub.get('orphan'):problems.append('请先复核资产清单')
    for k in keys:
        item=s.one(k);n=node(s,k)
        if n and n['subject']==f:
            if n['type']=='reference':have.add(n['role'])
            if n['type']=='layout':has_layout=True
        if not check and (not item['active'] or item['state']!='正式通过'):
            problems.append(k+' 尚未正式通过')
    if check:problems.extend(s.blockers(keys))
    missing=[r for r in req if r not in have]
    if level=='production' and not has_layout:missing.append('已审设计灰模')
    problems+=['待补 '+r for r in missing]
    return dict(subject=f,type=level,inputs=keys,missing=missing,issues=problems,ready=not problems)

def issues(s,k,n=None,sub=None,check=True,proof=False):
    n=n or node(s,k)
    if not n or n['type'] not in models:return []
    sub=sub or subjects(s).get(n['subject'])
    problems=modelcheck(s,n['subject'],n['type'],s.parents(k),check,sub)['issues']
    meta=n['meta']
    if not meta.get('scenes'):problems.append('待检查 Blender 工程')
    if meta.get('external') or meta.get('missing'):problems.append('请将外部资源打包后另存送审')
    previews=s.ids("""select i.id from design_items i join deps d on i.id=d.child join versions v on v.id=i.id
        where d.parent=? and i.type='output' and v.state not in ('完全否定','已退回','已替代','需复核')""",k)
    if not previews:problems.append('待提交模型回图供导演对照')
    elif check or proof:
        for p in previews:
            try:s.checkfile(s.one(p));break
            except (OSError,ValueError):continue
        else:problems.append('模型回图缺失或已改动')
    return problems

def graph(s):
    plans=subjects(s)
    nodes={}
    for sub in plans.values():sub.update(ids=[],missing=list(sub['required']))
    for r in s.c.execute("""select i.*,v.state,v.active from design_items i join versions v on v.id=i.id
                           order by v.rowid desc"""):
        k=r['id'];p=plans[r['subject']];p['ids'].append(k)
        n=dict(subject=r['subject'],type=r['type'],role=r['role'],meta=json.loads(r['meta']),
               inputs=s.parents(k),outputs=s.ids('select child from deps where parent=? order by rowid desc',k),preview='',issues=[])
        if n['type']=='reference' and r['active'] and r['state']=='正式通过' and r['role'] in p['missing']:
            p['missing'].remove(r['role'])
        nodes[k]=n
    for k,n in nodes.items():
        if n['type'] in models:
            n['issues']=issues(s,k,n,plans[n['subject']],False)
            images=[p for p in n['outputs'] if nodes.get(p,{}).get('type')=='output' and s.one(p)['state'] not in ('完全否定','已退回','已替代','需复核')]
            scene=n['meta'].get('defaultScene')
            n['preview']=next((p for p in images if scene and scene in s.ids('select shot from links where id=?',p)),next(iter(images),''))
    return dict(nodes=nodes,subjects=list(plans.values()),types=labels)

def trace(s,k):
    s.one(k)
    reverse="select child from deps where parent=?"
    ups=s.ids("""with recursive t(id) as (select parent from deps where child=? union
        select d.parent from deps d join t on d.child=t.id) select id from t""",k)
    downstream=s.affected(k)
    rows={}
    for key in [k]+ups+downstream:
        item=s.one(key)
        rows[key]=dict(id=key,name=item['name'],state=item['state'],path=item['path'],origin=item['origin'],
            info=node(s,key),inputs=s.parents(key),outputs=s.ids(reverse,key),
            shots=s.ids('select shot from links where id=? union select p.shot from refs r join packets p on p.id=r.packet where r.asset=?',key,key),
            packets=s.ids('select distinct packet from refs where asset=?',key))
    return dict(id=k,upstream=ups,downstream=downstream,versions=rows,issues=issues(s,k),
                affectedShots=sorted({j for v in [k]+downstream for j in rows[v]['shots']}))

def plan(s,a):
    f=a['subject'];prev=subjects(s).get(f,{})
    s.require(re.fullmatch(r'[A-Z0-9_-]{1,50}',f) and f not in s.gate_names,'需提供有效的资产编号')
    s.require(a.get('rev')==prev.get('rev',0) and a.get('note','').strip(),'清单已变化或缺少调整依据')
    kind=a.get('kind',prev.get('kind','其他'));name=a.get('name',prev.get('name','')).strip()
    req=a.get('required');opt=a.get('optional',[])
    s.require(name and kind in profiles and isinstance(req,list) and req and isinstance(opt,list)
              and '已审设计灰模' not in req+opt and len(req+opt)==len(set(req+opt)) and all(isinstance(x,str) and 0<len(x.strip())<=50 and x==x.strip() for x in req+opt),'请填写资产名及不重复的参考用途')
    s.c.execute('insert or replace into design_plans values(?,?,?,?,?,?)',(f,name,kind,prod.encode(req),prod.encode(opt),a['rev']+1))
    s.event(None,'总控','设计清单',prod.encode(dict(subject=f,required=req,optional=opt,note=a['note'])))
    if prev and prev.get('required')!=req:
        for k, in s.c.execute("select id from design_items where subject=? and type in ('layout','production')",(f,)).fetchall():
            if not modelcheck(s,f,node(s,k)['type'],s.parents(k),False)['missing']:continue
            for q in [k]+s.affected(k):
                if s.one(q)['state'] in ('正式通过','方向通过','待审核'):
                    s.c.execute("update versions set state='需复核',rev=rev+1 where id=?",(q,))
                    s.event(q,'系统','需复核','建模清单变化 '+f)
    return subject(s,f)

def register(s,a,existing=False,extra=None):
    f=a['subject'];t=a['type'];role=a.get('role','').strip() or models.get(t,'')
    sub=subject(s,f)
    s.require(t in labels and role and len(role)<=100,'请标明资产类型及参考用途')
    deps=list(dict.fromkeys(a.get('deps',[])))
    meta={'layers':a.get('layers',''),'planRev':sub['rev'],**(extra or {})}
    if existing:
        r=s.one(a['id']);k=r['id'];s.checkfile(r)
        s.require(not node(s,k) and r['family'] not in s.gate_names and not r['active'] and
                  r['state']=='待审核' and r['rev']==a.get('rev'),'仅可绑定尚未分类且待审核的当前版本')
        s.require(not s.affected(k),'已有下游，需另建版本以保护原关系')
        deps=list(dict.fromkeys(s.parents(k)+deps))
        path=r['path'];family=r['family']
    else:path=a['path'];family=a['family']
    suffix=Path(path).suffix.lower()
    s.require(family not in s.gate_names,'使用独立资产编号')
    for p in deps:
        s.require(s.one(p)['family']!=family,'同系列版本不能互为依赖')
        s.checkfile(s.one(p))
    if t in models:
        s.require(suffix=='.blend','模型请使用 .blend 文件')
        check=modelcheck(s,f,t,deps)
        s.require(check['ready'],'建模依据不完整。'+'；'.join(check['issues']))
    elif t=='reference':
        s.require(suffix in pictures or suffix in ('.md','.pdf','.csv','.txt','.json'),'参考图或结构资料格式无效')
        s.require(role in sub['required']+sub['optional'],'用途不在本资产清单中，请核对或先调整 designplan')
        if role in ('概念图','三视图','多视图'):s.require(suffix in pictures,'此用途需要可预览的图片')
    elif t=='output':
        sources=[p for p in deps if (node(s,p) or {}).get('type') in models]
        s.require(suffix in pictures and len(sources)==1 and node(s,sources[0])['subject']==f,'回图须关联同资产唯一来源工程的确切版本')
    else:
        s.require(suffix in pictures|{'.mp4','.mov'} and deps,'样片或合成候选需要图片、视频及确切来源')
    prev=s.c.execute("""select i.subject,i.type,i.role from design_items i join versions v on v.id=i.id
              where v.family=? limit 1""",(family,)).fetchone()
    if prev:s.require(tuple(prev)==(f,t,role),'同一系列须沿用资产、类型和用途，不同机位或用途请分组')
    if not prev and not existing:
        s.require(not s.c.execute('select 1 from versions where family=?',(family,)).fetchone(),
                  '系列已有未分类版本，请先绑定原版本或使用独立系列')
    if existing:
        for parent in deps:
            s.c.execute("insert or ignore into deps values(?,?)",(k,parent))
        s.c.execute('update versions set rev=rev+1 where id=?',(k,))
        s.event(k,'登记','设计关联',prod.encode(dict(subject=f,type=t,role=role,deps=deps)))
    else:
        k=s.add(dict(a,kind=labels[t],deps=deps),design=True)
    s.c.execute('insert into design_items values(?,?,?,?,?)',(k,f,t,role,prod.encode(meta)))
    return s.one(k)

def pack(s,a):
    sub=subject(s,a['subject'])
    level=a['type']
    keys=list(dict.fromkeys(a.get('deps',[])))
    check=modelcheck(s,sub['family'],level,keys)
    s.require(check['ready'] and keys,'请先核对已采用的建模依据。'+'；'.join(check['issues']))
    brief=a.get('brief','').strip()
    shots=list(dict.fromkeys(a.get('shots',[])))
    s.require(brief and set(shots)<=set(s.shots),'请填写建模说明并核实镜号')
    files=[]
    for k in keys:
        r=s.one(k);n=node(s,k)
        s.require(n and n['type'] in ('reference','layout','output','blockout'),'交接材料限设计资料、灰模和回图')
        files.append(dict(id=k,file=k+Path(r['path']).suffix.lower(),subject=n['subject'],type=n['type'],
                    role=n['role'],sha256=r['sha'],inputs=s.parents(k)))
    folder=s.BASE/'建模交接'/('MODEL-'+uuid.uuid4().hex[:12])
    s.require(folder.resolve().is_relative_to(s.BASE.resolve()),'建模交接目录无效')
    folder.mkdir(parents=True)
    for entry in files:
        dest=folder/entry['file']
        shutil.copyfile(s.resolve(s.one(entry['id'])['path']),dest)
        s.require(s.digest(dest)==entry['sha256'],'交接文件校验失败，请重新导出')
    prod.atomic(folder/'manifest.json',dict(schema=4,subject=sub,level=level,brief=brief,shots=shots,
                deps=keys,files=files,created=s.now()))
    (folder/'建模说明.md').write_text('# '+sub['name']+' · '+models[level]+'\n\n'+brief+'\n\n'+
                    '\n'.join('- '+x['role']+'  '+x['file'] for x in files),encoding='utf8')
    path=folder.relative_to(s.ROOT).as_posix()
    s.event(None,'总控','建模交接',prod.encode(dict(folder=path,deps=keys,subject=sub['family'])))
    return dict(folder=path,deps=keys,shots=shots)

def run(s,a):
    op=a['op']
    if op=='designpack':return pack(s,a)
    if op=='modeling':
        g=graph(s)
        if a.get('subject'):
            f=a['subject']
            g['subjects']=[p for p in g['subjects'] if p['family']==f]
            s.require(g['subjects'],'没有该资产')
            g['nodes']={k:v for k,v in g['nodes'].items() if v['subject']==f}
        return g
    if op=='trace':return trace(s,a['id'])
    if op=='designplan':return plan(s,a)
    if op in ('designadd','designbind'):return register(s,a,op=='designbind')
    if op=='modelcheck':return modelcheck(s,a['subject'],a['type'],a.get('deps',[]))
    return blender(s,a)

def has_return(s,ids,shot='',production=False):
    for key in ids:
        n=node(s,key)
        if not n or n['type']!='output':continue
        if shot and shot not in s.ids('select shot from links where id=?',key):continue
        allowed=('production',) if production else ('layout','production')
        if any((node(s,p) or {}).get('type') in allowed for p in s.parents(key)):return True
    return False

def formal_source(s,k):
    row=s.c.execute("""select p.shot,p.body from takes t join jobs j on t.job=j.id
                        join packets p on p.id=j.packet where t.asset=?""",(k,)).fetchone()
    if row:
        body=json.loads(row['body'])
        if body.get('mode')=='正式':return row['shot'],body
    meta=(node(s,k) or {}).get('meta',{})
    if meta.get('purpose')=='正式' and 'routing' in meta:return meta['shot'],meta
    return '',{}

def verify_source(s,k,adopting=False):
    shot,body=formal_source(s,k)
    if not shot:return []
    import routes
    if adopting and 'refs' in body:prod.check_job(s,body,shot)
    current=routes.Routing(s,verify=False).resolve('shot',shot)
    if current['stamp']!=body.get('routing',{}).get('stamp',''):return [k+' 制作路线或样片已改变，请按新方案提交']
    return current['issues']

def check_route(s,shot,bound,refs):
    """Formal AI packages retain the route decision and exact source material."""
    import routes
    current=routes.check(s,shot)
    s.require(current['stamp']==(bound or {}).get('stamp',''),'制作路线或样片已变，请重建方案')
    s.require(not current['issues'],'制作路线待审。'+'；'.join(current['issues']))
    route=current['route']
    s.require(route!='B','本镜为本机渲染路线，请通过 blendrender 制作')
    if route in ('A','C'):
        origins=set()
        for r in refs:
            origins.add(r['id'])
            origins.update(s.ids("""with recursive up(id) as (
                select parent from deps where child=? union select d.parent from deps d join up on d.child=up.id)
                select id from up""",r['id']))
        s.require(has_return(s,origins,shot,production=route=='C'),
                  '请引用已关联本镜的设计灰模或生产模型回图。混合镜头需要生产模型回图')

def render_scope(s,a,r,n):
    import routes
    shot=a.get('shot','')
    s.require(not shot or shot in s.shots,'镜号无效')
    s.require(a.get('purpose','试验') in ('正式','试验','样片'),'请指定试验、样片或正式')
    if a.get('purpose')!='正式':return []
    route=routes.check(s,shot)
    s.require(route['route'] in ('B','C') and not route['issues'],'正式本机渲染需 B/C 路线并经样片审核。'+'；'.join(route['issues']))
    s.require(n['type']=='production' and a.get('mode','render')=='render','正式渲染需使用生产模型和 render 模式')
    s.require(shot in s.ids('select shot from links where id=?',r['id']),'生产模型没有绑定此镜号')
    keys=list(dict.fromkeys(a.get('deps',[])+[route['sample'],r['id']]))
    missing=set(prod.needed(17))-{s.one(k)['family'] for k in keys}
    problems=s.blockers(keys)+issues(s,r['id'])
    s.require(not problems and not missing,'正式渲染待审。'+'；'.join(problems+sorted(missing)))
    return keys

def blender(s,a):
    import blender_bridge
    k=a['id'];r=s.one(k);n=node(s,k)
    s.require(n and n['type'] in models,'需要已登记的模型工程版本')
    s.checkfile(r)
    op=a['op'];file=s.resolve(r['path'])
    if op=='openblend':
        exe=blender_bridge._binary()
        folder=s.BASE/'Blender工作副本'/uuid.uuid4().hex[:12]
        s.require(folder.resolve().is_relative_to(s.BASE.resolve()),'工程工作目录无效')
        folder.mkdir(parents=True)
        target=folder/(k+'.blend')
        shutil.copyfile(file,target)
        s.require(s.digest(target)==r['sha'],'工作副本校验失败')
        subprocess.Popen([str(exe),'--offline-mode','--disable-autoexec',str(target)],cwd=folder,
                         stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return dict(path=target.relative_to(s.ROOT).as_posix())
    render=op=='blendrender'
    if render:
        s.require(n['meta'].get('scenes'),'请先检查工程 blendinspect')
        render_scope(s,a,r,n)
    # Release the reader before the subprocess. Recheck source and current route before registering.
    before=s.c.execute('select max(seq) from events').fetchone()[0]
    s.c.commit()
    result=blender_bridge.run(s.ROOT,file,a)
    s.c.execute('begin immediate')
    s.require(s.one(k)['rev']==r['rev'],'工程记录已变更，请重新读取版本')
    s.checkfile(r)
    if not render:
        meta=dict(n['meta'],**result)
        if meta!=n['meta']:
            s.c.execute('update design_items set meta=? where id=?',(prod.encode(meta),k))
            s.c.execute('update versions set rev=rev+1 where id=?',(k,))
            s.event(k,'工具','工程检查','Blender '+str(result['blender'])+' · '+str(len(result['scenes']))+' 个场景')
        return result
    if a.get('purpose')=='正式':
        s.require(before==s.c.execute('select max(seq) from events').fetchone()[0],
                  '渲染期间项目已更新，请重新核对依赖。输出未登记 '+result['directory'])
    deps=list(dict.fromkeys([k]+render_scope(s,a,r,n)))
    job='BR-'+uuid.uuid4().hex[:12]
    outputs=[]
    role={'render':'本机渲染','clay':'灰模','ortho':'正交'}[result['mode']]
    params={key:result.get(key) for key in ('scene','camera','mode','engine','samples','width','height','start','end')}
    params.update({key:a[key] for key in ('object','collection','shot','purpose') if key in a})
    if a.get('purpose')=='正式':
        import routes
        params['routing']={'stamp':routes.check(s,a['shot'])['stamp']}
    for j,file in enumerate(result['files']):
        label=Path(file).stem
        key=prod.encode([r['family'],result['scene'],params.get('camera'),result['mode'],a.get('shot'),a.get('purpose'),
                         a.get('object'),a.get('collection'),label])
        family='BR-'+hashlib.sha256(key.encode('utf8')).hexdigest()[:20].upper()
        shots=[a['shot']] if a.get('shot') else ([result['scene']] if result['scene'] in s.shots else [])
        val=dict(subject=n['subject'],type='output',role=role,name=r['name']+' · '+result['scene']+' · '+role+' '+label,
                 family=family,path=file,shots=shots,deps=deps,context=job+' · '+prod.encode(params))
        outputs.append(register(s,val,extra=dict(job=job,**params))['id'])
    s.c.execute('insert into render_jobs values(?,?,?,?,?)',(job,k,prod.encode(params),prod.encode(outputs),s.now()))
    return dict(result,job=job,outputs=outputs)
