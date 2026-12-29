"""One confirmed quote can create at most one remote request."""
import cloud as api
from cloud import need,prod,public
import json,uuid,time,re
def jobs(s):
    if not s.c.execute("select 1 from sqlite_master where type='table' and name='cloud_queue'").fetchone():return []
    return [dict(x,options=json.loads(x['options'])) for x in s.c.execute('select * from cloud_queue order by rowid desc')]
def table(s):
    s.c.execute("""create table if not exists cloud_queue(
      job text primary key references jobs,remote text, state text, options text,
      message text default '',asset text default '',updated text)""")
def change(s,j,state,message='',remote=None,asset=''):
    existing=s.c.execute("select asset from takes where job=?",(j,)).fetchone()
    if existing:state,message,asset='已回库','',existing[0]
    s.c.execute('update cloud_queue set state=?,message=?,remote=coalesce(?,remote),asset=?,updated=? where job=?',(state,message,remote,asset,s.now(),j))
    s.c.commit()
    return dict(job=j,state=state,message=message,asset=asset)
def remoteid(val):
    need(isinstance(val,str) and re.fullmatch('[a-zA-Z0-9_-]{1,180}',val),'任务 ID 不可用')
    return val
def prepare(s,a,c):
    p=s.c.execute('select * from packets where id=?',(a['packet'],)).fetchone()
    need(p,'方案不存在')
    q=api.inputs(s,c,p)
    need(api.money(a['estimate'])<=api.money(c['limit']),'估算超出单次上限')
    return dict(q,config=public(c),estimate=str(a['estimate']),endpoint=api.path(c,len(q['refs'])))
def run(s,a):
    op=a['op'];db=s.c
    if op=='cloudjobs':return jobs(s)
    if op=='forgetprovider':
        need(a.get('confirm')=='forget','请确认删除凭据')
        api.configpath(s).unlink(missing_ok=True);return public(api.defaults)
    if op=='saveprovider':
        if any(j['state'] in ('排队中','生成中','取消待核实') for j in jobs(s)):
            old=api.load(s)
            need(not old.get('key') or all(a.get(k,api.defaults[k])==old[k] for k in ('base','auth','provider')),'有在途任务，请先取回结果再更换服务')
        return api.save(s,a)
    c=api.load(s)
    if op=='provider':return public(c)
    need(c.get('key'),'请先在工作台配置视频服务')
    if op=='testprovider':
        suffix={'kling':'?pageNum=1&pageSize=1','ark':'?page_size=1','custom':'?limit=1'}[c['provider']]
        result=api.request(c,'GET',c['base']+api.path(c)+suffix)
        need(any(k in result for k in ('code','data','items','total','tasks','ok')),'未识别任务列表响应')
        return '已连通任务列表，未验证生成权限'
    if op=='quote':
        q=prepare(s,a,c)
        # A fresh quote is required even for a deliberate repeat of a previous version.
        token=uuid.uuid4().hex
        db.execute('create table if not exists cloud_quotes(token text primary key,expires integer,body text)')
        db.execute('delete from cloud_quotes where expires<?',(int(time.time()),))
        db.execute('insert into cloud_quotes values(?,?,?)',(token,int(time.time())+600,prod.encode(q)))
        return dict(q,token=token)
    table(s)
    if op=='generate':
        need(a.get('confirm')=='同意上传并计费','未确认上传与费用')
        need(db.execute("select 1 from sqlite_master where name='cloud_quotes'").fetchone(),'请先获取费用确认单')
        entry=db.execute('select * from cloud_quotes where token=? and expires>=?',(a['token'],int(time.time()))).fetchone()
        need(entry,'确认已使用或过期，请重新核对')
        q=json.loads(entry['body'])
        need(q==prepare(s,q,c),'方案或配置已变化，请重新确认')
        body=api.payload(s,c,q)
        job='C-'+uuid.uuid4().hex[:16]
        folder=s.BASE/'任务包'/q['packet']/job/'results'
        folder.mkdir(parents=True)
        db.execute('delete from cloud_quotes where token=?',(a['token'],))
        db.execute('insert into jobs values(?,?,?,?,?)',(job,q['packet'],'cloud',folder.parent.relative_to(s.ROOT).as_posix(),s.now()))
        db.execute("insert into cloud_queue(job,state,options,updated) values(?,'提交待核实',?,?)",(job,prod.encode(q),s.now()))
        s.event(None,'总控','确认云端生成',job+' '+q['packet']+' '+q['estimate']+' '+c['currency'])
        db.commit()
        try:
            response=api.request(c,'POST',c['base']+q['endpoint'],body)
            rid=remoteid(response['data']['task_id'] if c['provider']=='kling' else response['id'])
            return change(s,job,'排队中',remote=rid)
        except Exception as e:
            msg=str(e) if str(e).startswith('接口 HTTP ') else '未取得有效任务号'
            return change(s,job,'提交待核实',msg+'。请在服务商核对，请勿重复提交')
    task=next((r for r in jobs(s) if r['job']==a['job']),None)
    need(task,'未找到云端任务')
    q=task['options'];j=task['job'];provider=c['provider']
    need(all(c[k]==q['config'][k] for k in ('provider','base','auth')),'请恢复此任务原服务与地址')
    if op=='reconcile':
        need(task['state']=='提交待核实' and a.get('confirm')=='已核对','请先核对服务商任务记录')
        return change(s,j,'排队中',remote=remoteid(a['remote']))
    if task['state'] in ('已回库','已取消','失败'):return task
    url=c['base']+q['endpoint']+'/'+remoteid(task['remote'])
    db.commit()
    if op=='cancelvideo':
        need(provider!='kling' and a.get('confirm')=='cancel' and task['state']=='排队中','仅支持取消方舟或自定义排队任务')
        api.request(c,'DELETE',url)
        return change(s,j,'取消待核实','请核对服务商最终状态')
    need(op=='pollvideo','未知操作')
    try:
        data=api.request(c,'GET',url)
        if provider=='kling':
            data=data['data'];status=data['task_status']
        else:status=data['status']
        if status in ('cancelled','canceled','deleted'):return change(s,j,'已取消')
        if status in ('failed','expired','error'):return change(s,j,'失败','请在服务商按任务号核对原因')
        if status in ('submitted','processing','queued','running','pending'):
            state='生成中' if status in ('processing','running') else '排队中'
            if state==task['state']:return dict(job=j,state=state)
            return change(s,j,state)
        need(status in ('succeeded','succeed','completed'),'服务商任务状态未识别')
        if provider=='kling':link=data['task_result']['videos'][0]['url']
        elif provider=='ark':link=data['content']['video_url']
        else:link=data['video_url']
        folder=s.BASE/'任务包'/q['packet']/j/'results'
        clip=folder/'video.mp4'
        if not clip.exists():
            tmp=folder/(uuid.uuid4().hex+'.part')
            try:
                api.request(c,'GET',link,dest=tmp)
                prod.inspect_movie(tmp)
                tmp.replace(clip)
            finally:tmp.unlink(missing_ok=True)
        db.execute('begin immediate')
        old=db.execute('select asset from takes where job=?',(j,)).fetchone()
        if old:return change(s,j,'已回库',asset=old[0])
        result=prod.run(s,dict(op='take',job=j,path=str(clip),model=q['config']['model'],name=q['packet']+' · '+q['config']['model'],parameters={k:q[k] for k in ('seconds','quality','ratio')}))
        return change(s,j,'已回库',asset=result['asset'])
    except Exception as e:
        db.rollback()
        msg=str(e) if str(e).startswith(('接口 HTTP ','该片段已收录','视频超过','仅支持公网')) else '查询或视频校验失败，请检查服务商结果和 MP4 格式'
        return change(s,j,'需核对',msg)
