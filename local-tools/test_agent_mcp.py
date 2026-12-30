"""Selected material only, no external calls or production database changes."""
import os,sys,subprocess,tempfile,shutil,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    w=Path(td)
    for d in ('local-tools','制作总控'):(w/d).mkdir()
    for f in ('agent_mcp','studio','production','cloud','cloud_jobs','video_adapter','spatial','routes','editing'):
        shutil.copy(root/'local-tools'/(f+'.py'),w/'local-tools')
    shutil.copytree(root/'animation-production-control',w/'animation-production-control')
    cfg=json.loads((root/'制作总控/project.json').read_text(encoding='utf-8'))
    cfg.update(master='fixture.jpg',script='fake.txt',novel='fake.txt')
    (w/'制作总控/project.json').write_text(json.dumps(cfg))
    (w/'fake.txt').write_text('test')
    shutil.copy(root/'剧情试镜/P12-A.png',w/'fixture.jpg')
    for f in ('shots','dialogue'):shutil.copy(root/cfg[f],w)
    subprocess.check_output([sys.executable,'-B','local-tools/studio.py','init'],cwd=w)
    (w/'制作总控/selection.json').write_text(json.dumps(dict(project=cfg['id'],pid=os.getpid(),ids=['G02@v01'],current='G02@v01')))
    p=subprocess.Popen([sys.executable,'-E','-s','-B','local-tools/agent_mcp.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,cwd=w)
    def send(i,m,**kw):
        p.stdin.write((json.dumps(dict(id=i,jsonrpc='2.0',method=m,params=kw))+'\n').encode());p.stdin.flush()
    def resp():return json.loads(p.stdout.readline())['result']
    send(1,'initialize',protocolVersion='2025-06-18');assert resp()['serverInfo']['version']=='4.1.0'
    send(2,'tools/list');assert len(resp()['tools'])==7
    for i,name,args in [(3,'studio_selection',{}),(4,'studio_shot',{'shot':'P12-01'}),(5,'studio_image',{'id':'G02@v01'}),(6,'studio_image',{'id':'G01@v01'}),(7,'generate',{}),(8,'studio_focus',{'view':'viewer','layout':'pair'})]:
        send(i,'tools/call',name=name,arguments=args);data=resp()
        assert bool(data.get('isError'))==(i>=6)
        if i==5:assert data['content'][0]['type']=='image'
    send(9,'tools/call',name='studio_focus',arguments=dict(view='viewer',ids=['G02@v01']))
    import time
    focus=w/'制作总控/focus.json'
    for _ in range(50):
        if focus.exists():break
        time.sleep(.03)
    request=json.loads(focus.read_text(encoding='utf8'))
    (w/'制作总控/focus-ack.json').write_text(json.dumps(dict(token=request['token'])))
    assert json.loads(resp()['content'][0]['text'])['ack']['token']==request['token']
    p.stdin.close();assert p.wait(3)==0
    print('PASS MCP handshake, selection, shot, image boundary, restricted tools and navigation receipt')
