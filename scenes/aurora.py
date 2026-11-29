"""AURORA / a procedural Cycles render-pipeline demonstration."""
import bpy
import math
from mathutils import Vector
from pathlib import Path
from math import sin, cos, pi, radians

bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = 64
s.cycles.use_adaptive_sampling = True
s.cycles.adaptive_threshold = 0.035
s.cycles.use_denoising = True
s.cycles.max_bounces = 6
s.cycles.diffuse_bounces = 3
s.cycles.glossy_bounces = 4
s.render.resolution_x = 960
s.render.resolution_y = 540
s.render.resolution_percentage = 100
s.render.fps = 24
s.frame_start = 1
s.frame_end = 72
s.view_settings.view_transform = "AgX"
s.world = bpy.data.worlds.new("Midnight studio")
s.world.use_nodes = True
s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.025, 0.045, 0.075, 1)
s.world.node_tree.nodes["Background"].inputs[1].default_value = 0.28

def material(name, color, metallic=0, roughness=.35, emission=None, strength=1):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness
    if emission:
        p.inputs["Emission Color"].default_value = (*emission, 1)
        p.inputs["Emission Strength"].default_value = strength
    return m

titanium = material("Satin titanium", (.25,.32,.38), .88,.24)
gold = material("Champagne bronze", (.62,.27,.075), .86,.25)
black = material("Graphite ceramic", (.025,.04,.058), .65,.3)
floor = material("Midnight polished concrete", (.045,.062,.08), .28,.3)
cyan = material("Ion cyan", (.025,.35,.55), .35,.22, (.025,.68,1), 4)
amber = material("Warm indicators", (.9,.25,.04), .25,.28, (1,.22,.025), 3)
white = material("Ivory lettering", (.68,.8,.86), .45,.32, (.15,.3,.4), .25)

coremat = material("Aurora plasma shell", (.025,.13,.20), .72,.24)
n = coremat.node_tree.nodes
l = coremat.node_tree.links
p = n.get("Principled BSDF")
tex = n.new("ShaderNodeTexNoise")
tex.inputs["Scale"].default_value = 5.4
tex.inputs["Detail"].default_value = 3.5
tex.inputs["Roughness"].default_value = .65
ramp = n.new("ShaderNodeValToRGB")
ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
for pos, col in [(0.0,(.006,.015,.035,1)),(.43,(.012,.08,.16,1)),(.56,(.015,.36,.52,1)),(.67,(.1,.95,.85,1)),(.8,(.75,.3,.045,1))]:
    el = ramp.color_ramp.elements[0] if pos == 0 else ramp.color_ramp.elements.new(pos)
    el.position = pos
    el.color = col
l.new(tex.outputs["Fac"], ramp.inputs[0])
l.new(ramp.outputs[0],p.inputs["Base Color"])
l.new(ramp.outputs[0],p.inputs["Emission Color"])
p.inputs["Emission Strength"].default_value = .7
bump = n.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = .18
bump.inputs["Distance"].default_value = .06
l.new(tex.outputs["Fac"],bump.inputs["Height"])
l.new(bump.outputs[0],p.inputs["Normal"])

def decorate(obj, name, mat, parent=None, smooth=True):
    obj.name = name
    obj.data.materials.append(mat)
    if parent: obj.parent = parent
    if smooth and obj.type == "MESH":
        for poly in obj.data.polygons: poly.use_smooth = True
    return obj

def torus(name, major, minor, mat, parent=None, loc=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_segments=128, minor_segments=16, location=loc,
                                   major_radius=major, minor_radius=minor)
    return decorate(bpy.context.object,name,mat,parent)

def cylinder(name, radius, depth, z, mat, bevel=.04):
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=radius, depth=depth, location=(0,0,z))
    obj=decorate(bpy.context.object,name,mat)
    mod=obj.modifiers.new("Machined edge","BEVEL")
    mod.width=bevel
    mod.segments=3
    obj.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return obj

def arc(name, radius, start, end, z, thickness, mat, parent=None):
    data=bpy.data.curves.new(name,"CURVE")
    data.dimensions="3D"
    data.bevel_depth=thickness
    data.bevel_resolution=3
    count=max(8,int((end-start)*36))
    line=data.splines.new("POLY")
    line.points.add(count)
    for i,pt in enumerate(line.points):
        a=start+(end-start)*i/count
        pt.co=(radius*cos(a),radius*sin(a),z,1)
    obj=bpy.data.objects.new(name,data)
    s.collection.objects.link(obj)
    decorate(obj,name,mat,parent)
    return obj

def empty(name, loc=(0,0,0)):
    obj=bpy.data.objects.new(name,None)
    s.collection.objects.link(obj)
    obj.location=loc
    return obj

def keys(obj, prop, first, last):
    setattr(obj,prop,first)
    obj.keyframe_insert(data_path=prop,frame=1)
    setattr(obj,prop,last)
    obj.keyframe_insert(data_path=prop,frame=72)

# Studio floor and the machined display plinth.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.02))
decorate(bpy.context.object,"Infinite studio floor",floor)
cylinder("Lower pedestal",2.42,.16,.08,black)
cylinder("Titanium chamfer",2.32,.075,.196,titanium,.025)
cylinder("Floating platform",2.24,.14,.30,black)
torus("Pedestal light seal",2.27,.018,cyan,loc=(0,0,.234))
torus("Platform etched rim",2.08,.012,gold,loc=(0,0,.374))
for k in range(48):
    a=k*2*pi/48
    arc(f"Platform tick {k:02d}",1.99,a,a+.022,.379,.009,gold if k%4==0 else titanium)
cylinder("Central mounting puck",.53,.10,.423,titanium,.025)
torus("Emitter halo",.56,.024,cyan,loc=(0,0,.48))

center=(0,0,2.56)
root=empty("Magnetic suspension",center)
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64,radius=.82,location=(0,0,0))
core=decorate(bpy.context.object,"Plasma core",coremat,root)
keys(core,"rotation_euler",(0,.15,0),(.25,.65,1.1))
# Fine split bands on the core, and concentric rotating gimbals.
for lat in [-.34,.34]:
    rr=math.sqrt(.83**2-lat**2)
    torus("Core latitude conductor",rr,.012,gold,root,(0,0,lat))
for i,(radius,minor,angles,delta) in enumerate([
    (1.12,.075,(55,12,8),(35,60,125)),
    (1.48,.085,(106,-18,35),(150,22,-85)),
    (1.91,.10,(25,72,-15),(70,115,60)),
]):
    g=empty(f"Gimbal {i+1}",center)
    keys(g,"rotation_euler",tuple(map(radians,angles)),tuple(map(radians,delta)))
    torus(f"Gimbal {i+1} body",radius,minor,titanium if i!=1 else gold,g)
    for side in [-1,1]:
        torus(f"Gimbal {i+1} rail",radius,.019,black,g,(0,0,side*minor*.91))
    for j in range(4):
        a=j*pi/2+i*.3
        arc("Segmented cyan light",radius+minor*.75,a,a+.75,0,.018,cyan,g)
        arc("Warm calibration mark",radius+minor*.79,a+.91,a+1.04,0,.015,amber,g)
    for j in range(12):
        a=j*pi/6
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.035,
                                            location=(radius*cos(a),radius*sin(a),minor*.94))
        decorate(bpy.context.object,f"Gimbal rivet {i}-{j}",gold if i!=1 else black,g)
# A physical label etched on the plinth's upper surface.
def label(name, body, loc, size, mat):
    data=bpy.data.curves.new(name,"FONT")
    data.body=body
    data.align_x="CENTER"
    data.size=size
    data.extrude=.0006
    obj=bpy.data.objects.new(name,data)
    s.collection.objects.link(obj)
    obj.location=loc
    obj.data.materials.append(mat)
    return obj
label("Product mark","A U R O R A",(0,-1.67,.379),.18,white)
label("Edition mark","O R B I T A L   /   0 1",(0,-1.91,.379),.075,white)

def area(name,loc,power,color,size,target,shape="DISK",size_y=None):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=power
    data.color=color
    data.shape=shape
    data.size=size
    if size_y is not None: data.size_y=size_y
    obj=bpy.data.objects.new(name,data)
    s.collection.objects.link(obj)
    obj.location=loc
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj

area("Large softbox",(-4,-5,7),1750,(.78,.88,1),5,(0,0,2))
area("Amber rim",(4,2,5.5),2100,(1,.52,.21),3,(0,0,2))
area("Cyan strip",(-4,3,3.8),1700,(.12,.63,1),4,(0,0,2),"RECTANGLE",1.5)
area("Front fill",(3,-6,3.2),550,(.65,.82,1),3,(0,0,2))
area("Overhead", (0,0,8),900,(.75,.85,1),4,(0,0,0))

# Smooth dolly/orbit with focus held on the suspension.
target=empty("Camera aim",(0,0,2.0))
focus=empty("Focus",center)
camera_data=bpy.data.cameras.new("Cinema lens")
cam=bpy.data.objects.new("Camera",camera_data)
s.collection.objects.link(cam)
s.camera=cam
camera_data.lens=45
camera_data.dof.use_dof=True
camera_data.dof.focus_object=focus
camera_data.dof.aperture_fstop=4.5
constraint=cam.constraints.new("TRACK_TO")
constraint.target=target
constraint.track_axis="TRACK_NEGATIVE_Z"
constraint.up_axis="UP_Y"
keys(cam,"location",(5.6,-10.6,5.8),(8.1,-8.6,5.1))
keys(camera_data,"lens",45,49)

# Keep the compositor optional for Blender-version portability.
# The emission surfaces themselves render correctly without it.
s.frame_set(1)
Path("scenes").mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(Path("scenes/aurora.blend").resolve()))
print("AURORA scene saved",flush=True)
