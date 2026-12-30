"""V3.3: explicit per-request authorization, Windows user profile, no background POST retries."""
import base64,ctypes,hashlib,hmac,ipaddress,json,os,re,socket,time,uuid,urllib.request,urllib.parse,urllib.error
from pathlib import Path
from decimal import Decimal
import production as prod
ops={'provider','saveprovider','forgetprovider','testprovider','quote','generate','pollvideo','cancelvideo','cloudjobs','reconcile'}
defaults=dict(provider='kling',base='https://api-singapore.klingai.com',model='kling-v2-6',auth='key',seconds=5,ratio='16:9',quality='pro',limit='0',currency='CNY')
def need(test,message):
    if not test:raise ValueError(message)
def crypt(data,unlock=False):
    from ctypes import wintypes as w
    class Blob(ctypes.Structure):
        _fields_=[('size',w.DWORD),('data',ctypes.c_void_p)]
    buf=ctypes.create_string_buffer(data)
    src=Blob(len(data),ctypes.addressof(buf));out=Blob()
    fn=ctypes.windll.crypt32.CryptUnprotectData if unlock else ctypes.windll.crypt32.CryptProtectData
    if not fn(ctypes.byref(src),None,None,None,None,1,ctypes.byref(out)):raise ValueError('Windows 用户密钥库不可用')
    try:return ctypes.string_at(out.data,out.size)
    finally:ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.data))
def configpath(s):
    ident=hashlib.sha256(str(s.ROOT.resolve()).lower().encode()).hexdigest()[:24]
    return Path(os.environ['LOCALAPPDATA'])/'AnimationStudio'/'Credentials'/(ident+'.bin')
def load(s):
    p=configpath(s)
    if not p.exists():return dict(defaults)
    try:return json.loads(crypt(p.read_bytes(),True))
    except Exception:raise ValueError('无法解锁视频配置，请在原 Windows 账户下重新配置') from None
def public(c):
    return dict({k:c[k] for k in defaults},configured=bool(c.get('key')),revision=c.get('revision',''))
def endpoint(url):
    u=urllib.parse.urlsplit(url)
    need(u.scheme=='https' and u.hostname and not u.username and not u.password and not u.fragment and not re.search(r'[\\\s]',url),'需要有效的 HTTPS 地址')
    return u
def money(v):
    need(re.fullmatch(r'\d{1,7}(?:\.\d{1,4})?',str(v)) and Decimal(str(v))>0,'费用必须为正数，最多四位小数')
    return Decimal(str(v))
def save(s,a):
    old=load(s);c={k:a.get(k,v) for k,v in defaults.items()}
    c['base']=c['base'].strip().rstrip('/')
    need(not endpoint(c['base']).query,'服务地址不能包含密钥或查询参数')
    need(c['provider'] in ('ark','kling','custom') and c['auth'] in ('key','jwt'),'接口类型错误')
    need(c['auth']=='key' or c['provider']=='kling','仅可灵支持 AK/SK')
    need(re.fullmatch(r'[a-zA-Z0-9._:/-]{1,128}',c['model']),'请填写模型 ID')
    need(c['currency'] in ('CNY','USD') and 1<=int(c['seconds'])<=60,'币种或时长错误')
    c['seconds']=int(c['seconds']);money(c['limit'])
    need(re.fullmatch(r'(adaptive|[1-9]\d?:[1-9]\d?)',c['ratio']) and re.fullmatch(r'[a-zA-Z0-9_-]{1,16}',c['quality']),'画幅或质量参数错误')
    same=all(c[k]==old[k] for k in ['provider','base','auth'])
    for k in (['key','secret'] if c['auth']=='jwt' else ['key']):
        val=a.get(k,'').strip() or (old.get(k,'') if same else '')
        need(re.fullmatch('[!-~]{1,4096}',val),'请输入有效凭据，切换地址须重新填写')
        c[k]=val
    c['revision']=uuid.uuid4().hex
    p=configpath(s);p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    tmp.write_bytes(crypt(prod.encode(c).encode()));os.replace(tmp,p)
    return public(c)
def bearer(c):
    if c['auth']=='key':return c['key']
    def b(x):return base64.urlsafe_b64encode(x).rstrip(b'=')
    t=int(time.time())
    msg=b(b'{"alg":"HS256","typ":"JWT"}')+b'.'+b(json.dumps(dict(iss=c['key'],nbf=t-5,exp=t+1200)).encode())
    return (msg+b'.'+b(hmac.digest(c['secret'].encode(),msg,'sha256'))).decode()
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a):return None
def request(c,method,url,body=None,dest=None):
    u=endpoint(url)
    try:
        need(all(ipaddress.ip_address(ip[4][0]).is_global for ip in socket.getaddrinfo(u.hostname,u.port or 443)),'仅支持公网 HTTPS')
        headers={'Accept':'application/json'}
        if dest is None:
            need(url.startswith(c['base']+'/'),'服务地址不匹配')
            headers.update(Authorization='Bearer '+bearer(c))
        else:headers={'Accept':'video/*, application/octet-stream'}
        if body is not None:headers['Content-Type']='application/json'
        r=urllib.request.Request(url,method=method,headers=headers,data=prod.encode(body).encode() if body is not None else None)
        with urllib.request.build_opener(NoRedirect).open(r,timeout=75) as res:
            if dest is not None:
                size=0
                with dest.open('wb') as f:
                    while buf:=res.read(1024*512):
                        size+=len(buf);need(size<=1024**3,'视频超过 1 GiB');f.write(buf)
                need(size and int(res.headers.get('Content-Length',size))==size,'视频下载不完整')
                return
            raw=res.read(4*1024**2+1)
            need(len(raw)<=4*1024**2,'响应过大')
            data=json.loads(raw) if raw else {}
            need(isinstance(data,dict) and str(data.get('code',0))=='0','服务返回错误，请检查权限、模型和参数')
            return data
    except urllib.error.HTTPError as e:raise ValueError('接口 HTTP '+str(e.code)+'，请核实地址、权限和参数') from None
    except (OSError,urllib.error.URLError,json.JSONDecodeError):raise ValueError('连接失败或响应格式不正确') from None
def path(c,count=0):
    return {'kling':'/v1/videos/'+('image2video' if count else 'text2video'),'ark':'/contents/generations/tasks','custom':'/tasks'}[c['provider']]
def inputs(s,c,p):
    b=json.loads(p['body']);prod.check_job(s,b,p['shot'])
    need(not b['model'] or b['model']==c['model'],'方案模型与配置不同，请新建修订或切换配置')
    params=b['params']
    need(isinstance(params,dict) and set(params)<=set(('seconds','quality','ratio','language')),'云端参数限 seconds、quality、ratio、language，请调整方案')
    opt={k:params.get(k,c[k]) for k in ['seconds','quality','ratio']}
    need(type(opt['seconds'])==int and 1<=opt['seconds']<=60 and re.fullmatch(r'(adaptive|[1-9]\d?:[1-9]\d?)',opt['ratio']) and re.fullmatch('[a-zA-Z0-9_-]{1,16}',opt['quality']),'生成参数无效')
    lang=params.get('language','zh' if b['zh'] else 'en')
    need(lang in ('zh','en') and b[lang].strip(),'提示词为空')
    refs=[];size=0
    for ref in b['refs']:
        row=s.one(ref['id']);f=s.resolve(row['path']);size+=f.stat().st_size
        need(f.suffix.lower() in ('.png','.jpg','.jpeg') and size<=32*1024**2,'仅支持 PNG/JPEG，输入合计不超过 32 MiB')
        role=ref['role']
        kind='first_frame' if role in ('首帧','first_frame') else 'last_frame' if role in ('尾帧','last_frame') else 'reference_image'
        refs.append(dict(id=ref['id'],role=role,kind=kind,sha=row['sha']))
    kinds=[x['kind'] for x in refs]
    if c['provider']=='kling':
        if not refs:need(opt['ratio'] in ('16:9','9:16','1:1'),'可灵标准文生接口请选择 16:9、9:16 或 1:1')
        need(kinds in ([],['first_frame'],['first_frame','last_frame']),'可灵标准接口支持文生、首帧、首尾帧。请明确标注首帧、尾帧，其他参考图可先合成首帧')
        need(opt['quality'] in ('std','pro'),'可灵模式使用 std 或 pro')
        if refs:opt['ratio']='adaptive'
    if c['provider']=='ark':
        need(kinds in ([],['first_frame'],['first_frame','last_frame']) or set(kinds)=={'reference_image'},'方舟首尾帧与参考图不能混用')
    return dict(packet=p['id'],shot=p['shot'],mode=b['mode'],prompt=b[lang],negative=b['negative'],refs=refs,**opt)
def payload(s,c,q):
    pics=[]
    for r in q['refs']:
        f=s.resolve(s.one(r['id'])['path']);data=f.read_bytes()
        need(hashlib.sha256(data).hexdigest()==r['sha'],'参考图已变化')
        raw=base64.b64encode(data).decode()
        pics.append({'role':r['role'],'type':r['kind'],'url':'data:image/'+('png' if f.suffix.lower()=='.png' else 'jpeg')+';base64,'+raw})
    text=q['prompt'];neg=q['negative'];secs=q['seconds']
    if c['provider']=='kling':
        obj=dict(model_name=c['model'],prompt=text,duration=str(secs),mode=q['quality'])
        if neg:obj['negative_prompt']=neg
        if not pics:obj['aspect_ratio']=q['ratio']
        for k,x in zip(('image','image_tail'),pics):obj[k]=x['url'].split(',',1)[1]
        return obj
    if c['provider']=='ark':
        content=[dict(type='text',text=text+('\n避免：'+neg if neg else ''))]
        content.extend(dict(type='image_url',image_url={'url':x['url']},role=x['type']) for x in pics)
        return dict(model=c['model'],content=content,duration=secs,ratio=q['ratio'],resolution=q['quality'])
    return dict(model=c['model'],prompt=text,negative_prompt=neg,images=pics,duration=secs,ratio=q['ratio'],quality=q['quality'])
