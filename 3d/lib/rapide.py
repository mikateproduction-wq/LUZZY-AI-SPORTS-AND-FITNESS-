"""Rendu de contrôle rapide (C) : même cadrage que studio.py."""
import os; RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ctypes, math, numpy as np
from PIL import Image
_so, _c = RACINE + '/lib/raster.so', RACINE + '/lib/raster.c'
if not os.path.exists(_so) or os.path.getmtime(_so) < os.path.getmtime(_c): import subprocess; subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', _so, _c, '-lm'], check=True)
_l = ctypes.CDLL(_so); _f = lambda a: a.ctypes.data_as(ctypes.c_void_p)
def skin(v, b, w, M): o = np.empty((len(v), 3), 'f4'); _l.skin(len(v), _f(v), _f(b), _f(w), _f(M), _f(o)); return o
def mesh(ob, v=None):
    me = ob.data; me.calc_loop_triangles(); n = len(me.loop_triangles); t = np.empty(n * 3, 'i4'); m = np.empty(n, 'i4'); me.loop_triangles.foreach_get('vertices', t); me.loop_triangles.foreach_get('material_index', m)
    C = np.array([x.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3] for x in me.materials], 'f4'); return t.reshape(-1, 3), C[m]
def render(size, meshes, target, dist, az, elev, lens=50, ss=2):
    """meshes : liste de (sommets monde float32, triangles int32, couleurs par triangle)."""
    S = size * ss; a, e = math.radians(az), math.radians(elev); t = np.array(target); p = t + np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]) * dist
    fw = (t - p) / dist; r = np.cross(fw, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, fw); cam = np.concatenate([r, u, fw, p, [S * lens / 36]]).astype('f4')
    z = np.zeros(S * S, 'f4'); rgb = np.empty((S * S, 3), 'f4'); rgb[:] = (.36, .40, .47)
    g = np.array([(-6, -6, 0), (6, -6, 0), (6, 6, 0), (-6, 6, 0)], 'f4') + np.array([t[0], t[1], 0], 'f4'); yy, xx = np.mgrid[0:S, 0:S]; d = fw[None, None] + ((xx + .5 - S / 2) / cam[12])[..., None] * r - ((yy + .5 - S / 2) / cam[12])[..., None] * u
    with np.errstate(divide='ignore', invalid='ignore'): k = -p[2] / d[..., 2]                       # sol infini, calculé par rayon
    hit = p[:2] + d[..., :2] * k[..., None]; ok = (k > 0) & (np.abs(hit - t[:2]).max(-1) < 6); z.reshape(S, S)[ok] = 1 / k[ok]; rgb.reshape(S, S, 3)[ok] = (.50, .54, .60)
    keep = []
    for v, tr, c in meshes:
        v = np.ascontiguousarray(v, 'f4'); n = np.empty_like(v); _l.normals(len(v), _f(v), len(tr), _f(tr), _f(n)); keep.append((v, n, np.ascontiguousarray(tr, 'i4'), np.ascontiguousarray(c, 'f4'), np.empty_like(v)))
    for sh in (1, 0):
        for v, n, tr, c, s in keep: _l.draw(S, S, _f(z), _f(rgb), len(v), _f(v), _f(n), len(tr), _f(tr), _f(c), _f(cam), _f(s), sh)
    m = rgb[:, 0] < 0; rgb[m] = np.abs(rgb[m]) * .55; q = np.clip(rgb, 0, 1); q = np.where(q <= .0031308, q * 12.92, 1.055 * q ** (1 / 2.4) - .055)
    return Image.fromarray((q.reshape(S, S, 3) * 255).astype('u1')).resize((size, size), Image.BOX)
