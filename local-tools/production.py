"""Local production records, offline handoff and video intake."""
import csv, os, json, zipfile, shutil, re, uuid, math, struct
from pathlib import Path
from video_adapter import ROUTES
from xml.etree import ElementTree as ET

samples={'S01':'运动与模型测试','S02':'单镜艺术样片','S03':'连续段落样片'}
gates=['G%02d'%i for i in range(1,8)]+list(samples)+['G08']
phase={1:1,2:2,3:5,4:6,5:7,6:7,7:8,8:8,9:9,10:10,11:11,12:17,13:22}
ops={'pin','pins','breakdown','stage','setstage','routes','packet','handoff','take','annotation','cut','movie','focus','document','newfiles','scanadd','production'}
def needed(stage):
    return gates[:11 if stage==22 else 10 if stage>=17 else 9 if stage==16 else 8 if stage==15 else 7 if stage>=12 else 6 if stage>=10 else 0]

def migrate(s):
    c=s.c
    if c.execute('pragma user_version').fetchone()[0]>=3:return
    for ddl in [
    'create table shot_index(shot text primary key,payload text)',
    'create table packets(id text primary key,shot text references shot_index,segment text,plan text,prompt_rev integer,body text,created text,unique(shot,segment,plan,prompt_rev))',
    'create table refs(packet text references packets,asset text references versions,role text,ord int,primary key(packet,ord))',
    'create table jobs(id text primary key,packet text references packets,route text,folder text,created text)',
    'create table takes(asset text primary key references versions,job text references jobs,meta text)',
    'create table annotations(num integer primary key,asset text references versions,sec real,end_sec real,note text,at text)',
    'create table cuts(num integer primary key,shot text references shot_index,parts text,created text)',
    'create table image_info(id text primary key references versions,width int,height int)',
    ]:c.execute(ddl)
    c.executemany('insert into shot_index values(?,?)',[(r['镜号'],encode(r)) for r in csv_rows(s,'shots')])
    for key in samples:s.add({'family':key,'context':'未提交视频样片，需导演审阅'},True)
    for r in c.execute('select num,stage from tasks').fetchall():
        c.execute('update tasks set stage=? where num=?',(phase[r['stage']],r['num']))
    for k,path in c.execute("select id,path from versions where path!=''").fetchall():imginfo(s,k,path)
    c.execute('pragma user_version=3')

def imginfo(s,k,path):
    if Path(path).suffix.lower() in ('.png','.jpg','.jpeg','.bmp'):
        from PIL import Image
        with Image.open(s.resolve(path)) as im:
            s.c.execute('insert or replace into image_info values(?,?,?)',(k,*im.size))
def encode(obj):return json.dumps(obj,ensure_ascii=False,allow_nan=False)
def rows(c,q,*params):return [dict(r) for r in c.execute(q,params)]
def atomic(p,data):
    tmp=p.with_name(uuid.uuid4().hex+'.tmp')
    tmp.write_text(encode(data),encoding='utf-8')
    os.replace(tmp,p)
def data(s):
    c=s.c
    import cloud_jobs
    return dict(cloud=cloud_jobs.jobs(s),packets=[dict(r,body=json.loads(r['body'])) for r in rows(c,'select * from packets order by rowid desc')],
                jobs=rows(c,'select * from jobs order by rowid desc'),
                takes=[dict(r,meta=json.loads(r['meta'])) for r in rows(c,'select * from takes')],
                notes=rows(c,'select * from annotations order by num desc'),
                cuts=[dict(r,parts=json.loads(r['parts'])) for r in rows(c,'select * from cuts order by num desc')])
def sources(s):
    files=[s.cfg['novel'],s.cfg['script'],'制作总控/进度.md','animation-production-control/references/stages.md','animation-production-control/references/review.md','animation-production-control/references/video.md','animation-production-control/SKILL.md']
    files+=['animation-production-control/references/spatial.md','local-tools/建模与路线.md',
            'animation-production-control/references/edits.md','local-tools/选图与修改.md']
    files+=sorted(p.name for p in s.ROOT.iterdir() if p.suffix.lower() in {'.docx','.doc','.pdf','.md','.txt'} and p.name not in files)
    return [s.ROOT/p for p in files if (s.ROOT/p).is_file()]
def chart(s):
    return [l.split('|')[1:4] for l in (Path(__file__).resolve().parents[1]/'animation-production-control/references/stages.md').read_text(encoding='utf8').splitlines() if re.match(r'^\|\d\d ',l)]

homes="writing writing shots visual breakdown worlds design space keyframes wall animatic samples acting prompts samples sequence production rework finishing cuts sound delivery".split()
def breakdown(s):
    f=s.BASE/'资产拆解.json'
    if not f.is_file():return dict(rows=[],missing=s.shots,stale=False)
    doc=json.loads(f.read_text(encoding='utf-8-sig'))
    if not s.shots or s.digest(s.ROOT/s.cfg['shots'])!=doc['sha']:
        return dict(rows=[],missing=s.shots,stale=True)
    covered=set()
    for row in doc['rows']:
        s.require(set(row['shots'])<=set(s.shots),'清单含未知镜号')
        covered.update(row['shots'])
    return dict(rows=doc['rows'],missing=[k for k in s.shots if k not in covered],stale=False)

def pins(s):
    return [dict(id=r['id'],seq=r['seq'],at=r['at'],**json.loads(r['note'])) for r in s.c.execute("select * from events where action='画面标记' order by seq")]

def stage_home(s,n):
    home=homes[n-1]
    if not s.shots and home in ('shots','wall','production'):return 'writing' if n==3 else 'visual'
    return home

def workspace(s):
    row=s.c.execute("select seq,note from events where action='主阶段' order by seq desc limit 1").fetchone()
    n=json.loads(row['note'])['stage'] if row else s.cfg.get('currentStage',1)
    s.require(type(n)==int and 1<=n<=22,'主阶段无效')
    home=stage_home(s,n)
    return dict(stage=n,rev=row['seq'] if row else 0,name=chart(s)[n-1][0],home=home)

def change_stage(s,n,rev,note):
    old=workspace(s)
    s.require(type(n)==int and 1<=n<=22 and note.strip(),'需要阶段编号和切换依据')
    s.require(old['rev']==rev,'主阶段已变化，请重新核实')
    if old['stage']!=n:s.event(None,'总控','主阶段',encode(dict(stage=n,note=note)))
    return workspace(s)

def csv_rows(s,key):
    if not s.cfg.get(key):return []
    path=s.ROOT/s.cfg[key]
    if not path.is_file():return []
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def desktop(s):
    c=s.c
    lines,shots=csv_rows(s,'dialogue'),csv_rows(s,'shots')
    docs=sources(s)
    reading={k:docs.index(s.ROOT/s.cfg[k]) for k in ('novel','script') if s.ROOT/s.cfg[k] in docs}
    return dict(breakdown=breakdown(s),pins=pins(s),master=s.cfg["master"],cfg={k:s.cfg[k] for k in ('id','title','edition','fps','aspect')},gates=gates,choices=s.choices,
      shots=shots,lines=lines,reading=reading,docs=[x.name for x in docs],
      stages=chart(s),stageHomes=[stage_home(s,n) for n in range(1,len(homes)+1)],
      dimensions={r[0]:[r[1],r[2]] for r in c.execute('select * from image_info')},video=data(s))
def local_file(s,a):
    if a.get('id'):p=s.resolve(s.one(a['id'])['path'])
    else:p=sources(s)[int(a['index'])]
    if a.get('external'):
        s.require(p.suffix.lower() in '.png .jpg .jpeg .bmp .pdf .txt .md .doc .docx .wav .mp4 .mov .csv .json'.split(),'类型不支持')
        os.startfile(str(p));return '已打开'
    if p.suffix.lower()=='.docx':
        with zipfile.ZipFile(p) as z:doc=ET.fromstring(z.read('word/document.xml'))
        return '\n\n'.join(''.join(t.text or '' for t in x.findall('.//{*}t')) for x in doc.findall('.//{*}p'))
    if p.suffix.lower() in ('.md','.txt','.csv','.json'):return p.read_text(encoding='utf-8-sig')
    return '请用系统阅读器查看原文件。'

def inspect_movie(path):
    """Read movie track dimensions and source time base, without re-encoding."""
    with path.open('rb') as f:
        def boxes(start,end):
            while start+8<=end:
                f.seek(start);size,kind=struct.unpack('>I4s',f.read(8));h=8
                if size==1:size=struct.unpack('>Q',f.read(8))[0];h=16
                if size==0:size=end-start
                if size<h or start+size>end:break
                yield kind,(start+h,start+size)
                start+=size
        def get(box,k):return next(v for name,v in boxes(*box) if name==k)
        def read(box,n,fmt):
            f.seek(box[0]+n);return struct.unpack('>'+fmt,f.read(struct.calcsize('>'+fmt)))
        moov=get((0,path.stat().st_size),b'moov')
        for kind,tr in boxes(*moov):
            if kind!=b'trak':continue
            md=get(tr,b'mdia')
            if read(get(md,b'hdlr'),8,'4s')[0]!=b'vide':continue
            tk=get(tr,b'tkhd');w,h=read(tk,tk[1]-tk[0]-8,'II')
            hdr=get(md,b'mdhd');v=read(hdr,0,'B')[0]
            scale,length=read(hdr,20,'IQ') if v else read(hdr,12,'II')
            table=get(get(md,b'minf'),b'stbl');stts=get(table,b'stts')
            count=read(stts,4,'I')[0]
            frames=read(get(table,b'stsz'),8,'I')[0]
            if not frames or not scale or not length:break
            return dict(width=w>>16,height=h>>16,duration=length/scale,frames=frames,fps=frames*scale/length,variable=count!=1)
    raise ValueError('请使用带完整时间表的 MP4 或 MOV')
def check_job(s,b,shot=None):
    if b['mode']=='正式':
        import spatial
        spatial.check_route(s,shot,b.get('routing'),b.get('refs',[]))
        deps=b['deps']
        issues=s.blockers(deps)
        missing=set(needed(17))-{s.one(k)['family'] for k in deps}
        s.require(not issues and not missing,'正式生产待审 '+','.join(sorted(missing)+issues))
    for ref in b['refs']:
        item=s.one(ref['id'])
        s.require(Path(item['path']).suffix.lower()!='.blend','请使用工程回图，不能发送 Blender 原工程')
        s.checkfile(item)
def run(s,a):
    op=a['op'];c=s.c;require=s.require
    if op=='breakdown':return breakdown(s)
    if op=='pins':return [p for p in pins(s) if not a.get('id') or p['id']==a['id']]
    if op=='pin':
        r=s.one(a['id'])
        require(Path(r['path']).suffix.lower() in ('.jpg','.jpeg','.png','.bmp') and int(a['rev'])==int(r['rev']),'请选择当前图片版本')
        s.checkfile(r)
        x,y=float(a['x']),float(a['y'])
        require(0<=x<=1 and 0<=y<=1 and a['note'].strip(),'坐标或批注无效')
        s.event(r['id'],'批注','画面标记',encode(dict(x=x,y=y,note=a['note'].strip())))
        return pins(s)[-1]
    if op=='stage':return workspace(s)
    if op=='setstage':return change_stage(s,a['stage'],a['rev'],a['note'])
    if op=='routes':return ROUTES
    if op=='document':return local_file(s,a)
    if op=='production':return data(s)
    if op=='focus':
        keys=a.get('ids',[]);shot=a.get('shot','')
        for k in keys:s.one(k)
        view=a.get('view','viewer' if keys else 'shots')
        require(view in homes or view in ('modeling','routes','layout','settings','generate','board','workspace','writing','visual','library','viewer','compare','shots','wall','production','samples','review','cuts','overview','docs'),'工作区不存在')
        require(not shot or shot in s.shots,'镜号无效')
        require(view!='viewer' or len(keys)>=1,'需指定目标版本')
        if view=='board':
            require(2<=len(keys)==len(set(keys)) and all(Path(s.one(k)['path']).suffix.lower() in ('.jpg','.jpeg','.png','.bmp','.mp4','.mov') for k in keys),'联看需要至少两个不同的画面版本')
        if view=='viewer':
            require(Path(s.one(keys[-1])['path']).suffix.lower() in ('.jpg','.png','.jpeg','.bmp','.mp4','.mov'),'请使用文档或审核视图')
        if view=='compare':
            require(len(set(keys))==2 and len(keys)==2,'对比需两个不同版本')
            def media_type(k):
                ext=Path(s.one(k)['path']).suffix.lower()
                return 'img' if ext in ('.jpg','.png','.jpeg','.bmp') else 'video' if ext in ('.mp4','.mov') else None
            require(media_type(keys[0]) and media_type(keys[0])==media_type(keys[1]),'仅可对比相同类型的图片或视频')
        subject=a.get('subject','')
        if subject and view=='modeling':
            import spatial
            require(subject in spatial.subjects(s),'没有该建模资产')
            require(all((spatial.node(s,k) or {}).get('subject')==subject for k in keys),'建模资产与版本不匹配')
        elif subject and view=='routes':
            import routes
            require(subject in routes.Routing(s).scenes,'路线场景不存在')
        elif subject:
            row=next((r for r in breakdown(s)['rows'] if r['family']==subject),None)
            require(row and view in ('breakdown','worlds','design','space') and row['kind'] in {'breakdown':[row['kind']],'worlds':['场景'],'space':['场景','图文'],'design':['人物','生物','服装','道具']}[view],'该工作区没有这项资产线索')
        if a.get('packet'):
            target=c.execute('select shot from packets where id=?',(a['packet'],)).fetchone()
            require(target and view=='generate','生成方案无效')
            shot=target['shot']
        layout=a.get('layout','')
        require(layout in ('','solo','pair','immersive','return') and (view!='layout' or layout),'窗口模式无效')
        require(a.get('ratio',0) in (0,30,33,40,50),'比例无效')
        agent=a.get('agent','').lower()
        require(not agent or (layout=='pair' and agent in 'codex workbuddy claude cursor trae windsurf vscode antigravity qoder kiro opencode chatgpt copilot'.split()),'协作对象无效，浏览器和终端请在窗口模式手选')
        body=dict(agent=agent,layout=layout,ratio=a.get('ratio',0),packet=a.get('packet',''),subject=subject,project=s.cfg['id'],token=uuid.uuid4().hex,ids=keys,view=view,shot=shot,sec=float(a.get('sec',0)))
        atomic(s.BASE/'focus.json',body)
        return body
    if op in ('newfiles','scanadd'):
        known=set(s.ids('select origin from versions'))
        paths=[f.relative_to(s.ROOT).as_posix() for d in ('剧情试镜','待入库') for f in (s.ROOT/d).rglob('*') if f.suffix.lower() in ('.png','.jpg','.jpeg','.bmp') and f.is_file()]
        names=sorted(set(paths)-known)
        if op=='newfiles':return names
        require(set(a['paths'])<=set(names),'请先核对未登记文件')
        return [s.add(dict(family='ART-'+uuid.uuid4().hex[:8].upper(),name=Path(f).stem,path=f,kind='未分类')) for f in a['paths']]
    if op=='packet':
        shot=a['shot'];seg=a.get('segment','01');plan=a.get('plan','A')
        require(shot in s.shots and all(re.fullmatch('[A-Z0-9_-]{1,16}',x) for x in (plan,seg)),'镜号、片段或方案编号不正确')
        rev=c.execute('select coalesce(max(prompt_rev),0)+1 from packets where shot=? and segment=? and plan=?',(shot,seg,plan)).fetchone()[0]
        pid=f'{shot}-{seg}-{plan}-v{rev:02d}'
        b={k:a.get(k,'') for k in ('intent','motion','zh','en','negative','model','changes')}
        require(b['intent'] and b['motion'] and (b['zh'] or b['en']),'需要导演意图、动作和提示词')
        b.update(mode=a.get('mode','样片'),params=a.get('params',{}),refs=a.get('refs',[]),deps=list(dict.fromkeys(a.get('deps',[]))),fps=s.cfg['fps'],aspect=s.cfg['aspect'],edition=s.cfg['edition'])
        require(b['mode'] in ('样片','正式'),'模式无效')
        for r in b['refs']:
            require(r['role'],'请标明参考图用途')
            if r['id'] not in b['deps']:b['deps'].append(r['id'])
        for k in b['deps']:s.one(k)
        import routes
        info=routes.check(s,shot)
        b['routing']={k:info[k] for k in ('stamp','route','sample','source','sourceKey')}
        if b['mode']=='正式' and info['sample'] and info['sample'] not in b['deps']:b['deps'].append(info['sample'])
        check_job(s,b,shot)
        c.execute('insert into packets values(?,?,?,?,?,?,?)',(pid,shot,seg,plan,rev,encode(b),s.now()))
        for i,r in enumerate(b['refs']):c.execute('insert into refs values(?,?,?,?)',(pid,r['id'],r['role'],i))
        s.event(None,'总控','提示词版本',pid)
        return pid
    if op=='handoff':
        require(ROUTES.get(a.get('route','external'))=='offline-package','仅支持导出本地任务包，云端与本地推理接口均未启用')
        p=dict(c.execute('select * from packets where id=?',(a['packet'],)).fetchone())
        b=json.loads(p['body']);check_job(s,b,p['shot'])
        job='J-'+uuid.uuid4().hex[:10];folder=s.BASE/'任务包'/p['id']/job
        (folder/'references').mkdir(parents=True);(folder/'results').mkdir()
        for n,r in enumerate(b['refs'],1):
            row=s.one(r['id']);src=s.resolve(row['path'])
            r.update(file='references/'+str(n).zfill(2)+'-'+src.name,sha256=row['sha'])
            shutil.copyfile(src,folder/r['file'])
        for name,txt in [('导演意图.md',b['intent']+'\n\n'+b['motion']),('中文提示词.txt',b['zh']),('English.txt',b['en']),('操作说明.md','按 manifest.json 的角色顺序使用参考图。原始结果放入 results，回到 Codex 指定任务编号 '+job+' 登记，保留模型原始帧率。')]:
            (folder/name).write_text(txt,encoding='utf8')
        atomic(folder/'manifest.json',dict(schema=4,job=job,packet=p['id'],shot=p['shot'],segment=p['segment'],plan=p['plan'],**b))
        rel=folder.relative_to(s.ROOT).as_posix()
        c.execute('insert into jobs values(?,?,?,?,?)',(job,p['id'],'external',rel,s.now()))
        s.event(None,'总控','任务包导出',job)
        return dict(job=job,folder=rel)
    if op=='take':
        j=dict(c.execute('select p.*,j.folder from packets p join jobs j on p.id=j.packet where j.id=?',(a['job'],)).fetchone())
        b=json.loads(j['body']);src=s.resolve(a['path'])
        require(src.suffix.lower() in ('.mp4','.mov'),'请提供 MP4 或 MOV')
        info=inspect_movie(src)
        info.update(model=a.get('model',b['model']),parameters=a.get('parameters',{}),cost=a.get('cost'),currency=a.get('currency',''),elapsed=a.get('elapsed'))
        family=('SAMPLE-' if b['mode']=='样片' else 'TAKE-')+j['shot']+'-'+j['segment']
        require(not c.execute('select 1 from versions where family=? and sha=?',(family,s.digest(src))).fetchone(),'该片段已收录相同文件')
        deps=list(dict.fromkeys(b['deps']+[r['id'] for r in b['refs']]))
        k=s.add(dict(family=family,name=a.get('name',src.stem),kind=b['mode']+'视频',path=str(src),shots=[j['shot']],deps=deps,context=j['id']+' · '+a['job']))
        c.execute('insert into takes values(?,?,?)',(k,a['job'],encode(info)))
        return dict(asset=k,**info)
    if op in ('annotation','cut'):
        def valid(k,start,end):
            r=c.execute('select meta from takes where asset=?',(k,)).fetchone()
            require(r and 0<=start<=end<=json.loads(r[0])['duration']+0.001,'视频或选区时间无效')
        if op=='annotation':
            start=float(a['sec']);end=float(a.get('end',start));valid(a['id'],start,end)
            require(a['note'].strip(),'批注为空')
            c.execute('insert into annotations(asset,sec,end_sec,note,at) values(?,?,?,?,?)',(a['id'],start,end,a['note'],s.now()))
            s.event(a['id'],'批注',f'{start:.3f}–{end:.3f}s',a['note'])
            return '批注已保存'
        require(a['parts'],'缺少剪辑区间')
        for r in a['parts']:
            valid(r['id'],r['in'],r['out'])
            require(r['out']>r['in'] and a['shot'] in s.ids('select shot from links where id=?',r['id']),'镜号或区间不匹配')
        n=c.execute('insert into cuts(shot,parts,created) values(?,?,?)',(a['shot'],encode(a['parts']),s.now())).lastrowid
        s.event(None,'总控','剪辑草案',str(n));return n
    if op=='movie':
        require(a['family'] not in s.gate_names and a['deps'],'合成需提供独立编号和实际来源版本')
        require(s.resolve(a['path']).suffix.lower() in ('.mp4','.mov'),'需要视频文件')
        k=s.add(dict(family=a['family'],kind='合成镜头',name=a['name'],path=a['path'],shots=[a['shot']],deps=a['deps'],context=a.get('context','')))
        return k
    raise ValueError('未知操作')
