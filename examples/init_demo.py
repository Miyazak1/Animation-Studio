"""Create a small artificial demo only in an empty working copy."""
import json,hashlib,sys,shutil,subprocess,os
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1]
os.chdir(root)
base=Path('制作总控')
test=Path('剧情试镜')
if any(p.exists() for p in [base,test,*map(Path,('shots.csv','dialogue.csv','reference.png','script.txt','novel.txt'))]):
    sys.exit('Existing project files found. Use a clean clone to initialize.')
base.mkdir()
test.mkdir()
shutil.copy('examples/project.json',base/'project.json')
Path('shots.csv').write_text("""镜号,话次,页题,时间与地点,入点24fps,出点不含,时长秒,机位,画面,声音与文字,本页导演提示
P01-01,一,信号,轨道站,00:00:00:00,00:00:04:00,4,全景,驾驶员走到窗前。,电机声,固定机位
P12-01,一,信号,轨道站,00:00:04:00,00:00:09:00,5,中景,机器人转向窗外的星球。,收到。,保留停顿
P12-02,一,信号,轨道站,00:00:09:00,00:00:12:00,3,特写,驾驶员关掉信号灯。,静音,保持轴线
""",encoding='utf8')
Path('dialogue.csv').write_text('镜号,呈现方式,处理,成稿文字,原段全文\nP12-01,对白,保留,收到。,收到。\n',encoding='utf8')
Path('novel.txt').write_text('机器人在舷窗前停下。它说，收到。',encoding='utf8')
Path('script.txt').write_text('驾驶员看向窗外。机器人停顿，转身。',encoding='utf8')
rows=[dict(family=k,name=n,kind=t,brief='示例资产，待核实',evidence='画面线索',shots=ids) for k,n,t,ids in [
('ROBOT','机器人','道具',['P12-01']),('PILOT','驾驶员','人物',['P01-01','P12-02']),('STATION','轨道站','场景',['P01-01','P12-01','P12-02'])]]
(base/'资产拆解.json').write_text(json.dumps(dict(source='shots.csv',sha=hashlib.sha256(Path('shots.csv').read_bytes()).hexdigest(),rows=rows),ensure_ascii=False),encoding='utf8')
for i,file in enumerate([Path('reference.png'),test/'P12-A.png',test/'P12-B.png']):
    im=Image.new('RGB',(960,480),'#101724')
    d=ImageDraw.Draw(im)
    for j in range(120):d.point(((j*317)%960,(j*j*43)%480),fill='#cedded')
    x=340+i*115
    d.ellipse((x,-85,x+440,355),fill=['#317474','#ba7146','#506b94'][i])
    d.rectangle((0,360,960,480),fill='#202d40')
    d.rounded_rectangle((162,215,274,414),24,fill='#aab8ba')
    d.rectangle((176,238,260,281),fill='#243049')
    d.ellipse((222,250,242,270),fill='#ffca80')
    im.save(file)
subprocess.run([sys.executable,'-B','local-tools/studio.py','init'],stdout=subprocess.DEVNULL,check=True)
