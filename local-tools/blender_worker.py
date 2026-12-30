"""Blender-side fixed worker for blender_bridge. Never saves the source project."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def require(test, message):
    if not test:
        raise ValueError(message)


def describe(s):
    r = s.render
    return dict(name=s.name, camera=s.camera.name if s.camera else '',
                cameras=sorted(o.name for o in s.objects if o.type=='CAMERA'),
                collections=sorted(c.name for c in s.collection.children_recursive),
                width=r.resolution_x, height=r.resolution_y, percentage=r.resolution_percentage,
                start=s.frame_start, end=s.frame_end, current=s.frame_current,
                fps=round(r.fps/r.fps_base,6), engine=r.engine)


def dependencies(root):
    external, missing = set(), set()
    brushes = Path(bpy.utils.resource_path('LOCAL'))/'datafiles'/'assets'/'brushes'
    for raw in bpy.utils.blend_paths(absolute=True, packed=False):
        if not raw:
            continue
        f = Path(raw)
        if f.drive.startswith('\\\\') or not f.is_absolute():
            external.add(f.name or '未解析的外部资源')
            continue
        # Blender's factory startup references the bundled Grease Pencil brushes.
        if f.parent == brushes and f.match('essentials_brushes-*.blend') and f.is_file():
            continue
        label = f.relative_to(root).as_posix() if f.is_relative_to(root) else f.name
        external.add(label)
        if not f.is_file():
            missing.add(label)
    return sorted(external), sorted(missing)


def dimensions(s, a, count):
    r = s.render
    ratio = 1 if a['mode']=='ortho' else r.resolution_x*r.pixel_aspect_x/(r.resolution_y*r.pixel_aspect_y)
    width = a.get('width')
    height = a.get('height')
    if not width and not height:
        width = 1024 if a['mode']=='ortho' else min(1280,r.resolution_x)
    if not height:
        height = round(width/ratio)
    if not width:
        width = round(height*ratio)
    require(64<=width<=4096 and 64<=height<=4096 and width*height<=8847360,
            '单边 64–4096 像素，每帧最多 8847360 像素')
    require(width*height*count<=100000000,'总像素数超过 1 亿，请分批渲染')
    return width,height


def configure(s, a, width, height, samples):
    # A file can have animation curves on render settings. Clear scene-level
    # animation in memory, keeping object, camera and rig animation intact.
    s.animation_data_clear()
    s.timeline_markers.clear()
    r = s.render
    r.use_compositing = r.use_sequencer = r.use_freestyle = False
    r.use_border = r.use_multiview = r.use_stamp = False
    r.use_render_cache = r.use_auto_generate_texture_cache = False
    r.save_output = False
    r.filepath = str(Path(a['output'])/'disabled.png')
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA'
    r.image_settings.color_depth = '8'
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1.0
    if a['engine'] != 'project':
        r.engine = {'cycles':'CYCLES', 'eevee':'BLENDER_EEVEE'}[a['engine']]
    require(r.engine in ('CYCLES','BLENDER_EEVEE','BLENDER_WORKBENCH'), '不支持该渲染引擎，请指定 cycles 或 eevee')
    if r.engine == 'CYCLES':
        if s.cycles.device == 'GPU':
            prefs = bpy.context.preferences.addons['cycles'].preferences
            for driver in ('OPTIX','CUDA','HIP','ONEAPI','METAL'):
                try:
                    prefs.compute_device_type = driver
                    prefs.refresh_devices()
                except (TypeError,RuntimeError):
                    continue
                for d in prefs.devices:
                    d.use = d.type == driver
                if any(d.use for d in prefs.devices):
                    break
            else:
                s.cycles.device = 'CPU'
        s.cycles.samples = samples
        s.cycles.use_sample_subset = False
        for layer in s.view_layers:
            layer.samples = 0
    elif r.engine == 'BLENDER_EEVEE':
        s.eevee.taa_render_samples = samples
    if a['mode'] in ('clay','ortho'):
        require(r.engine != 'BLENDER_WORKBENCH', '灰模导出请选择 cycles 或 eevee')
        mat = bpy.data.materials.new('Studio • clay')
        mat.diffuse_color = (.46,.46,.46,1)
        inputs = mat.node_tree.nodes.get('Principled BSDF').inputs
        inputs['Base Color'].default_value = (.46,.46,.46,1)
        inputs['Roughness'].default_value = .82
        for layer in s.view_layers:
            layer.material_override = mat
        r.use_motion_blur = False


def orthographic(s, a):
    """Frame visible objects with a common world scale for all four angles."""
    if 'collection' in a:
        c = next((c for c in s.collection.children_recursive if c.name == a['collection']),None)
        require(c is not None,'当前场景未找到该集合')
        group = set(c.all_objects)
    elif 'object' in a:
        o = s.objects.get(a['object'])
        require(o is not None,'当前场景未找到该物体')
        group = {o,*o.children_recursive}
    else:
        group = set(s.objects)
    for o in s.objects:
        if o not in group or o.type=='LIGHT':
            o.hide_render = True
    graph = bpy.context.evaluated_depsgraph_get()
    lower = Vector((math.inf,)*3)
    upper = Vector((-math.inf,)*3)
    for o in group:
        if o.hide_render or o.type not in {'MESH','CURVE','FONT','SURFACE','META','VOLUME','POINTCLOUD','CURVES','GREASEPENCIL'}:
            continue
        obj = o.evaluated_get(graph)
        for corner in obj.bound_box:
            p = obj.matrix_world @ Vector(corner)
            for k in range(3):
                lower[k] = min(lower[k],p[k])
                upper[k] = max(upper[k],p[k])
    size = max(upper-lower)
    require(0<size<1e8, '未找到可测量的几何体，请检查所选物体或集合')
    centre = (lower+upper)*.5
    s.world = bpy.data.worlds.new('Studio • world')
    s.world.node_tree.nodes.get('Background').inputs[0].default_value = (.48,.48,.48,1)
    s.render.film_transparent = False
    for i,(x,y,z,energy) in enumerate(((2,-3,4,2.6),(-4,2,2,1.4))):
        data = bpy.data.lights.new('Studio • light','SUN')
        data.angle = .33
        data.energy = energy
        sun = bpy.data.objects.new('Studio • light',data)
        s.collection.objects.link(sun)
        sun.rotation_euler = Vector((-x,-y,-z)).to_track_quat('-Z','Y').to_euler()
    data = bpy.data.cameras.new('Studio • orthographic')
    data.type = 'ORTHO'
    data.sensor_fit = 'HORIZONTAL'
    data.ortho_scale = size*1.13*max(1,s.render.resolution_x/s.render.resolution_y)
    data.clip_start, data.clip_end = max(.00001,size*.001),max(1,size*10)
    cam = bpy.data.objects.new('Studio • orthographic',data)
    s.collection.objects.link(cam)
    s.camera = cam
    return centre, size


def frame(s, path):
    # Never render to a path from the .blend. Materialize only the in-memory
    # render result using our own fresh PNG path.
    require(not path.exists(),'输出已存在，请重新建立任务')
    done = bpy.ops.render.render(write_still=False, scene=s.name)
    require('FINISHED' in done,'渲染被取消')
    bpy.data.images['Render Result'].save_render(filepath=str(path),scene=s)


def render(a, result):
    require(not result['external'], '工程引用外部文件，请先打包资源并另存自包含版本。'+'、'.join(result['external'][:4]))
    require('scene' in a or len(bpy.data.scenes)==1, '多场景工程需先选择 scene')
    s = bpy.data.scenes.get(a.get('scene',result['defaultScene']))
    require(s is not None,'工程中未找到该场景')
    bpy.context.window.scene = s
    start = a.get('start',s.frame_current)
    end = a.get('end',start)
    ortho = a['mode']=='ortho'
    width,height = dimensions(s,a,4 if ortho else end-start+1)
    samples = a.get('samples',16)
    configure(s,a,width,height,samples)
    out = Path(a['output'])
    s.frame_set(start)
    if ortho:
        centre, size = orthographic(s,a)
        result['orthoScale'] = s.camera.data.ortho_scale
        for name,axis in [('front',(0,-1,0)),('right',(1,0,0)),('back',(0,1,0)),('top',(0,0,1))]:
            s.camera.location = centre+Vector(axis)*size*3
            s.camera.rotation_euler = (-Vector(axis)).to_track_quat('-Z','Y').to_euler() if name!='top' else (0,0,0)
            frame(s,out/(name+'.png'))
            result['files'].append(name+'.png')
    else:
        cam = s.objects.get(a['camera']) if 'camera' in a else s.camera
        require(cam is not None and cam.type == 'CAMERA','请选择当前场景中的相机')
        s.camera = cam
        for n in range(start,end+1):
            s.frame_set(n)
            name = f'frame-{n:06d}.png'
            frame(s,out/name)
            result['files'].append(name)
    result.update(scene=s.name, camera=s.camera.name, mode=a['mode'], width=width, height=height,
                  start=start, end=end, engine=s.render.engine,samples=samples)
    result['warnings'].append('已禁用合成器、序列编辑器、场景级参数动画与自动切机，固定所选相机。')


def main(a):
    require(bpy.app.version >= (5,3,0), '需要 Blender 5.3 或更新版本')
    require(not bpy.app.online_access and bpy.app.online_access_override, '未启用 Blender 离线模式')
    prefs = bpy.context.preferences.filepaths
    prefs.use_scripts_auto_execute = False
    prefs.use_auto_save_temporary_files = False
    ok = bpy.ops.wm.open_mainfile(filepath=a['source'],load_ui=False,use_scripts=False)
    require('FINISHED' in ok,'工程打开失败')
    external,missing = dependencies(Path(a['root']))
    result = dict(blender=bpy.app.version_string,defaultScene=bpy.context.scene.name,
                  scenes=[describe(s) for s in bpy.data.scenes],external=external,missing=missing,
                  files=[],warnings=[])
    if external:
        result['warnings'].append('存在外部引用。请打包资源后另存新版本，避免工程快照缺少纹理或链接库。')
    if bpy.app.autoexec_fail:
        result['warnings'].append('已拦截工程内脚本，驱动效果可能不同。')
    if a['op']=='blendrender':
        render(a,result)
    return result


if __name__ == '__main__':
    spec = Path(sys.argv[sys.argv.index('--')+1])
    try:
        data = main(json.loads(spec.read_text(encoding='utf-8')))
    except Exception as exc:
        data = {'error':str(exc)[:600] or 'Blender 处理失败'}
    spec.with_name('result.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
