"""Four reusable product photography sets. Run in Blender 5.3 background mode."""
import bpy
import math
import os
from mathutils import Vector
from pathlib import Path
from math import pi, sin, cos

kind = os.environ["STUDIO"]
out = Path(os.environ.get("STUDIO_OUTPUT","studio-output")).resolve()
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine="CYCLES"
s.cycles.samples=128
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.018
s.cycles.use_denoising=True
s.cycles.denoiser="OPENIMAGEDENOISE"
s.cycles.max_bounces=10
s.cycles.transmission_bounces=8
s.render.resolution_x=1280
s.render.resolution_y=960
s.render.resolution_percentage=100
s.render.image_settings.file_format="PNG"
s.view_settings.view_transform="AgX"
s.world=bpy.data.worlds.new("Studio ambience")
s.world.use_nodes=True
s.world.node_tree.nodes["Background"].inputs[0].default_value=(.17,.19,.22,1)
s.world.node_tree.nodes["Background"].inputs[1].default_value=.22

def collection(name):
    c=bpy.data.collections.new(name)
    s.collection.children.link(c)
    return c
setcol=collection("01 • Set architecture")
props=collection("02 • Styling props")
product=collection("03 • Replaceable product")
lights=collection("04 • Lighting")
cameras=collection("05 • Cameras")
def move(obj,c):
    for old in list(obj.users_collection): old.objects.unlink(obj)
    c.objects.link(obj)
    return obj
def mat(name,color,metal=0,rough=.35,trans=0,emit=None,energy=1):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
    p=m.node_tree.nodes.get("Principled BSDF")
    for key,val in [("Base Color",(*color,1)),("Metallic",metal),("Roughness",rough),("Transmission Weight",trans),("IOR",1.46)]:
        p.inputs[key].default_value=val
    if emit:
        p.inputs["Emission Color"].default_value=(*emit,1)
        p.inputs["Emission Strength"].default_value=energy
    return m
def marble(name,base,vein):
    m=mat(name,base,.08,.28)
    n=m.node_tree.nodes;l=m.node_tree.links
    p=n.get("Principled BSDF")
    coord=n.new("ShaderNodeTexCoord")
    noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=3;noise.inputs["Detail"].default_value=5
    l.new(coord.outputs["Generated"],noise.inputs["Vector"])
    wave=n.new("ShaderNodeTexWave");wave.wave_type="BANDS";wave.bands_direction="DIAGONAL"
    wave.inputs["Scale"].default_value=3.4;wave.inputs["Distortion"].default_value=8
    l.new(coord.outputs["Generated"],wave.inputs["Vector"])
    ramp=n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.025;ramp.color_ramp.elements[0].color=(*vein,1)
    ramp.color_ramp.elements[1].position=.19;ramp.color_ramp.elements[1].color=(*base,1)
    l.new(wave.outputs["Fac"],ramp.inputs[0]);l.new(ramp.outputs["Color"],p.inputs["Base Color"])
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.12;bump.inputs["Distance"].default_value=.035
    l.new(noise.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs[0],p.inputs["Normal"])
    return m
def finish(o,name,m,c,smooth=False,bevel=0):
    o.name=name;move(o,c)
    if m:o.data.materials.append(m)
    if o.type=="MESH":
        for p in o.data.polygons:p.use_smooth=smooth
        if bevel:
            b=o.modifiers.new("Machined bevel","BEVEL");b.width=bevel;b.segments=5
            o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o
def box(name,loc,dim,m,c=setcol,bevel=.04,rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if rot:o.rotation_euler=rot
    return finish(o,name,m,c,False,bevel)
def cyl(name,loc,r,h,m,c=setcol,bevel=.035,rot=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=r,depth=h,location=loc)
    o=bpy.context.object
    if rot:o.rotation_euler=rot
    return finish(o,name,m,c,True,bevel)
def sphere(name,loc,r,m,c=props,scale=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r,location=loc)
    o=bpy.context.object
    if scale:o.scale=scale
    return finish(o,name,m,c,True)
def arc(name,center,r,a,b,thick,m,c=setcol):
    d=bpy.data.curves.new(name,"CURVE");d.dimensions="3D";d.bevel_depth=thick;d.bevel_resolution=5
    sp=d.splines.new("POLY");count=max(12,int(abs(b-a)*48));sp.points.add(count)
    for i,p in enumerate(sp.points):
        t=a+(b-a)*i/count;p.co=(r*cos(t),0,r*sin(t),1)
    o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=center;d.materials.append(m);return o
def text(name,body,loc,size,m,c=product):
    d=bpy.data.curves.new(name,"FONT");d.body=body;d.align_x="CENTER";d.size=size
    o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=loc;o.rotation_euler=(pi/2,0,0);d.materials.append(m);return o
def area(name,loc,power,color,size,target=(0,0,1.5),size_y=None):
    d=bpy.data.lights.new(name,"AREA");d.energy=power;d.color=color
    d.shape="RECTANGLE" if size_y else "DISK";d.size=size
    if size_y:d.size_y=size_y
    o=bpy.data.objects.new(name,d);lights.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    return o
def camera(name,loc,target,lens):
    d=bpy.data.cameras.new(name);d.lens=lens
    o=bpy.data.objects.new(name,d);cameras.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    return o
def cyclorama(m):
    # Camera looks toward +Y; a continuous curved sweep eliminates the horizon.
    cross=[(-14,0),(3,0)]
    for i in range(1,33):
        a=i*pi/64;cross.append((3+3*sin(a),3-3*cos(a)))
    cross.append((6,12))
    v=[(x,y,z) for y,z in cross for x in (-16,16)]
    f=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(cross)-1)]
    mesh=bpy.data.meshes.new("Seamless sweep");mesh.from_pydata(v,[],f);mesh.update()
    o=bpy.data.objects.new("Seamless cyclorama",mesh);setcol.objects.link(o);mesh.materials.append(m)
    for p in mesh.polygons:p.use_smooth=True
def bottle(z,body,cap,ink,brand,sub,shape="round"):
    if shape=="round":
        cyl("Bottle • body",(0,0,z+.68),.46,1.36,body,product,.085)
        cyl("Bottle • shoulder",(0,0,z+1.36),.28,.12,cap,product,.025)
        cyl("Bottle • cap",(0,0,z+1.57),.30,.34,cap,product,.025)
        y=-.46
    else:
        box("Bottle • body",(0,0,z+.62),(.98,.64,1.24),body,product,.12)
        cyl("Bottle • collar",(0,0,z+1.28),.26,.11,cap,product,.02)
        cyl("Bottle • cap",(0,0,z+1.49),.29,.32,cap,product,.025)
        y=-.321
    text("Brand",brand,(0,y-.002,z+.70),.135,ink)
    text("Subtitle",sub,(0,y-.004,z+.48),.052,ink)
    text("Volume","50 mL",(0,y-.005,z+.20),.047,ink)
def flutes(x0,x1,y,height,m,n=20):
    for i in range(n):
        x=x0+(x1-x0)*i/max(1,n-1)
        cyl("Architectural fluting",(x,y,height/2),.065,height,m,setcol,.01)
ivory=mat("Warm ivory",(.78,.72,.61),0,.33)
gold=mat("Champagne alloy",(.65,.35,.13),.87,.22)
white=mat("Porcelain",(.8,.83,.86),0,.24)
ink=mat("Ink",(.022,.028,.035),.1,.4)
glass=mat("Clear crystal",(.96,.98,1),0,.06,1)

if kind=="pearl":
    cyclorama(mat("Soft white sweep",(.73,.76,.79),0,.32))
    cyl("Main ivory podium",(0,0,.23),1.47,.46,white)
    cyl("Champagne reveal",(0,0,.065),1.49,.06,gold)
    box("Marble side block",(-1.85,.74,.46),(.95,.9,.92),marble("Calacatta",(.78,.75,.69),(.36,.31,.28)),props)
    arc("Sculptural backdrop arch",(0,1.4,.5),1.77,0,pi,.14,ivory)
    arc("Inner gold line",(0,1.37,.5),1.59,0,pi,.016,gold)
    sphere("Porcelain pearl",(1.73,.3,.39),.39,white)
    sphere("Small pearl",(-1.45,-.6,.14),.14,white)
    bottle(.46,mat("Champagne lacquer",(.77,.63,.41),.23,.2),gold,ink,"ÉLAN","EAU DE PARFUM","square")
    area("Key • overhead softbox",(-2,-3,6),1200,(1,.91,.79),4)
    area("Fill • strip",(4,-1,3),750,(.83,.91,1),2.8,size_y=4)
    area("Rim • softbox",(0,3,5),1250,(1,.84,.62),3)
    area("Front card",(0,-5,3),180,(1,1,1),4)
elif kind=="noir":
    dark=mat("Black lacquer",(.018,.021,.025),.32,.2)
    stone=marble("Obsidian / bronze vein",(.022,.025,.031),(.34,.16,.065))
    cyclorama(dark)
    cyl("Bronze base",(0,0,.12),1.7,.24,gold)
    cyl("Obsidian plinth",(0,0,.40),1.4,.36,stone)
    arc("Bronze halo",(0,1.25,1.9),1.65,0,2*pi,.045,gold)
    cyl("Stone medallion",(.55,1.53,1.85),1.18,.10,stone,setcol,.025,(pi/2,0,0))
    flutes(1.75,3.4,2.0,4.4,gold,13)
    sphere("Bronze accent",(1.65,.2,.3),.30,gold)
    cyl("Side riser",(-1.65,.4,.15),.49,.3,stone,props)
    sphere("Obsidian accent",(-1.65,.4,.53),.23,dark)
    amber=mat("Amber smoked lacquer",(.13,.038,.011),.31,.19)
    pale=mat("Gold lettering",(.8,.47,.18),.58,.26)
    bottle(.58,amber,gold,pale,"NOIR","EXTRAIT DE PARFUM","square")
    area("Warm key",(-3,-3,5),1000,(1,.66,.35),2.5,size_y=4)
    area("Gold rim",(2,2,4.5),1800,(1,.46,.14),2.2)
    area("Cool strip",(3,-2,3),550,(.68,.79,1),1,size_y=4)
    area("Front softbox",(0,-4,2.8),110,(1,.82,.63),3)
elif kind=="blush":
    pink=mat("Dusty rose",(.62,.25,.25),0,.37)
    pale=mat("Blush plaster",(.78,.48,.43),0,.44)
    cyclorama(pale)
    cyl("Base tier",(0,0,.14),1.65,.28,ivory)
    cyl("Rose tier",(0,0,.37),1.36,.20,pink)
    cyl("Ivory tier",(0,0,.56),1.06,.18,ivory)
    # Full arch backdrop silhouette.
    box("Arch lower panel",(0,1.65,.94),(2.9,.18,1.88),pink,setcol,.06)
    cyl("Arch crown",(0,1.65,1.87),1.45,.18,pink,setcol,.035,(pi/2,0,0))
    flutes(-3,-1.8,1.4,4.3,glass,12)
    box("Acrylic styling block",(1.64,.45,.45),(.63,.63,.90),glass,props,.02)
    sphere("Crystal globe",(1.64,.45,1.12),.22,glass)
    sphere("Crystal droplet",(1.45,-.8,.12),.12,glass)
    # Stylized blossoms made from five individually modeled petals.
    petal=mat("Petal satin",(.95,.53,.54),0,.43)
    stem=mat("Botanical stem",(.24,.10,.04),0,.48)
    for k in range(3):
        x=-1.8+.21*k;h=1.55+.29*k
        o=box("Botanical stem",(x,.35,h/2),(.026,.026,h),stem,props,.01)
        o.rotation_euler[1]=-.15+.14*k
        for j in range(5):
            a=j*2*pi/5
            o=sphere("Blossom petal",(x+.13*cos(a),.32,h+.13*sin(a)),.13,petal,props,(.85,.36,1.16))
            o.rotation_euler[1]=a
        sphere("Blossom center",(x,.22,h),.065,gold)
    bottle(.65,mat("Frosted cream ceramic",(.88,.72,.58),0,.26),gold,ink,"ROSÉ","BOTANICAL SERUM")
    area("Daylight key",(-4,-2,6),1600,(1,.82,.68),3)
    area("Soft fill",(3,-2,4),650,(1,.9,.83),4)
    area("Rim",(1,3,5),1250,(1,.73,.65),3)
elif kind=="neon":
    navy=mat("Midnight navy",(.008,.015,.035),.42,.24)
    metal=mat("Anodized graphite",(.035,.052,.085),.78,.27)
    cyan=mat("Cyan LED",(.01,.45,.65),.15,.25,0,(.01,.75,1),5)
    magenta=mat("Magenta LED",(.6,.015,.24),.15,.25,0,(1,.015,.35),5)
    cyclorama(navy)
    box("Base platform",(0,0,.14),(3.25,2.5,.28),metal)
    box("Luminous lower reveal",(0,0,.05),(3.30,2.55,.045),magenta)
    cyl("Crystal turntable",(0,0,.40),1.27,.22,glass,setcol,.025)
    cyl("Cyan halo under crystal",(0,0,.29),1.24,.045,cyan,setcol,.015)
    arc("Cyan halo left",(0,1.35,1.68),1.7,pi/2,pi*1.5,.029,cyan)
    arc("Magenta halo right",(0,1.35,1.68),1.7,-pi/2,pi/2,.029,magenta)
    flutes(-3,-2,1.8,4.3,metal,13)
    for x in [-2.5,-2.15,2.12,2.45]:
        box("Vertical light bar",(x,1.7,2.1),(.035,.06,3.7),cyan if x<0 else magenta,setcol,.008)
    box("Side cube",(1.9,.7,.48),(.64,.76,.96),metal,props)
    sphere("Crystal globe",(-1.88,.45,.35),.35,glass)
    # Replaceable premium portable speaker, with grille and machined detailing.
    z=.51
    box("Speaker enclosure",(0,0,z+.52),(1.52,.71,1.04),metal,product,.17)
    box("Front grille",(0,-.36,z+.52),(1.33,.07,.80),navy,product,.11)
    for row in range(13):
        for col in range(23):
            x=(col-11)*.052;zz=z+.52+(row-6)*.052
            cyl("Grille perforation",(x,-.40,zz),.011,.009,ink,product,.001,(pi/2,0,0))
    box("Status indicator",(0,-.409,z+.11),(.20,.014,.022),cyan,product,.009)
    cyl("Volume knob",(.48,0,z+1.05),.14,.08,metal,product,.018)
    text("Brand","P U L S E",(0,-.414,z+.88),.09,white)
    area("Cyan key",(-3,-2,3),850,(.08,.68,1),2.6,size_y=3)
    area("Magenta rim",(3,1.5,3.8),1250,(1,.04,.32),2.5,size_y=3)
    area("Neutral overhead",(0,0,5.4),650,(.85,.91,1),3)
    area("Neutral front",(0,-4,2.5),150,(.9,.95,1),3)
else: raise ValueError(kind)

s.camera=camera("Hero camera",(.65,-7.9,3.6),(0,0,1.42),48)
camera("Wide set camera",(5.6,-9.5,6.2),(0,0,1.65),35)
# Store a render-ready editable scene. Product and set are separate collections.
s.render.filepath="//"+kind+".png"
bpy.ops.wm.save_as_mainfile(filepath=str(out/(kind+".blend")))
s.render.filepath=str(out/(kind+".png"))
bpy.ops.render.render(write_still=True)
if not (out/(kind+".png")).is_file(): raise RuntimeError("Missing render")
