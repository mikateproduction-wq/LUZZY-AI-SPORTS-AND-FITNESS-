"""Studio de contrôle : lumière, sol, caméra, planche-contact."""
import bpy, math
from mathutils import Vector

def setup(res=(320, 320), samples=10):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 2; sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res; sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('studio'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.60, .66, .75, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    for n, e, r, a in (('cle', 2.3, (.85, .15, .6), .15), ('contre', 1.0, (-.9, 0, .4), .3)):
        l = bpy.data.lights.new(n, 'SUN'); l.energy = e; l.angle = a; o = bpy.data.objects.new(n, l); o.rotation_euler = r; sc.collection.objects.link(o)
    me = bpy.data.meshes.new('sol'); me.from_pydata([(-6, -6, 0), (6, -6, 0), (6, 6, 0), (-6, 6, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('sol', me); sc.collection.objects.link(o)
    m = bpy.data.materials.new('sol'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.42, .46, .52, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; me.materials.append(m)
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(c); sc.camera = c; c.data.lens = 50
    return sc

def aim(target, dist, azimuth, elev=10):
    """azimuth 0 = face, 90 = profil gauche du personnage, 180 = dos."""
    c = bpy.context.scene.camera; a, e = math.radians(azimuth), math.radians(elev); t = Vector(target)
    c.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler()

def shot(path):
    import os, sys
    bpy.context.scene.render.filepath = path; sys.stdout.flush(); old = os.dup(1); nul = os.open(os.devnull, os.O_WRONLY); os.dup2(nul, 1)
    try: bpy.ops.render.render(write_still=True)
    finally: os.dup2(old, 1); os.close(old); os.close(nul)
