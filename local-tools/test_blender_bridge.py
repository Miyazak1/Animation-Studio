"""Pure validation tests, plus optional Blender fixture checks via --real."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def make_fixture():
    import bpy
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    base = Path.cwd()
    s = bpy.context.scene
    s.name = '场景 01'
    s.render.engine = 'CYCLES'
    s.render.filepath = str(base/'do-not-write.png')
    auto = bpy.data.texts.new('startup.py')
    auto.write("raise RuntimeError('should not run')\n")
    auto.use_module = True
    bpy.ops.wm.save_as_mainfile(relative_remap=False, filepath=str(base/'trusted.blend'))
    img = bpy.data.images.new('missing',width=32,height=32)
    img.source = 'FILE'
    img.filepath = '//absent.png'
    img.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(relative_remap=False, filepath=str(base/'broken.blend'))


def reject(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError('Invalid operation accepted')


def test(base, real):
    import blender_bridge as bridge
    for options in ({'mode':'unknown'}, {'engine':'custom'}, {'mode':'ortho','camera':'cam'},
                    {'samples':0}, {'width':True}, {'width':8192}, {'height':12},
                    {'start':0,'end':24}, {'end':1}, {'start':1,'end':0}):
        reject(lambda: bridge._parameters(dict(op='blendrender',**options)))
    bad = {'script':'custom.py','args':['--python-expr'],'path':'remote','exe':'other','output':'custom'}
    assert not set(bridge._parameters(dict(op='blendrender',**bad))).intersection(bad)
    outside = base/'elsewhere.blend'
    outside.touch()
    project = base/'sandbox'
    project.mkdir()
    reject(lambda: bridge._source(project,outside))
    reject(lambda: bridge._source(project,'../elsewhere.blend'))
    if not real:
        print('PASS Blender validation. Add --real for the local renderer.')
        return
    env = dict(os.environ,BLENDER_USER_RESOURCES=str(base/'settings'),TEMP=str(base),TMP=str(base))
    subprocess.run([str(bridge._binary()),'--background','--factory-startup','--disable-autoexec',
                    '--offline-mode','--python-exit-code','1','--python',str(Path(__file__).resolve()),
                    '--','fixture'],cwd=project,env=env,check=True,timeout=90,
                   creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    f = project/'trusted.blend'
    digest = hashlib.sha256(f.read_bytes()).digest()
    req = dict(op='blendrender',width=192,height=128,samples=1)
    metadata = bridge.run(project,f,dict(op='blendinspect'))
    assert metadata['scenes'][0]['name']=='场景 01' and not metadata['files']
    damaged = project/'broken.blend'
    assert 'absent.png' in bridge.run(project,damaged,dict(op='blendinspect'))['missing']
    reject(lambda: bridge.run(project,damaged,req))
    reject(lambda: bridge.run(project,f,{**req,'scene':'wrong'}))
    outputs = set()
    for details,expected in [({'mode':'clay'},1),({'mode':'ortho','object':'Cube'},4),
                              ({'start':1,'end':2},2)]:
        r = bridge.run(project,f,{**req,**details})
        assert len(r['files']) == expected and not outputs.intersection(r['files'])
        outputs.update(r['files'])
        assert all((project/p).is_file() for p in r['files'])
    assert len(outputs)==7 and hashlib.sha256(f.read_bytes()).digest() == digest
    assert not (project/'do-not-write.png').exists()
    print('PASS isolated Blender inspect, missing dependencies, clay, orthographic, sequence, unchanged source')


if __name__ == '__main__':
    if sys.argv[-2:]==['--','fixture']:
        make_fixture()
    else:
        with tempfile.TemporaryDirectory(prefix='studio3d-test-') as folder:
            test(Path(folder).resolve(), '--real' in sys.argv)
