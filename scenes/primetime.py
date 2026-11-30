"""PRIMETIME — original broadcast motion graphics; fully editable native Blender scene."""
import bpy
import math
import os
from pathlib import Path
from mathutils import Vector
from math import pi, sin, cos

bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine="CYCLES"
s.render.fps=60
s.frame_start=1
s.frame_end=240
s.render.resolution_x=960
s.render.resolution_y=540
s.render.resolution_percentage=100
s.cycles.samples=48
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.045
s.cycles.use_denoising=True
s.cycles.max_bounces=5
s.cycles.glossy_bounces=3
s.view_settings.view_transform="AgX"
if hasattr(s.render,"use_motion_blur"):
    s.render.use_motion_blur=True
    s.render.motion_blur_shutter=.38
else:
    print("Motion blur property unavailable in this Blender build")
s.world=bpy.data.worlds.new("Arena atmosphere")
s.world.use_nodes=True
s.world.node_tree.nodes["Background"].inputs[0].default_value=(.035,.055,.085,1)
s.world.node_tree.nodes["Background"].inputs[1].default_value=.3

def mat(name,c,metal=0,rough=.35,emit=None,power=1):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*c,1)
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1)
    p.inputs["Metallic"].default_value=metal
    p.inputs["Roughness"].default_value=rough
    if emit:
        p.inputs["Emission Color"].default_value=(*emit,1)
        p.inputs["Emission Strength"].default_value=power
    return m
steel=mat("Brushed broadcast titanium",(.25,.33,.42),.82,.26)
black=mat("Carbon black",(.012,.019,.033),.55,.27)
navy=mat("Deep navy enamel",(.015,.045,.10),.55,.25)
blue=mat("Electric cobalt",(.018,.12,.48),.62,.23)
red=mat("Crimson enamel",(.48,.025,.042),.58,.24)
silver=mat("Bright silver",(.72,.82,.92),.58,.25, (.34,.46,.65),.15)
white=mat("Broadcast white",(.84,.92,1),.08,.32,(.75,.86,1),.5)
gold=mat("Champagne accent",(.7,.37,.10),.68,.26)
cyan=mat("Ice blue illumination",(.015,.37,.8),.15,.25,(.025,.48,1),4)
orange=mat("Red illumination",(.8,.035,.02),.12,.25,(1,.045,.018),4)
warm=mat("Amber illumination",(.6,.23,.025),.2,.25,(1,.4,.045),3)
font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font=bpy.data.fonts.load(font_path) if Path(font_path).is_file() else None
if font: font.pack()

def empty(name,loc=(0,0,0)):
    o=bpy.data.objects.new(name,None);s.collection.objects.link(o);o.location=loc;return o
def box(name,loc,dim,m,parent=None,bevel=.035,angle=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.rotation_euler[1]=angle
    o.data.materials.append(m)
    if bevel:
        b=o.modifiers.new("Edge highlights","BEVEL");b.width=bevel;b.segments=3
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    if parent:o.parent=parent
    return o
def text(name,body,loc,size,m,parent=None,extrude=.018):
    d=bpy.data.curves.new(name,"FONT");d.body=body;d.align_x="CENTER";d.align_y="CENTER"
    d.size=size;d.extrude=extrude;d.bevel_depth=.006 if extrude else .001;d.bevel_resolution=3
    if font:d.font=font
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o)
    o.location=loc;o.rotation_euler=(pi/2,0,0);d.materials.append(m)
    if parent:o.parent=parent
    return o
def polygon(name,points,depth,m,parent,loc):
    # Extruded silhouette in the X/Z plane.
    n=len(points)
    v=[(x,y,z) for y in (-depth/2,depth/2) for x,z in points]
    f=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]
    f += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update()
    o=bpy.data.objects.new(name,mesh);s.collection.objects.link(o);o.parent=parent;o.location=loc
    mesh.materials.append(m)
    b=o.modifiers.new("Polished edges","BEVEL");b.width=.025;b.segments=3
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o
def key(o,prop,frames):
    for f,val in frames:
        setattr(o,prop,val);o.keyframe_insert(data_path=prop,frame=f)
def area(name,loc,power,color,size,target=(0,0,2.4),sy=None):
    d=bpy.data.lights.new(name,"AREA");d.energy=power;d.color=color
    d.shape="RECTANGLE" if sy else "DISK";d.size=size
    if sy:d.size_y=sy
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler();return o

# Physical broadcast stage: reflective floor, stacked angled wall plates and LED runners.
box("Reflective stage",(0,0,-.1),(50,40,.2),black,bevel=.02)
box("Arena wall",(0,4,3.5),(34,.3,12),navy)
for i in range(-6,7):
    box("Diagonal wall rib",(i*1.45,3.45,3.0),(.23,.23,10),steel,angle=-.38)
    if i%2==0:
        box("Wall LED",(i*1.45+.18,3.25,3.0),(.035,.045,10),cyan if i<0 else orange,bevel=.008,angle=-.38)
for sign in [-1,1]:
    for i in range(3):
        box("Stage rail",(sign*(3.3+i*.45),.6,.03),(.055,12,.045),cyan if sign<0 else orange,bevel=.008)
# Moving light slashes behind foreground titles, physically illuminated.
for i in range(5):
    o=box("Animated metallic sweep",(-11,2.2+i*.09,2.7),(.16,.16,8),steel,angle=-.55)
    key(o,"location",[(1,(-12+i*.45,2.2+i*.09,2.7)),(120,(0+i*.45,2.2+i*.09,2.7)),(240,(12+i*.45,2.2+i*.09,2.7))])
    o=box("Animated light slash",(-11,2.0+i*.09,2.7),(.035,.04,8),cyan if i%2==0 else warm,bevel=.005,angle=-.55)
    key(o,"location",[(1,(-12+i*.45,2.0+i*.09,2.7)),(120,(0+i*.45,2.0+i*.09,2.7)),(240,(12+i*.45,2.0+i*.09,2.7))])

# Opening title: each layer arrives separately, with a small overshoot.
intro=empty("01 / Opening lockup")
box("Title backing",(0,.20,2.6),(8.6,.35,2.65),black,intro,.13)
box("Inset steel strip",(0,-.02,3.85),(8.1,.1,.08),steel,intro,.02)
box("Inset illuminated strip",(0,-.10,1.38),(8.1,.08,.04),cyan,intro,.01)
text("Network eyebrow","GRIDIRON  /  LIVE",(0,-.08,3.48),.28,gold,intro,.008)
headline=text("Opening title","GAME DAY",(0,-.14,2.67),1.25,white,intro,.045)
text("Opening strap","THE STAGE IS SET",(0,-.10,1.84),.29,silver,intro,.009)
key(intro,"location",[(1,(0,0,-5)),(10,(0,0,-5)),(34,(0,0,.13)),(45,(0,0,0)),(85,(0,0,0)),(105,(0,0,6)),(240,(0,0,6))])
key(headline,"scale",[(1,(.70,.70,.70)),(24,(.9,.9,.9)),(42,(1,1,1)),(85,(1,1,1))])

# Matchup: two independently sliding plates, beveled original emblems.
left=empty("02 / North side")
right=empty("03 / South side")
def team(parent,teamname,subtitle,primary,light,emblem):
    box("Team card frame",(0,.15,2.65),(4.06,.42,3.28),steel,parent,.12)
    box("Team enamel face",(0,-.12,2.65),(3.88,.14,3.08),primary,parent,.10)
    box("Team title recess",(0,-.23,1.65),(3.74,.10,.83),black,parent,.06)
    for j in range(4):
        box("Inset diagonal rib",(-1.48+j*.21,-.21,3.05),(.055,.055,1.82),steel,parent,.01,angle=-.35)
    polygon("Original team emblem",emblem,.13,white,parent,(0,-.36,3.03))
    box("Team light strip",(0,-.30,1.22),(3.6,.04,.045),light,parent,.012)
    text("Team name",teamname,(0,-.33,1.78),.51,white,parent,.016)
    text("Team descriptor",subtitle,(0,-.33,1.42),.18,silver,parent,.005)
team(left,"NORTH","BLUE DIVISION",blue,cyan,[(-.65,-.48),(-.13,.65),(.10,.18),(.57,.18),(.05,-.64),(-.05,-.13)])
team(right,"SOUTH","RED DIVISION",red,orange,[(-.62,.43),(-.17,.57),(0,.29),(.17,.57),(.62,.43),(.39,-.19),(0,-.62),(-.39,-.19)])
key(left,"location",[(1,(-10,0,0)),(88,(-10,0,0)),(115,(-2.18,0,0)),(126,(-2.3,0,0)),(240,(-2.3,0,0))])
key(right,"location",[(1,(10,0,0)),(92,(10,0,0)),(119,(2.18,0,0)),(130,(2.3,0,0)),(240,(2.3,0,0))])
key(left,"rotation_euler",[(88,(0,.28,0)),(115,(0,-.035,0)),(132,(0,0,0))])
key(right,"rotation_euler",[(92,(0,-.28,0)),(119,(0,.035,0)),(136,(0,0,0))])

lock=empty("04 / Matchup overlay")
box("Top broadcast banner",(0,-.50,4.54),(6.5,.18,.50),black,lock,.055)
text("Top header","PRIMETIME  /  MATCHUP",(0,-.62,4.54),.28,white,lock,.006)
box("Lower broadcast banner",(0,-.50,.72),(6.3,.18,.47),black,lock,.055)
text("Lower header","TWO SIDES. ONE STAGE.",(0,-.62,.72),.29,white,lock,.007)
box("Versus badge",(0,-.65,2.69),(.76,.18,.76),black,lock,.13,pi/4)
text("Versus","VS",(0,-.79,2.69),.32,gold,lock,.012)
key(lock,"location",[(1,(0,0,-8)),(121,(0,0,-8)),(143,(0,0,.09)),(154,(0,0,0)),(240,(0,0,0))])

# Foreground transition wipes sweep through, with intentional overlap during the cut.
for i in range(3):
    o=box("Foreground wipe "+str(i),(-16,-2.5-i*.15,2.5),(3.1,.18,10),[steel,blue,black][i],bevel=.07,angle=-.40)
    key(o,"location",[(1,(-16,-2.5-i*.15,2.5)),(75+i*4,(-16,-2.5-i*.15,2.5)),(115+i*4,(16,-2.5-i*.15,2.5)),(240,(16,-2.5-i*.15,2.5))])
area("Front giant softbox",(0,-7,6.5),1850,(.83,.91,1),6)
area("Blue rim",(-5,1.0,4.7),1500,(.06,.32,1),3,sy=5)
area("Red rim",(5,1.0,4.7),1500,(1,.09,.04),3,sy=5)
area("Overhead strip",(0,0,7.2),1800,(1,.85,.65),4,sy=1.6)
sweep=area("Animated moving reflection",(-6,-2,5),900,(.85,.95,1),1.3,sy=4)
key(sweep,"location",[(1,(-6,-2,5)),(100,(5,-2,5)),(240,(-5,-2,5))])
target=empty("Camera target",(0,0,2.62))
d=bpy.data.cameras.new("Broadcast camera");d.lens=39
cam=bpy.data.objects.new("Broadcast camera",d);s.collection.objects.link(cam);s.camera=cam
con=cam.constraints.new("TRACK_TO");con.target=target;con.track_axis="TRACK_NEGATIVE_Z";con.up_axis="UP_Y"
key(cam,"location",[(1,(.65,-13.9,3.9)),(74,(-.12,-12.3,3.15)),(122,(.30,-13.4,3.5)),(240,(0,-12.8,3.22))])
s.frame_set(1)
out=Path("scenes");out.mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"primetime.blend").resolve()))
print("PRIMETIME ready; 240 native frames at 60 fps",flush=True)
