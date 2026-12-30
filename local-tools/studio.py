"""Shared local store. Read commands never infer a director's decision."""
import csv, datetime as dt, hashlib, json, os, re, sqlite3, sys, uuid, shutil
from pathlib import Path
from contextlib import closing
import production as prod
import cloud,cloud_jobs,spatial,routes

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "制作总控"
DB = BASE / "studio.sqlite3"
cfg = json.loads((BASE/"project.json").read_text(encoding="utf-8-sig"))
choices = "正式通过 方向通过 局部修改 综合改进 重新创作 完全否定 保留候选 暂时搁置".split()
def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")
def require(ok,msg):
    if not ok: raise ValueError(msg)
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,"sha256").hexdigest()
def resolve(name):
    p=(ROOT/name).resolve()
    require(p.is_relative_to(ROOT) and p.is_file(),"请提供项目内已有文件")
    return p
def backup():
    target=BASE/"备份"/("studio-"+dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".sqlite3")
    target.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DB)) as src, closing(sqlite3.connect(target)) as out:
        src.backup(out)
        require(out.execute('pragma integrity_check').fetchone()[0]=='ok','备份校验失败')
    return str(target)

schema="""
create table if not exists tasks(num integer primary key,name text,stage int,priority int,state text,needs text,formal int,note text,output text default '',rev int default 1);
create table if not exists versions(
 id text primary key, family text, v integer, name text, kind text, grade text, page text,
 path text, origin text, sha text, state text, active int default 0, rev int default 1,
 pre text default '', context text default '', unique(family,v));
create unique index if not exists current_version on versions(family) where active=1;
create table if not exists events(seq integer primary key, id text references versions, at text, actor text, action text, note text);
create table if not exists deps(child text references versions, parent text references versions, primary key(child,parent));
create table if not exists links(id text references versions, shot text,primary key(id,shot));
"""
def event(k,actor,action,note):
    c.execute("insert into events(id,at,actor,action,note) values(?,?,?,?,?)",(k,now(),actor,action,note))
def one(k):
    row=c.execute("select * from versions where id=?",(k,)).fetchone()
    require(row,"未找到版本 "+k)
    return dict(row)
def checkfile(row):
    require(row['path'] and digest(resolve(row['path']))==row['sha'],"材料缺失或内容已变，需重新送审 "+row['id'])
def ids(sql,*params):
    return [r[0] for r in c.execute(sql,params)]
def parents(k):
    return ids('select parent from deps where child=?',k)
def affected(k):
    return ids('''with recursive tree(id) as (select child from deps where parent=? union
        select d.child from deps d join tree on d.parent=tree.id) select id from tree''',k)
def blockers(keys):
    seen=set(); issues=[]
    def visit(k):
        if k in seen:return
        seen.add(k); r=one(k)
        if not r['active'] or r['state']!='正式通过':issues.append(k+' 未采用或需复核')
        try:checkfile(r)
        except (ValueError,OSError):issues.append(k+' 原件异常')
        if r['active'] and r['state']=='正式通过':
            module=sys.modules[__name__]
            issues.extend(spatial.issues(module,k,check=False,proof=True))
            issues.extend(spatial.verify_source(module,k))
        for p in parents(k):visit(p)
    for k in keys:visit(k)
    return issues
def add(a,seed=False,design=False):
    family=a['family']; grade=a.get('grade','S')
    require(re.fullmatch('[A-Z0-9_-]{1,60}',family) and grade in ['S','A','B'],'编号或等级无效')
    gate=family in gate_names
    require(gate or a.get('kind')!='审核节点','未知审核节点')
    require(not gate or grade=='S','审核节点必须为 S 级')
    if not seed and not design:
        require(not c.execute('select 1 from design_items d join versions v using(id) where v.family=?',(family,)).fetchone(),'请用 designadd 延续设计系列')
    old=c.execute('select grade from versions where family=?',(family,)).fetchone()
    require(not old or old[0]==grade,'同一资产不得更改审核等级')
    v=c.execute('select coalesce(max(v),0)+1 from versions where family=?',(family,)).fetchone()[0]
    k=f'{family}@v{v:02d}'
    name=gate_names[family] if gate else a['name']
    page=a.get('page',''); links=a.get('shots',[])
    require(not page or page in pages,'未知页码')
    require(set(links)<=set(shots),'存在未知镜号')
    deps=a.get('deps',[])
    for p in deps:
        require(one(p)['family']!=family,'不能把同组候选作为制作依赖，请用 context 记录参考来源')
    path=origin=sha=''
    if a.get('path'):
        src=resolve(a['path']);origin=src.relative_to(ROOT).as_posix()
        require(src.suffix.lower() in '.png .jpg .jpeg .bmp .pdf .txt .md .docx .csv .wav .mp4 .mov .json'.split() or
                (design and src.suffix.lower()=='.blend'),'模型工程请通过 designadd 登记，其余请使用受支持的格式')
        sha=digest(src)
        dest=BASE/'原件'/family/(k+'-'+sha[:12]+src.suffix.lower())
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():
            with dest.open('xb') as out,src.open('rb') as inp:shutil.copyfileobj(inp,out)
        require(digest(dest)==sha,'快照校验失败')
        path=dest.relative_to(ROOT).as_posix()
    else: require(seed and gate,'送审需要绑定具体材料')
    state='待审核' if path else '待提交'
    if seed:state=a.get('state',state)
    c.execute('''insert into versions(id,family,v,name,kind,grade,page,path,origin,sha,state,context)
        values(?,?,?,?,?,?,?,?,?,?,?,?)''',(k,family,v,name,'审核节点' if gate else a.get('kind','设定'),grade,page,path,origin,sha,state,a.get('context','')))
    c.executemany('insert into links values(?,?)',[(k,t) for t in links])
    c.executemany('insert into deps values(?,?)',[(k,t) for t in deps])
    if path and c.execute("pragma user_version").fetchone()[0]>=3:prod.imginfo(sys.modules[__name__],k,path)
    event(k,'迁移' if seed else '登记',state,a.get('context','') or origin)
    return k
gate_names={'G%02d'%i:n for i,n in enumerate(cfg['gates'],1)} | prod.samples
def init():
    for k in list(gate_names)[:8]:
        a={'family':k,'context':'需提交可核实的材料后由导演审阅'}
        if k=='G01' and (ROOT/cfg['script']).is_file():a.update(path=cfg['script'],context='剧本工作稿，待导演审核')
        if k=='G02' and (ROOT/cfg['master']).is_file():a.update(path=cfg['master'],context='美术参考，待导演审核')
        add(a,True)
    for f in sorted((ROOT/'剧情试镜').glob('*.png')):
        m=re.match(r'^P\d\d',f.name)
        page=m[0] if m and m[0] in pages else ''
        a=dict(family='TEST-'+(page or 'E'+digest(f)[:8].upper()),name=f.stem,path=str(f),page=page,
               kind='剧情试镜' if page else '早期探索',state='待审核' if page else '历史探索',
               context='旧图按文件名关联页码，版本编号仅为登记顺序。' if page else '早期探索，未指定镜号。')
        add(a,True)
def snapshot():
    rows=[]
    for rec in c.execute('select rowid as ord,* from versions order by family,v desc'):
        r=dict(rec);k=r['id']
        r['shots']=' | '.join(ids('select shot from links where id=? order by shot',k))
        r['deps']=' | '.join(parents(k))
        r['history']='\n'.join(f"{x['at'][:16].replace('T',' ')}  {x['actor']} · {x['action']}\n{json.loads(x['note'])['note'] if x['action']=='画面标记' else x['note']}" for x in c.execute("select * from events where id=? order by seq desc",(k,)))
        rows.append({t:str(v) for t,v in r.items()})
    return rows
def mutate(a):
    op=a['op']
    if op=='add':return one(add(a))
    k=a['id'];r=one(k)
    require(int(a['rev'])==r['rev'],'记录已更新，请刷新后重新查看')
    checkfile(r)
    note=a.get('note','').strip()
    if op=='link':
        require(set(a['shots'])<=set(shots),'未知镜号')
        c.execute('delete from links where id=?',(k,))
        c.executemany('insert into links values(?,?)',[(k,t) for t in a['shots']])
        event(k,'登记','镜号更新',' | '.join(a['shots']))
    elif op=='precheck':
        require(note,'请输入预审依据')
        c.execute('update versions set pre=? where id=?',(note,k))
        event(k,'AI','预审',note)
    elif op=='review':
        choice=a['decision']; actor=a['source']
        require(actor in ['导演·桌面','导演·对话'] and choice in choices,'只接受明确导演决定')
        require(note,'请记录导演意见或明确指令')
        adopted=choice=='正式通过'
        previous=ids('select id from versions where family=? and active=1',(r['family']))
        if adopted:
            if r['family'] in ('G07','S01','S02','S03','G08'):
                prev=prod.gates[prod.gates.index(r['family'])-1]
                require(any(one(p)['family']==prev for p in parents(k)),'需绑定前一审核节点 '+prev+' 的采用版本')
            require(a.get('confirm')==k,'请明确确认本次采用的版本')
            problems=blockers(parents(k))+spatial.issues(sys.modules[__name__],k)
            problems.extend(spatial.verify_source(sys.modules[__name__],k,adopting=True))
            require(not problems,'上游依赖未满足，先保留候选。'+'；'.join(problems))
        changed=previous if (adopted or r['active']) else []
        for old in changed:
            if old==k and adopted:continue
            if old!=k:
                c.execute("update versions set active=0,state='已替代',rev=rev+1 where id=?",(old,))
                event(old,'系统','已替代',k)
            for child in affected(old):
                item=one(child)
                if item['state'] in ['正式通过','方向通过','待审核']:
                    c.execute("update versions set state='需复核',rev=rev+1 where id=?",(child,))
                    event(child,'系统','需复核','原依赖发生变化 '+old)
        c.execute('update versions set active=?,state=? where id=?',(int(adopted),choice,k))
        event(k,actor,choice,note)
    else:raise ValueError('未知动作')
    c.execute('update versions set rev=rev+1 where id=?',(k,))
    return one(k)


def queue(a):
    """One task per small batch. Progression is explicit, never a background launch."""
    op=a['op']
    if op=='plan':
        need=a.get('deps',[]); stage=int(a['stage'])
        require(1<=stage<=22 and a['name'].strip(),'请指定有效阶段及任务名称')
        for k in need:one(k)
        formal=bool(a.get('formal',False))
        if stage in (10,11) or stage>=17:require(formal,'正式阶段必须标明 formal，样片试验用阶段 12–16')
        inserted=c.execute("insert into tasks(name,stage,priority,state,needs,formal,note) values(?,?,?,?,?,?,?)",
          (a['name'],stage,int(a.get('priority',0)),'待制作',json.dumps(need),int(formal),a.get('note','')))
        selected=a.get('shots',[])
        require(set(selected)<=set(shots),'请提供有效的任务镜号')
        c.executemany('insert into task_shots values(?,?)',[(inserted.lastrowid,x) for x in dict.fromkeys(selected)])
        event(None,'总控','排期',str(inserted.lastrowid)+' '+a['name'])
    elif op=='task':
        item=c.execute('select * from tasks where num=?',(a['num'],)).fetchone()
        require(item and item['rev']==int(a['rev']),'任务不存在或版本已变化')
        to=a['state']
        require(to in ['待制作','制作中','已暂停','待审核','已完成','受阻'],'状态无效')
        issues=task_issues(item)
        if to in ['制作中','已完成']:require(not issues,'；'.join(issues))
        result=a.get('output',item['output'])
        if result:one(result)
        if to in ['已完成','待审核']:require(result,'请指定交付版本')
        if to=='已完成':require(not blockers([result]),'交付版本尚未正式采用')
        c.execute('update tasks set state=?,priority=?,note=?,output=?,rev=rev+1 where num=?',
          (to,int(a.get('priority',item['priority'])),a.get('note',item['note']),result,item['num']))
        if to=='制作中' and item['state']!='制作中' and a.get('primary',True):
            prod.change_stage(sys.modules[__name__],item['stage'],a.get('stageRev',prod.workspace(sys.modules[__name__])['rev']),'开工 #'+str(item['num']))
        event(None,'总控',to,str(item['num'])+' '+item['name']+' '+result)
    return [dict(dict(t),shots=ids('select shot from task_shots where num=?',t['num']),issues=task_issues(t)) for t in c.execute('select * from tasks order by priority desc,num')]

def task_issues(t):
    need=json.loads(t['needs'])
    if not t['formal']:return []
    problems=blockers(need)
    # Formal production batches must include the current approved gate versions.
    for family in prod.needed(t['stage']):
        if not any(k.split('@')[0]==family for k in need):problems.append('待指定 '+family+' 的采用版本')
    if t['state']=='已完成' and t['output']:problems+=blockers([t['output']])
    if 17<=t['stage']<=19 and c.execute('select 1 from route_log').fetchone():
        routing=routes.Routing(sys.modules[__name__])
        keys=ids('select shot from task_shots where num=?',t['num']) or shots
        for key in keys:
            problems.extend(key+' '+msg for msg in routing.resolve('shot',key)['issues'])
    return problems

def run(a):
    global c,shots,pages
    op=a["op"]
    if op=='selection':
        s=json.loads((BASE/'selection.json').read_text(encoding='utf-8-sig'))
        s['age_seconds']=int(dt.datetime.now().timestamp()-(BASE/'selection.json').stat().st_mtime)
        return s
    if op=='init':require(not DB.exists(),'数据库已存在')
    else:require(DB.is_file(),'缺少项目库')
    if op=='backup':return backup()
    shots=[row['镜号'] for row in prod.csv_rows(sys.modules[__name__],'shots')]
    pages={v.split('-')[0] for v in shots}
    c=sqlite3.connect(DB,timeout=5)
    c.row_factory=sqlite3.Row
    try:
        c.execute('pragma foreign_keys=on')
        if op=='init':c.executescript(schema)
        s=sys.modules[__name__]
        version=c.execute('pragma user_version').fetchone()[0]
        require(version<=4,'项目库版本较新，请使用匹配的工作台')
        require(version>=3 or op in ('init','migrate'),'请先备份并执行 migrate')
        c.execute('begin immediate' if version<4 or op in ('quote','generate','reconcile','designplan','designadd','designbind','setroute','bindscene','routesample') or op in ('init','add','review','precheck','link','plan','task','migrate','packet','handoff','take','annotation','cut','movie','pin','setstage','scanadd') else 'begin')
        if op=='init':init()
        if op in ('init','migrate'):prod.migrate(sys.modules[__name__])
        if version<4:
            spatial.migrate(s)
            routes.migrate(s)
            c.execute('create table if not exists task_shots(num integer references tasks,shot text,primary key(num,shot))')
            c.execute('pragma user_version=4')
        seq=c.execute('select coalesce(max(seq),0) from events').fetchone()[0]
        if op in ('snapshot','init','desktop'):
            result={'phase':prod.workspace(sys.modules[__name__]),'seq':seq,'items':snapshot(),'project':cfg['id'],'tasks':queue(dict(op='tasks'))}
            if op=='desktop':result.update(prod.desktop(s),v4=dict(spatial.graph(s),routes=routes.desktop(s)))
        elif op=='migrate':result={'version':4,'shots':len(shots)}
        elif op in spatial.ops:result=spatial.run(s,a)
        elif op in routes.ops:result=routes.run(s,a)
        elif op in cloud.ops:result=cloud_jobs.run(sys.modules[__name__],a)
        elif op in prod.ops:result=prod.run(sys.modules[__name__],a)
        elif op in ('plan','tasks','task'):result=queue(a)
        elif op=='status':
            result={'phase':prod.workspace(sys.modules[__name__]),'seq':seq,'counts':dict(c.execute('select state,count(*) from versions group by state')),
                    'gates':[dict(r) for r in c.execute("select family,name,state,id from versions where kind='审核节点' and v=(select max(b.v) from versions b where b.family=versions.family)")],
                    'current':ids("select id from versions where active=1 and state='正式通过'"),
                    'shots':len(shots),'linked':c.execute('select count(distinct shot) from links').fetchone()[0]}
        elif op=='show':
            one(a['id'])
            result=next(v for v in snapshot() if v['id']==a['id'])
            result['seq']=seq
            result['downstream']=[dict(id=k,shots=ids('select shot from links where id=?',k)) for k in affected(a['id'])]
        elif op=='ready':
            require(a.get('ids'),'请列出目标所需的节点与版本')
            problems=blockers(a['ids'])
            result={'ready':not problems,'issues':problems,'scope':a['ids']}
        elif op=='verify':
            result={'db':ids('pragma integrity_check'),'missing_or_changed':[]}
            for row in c.execute("select * from versions where path!=''"):
                try: checkfile(row)
                except (ValueError,OSError):result['missing_or_changed'].append(row['id'])
        else:
            if op=='review':require(int(a['seq'])==seq,'其他操作已更新项目，请刷新并复核')
            result=mutate(a)
        c.commit()
        return result
    finally:c.close()

if __name__=='__main__':
    try:
        req=json.loads(sys.stdin.buffer.read().decode("utf-8-sig")) if len(sys.argv)==1 else dict(op=sys.argv[1],id=sys.argv[2] if len(sys.argv)>2 else '')
        reply={'ok':True,'data':run(req)}
    except Exception as e:reply={'ok':False,'error':str(e)}
    sys.stdout.buffer.write(json.dumps(reply,ensure_ascii=False).encode())
    sys.exit(0 if reply['ok'] else 1)
