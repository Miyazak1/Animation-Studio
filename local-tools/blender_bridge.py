"""One-shot Blender 5.3 adapter. studio.py owns the snapshot and the DB transaction.

Only use trusted .blend files. Offline/autoexec flags are not an OS sandbox.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile


def _require(test, message):
    if not test:
        raise ValueError(message)


def _binary():
    configured = os.environ.get('BLENDER_EXE')
    if not configured and os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as key:
                configured = winreg.QueryValueEx(key, 'BLENDER_EXE')[0]
        except OSError:
            pass
    exe = Path(configured or r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')
    _require(exe.is_absolute() and exe.name.lower() in ('blender.exe', 'blender')
             and not exe.drive.startswith('\\\\') and exe.is_file(),
             '未找到 Blender 5.3，请安装或将 BLENDER_EXE 指向本机 blender.exe。')
    return exe


def _parameters(a):
    op = a.get('op')
    _require(op in ('blendinspect', 'blendrender'), '未知 Blender 操作')
    # Do not forward user paths, command lines or scripts to Blender.
    req = {'op': op}
    if op == 'blendinspect':
        return req
    for k in ('scene', 'camera', 'object', 'collection'):
        v = a.get(k, '')
        _require(isinstance(v, str) and len(v) <= 1024 and '\x00' not in v, k+' 名称无效')
        if v:
            req[k] = v
    mode = req['mode'] = a.get('mode', 'render')
    req['engine'] = a.get('engine', 'project')
    _require(mode in ('render', 'clay', 'ortho'), '支持 render、clay、ortho')
    _require(req['engine'] in ('project', 'cycles', 'eevee'), '引擎应为 project、cycles 或 eevee')
    _require(not ('object' in req and 'collection' in req), '物体与集合只选一个')
    if mode == 'ortho':
        _require('camera' not in req, '正交视图由工作台创建专用相机')
    else:
        _require('object' not in req and 'collection' not in req, '仅正交视图支持指定物体或集合')
    for k, low, high in [('width',64,4096), ('height',64,4096), ('samples',1,256),
                         ('start',-1048574,1048574), ('end',-1048574,1048574)]:
        if k in a:
            _require(type(a[k]) is int and low <= a[k] <= high, f'{k} 需为 {low} 至 {high} 之间的整数')
            req[k] = a[k]
    if 'end' in req:
        _require('start' in req and 0 <= req['end'] - req['start'] < 24, '每次渲染 1–24 帧，请同时指定起止帧')
        _require(mode != 'ortho' or req['end'] == req['start'], '正交四视图仅支持单帧')
    return req


def _source(root, path):
    p = Path(path)
    _require(not p.drive.startswith('\\\\') and '..' not in p.parts
             and not any(':' in part for part in p.parts[1 if p.anchor else 0:]), '工程路径无效')
    f = (root/p).resolve()
    _require(f.is_relative_to(root) and f.suffix.lower() == '.blend' and f.is_file(),
             '请选择项目内的 .blend 版本')
    return f


def _output(root):
    d = root
    for part in ('制作总控', 'Blender输出'):
        d = d/part
        _require(d.resolve() == d, '输出目录不可重定向')
        d.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix='render-', dir=d)).resolve()


def run(root: Path, path: Path, request: dict) -> dict:
    """Inspect a verified snapshot or render PNGs into a fresh project directory."""
    root = Path(root).resolve(strict=True)
    source = _source(root, path)
    req = _parameters(request)
    exe = _binary()
    worker = Path(__file__).resolve().with_name('blender_worker.py')
    _require(worker.is_file(), '缺少 Blender 后台工具')
    render = req['op'] == 'blendrender'
    out = _output(root) if render else None
    req.update(root=str(root), source=str(source), output=str(out) if out else '')
    with tempfile.TemporaryDirectory(prefix='studio-blender-') as tmp:
        work = Path(tmp)
        spec = work/'request.json'
        spec.write_text(json.dumps(req, ensure_ascii=False), encoding='utf-8')
        env = {k:v for k,v in os.environ.items() if not k.upper().startswith(('BLENDER_', 'PYTHON'))}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp, OPTIX_CACHE_PATH=tmp,
                   BLENDER_USER_RESOURCES=str(work/'resources'),
                   BLENDER_USER_EXTENSIONS=str(work/'extensions'))
        args = [str(exe), '--background', '--factory-startup', '--offline-mode',
                '--disable-autoexec', '--python-exit-code', '1', '--python', str(worker),
                '--', str(spec)]
        try:
            job = subprocess.run(args, cwd=work, env=env, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                                 creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
                                 timeout=1800 if render else 120)
        except subprocess.TimeoutExpired as e:
            raise ValueError('Blender 超时，未登记输出。请减小帧数或尺寸后重试。') from e
        report = work/'result.json'
        _require(job.returncode == 0 and report.is_file(),
                 'Blender 后台进程异常，请确认版本为 5.3 及以上并检查显存与工程。')
        result = json.loads(report.read_text(encoding='utf-8'))
    _require('error' not in result, result.get('error'))
    if render:
        from PIL import Image
        files = []
        for name in result['files']:
            f = (out/name).resolve()
            _require(f.parent == out and f.suffix == '.png' and f.is_file(), '输出路径异常')
            with Image.open(f) as image:
                _require(image.format == 'PNG' and image.size == (result['width'],result['height']),
                         '帧格式或分辨率异常')
                image.verify()
            files.append(f.relative_to(root).as_posix())
        count = 4 if req['mode'] == 'ortho' else result['end'] - result['start'] + 1
        _require(len(set(files)) == len(files) == count, '本次渲染帧数不完整')
        result.update(files=files, directory=out.relative_to(root).as_posix())
    return result
