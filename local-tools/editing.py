"""Project-scoped image edits. Browsing, editing and director approval are independent."""
import hashlib
import json
import os
import time
import uuid
from pathlib import Path

import production
import spatial

ops={'editstatus','editlock','editunlock','editstart','editfinish','editack','editdefer','selection'}
writes=ops-{'selection','editstatus'}
encode=production.encode


def migrate(s):
    s.c.execute("""create table if not exists image_edits(
        token text primary key, project text not null, source text not null references versions(id),
        status text not null check(status in ('locked','working','cancelled','done')),
        frozen text not null, note text not null default '', created text not null, updated text not null,
        result text unique references versions(id), delivered text)""")
    s.c.execute("""create unique index if not exists one_edit_per_project on image_edits(project)
                   where status in ('locked','working')""")


def live(pid, stamp):
    """Do not revive the last selection after Studio closes or its process ID is recycled."""
    if type(pid)!=int or not 0<pid<2**32:
        return False
    try:
        if os.name!='nt':
            os.kill(pid,0)
            return True
        import ctypes as ct
        api=ct.WinDLL('kernel32',use_last_error=True)
        api.OpenProcess.restype=ct.c_void_p
        handle=ct.c_void_p(api.OpenProcess(0x1000,False,pid))
        if not handle.value:return False
        try:
            code=ct.c_ulong()
            times=[ct.c_ulonglong() for _ in range(4)]
            if not api.GetExitCodeProcess(handle,ct.byref(code)) or code.value!=259:return False
            if not api.GetProcessTimes(handle,*(ct.byref(v) for v in times)):return False
            return times[0].value/10000000-11644473600<=stamp+1
        finally:
            api.CloseHandle(handle)
    except (OSError,OverflowError):
        return False


def selection(s):
    p=s.BASE/'selection.json'
    try:
        with p.open('r',encoding='utf-8-sig') as f:
            sel=json.load(f)
            stamp=os.fstat(f.fileno()).st_mtime
    except FileNotFoundError:
        return dict(project=s.cfg['id'],ids=[],current='',age_seconds=None,live=False,fresh=False,reason='本项目还没有桌面选择')
    s.require(isinstance(sel,dict) and sel.get('project')==s.cfg['id'],'选择记录来自其他项目，请重新选择')
    age=time.time()-stamp
    running=live(sel.get('pid'),stamp)
    fresh=running and -2<=age<=300
    why='' if fresh else ('选择记录已过期，请在工作台重新选图' if running else '工作台已关闭或选择来自旧窗口')
    sel.update(age_seconds=int(age),live=running,fresh=fresh)
    if why:sel['reason']=why
    return sel


def lookup(s,token):
    s.require(isinstance(token,str) and token,'请提供本次修改的锁定编号')
    row=s.c.execute('select * from image_edits where project=? and token=?',(s.cfg['id'],token)).fetchone()
    s.require(row,'修改记录不存在，请先读取 editstatus')
    return row


def describe(s,row,detail=False):
    if not row:return None
    data=json.loads(row['frozen'])
    primary=data['images'][0]
    out=dict(token=row['token'],id=row['source'],rev=primary['rev'],name=primary['name'],
             refs=[r['id'] for r in data['images'][1:]],status=row['status'],at=row['created'],
             updated=row['updated'],result=row['result'],pending=row['status']=='done' and row['delivered'] is None,
             delivered=row['delivered'] or None,deferred=row['delivered']=='',note=row['note'])
    stale=[r['id'] for r in data['images'] if s.one(r['id'])['rev']!=r['rev']]
    out['stale']=stale
    if detail:out.update(data)
    return out


def status(s,detail=False):
    def latest(where):
        row=s.c.execute('select * from image_edits where project=? and '+where+' order by rowid desc limit 1',
                        (s.cfg['id'],)).fetchone()
        return describe(s,row,detail)
    return dict(lock=latest("status in ('locked','working')"),last=latest("status='done'"))


def image_data(s,k):
    r=s.one(k)
    s.require(Path(r['path']).suffix.lower() in spatial.pictures,'请选择 PNG、JPEG 或 BMP 图片版本')
    s.checkfile(r)
    out={key:r[key] for key in ['id','name','rev','path','sha','state','kind','family']}
    out['shots']=s.ids('select shot from links where id=? order by shot',k)
    out['deps']=s.parents(k)
    return out


def frozen_inputs(s,a):
    key=a.get('id')
    refs=a.get('refs',[])
    s.require(isinstance(key,str) and isinstance(refs,list) and all(isinstance(x,str) for x in refs)
              and len({key,*refs})==len(refs)+1,'请指定一个主图及不重复的参考图版本')
    images=[image_data(s,k) for k in [key]+refs]
    s.require(images[0]['family'] not in s.gate_names,'审核节点只可作参考，请锁定需要修改的图片版本')
    s.require(str(a.get('rev'))==str(images[0]['rev']),'原图记录已变化，请刷新后重新核对')
    if 'requestId' in a:
        sel=selection(s)
        s.require(sel.get('fresh'),sel.get('reason') or '请在桌面重新选图')
        s.require(a['requestId'] and a['requestId']==sel.get('requestId'),'选择已切换，请重新读取 selection')
        chosen=set(sel.get('ids',[]))
        if sel.get('explicitCurrent'):
            chosen.add(sel.get('current'))
        if sel.get('view')=='compare':
            chosen.update([sel.get('compareA'),sel.get('compareB')])
        s.require({key,*refs}<=chosen,'请主动选中主图和参考图，或明确指定版本')
        if key==sel.get('current'):
            s.require(str(sel.get('revision'))==str(images[0]['rev']),'桌面显示的是旧记录，请刷新')
    return dict(images=images,pins=[p for p in production.pins(s) if p['id']==key])


def lock(s,a):
    state=status(s)
    s.require(not state['lock'],'已有锁定的修改对象，请先查看或解除原锁定')
    s.require(not (state['last'] or {}).get('pending'),'上一轮修改仍在等待 A/B 展示，请在工作台查看或明确暂存对比')
    data=frozen_inputs(s,a)
    token=uuid.uuid4().hex
    at=s.now()
    s.c.execute("""insert into image_edits(token,project,source,status,frozen,created,updated)
                   values(?,?,?,'locked',?,?,?)""",(token,s.cfg['id'],a['id'],encode(data),at,at))
    return lookup(s,token)


def verify_inputs(s,row):
    frozen=json.loads(row['frozen'])
    for prev in frozen['images']:
        current=image_data(s,prev['id'])
        s.require(current==prev,'主图或参考图已变更，请核对后重新锁定 '+prev['id'])
    return frozen


def start(s,a):
    if a.get('token'):
        row=lookup(s,a['token'])
    else:
        s.require(a.get('requestId') or a.get('explicit') is True,'请携带当前选择回执，或先明确锁定版本')
        row=lock(s,a)
    s.require(row['status']=='locked','该修改已开始或结束，请查询 editstatus，勿重复开工')
    s.require(a.get('id',row['source'])==row['source'],'请求对象与锁定对象不符')
    note=a.get('note','').strip()
    s.require(note,'请记录本次修改要求')
    data=verify_inputs(s,row)
    data['pins']=[p for p in production.pins(s) if p['id']==row['source']]
    s.c.execute("update image_edits set status='working',note=?,frozen=?,updated=? where token=?",
                (note,encode(data),s.now(),row['token']))
    return describe(s,lookup(s,row['token']),True)


def candidate(s,row,a,src,frozen):
    original=s.one(row['source'])
    source=frozen['images'][0]
    refs=[i['id'] for i in frozen['images'][1:]]
    details=['修改自 '+original['id'],row['note']]
    if refs:details.append('参考 '+'、'.join(refs))
    if a.get('context'):details.append(a['context'].strip())
    spec=dict(family=original['family'],kind=original['kind'],grade=original['grade'],
              name=a.get('name','').strip() or original['name'],page=original['page'],path=str(src),
              shots=source['shots'],deps=source['deps'],context='\n'.join(details))
    info=spatial.node(s,original['id'])
    if not info:return s.add(spec)
    spec.update(subject=info['subject'],type=info['type'],role=info['role'],layers=info['meta'].get('layers',''))
    if info['type']=='output':
        # Painted changes to a render are a derivative, not new evidence of Blender geometry.
        spec.update(family='PAINT-'+hashlib.sha256(original['family'].encode()).hexdigest()[:20].upper(),
                    type='composite',role='回图修订',deps=[original['id']])
    return spatial.register(s,spec,extra={'editedFrom':original['id'],'editRefs':refs})['id']


def finish(s,row,a):
    s.require(row['status'] in ('working','done'),'修改未开始或锁定已解除，不能登记结果')
    s.require(a.get('id',row['source'])==row['source'],'请求与锁定主图不匹配')
    src=s.resolve(a['path'])
    s.require(src.suffix.lower() in spatial.pictures,'修改结果必须是项目内的 PNG、JPEG 或 BMP 图片')
    sha=s.digest(src)
    if row['status']=='done':
        new=s.one(row['result'])
        s.require(sha==new['sha'],'该次修改已有结果，请另开一次修改')
        s.checkfile(new)
    else:
        from PIL import Image
        frozen=verify_inputs(s,row)
        s.require(not src.is_relative_to((s.BASE/'原件').resolve()),'请另存新图片，不可用原件快照登记修改')
        s.require(sha not in {r['sha'] for r in frozen['images']},'结果与主图或参考图相同，请核对新文件')
        with Image.open(src) as im:
            s.require(im.format=={'.png':'PNG','.jpg':'JPEG','.jpeg':'JPEG','.bmp':'BMP'}[src.suffix.lower()],
                      '图片格式与扩展名不一致')
            im.load()
        k=candidate(s,row,a,src,frozen)
        new=s.one(k)
        s.require(new['sha']==sha,'图片在登记期间发生变化，请重试')
        s.c.execute("update image_edits set status='done',result=?,updated=? where token=?",
                    (k,s.now(),row['token']))
        row=lookup(s,row['token'])
    return dict(id=new['id'],token=row['token'],compareA=row['source'],compareB=new['id'],
                state=new['state'],path=new['path'],pending=row['delivered'] is None)


def acknowledge(s,row):
    s.require(row['status']=='done','该修改尚未生成结果')
    if row['delivered']:return status(s)
    sel=selection(s)
    s.require(sel.get('fresh') and sel.get('view')=='compare' and sel.get('current')==row['result']
              and (sel.get('compareA'),sel.get('compareB'))==(row['source'],row['result']),
              '工作台尚未显示本次 A/B，请重新打开对比')
    s.c.execute("update image_edits set delivered=? where token=?",(s.now(),row['token']))
    return status(s)


def run(s,a):
    op=a['op']
    if op=='selection':return dict(selection(s),edit=status(s))
    if op=='editstatus':
        if a.get('token'):return describe(s,lookup(s,a['token']),True)
        return status(s,True)
    if op=='editlock':
        lock(s,a)
        return status(s)
    if op=='editstart':return start(s,a)
    row=lookup(s,a.get('token'))
    if op=='editfinish':return finish(s,row,a)
    if op=='editack':
        s.require(a.get('id')==row['source'] and a.get('result')==row['result'],'对比版本不匹配')
        return acknowledge(s,row)
    if op=='editdefer':
        s.require(row['status']=='done' and row['delivered'] is None and a.get('result')==row['result'],
                  '请核对待展示的修改结果')
        s.c.execute("update image_edits set delivered='' where token=?",(row['token'],))
        return status(s)
    if op=='editunlock':
        s.require(row['status'] in ('locked','working'),'该锁定已解除或完成')
        s.require(a.get('status',row['status'])==row['status'],'修改状态已改变，请核对后再解除')
        s.c.execute("update image_edits set status='cancelled',updated=? where token=?",(s.now(),row['token']))
        return status(s)
    raise ValueError('未知修改操作')
