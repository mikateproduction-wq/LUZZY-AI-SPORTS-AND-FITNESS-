import os; RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys; sys.path.insert(0,RACINE + '/lib'); import bpy, characters
bpy.ops.wm.read_factory_settings(use_empty=True)
for n in ('homme','femme'): characters.build(n)
bpy.ops.wm.save_as_mainfile(filepath=RACINE + '/personnages.blend', compress=True)
import mathutils
for n in ('homme','femme'):
    b=bpy.data.objects[f'{n}_rig'].data.bones; J=lambda k:b[k].head_local
    u=(J('lowerarm_l')-J('upperarm_l')).normalized(); f=(J('hand_l')-J('lowerarm_l')).normalized(); t=(J('calf_l')-J('thigh_l')).normalized(); s=(J('foot_l')-J('calf_l')).normalized()
    print(n,'coude',round(u.angle(f)*57.3,1),[round(x,2) for x in u.cross(f).normalized()],'genou',round(t.angle(s)*57.3,1),[round(x,2) for x in t.cross(s).normalized()],'bones',len(b))
    fd=(J('middle_01_l')-J('hand_l')).normalized(); print(' doigts',[round(x,2) for x in fd],'index-auriculaire',[round(x,2) for x in (J('index_01_l')-J('pinky_01_l')).normalized()],'pied',[round(x,2) for x in (J('ball_l')-J('foot_l'))],'taille',round(bpy.data.objects[n].dimensions.z,3))
