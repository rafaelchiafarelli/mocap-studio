import bpy,gzip,math,random,sys,os,numpy as np
from mathutils import Vector,noise
from mathutils.bvhtree import BVHTree
from math import radians as rd
# Uso: python3 close_cena.py LARGURA ALTURA AMOSTRAS saida.png [cena.blend]
# Precisa do bpy 5.2.2 (pip install bpy==5.2.2) e dos dados do MPFB2:
#   MPFB_DATA=/caminho/mpfb2/src/mpfb/data/
W,H,S,OUT=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),os.path.abspath(sys.argv[4])
random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
D=os.path.join(os.environ.get('MPFB_DATA','mpfb2/src/mpfb/data'),'')
co=[];groups={};g=None
for l in open(D+'3dobjs/base.obj'):
    if l.startswith('v '): co.append([float(c) for c in l.split()[1:4]])
    elif l.startswith('g '): g=l.split()[1];groups.setdefault(g,[])
    elif l.startswith('f '): groups[g].append([int(t.split('/')[0])-1 for t in l.split()[1:]])
co=np.array(co)
def tg(p,w):
    for l in gzip.open(D+'targets/'+p+'.target.gz','rt'):
        if l[0]=='#' or not l.strip(): continue
        i,x,y,z=l.split()[:4];co[int(i)]+=w*np.array([float(x),float(y),float(z)])
for e,w in (('african',.38),('caucasian',.34),('asian',.28)): tg(f'macrodetails/{e}-female-young',w)
tg('macrodetails/universal-female-young-averagemuscle-averageweight',1)
for s in('left','right'):
    tg(f'expression/units/caucasian/eye-{s}-closure',.20)
    tg(f'expression/units/caucasian/eyebrows-{s}-down',.18)
tg('expression/units/caucasian/mouth-compression',.30)
tg('mouth/mouth-upperlip-volume-decr',.55);tg('mouth/mouth-lowerlip-volume-decr',.45);tg('mouth/mouth-scale-horiz-incr',.30)
tg('head/head-age-incr',.22);tg('head/head-fat-decr',.25)
tg('expression/units/caucasian/eyebrows-left-inner-up',.12)
P=np.stack([co[:,0],-co[:,2],co[:,1]],1)*.1
def idx(n): return sorted({i for f in groups[n] for i in f})
eL=P[idx('helper-l-eye')];eR=P[idx('helper-r-eye')]
cL=(eL.max(0)+eL.min(0))/2;cR=(eR.max(0)+eR.min(0))/2
mid=(cL+cR)/2;P-=mid;cL-=mid;cR-=mid
re=(eL.max(0)-eL.min(0))[0]/2
print('eyes',cL,cR,re)
def mesh(n,v,f,m=None,smooth=True,sub=0):
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(a) for a in v],[],f);me.update()
    o=bpy.data.objects.new(n,me);sc.collection.objects.link(o)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if m: me.materials.append(m)
    if sub: q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=sub
    return o
def part(n,faces,m,sub=0,off=0):
    us=sorted({i for f in faces for i in f});mp={a:b for b,a in enumerate(us)}
    return mesh(n,P[us],[[mp[i] for i in f] for f in faces],m,True,sub)
def mat(n,c,r=.5,met=0,em=None,es=0,**k):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=met
    if em: b.inputs['Emission Color'].default_value=(*em,1);b.inputs['Emission Strength'].default_value=es
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def nd(m,t,**k):
    n=m.node_tree.nodes.new(t)
    for a,v in k.items():
        if a in n.inputs: n.inputs[a].default_value=v
        else: setattr(n,a,v)
    return n
def bump(m,layers,dist=.001):
    L=m.node_tree.links;b=m.node_tree.nodes['Principled BSDF'];tc=nd(m,'ShaderNodeTexCoord');prev=None
    for sc_,st,ty in layers:
        t=nd(m,'ShaderNodeTexVoronoi' if ty=='v' else 'ShaderNodeTexNoise');t.inputs['Scale'].default_value=sc_
        if ty=='n': t.inputs['Detail'].default_value=6
        L.new(tc.outputs['Object'],t.inputs['Vector']);q=nd(m,'ShaderNodeBump');q.inputs['Strength'].default_value=st;q.inputs['Distance'].default_value=dist
        L.new(t.outputs[0],q.inputs['Height'])
        if prev: L.new(prev.outputs[0],q.inputs['Normal'])
        prev=q
    L.new(prev.outputs[0],b.inputs['Normal']);return tc
# --- pele
body=[f for f in groups['body'] if P[f,2].mean()>-.21 and not(P[f,2].mean()<-.10 and abs(P[f,0].mean())>.055)]
mouthz=-.072
skin=mat('pele',(.40,.215,.14),.46,Subsurface_Weight=.22,Subsurface_Scale=.006)
skin.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value=(1,.35,.2)
tc=bump(skin,[(900,.22,'v'),(260,.16,'n'),(60,.08,'n')],.0006)
me=part('rosto',body,skin,2)
at=me.data.color_attributes.new('cor','FLOAT_COLOR','POINT')
front=[v.co for v in me.data.vertices if abs(v.co.x)<.004 and v.co.y<-.0]
nose=min(front,key=lambda v:v.y);print('nose',nose,'minz',min(v.z for v in front),'top',max(v.co.z for v in me.data.vertices))
for v in me.data.vertices:
    c=v.co
    # labios
    d=math.hypot(c.x/.0255,(c.z+.0565+.0035*(1-abs(c.x)/.0255)*(1 if c.z>-.0555 else -1)*0)/(.0098-.0055*min(1,abs(c.x)/.0255)))
    lip=.55*max(0,min(1,(1.0-d)*5)) if c.y<-.015 else 0
    ck=math.exp(-(((abs(c.x)-.04)/.02)**2+((c.z+.035)/.02)**2))*.35
    ns=math.exp(-((c.x/.014)**2+((c.z+.034)/.012)**2))*.25
    ey=math.exp(-(((abs(c.x)-.0285)/.02)**2+((c.z-.002)/.013)**2))*.55
    n=noise.noise(c*90)*.10+noise.noise(c*300)*.07
    b=np.array([.40,.215,.14])*(1+n);b=b*(1-ck-ns)+np.array([.46,.17,.115])*(ck+ns)
    b=b*(1-ey)+np.array([.27,.135,.09])*ey;b=b*(1-lip)+np.array([.27,.115,.085])*lip
    at.data[v.index].color=(*[max(0,float(q)) for q in b],1)
a=nd(skin,'ShaderNodeVertexColor',layer_name='cor');skin.node_tree.links.new(a.outputs[0],skin.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
# --- olhos: olhar para a lista (baixo, lado)
def mix(m,fac,a,b):
    n=nd(m,'ShaderNodeMix',data_type='RGBA');L=m.node_tree.links
    L.new(fac,n.inputs[0])
    for s,v in((6,a),(7,b)):
        if isinstance(v,tuple): n.inputs[s].default_value=(*v,1)
        else: L.new(v,n.inputs[s])
    return n.outputs[2]
eye=mat('olho',(.8,.75,.72),.06,Coat_Weight=1,Coat_Roughness=.02)
tc=nd(eye,'ShaderNodeTexCoord');sp=nd(eye,'ShaderNodeSeparateXYZ');L=eye.node_tree.links;L.new(tc.outputs['Object'],sp.inputs[0])
def gt(m,o,t):
    n=nd(m,'ShaderNodeMath',operation='GREATER_THAN');m.node_tree.links.new(o,n.inputs[0]);n.inputs[1].default_value=t;return n.outputs[0]
nz=nd(eye,'ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1400;L.new(tc.outputs['Object'],nz.inputs['Vector'])
iris=mix(eye,nz.outputs[0],(.025,.011,.006),(.10,.045,.02))
R_=re*1.0
o1=mix(eye,gt(eye,sp.outputs[2],R_*math.cos(rd(30))),(.30,.27,.26),iris)
o2=mix(eye,gt(eye,sp.outputs[2],R_*math.cos(rd(13))),o1,(.002,.002,.002))
L.new(o2,eye.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
target=Vector((.04,-.50,-.135))
for c in(cL,cR):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=R_,location=tuple(c));e=bpy.context.object
    e.rotation_euler=(target-Vector(c)).to_track_quat('Z','Y').to_euler();bpy.ops.object.shade_smooth();e.data.materials.append(eye)
# --- pelos (sobrancelha e cilios) presos a malha
dg=bpy.context.evaluated_depsgraph_get();ev=me.evaluated_get(dg);bv=BVHTree.FromObject(me,dg)
hair=mat('pelo',(.018,.011,.008),.45)
def hairs(n,strands):
    cu=bpy.data.curves.new(n,'CURVE');cu.dimensions='3D';cu.bevel_depth=1;cu.bevel_resolution=1
    for pts,r in strands:
        s=cu.splines.new('POLY');s.points.add(len(pts)-1)
        for i,p in enumerate(pts): s.points[i].co=(*p,1);s.points[i].radius=r*(1-.85*i/(len(pts)-1))
    o=bpy.data.objects.new(n,cu);sc.collection.objects.link(o);cu.materials.append(hair)
def hit(x,z):
    h=bv.ray_cast(Vector((x,-.2,z)),Vector((0,1,0)));return h[0],h[1]
br=[]
for sd in(-1,1):
    for _ in range(300):
        t=random.random();x=.0125+.040*t
        zc=.0165+.0085*math.sin(min(1,t*1.25)*math.pi*.56)-.0075*max(0,t-.6)/.4
        wd=.0029*(1-.75*max(0,t-.35)/.65);z=zc+random.gauss(0,.5)*wd
        ang=rd(78-70*min(1,t*1.9)-22*max(0,t-.55)+random.gauss(0,9));ln_=random.uniform(.005,.0085)
        pts=[]
        for k in range(5):
            u=k/4*ln_;p,nn=hit(sd*(x+math.cos(ang)*u),z+math.sin(ang)*u*.8)
            if p: pts.append(p+nn*(.0002+.0007*math.sin(u/ln_*2.6)))
        if len(pts)==5: br.append((pts,.0001))
hairs('sobrancelha',br)
la=[]
for nme,up in(('1',1),('2',-1)):
    for sd in('l','r'):
        for f in groups[f'helper-{sd}-eyelashes-{nme}']:
            q=[Vector(P[i]) for i in f]
            if len(q)<4: continue
            c=Vector(cL if sd=='l' else cR)
            q.sort(key=lambda v:(v-c).length);i0,i1,o0,o1_=q
            if (o0-i0).length>(o1_-i0).length: o0,o1_=o1_,o0
            for _ in range(5 if up>0 else 2):
                t=random.random();a_=i0.lerp(i1,t);b_=o0.lerp(o1_,t)
                k=.8 if up>0 else .45;m_=a_.lerp(b_,.5*k)
                la.append(([a_,m_+Vector((0,0,-.0008*up)),a_.lerp(b_,k)],.00011))
print('cilios',len(la))
hairs('cilios',la)
# --- touca: copia da cabeca com abertura
cap=mat('touca',(.022,.027,.042),.85,Sheen_Weight=.4);bump(cap,[(1500,.35,'n'),(45,.35,'n')],.002)
def isface(f):
    c=P[f].mean(0);return (c[0]/.063)**2+((c[2]+.028)/.088)**2<1 and c[1]<.055
em_=ev.to_mesh();Q=np.array([v.co[:] for v in em_.vertices])
def isf(p):
    c=Q[list(p)].mean(0);return (c[0]/.0625)**2+((c[2]+.030)/.086)**2<1 and c[1]<.055
cf=[list(p.vertices) for p in em_.polygons if not isf(p.vertices)]
us=sorted({i for f in cf for i in f});mp={a:b for b,a in enumerate(us)}
co_=mesh('touca',Q[us],[[mp[i] for i in f] for f in cf],cap)
q=co_.modifiers.new('sm','SMOOTH');q.iterations=12;q.factor=.5;q=co_.modifiers.new('e','DISPLACE');q.strength=.0075;q.mid_level=0;q=co_.modifiers.new('so','SOLIDIFY');q.thickness=.005;q.offset=1
white=mat('traje',(.55,.57,.60),.75);bump(white,[(1800,.25,'n'),(26,.5,'n'),(9,.6,'n')],.006)
plast=mat('plastico',(.50,.52,.55),.32,Coat_Weight=.5)
tcp=nd(plast,'ShaderNodeTexCoord');nn=nd(plast,'ShaderNodeTexNoise');nn.inputs['Scale'].default_value=22;nn.inputs['Detail'].default_value=10;plast.node_tree.links.new(tcp.outputs['Object'],nn.inputs['Vector'])
rp=nd(plast,'ShaderNodeMapRange');rp.inputs[1].default_value=.35;rp.inputs[2].default_value=.7;rp.inputs[3].default_value=.2;rp.inputs[4].default_value=.6;plast.node_tree.links.new(nn.outputs[0],rp.inputs[0]);plast.node_tree.links.new(rp.outputs[0],plast.node_tree.nodes['Principled BSDF'].inputs['Roughness'])
plast.node_tree.links.new(mix(plast,rp.outputs[0],(.60,.62,.65),(.36,.37,.39)),plast.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
metal=mat('metal',(.35,.37,.40),.3,1);dark=mat('escuro',(.02,.022,.03),.5)
for sd in(-1,1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.034,depth=.022,location=(sd*.085,.075,-.025),rotation=(0,rd(90),0));e=bpy.context.object;e.data.materials.append(dark)
    q=e.modifiers.new('b','BEVEL');q.width=.007;q.segments=4;bpy.ops.object.shade_smooth()
hairs('mic',[([Vector((-.088,.06,-.04)),Vector((-.082,.015,-.066)),Vector((-.062,-.022,-.078)),Vector((-.036,-.043,-.077)),Vector((-.024,-.048,-.074))],.0024)])
bpy.ops.mesh.primitive_uv_sphere_add(radius=.0065,location=(-.022,-.049,-.073),scale=(1.5,1,1));bpy.context.object.data.materials.append(dark)
# --- capacete
Hc=Vector((0,.062,.0));HR=.163;A0=62
def cap_sphere(n,a0,a1,r,m,seg=128,rg=48):
    v=[];f=[]
    for i in range(rg+1):
        a=rd(a0+(a1-a0)*i/rg)
        for j in range(seg):
            t=2*math.pi*j/seg;v.append((Hc.x+r*math.sin(a)*math.cos(t),Hc.y-r*math.cos(a),Hc.z+r*math.sin(a)*math.sin(t)))
    for i in range(rg):
        for j in range(seg): f.append([i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j])
    return mesh(n,v,f,m)
h=cap_sphere('casco',A0,178,HR,plast);q=h.modifiers.new('s','SOLIDIFY');q.thickness=.014
pad=mat('forro',(.17,.18,.215),.9);bump(pad,[(1300,.3,'n'),(40,.3,'n')],.002)
cap_sphere('forro',A0+3,178,HR-.016,pad)
for al,n_,sz in((88,14,.030),(118,11,.032)):
    for i in range(n_):
        t=2*math.pi*(i+(.5 if al>100 else 0))/n_;a=rd(al);d=Vector((math.sin(a)*math.cos(t),-math.cos(a),math.sin(a)*math.sin(t)))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,radius=1,location=Hc+d*(HR-.017));e=bpy.context.object
        e.scale=(sz,sz*1.05,.011);e.rotation_euler=d.to_track_quat('Z','Y').to_euler();bpy.ops.object.shade_smooth();e.data.materials.append(pad)
strip=mat('fita de luz',(0,0,0),em=(.70,.84,1),es=14)
for t0 in(rd(62),rd(118)):
    for k in range(7):
        t=t0+rd(4.2)*(k-3);a=rd(A0+9);d=Vector((math.sin(a)*math.cos(t),-math.cos(a),math.sin(a)*math.sin(t)))
        bpy.ops.mesh.primitive_cube_add(size=1,location=Hc+d*(HR-.019),scale=(.008,.004,.003));e=bpy.context.object;e.rotation_euler=d.to_track_quat('Z','Y').to_euler();e.data.materials.append(strip)
for x_,z_,e_ in((-.070,.092,.26),(.070,.092,.15),(-.108,-.03,.05),(.108,-.03,.07)):
    l=bpy.data.lights.new('interna','POINT');l.energy=e_;l.color=(.66,.82,1);l.shadow_soft_size=.006;o=bpy.data.objects.new('interna',l);sc.collection.objects.link(o);o.location=(x_,.045,z_);o.visible_glossy=False
def torus(r,t,loc,rot,m):
    bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=t,major_segments=160,minor_segments=24,location=loc,rotation=rot);bpy.ops.object.shade_smooth();bpy.context.object.data.materials.append(m);return bpy.context.object
rr=HR*math.sin(rd(A0));ry=Hc.y-HR*math.cos(rd(A0))
torus(rr,.0085,(0,ry,Hc.z),(rd(90),0,0),plast);torus(rr-.007,.0035,(0,ry-.006,Hc.z),(rd(90),0,0),dark)
for i in range(16):
    t=2*math.pi*(i+.5)/16
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.0034,depth=.004,location=(math.cos(t)*(rr+.001),ry-.0085,Hc.z+math.sin(t)*(rr+.001)),rotation=(rd(90),0,0));bpy.context.object.data.materials.append(metal)
vis=bpy.data.materials.new('visor');vis.use_nodes=True;N=vis.node_tree;N.nodes.clear()
ou=N.nodes.new('ShaderNodeOutputMaterial');mx=N.nodes.new('ShaderNodeMixShader');tr=N.nodes.new('ShaderNodeBsdfTransparent');gl=N.nodes.new('ShaderNodeBsdfGlossy');fr=N.nodes.new('ShaderNodeFresnel')
tr.inputs[0].default_value=(.90,.93,.96,1);gl.inputs['Roughness'].default_value=.012;fr.inputs[0].default_value=1.62
N.links.new(fr.outputs[0],mx.inputs[0]);N.links.new(tr.outputs[0],mx.inputs[1]);N.links.new(gl.outputs[0],mx.inputs[2]);N.links.new(mx.outputs[0],ou.inputs[0])
cap_sphere('visor',.01,A0,HR-.003,vis).data.flip_normals()
# --- gola e traje
torus(.134,.011,(0,.066,-.147),(rd(-6),0,0),metal);torus(.143,.009,(0,.066,-.165),(rd(-6),0,0),plast);torus(.136,.004,(0,.066,-.132),(rd(-6),0,0),dark)
for i in range(22):
    t=2*math.pi*i/22;bpy.ops.mesh.primitive_cube_add(size=.012,location=(math.cos(t)*.146,.066+math.sin(t)*.146,-.149),rotation=(0,0,t));bpy.context.object.data.materials.append(metal if i%3 else dark)
v=[];f=[];U,Vv=160,60
for i in range(Vv+1):
    s=i/Vv;z=-.172-.34*s**1.5
    rx=.142+.185*min(1,s*2.2)**.6;ryy=.142+.05*min(1,s*2)
    for j in range(U):
        t=2*math.pi*j/U;p=Vector((math.cos(t)*rx,.08+math.sin(t)*ryy,z));
        w=noise.noise(Vector((p.x*9,p.y*9,p.z*26)))*.016+noise.noise(Vector((p.x*30,p.y*22,p.z*60)))*.006
        k=1+w/.2*min(1,s*6);v.append((p.x*k,.08+(p.y-.08)*k,z+w*.6*min(1,s*6)))
for i in range(Vv):
    for j in range(U): f.append([i*U+j,(i+1)*U+j,(i+1)*U+(j+1)%U,i*U+(j+1)%U])
mesh('tronco',v,f,white).visible_glossy=False
# --- cabine
wall=mat('parede',(.035,.032,.05),.55);bump(wall,[(14,.3,'n')],.004)
def bx(x,y,z,w,d,hh,m,b=.004):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z),scale=(w,d,hh));e=bpy.context.object;e.data.materials.append(m);bpy.ops.object.transform_apply(location=False)
    q=e.modifiers.new('b','BEVEL');q.width=b;q.segments=2;return e
bx(0,1.15,0,3,.05,2,wall)
cold=mat('led',(0,0,0),em=(.55,.72,1),es=6);cold2=mat('led2',(0,0,0),em=(.45,.6,.9),es=1.6)
for sd in(-1,1):
    for r_ in range(4):
        for c_ in range(3):
            X=sd*(.30+c_*.2);Z=.36-r_*.2;bx(X,1.06-.05*c_,Z,.18,.12,.17,wall,.01)
            for k in range(random.randint(3,9)):
                m=random.choice([cold,cold2,metal,metal,dark,metal]);bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.0065,location=(X-.06+.03*(k%5),.995-.05*c_,Z+.05-.045*(k//5)));bpy.context.object.data.materials.append(m)
    hairs('cabo',[([Vector((sd*.95,1,.5)),Vector((sd*.6,.85,.15)),Vector((sd*.5,.8,-.2)),Vector((sd*.7,.7,-.6))],.018)])
bx(0,.34,.02,.34,.10,.5,dark,.04)
# --- lista real, que ilumina e reflete no visor
bpy.ops.object.empty_add(location=(.265,-.50,-.20));em=bpy.context.object
em.rotation_euler=(Vector((0,0,-.02))-em.location).to_track_quat('Z','Y').to_euler()
def child(o): o.parent=em
sc_c=mat('tela',(0,0,0),em=(.10,.17,.30),es=.5);ci=mat('tcold',(0,0,0),em=(.62,.80,1),es=5);am=mat('ambar',(0,0,0),em=(1,.40,.035),es=16)
bpy.ops.mesh.primitive_plane_add(size=1);p=bpy.context.object;p.scale=(.30,.20,1);p.data.materials.append(sc_c);child(p)
for i,(t,ok) in enumerate([('PRESSURIZAÇÃO',1),('COMBUSTÍVEL',1),('COMUNICAÇÃO',0),('TRAJETÓRIA',1)]):
    y=.065-i*.044;m=ci if ok else am
    bpy.ops.object.text_add(location=(-.085,y-.011,.002));x=bpy.context.object;x.data.body=t;x.data.size=.032;x.data.materials.append(m);child(x)
    for dx,dy,w,hh in((0,.013,.03,.004),(0,-.013,.03,.004),(.013,0,.004,.03),(-.013,0,.004,.03))+(((0,0,.016,.016),) if ok else ()):
        bpy.ops.mesh.primitive_plane_add(size=1,location=(-.115+dx,y+dy,.002));x=bpy.context.object;x.scale=(w,hh,1);x.data.materials.append(m);child(x)
def area(loc,to,size,e,c):
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.size=size;l.color=c;o=bpy.data.objects.new('a',l);sc.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_glossy=False;return o
LT=[area((-.56,-.36,-.13),(0,0,-.03),.06,9.5,(.72,.85,1)),area((-.75,.55,.45),(0,.05,.05),.3,20,(.62,.78,1)),area((.8,.6,.25),(0,.06,0),.2,9,(.5,.55,1)),area((0,.3,1),(0,1.1,0),.6,.3,(.55,.6,1))]
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.025,.05,1);w.node_tree.nodes['Background'].inputs[1].default_value=.12
cam=bpy.data.cameras.new('c');cam.lens=112;co2=bpy.data.objects.new('c',cam);sc.collection.objects.link(co2);sc.camera=co2
co2.location=(-.36,-1.36,-.06);co2.rotation_euler=(Vector((0.0,.02,-.012))-co2.location).to_track_quat('-Z','Y').to_euler()
cam.dof.use_dof=True;cam.dof.focus_distance=1.40;cam.dof.aperture_fstop=4
r=sc.render;r.engine='CYCLES';r.resolution_x=W;r.resolution_y=H;r.filepath=OUT;r.threads_mode='AUTO'
c=sc.cycles;c.samples=S;c.use_denoising=True;c.use_adaptive_sampling=True;c.adaptive_threshold=.02;c.max_bounces=7;c.transparent_max_bounces=12;c.sample_clamp_indirect=4
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.25
from bpy_extras.object_utils import world_to_camera_view as wc
import json
bpy.context.view_layer.update()
pj=lambda p:(lambda q:[q.x*W,(1-q.y)*H])(wc(sc,co2,Vector(p)))
json.dump({k:pj(p) for k,p in dict(el=(cL[0],-.014,0),er=(cR[0],-.014,0),mo=(0,-.034,-.057),ml=(-.025,-.02,-.057)).items()},open(os.path.splitext(OUT)[0]+'_pontos.json','w'))
if __name__=='__main__':
    bpy.ops.render.render(write_still=True)
    if len(sys.argv)>5: bpy.ops.wm.save_as_mainfile(filepath=sys.argv[5],compress=True)
