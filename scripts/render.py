#!/usr/bin/env python3
"""Render the nine views.  python scripts/render.py [--shots 1,2] [--size 2160x1256] [--spp 160] [--out renders] [--blend file]"""
import sys, os, time, argparse; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bpy
from conservatory import scene, landscape, shots
a = argparse.ArgumentParser(); a.add_argument('--shots', default='1,2,3,4,5,6,7,8,9'); a.add_argument('--size', default='2160x1256'); a.add_argument('--spp', type=int, default=160); a.add_argument('--out', default='renders'); a.add_argument('--blend'); a.add_argument('--thr', type=float, default=.03)
a = a.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
t = time.time(); S = scene.create(); print('built %.0fs, %d objects' % (time.time()-t, len(bpy.data.objects)), flush=True); w, h = map(int, a.size.split('x')); os.makedirs(a.out, exist_ok=True)
for sid in map(int, a.shots.split(',')):
    sh = next(q for q in shots.SHOTS if q['id'] == sid)
    t = time.time(); el, az = scene.light(sh, shots.DOY); scene.camera(sh); scene.settings(w, h, a.spp, a.thr)
    landscape.turf_near(S, bpy.data.collections['Garden'], sh['cam'], sh['tgt'] if sh['id'] in (1, 2, 3, 8) and not a.blend else None)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend), compress=True); print('saved', a.blend); break
    bpy.context.scene.render.filepath = os.path.abspath(f"{a.out}/{sh['id']:02d}_{sh['key']}.png"); bpy.ops.render.render(write_still=True)
    print(f"{sh['id']} {sh['key']} sun el {el:.1f} az {az:.1f}  {time.time()-t:.0f}s", flush=True)
