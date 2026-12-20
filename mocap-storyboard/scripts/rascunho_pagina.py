# Uso: python3 rascunho_pagina.py saida.svg  (rascunho 2D da pagina, sem Blender)
import math,random
random.seed(7)
K,N,V,M,L,A='#0E0F14','#2B3A5C','#4A4560','#7C8494','#C9D6E6','#F2A63B'
o=[]
def P(d,f,s='none',w=0,x=''): return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {x}/>'
def poly(p,f,s=K,w=2,x=''): return P('M'+'L'.join(f'{a:.1f},{b:.1f} ' for a,b in p)+'Z',f,s,w,x)
def R(x,y,w,h,f,s='none',sw=0,e=''): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" stroke="{s}" stroke-width="{sw}" {e}/>'
def C(x,y,r,f,e=''): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" {e}/>'
def ln(x1,y1,x2,y2,c=K,w=2,e=''): return P(f'M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}','none',c,w,e)
def hatch(x,y,w,h,n,ang=0.5,c=K,sw=2.5):
    s=''
    for i in range(n):
        a=x+random.random()*w;b=y+random.random()*h;l=random.uniform(18,70)
        s+=ln(a,b,a+l*math.cos(ang),b+l*math.sin(ang),c,random.uniform(.8,sw))
    return s
def panel(i,x,y,w,h,body,tone=True):
    t=f'<rect width="{w}" height="{h}" fill="url(#dots)" opacity=".16"/>' if tone else ''
    o.append(f'<clipPath id="c{i}"><rect width="{w}" height="{h}"/></clipPath><g transform="translate({x},{y})"><g clip-path="url(#c{i})">{body}{t}<rect width="{w}" height="{h}" filter="url(#grain)" opacity=".22"/></g></g>')
ink=lambda s,k='ink':f'<g filter="url(#{k})">{s}</g>'

# ---------- 1 centro espacial
F=1472;pt=math.radians(4.5)
def pr(x,y,z):
    Y=y+200;Z=z-40
    d=Y*math.cos(pt)-Z*math.sin(pt);u=Y*math.sin(pt)+Z*math.cos(pt)
    return 750+F*x/d,310-F*u/d
def box(x,y,w,d,h,c=('#8b95ab','#3d4a6b','#171b29','#59668a'),s=K,sw=2):
    r=''
    a=lambda X,Y,Z:pr(X,Y,Z)
    r+=poly([a(x,y,h),a(x+w,y,h),a(x+w,y+d,h),a(x,y+d,h)],c[3],s,sw)
    if x>0: r+=poly([a(x,y,0),a(x,y,h),a(x,y+d,h),a(x,y+d,0)],c[0],s,sw)
    if x+w<0: r+=poly([a(x+w,y,0),a(x+w,y,h),a(x+w,y+d,h),a(x+w,y+d,0)],c[2],s,sw)
    r+=poly([a(x,y,0),a(x+w,y,0),a(x+w,y,h),a(x,y,h)],c[1],s,sw)
    return r
hz=310-F*math.tan(pt)
b=R(0,0,1500,620,'#131728')
for _ in range(90): b+=C(random.random()*1500,random.random()*150,random.choice([.8,1.2,1.8]),L,'opacity=".7"')
b+=C(250,70,26,L)+C(262,64,24,'#131728')
g=P(f'M0,{hz-45} L120,{hz-80} 260,{hz-50} 420,{hz-105} 600,{hz-58} 760,{hz-88} 900,{hz-40} 1100,{hz-70} 1300,{hz-35} 1500,{hz-82} L1500,{hz+40} 0,{hz+40}Z','#0c0e16','#3b4a70',2.5)
g+=poly([(0,hz),(1500,hz),(1500,620),(0,620)],'#1d2540','none',0)
city=[]
for _ in range(230):
    y=random.uniform(700,2100);x=random.uniform(-.56,.56)*(y+200)
    if abs(F*x/(y+200)+750-1130)<50 and y<1500: continue
    city.append((y,x))
for y,x in sorted(city,reverse=True):
    g+=box(x,y,random.uniform(25,60),30,random.uniform(12,62),('#27304a','#10131f','#0b0d14','#1a2136'),'#07080c',1.2)
# estudio
sx,sy=365,1250
g+=box(sx,sy,62,40,72,('#4c5a7c','#1a2136','#0b0d14','#33405f'))
for i in range(6):
    for j in range(7):
        q=[pr(sx+4+i*9.6,sy,5+j*9.4),pr(sx+10.5+i*9.6,sy,5+j*9.4),pr(sx+10.5+i*9.6,sy,11+j*9.4),pr(sx+4+i*9.6,sy,11+j*9.4)]
        g+=poly(q,'#f2f7ff','none',0)
# patio
def gp(p,c,s='none',w=0): return poly([pr(*q) for q in p],c,s,w)
g+=gp([(-260,60,0),(260,60,0),(330,420,0),(-330,420,0)],'#33405f')
g+=gp([(-14,-120,0),(14,-120,0),(14,480,0),(-14,480,0)],'#4a5878')
g+=gp([(-300,95,0),(300,95,0),(300,112,0),(-300,112,0)],'#4a5878')
for i in range(-10,24): g+=gp([(-.7,i*22,0),(.7,i*22,0),(.7,i*22+10,0),(-.7,i*22+10,0)],'#8793b0')
def lamp(x,y):
    c=pr(x,y,0);t=pr(x,y,13);k=F/(y+200)
    return f'<ellipse cx="{c[0]:.0f}" cy="{c[1]:.0f}" rx="{17*k:.0f}" ry="{3.6*k:.0f}" fill="#93a3c4" opacity=".75"/>'+ln(*c,*t,K,3)+C(t[0],t[1],4.5,'#fff')+C(t[0],t[1],15,L,'opacity=".25"')
def arch(x,y,w,d,h):
    r='';n=14
    pf=[(x+w/2-w/2*math.cos(math.pi*i/n),h*.42+h*.58*math.sin(math.pi*i/n)) for i in range(n+1)];pf=[(x,0)]+pf+[(x+w,0)]
    for i in range(len(pf)-1):
        a,e=pf[i],pf[i+1]
        t=i/len(pf);c='#a9b5cd' if t<.42 else '#65739a' if t<.6 else '#2a3350' if t<.75 else '#121624'
        r+=poly([pr(a[0],y,a[1]),pr(e[0],y,e[1]),pr(e[0],y+d,e[1]),pr(a[0],y+d,a[1])],c,c,1)
    r+=poly([pr(a,y,z) for a,z in pf],'#2b3654',K,3)
    return r
for x,y in [(-150,330),(60,330),(160,330)]: g+=lamp(x,y)
for a in [(-250,300,60,30,14),(-175,300,60,30,14),(150,290,70,30,18)]: g+=box(*a)
g+=arch(-75,190,140,110,62)
# portao aberto, nave dentro
g+=gp([(-32,190,0),(22,190,0),(22,190,46),(-32,190,46)],'#05060a',K,3)
g+=gp([(-8,189,0),(-2,189,0),(-2,189,34),(-5,189,42),(-8,189,34)],L)
g+=gp([(-18,189,0),(-13,189,0),(-13,189,38),(-18,189,38)],'#56648a')
for a in [(-190,170,62,34,15),(-200,90,50,40,12),(110,180,55,40,20),(95,80,38,26,10)]: 
    g+=box(*a)
    for i in range(int(a[2]//9)):
        X=a[0]+3+i*9; lit=random.random()<.1
        g+=gp([(X,a[1],4),(X+4,a[1],4),(X+4,a[1],8),(X,a[1],8)],L if lit else '#0d111d')
for x,y in [(-60,135),(50,135),(-130,45),(36,20)]: g+=lamp(x,y)
for i in range(5): g+=ln(*pr(120+i*9,40,0),*pr(120+i*9,56,0),'#8793b0',1.6)
g+=box(130,42,4.2,8,3,('#aeb9cf','#4c5a7c','#1a2136','#8b95ab'))
# cerca
for i in range(-34,35):
    x=i*5
    if abs(x)>14: g+=ln(*pr(x,-62,0),*pr(x,-62,6),K,3)
for z in (2,4,6):
    g+=ln(*pr(-170,-62,z),*pr(-15,-62,z),K,2)+ln(*pr(15,-62,z),*pr(170,-62,z),K,2)
g+=box(17,-58,9,8,7)+gp([(19,-58,2.6),(24,-58,2.6),(24,-58,5.4),(19,-58,5.4)],L)
g+=hatch(0,430,1500,180,130,.05,'#10131f')+P('M0,620 L0,520 Q160,545 330,620Z',K)+P('M1500,620 L1500,500 Q1330,540 1180,620Z',K)
b+=ink(g,'ink1')
panel(1,100,100,1500,620,b)

# ---------- 2 hangar
b=R(0,0,880,660,'#1b2340');g=''
for i in range(9):
    x=i*110; xt=440+(x-440)*.72
    g+=poly([(x-9,560),(x+9,560),(xt+6,0),(xt-6,0)],'#0f1322','none',0)+ln(x+11,560,xt+8,0,'#4a5a85',2.5)
for y in (80,190,320,450): g+=ln(0,y+12,880,y-8,'#0f1322',9)+ln(0,y+6,880,y-14,'#3b4a70',2)
for x,y in [(90,60),(800,50),(640,28)]: g+=P(f'M{x-45},{y} h90 l-14,-22 h-62Z',K)+f'<ellipse cx="{x}" cy="{y}" rx="42" ry="7" fill="#fff"/>'+P(f'M{x-40},{y+5} L{x-150},560 L{x+150},560 L{x+40},{y+5}Z',L,x='opacity=".09"')
g+=poly([(0,548),(880,548),(880,660),(0,660)],'#2f3d62','none',0)
for x in range(-400,1400,120): g+=ln(440+(x-440)*.55,548,x,660,'#18203a',2.5)
g+=f'<ellipse cx="735" cy="592" rx="110" ry="17" fill="#8fa0c4"/><ellipse cx="300" cy="590" rx="120" ry="15" fill="#6c7ca3"/>'
# nave
g+=poly([(415,585),(425,520),(585,520),(597,585)],'#0b0d14')
g+=P('M400,560 L432,400 L440,545Z','#8d98b0',K,4)+P('M612,560 L578,400 L570,545Z','#1a2036',K,4)
body='M430,540 L448,150 Q462,62 506,26 Q550,62 562,150 L580,540Z'
g+=P(body,'#7C8494',K,5)
g+=P('M430,540 L448,150 Q462,62 506,26 Q482,70 478,150 L472,540Z','#dfe7f2')
g+=P('M580,540 L562,150 Q550,62 506,26 Q528,70 532,150 L540,540Z','#232c48')
g+=P('M448,150 Q506,166 562,150 M441,300 Q506,318 569,300 M436,410 Q506,430 574,410 M431,515 Q506,537 579,515','none',K,3.5)
for y in (180,200,325,345,440,460): g+=P(f'M{446-(y-150)*.045},{y} q60,16 {118+(y-150)*.09},0','none','#3a4461',1.5)
g+=R(488,215,34,50,'#12172a',K,3,'rx="8"')
g+=poly([(466,470),(520,474),(520,500),(465,496)],'#2f6b57',K,2)+C(493,485,9,'#d8c25a')
g+=P('M470,540 L462,582 L500,582 L494,540Z M520,540 L514,582 L552,582 L544,540Z','#2a3350',K,4)
# torre
tl=lambda y:(212+(560-y)*.05,338-(560-y)*.03)
for i in range(10):
    y1=560-i*58;y2=y1-58;a,c=tl(y1);d,e=tl(y2)
    g+=ln(a,y1,e,y2,'#0b0d14',6)+ln(c,y1,d,y2,'#0b0d14',6)+ln(a,y1,c,y1,'#56648a',7)+ln(a,y1+4,c,y1+4,K,4)
for k in (0,1): g+=ln(tl(570)[k],570,tl(-10)[k],-10,K,15)+ln(tl(570)[k]-2,570,tl(-10)[k]-2,-10,'#7c8bb0',4)
g+=poly([(322,232),(490,226),(490,244),(322,252)],'#56648a',K,3)
for i in range(7): g+=ln(330+i*23,230,342+i*23,200,K,2.5)
g+=ln(325,202,488,198,K,3)
g+=R(246,268,64,96,'#f4f8ff',K,5)+C(278,316,95,L,'opacity=".16"')
g+=P('M262,364 L264,322 Q278,308 292,322 L295,364Z','#4c5a7c',K,2)+C(278,306,13,'#7C8494','stroke="#0E0F14" stroke-width="2"')+R(268,325,20,20,'#2a3350',K,1.5)
g+=ln(278,268,278,0,K,3)+ln(267,364,267,268,K,2)
# primeiro plano
g+=R(20,560,96,78,'#1c2440',K,4)+R(26,566,30,66,'#3a4868')+R(96,586,80,56,'#121726',K,4)+R(40,512,62,48,'#2a3552',K,4)+R(45,517,18,38,'#56648a')
g+=P('M630,600 l8,36 h30 l8,-36Z','#56648a',K,3)+ln(664,606,690,520,K,5)+P('M630,600 q22,-30 46,0','none',K,2.5)
# quem filma
g+=P('M716,606 L722,556 L718,520 Q720,502 737,500 Q754,502 756,520 L753,556 L760,606 L742,606 L738,566 L732,606Z','#171c2e',K,2)+P('M718,520 Q720,502 737,500 L732,560 L722,556Z','#8fa0c4')
g+=C(736,489,12,'#171c2e')+P('M724,488 a12,12 0 0 1 12,-12 l-2,12Z','#8fa0c4')
g+=P('M724,514 L708,498 L704,482 M748,514 L722,502 L710,484','none',K,9)+P('M724,512 L708,497 L704,484','none','#6c7ca3',3)+R(694,470,20,11,K,'#8fa0c4',1.5)
g+=hatch(0,560,880,95,60,.04,'#131829')+hatch(540,380,40,150,14,1.3)
b+=ink(g);panel(2,100,760,880,660,b)

# ---------- 3 cabine
b=R(0,0,580,660,'#1a1a2b');g=''
g+=poly([(60,40),(520,40),(470,215),(110,215)],'#2B3A5C',K,12)+poly([(290,40),(520,40),(470,215),(290,215)],'#22304f','none',0)+ln(290,40,290,215,K,16)
g+=P('M130,215 L150,60 M190,215 L200,50 M350,215 L345,50','none','#56648a',5)+C(405,85,13,'#fff')+C(405,85,40,L,'opacity=".25"')
g+=poly([(0,0),(60,40),(110,215),(60,660),(0,660)],'#2a2840',K,5)+poly([(580,0),(520,40),(470,215),(520,660),(580,660)],'#1f1e30',K,5)
g+=poly([(110,215),(470,215),(540,400),(40,400)],'#4A4560',K,5)
def scr(p,n):
    s=poly(p,'#9fb6d6',K,6);(x1,y1),(x2,y2),(x3,y3),(x4,y4)=p
    for i in range(n):
        t=(i+1)/(n+1);f=random.uniform(.4,.85);l=(x1+(x4-x1)*t,y1+(y4-y1)*t);r=(x2+(x3-x2)*t,y2+(y3-y2)*t)
        s+=ln(l[0]+(r[0]-l[0])*.1,l[1],l[0]+(r[0]-l[0])*f,l[1]+(r[1]-l[1])*f,'#2B3A5C',4)
    return s
g+=scr([(132,235),(222,235),(212,305),(112,305)],4)+scr([(240,235),(340,235),(346,305),(234,305)],4)+scr([(358,235),(448,235),(470,305),(366,305)],3)
for r in range(3):
    for i in range(22):
        x=90-r*12+i*(19+r*1.2);c=random.choice(['#7C8494','#7C8494','#2a2840','#C9D6E6'])
        g+=R(x,325+r*22,10,9,c,K,2)
for k in range(5):
    y=270+k*72;g+=poly([(12,y),(72-k*4,y+6),(68-k*4,y+54),(12,y+58)],'#4A4560',K,4)+C(30,y+20,6,L if k%2 else M)+C(50,y+22,6,M)+ln(22,y+42,56,y+42,M,4)
    g+=poly([(568,y),(508+k*4,y+6),(512+k*4,y+54),(568,y+58)],'#35324a',K,4)+C(548,y+20,6,M)+C(530,y+22,6,L if k==1 else M)
g+=P('M0,90 Q80,170 40,300 M14,60 Q110,160 62,280 M580,120 Q500,200 545,300 M566,60 Q490,170 528,290','none',K,9)+P('M0,86 Q78,168 38,298 M580,116 Q502,198 547,298','none','#5d6a8c',2.5)
# silhueta
g+=P('M120,660 L130,520 Q140,440 205,420 L375,420 Q440,440 450,520 L460,660Z','#23223a',K,6)+P('M130,520 Q140,440 205,420 L230,420 Q160,450 152,530 L146,660 L120,660Z','#C9D6E6')+P('M450,520 Q440,440 375,420 L358,420 Q424,450 432,530 L440,660 L460,660Z','#7C8494')
g+=C(290,345,92,'#191a2a','stroke="#0E0F14" stroke-width="7"')+P('M203,370 A92,92 0 0 1 290,253 A92,92 0 0 1 377,370 A84,80 0 0 0 290,268 A84,80 0 0 0 203,370Z','#dfe7f2')+P('M250,425 h80 v22 h-80Z','#4A4560',K,4)
g+=P('M178,660 L190,500 Q200,462 240,458 L340,458 Q380,462 390,500 L402,660Z',K,'#3a4868',4)+P('M215,660 L222,500 M365,660 L358,500','none','#2a3350',5)+R(262,480,56,14,'#2a3350')
g+=P('M455,540 Q500,480 470,425','none',K,34)+P('M448,540 Q488,485 462,428','none','#7C8494',7)+C(466,418,17,'#7C8494','stroke="#0E0F14" stroke-width="4"')
# mala
g+=R(452,540,116,112,'#5b4a4c',K,6,'rx="10"')+R(460,548,36,96,'#8a7376',e='rx="6"')+P('M490,540 v-16 h40 v16','none',K,8)+P('M446,580 h128 M446,616 h128','none',K,10)+R(500,572,20,16,M,K,3)+R(500,608,20,16,M,K,3)
g+=hatch(60,420,60,200,24,1.4)+hatch(150,460,280,190,30,1.3,'#3a4868',2)
b+=ink(g);panel(3,1020,760,580,660,b)

# ---------- 4 close
b=R(0,0,1300,640,'#14131f');g=''
for x,y,w,h in [(30,60,150,90),(40,190,110,200),(1090,40,170,120),(1120,210,140,240),(930,20,90,70)]:
    g+=R(x,y,w,h,'#242238',K,5)+R(x+8,y+8,w*.3,h-16,'#35324a')
    for i in range(int(h/34)): g+=C(x+w*.65,y+24+i*32,6,random.choice(['#56648a','#7C8494','#35324a']))
g+=P('M0,520 Q200,470 300,520 M1300,470 Q1120,440 1020,530','none',K,22)
# ombros + gola
g+=P('M120,640 Q170,520 380,505 L920,505 Q1130,520 1180,640Z','#59627a',K,7)+P('M120,640 Q170,520 380,505 L440,505 Q260,545 236,640Z',L)+P('M900,505 Q1130,520 1180,640 L860,640Z','#1c2036')
g+=P('M330,548 Q650,640 970,548 L960,600 Q650,690 340,600Z','#8f9ab2',K,6)+P('M650,618 Q830,612 970,548 L960,600 Q820,650 650,656Z','#2b3350')
for i in range(9): g+=ln(375+i*69,568+30*math.sin(math.pi*(i+.5)/9),373+i*69,606+32*math.sin(math.pi*(i+.5)/9),K,4)
# capacete
g+=P('M300,330 Q296,20 650,-40 Q1004,20 1000,330 Q996,520 860,580 Q650,640 440,580 Q304,520 300,330Z','#7C8494',K,9)
g+=P('M300,330 Q296,20 650,-40 Q400,40 372,320 Q372,500 470,588 L440,580 Q304,520 300,330Z','#e6edf6')
g+=P('M1000,330 Q1004,20 650,-40 Q890,60 925,320 Q925,500 830,590 L860,580 Q996,520 1000,330Z','#1b2036')
g+=P('M986,250 Q998,400 930,500','none',L,5)
# visor
vis='M392,320 Q392,70 650,56 Q908,70 908,320 Q904,500 800,542 Q650,580 500,542 Q396,500 392,320Z'
o.append(f'<clipPath id="vis"><path d="{vis}"/></clipPath>')
g+=P(vis,'#0b0c13',K,16)
f=''
# touca
f+=P('M478,560 Q440,300 500,190 Q560,96 650,94 Q740,96 800,190 Q860,300 822,560Z','#23263a',K,5)+P('M478,560 Q440,300 500,190 Q530,135 575,115 Q520,200 516,330 L524,560Z','#8b95ab')+P('M650,94 v60','none','#4c5a7c',4)
f+=P('M476,330 q-16,50 4,100 q34,10 42,-10 l-6,-92 q-22,-14 -40,2Z','#4c5a7c',K,5)
# rosto
face='M532,300 Q528,212 580,180 Q650,158 720,180 Q772,212 768,300 Q768,400 728,458 Q690,510 650,512 Q610,510 572,458 Q532,400 532,300Z'
f+=P(face,'#7d5d62',K,5)
# luz de baixo, lado esquerdo
f+=P('M536,330 Q556,350 600,346 Q622,352 622,380 Q604,398 606,424 Q628,438 652,434 L656,508 Q612,512 574,458 Q538,404 536,330Z','#c9a3a0')
f+=P('M560,382 Q572,366 598,372 Q600,398 588,430 Q566,412 560,382Z','#e8cdc6')+P('M606,478 Q630,470 654,474 L655,505 Q626,506 606,478Z','#e8cdc6')
# metade preta
f+=P('M664,166 Q772,190 768,300 Q768,400 728,458 Q690,510 654,512 Q676,480 668,448 Q690,430 676,410 Q690,392 674,368 Q664,330 676,300 Q660,240 664,166Z',K)
f+=P('M690,330 Q716,352 748,336 Q744,392 716,430 Q694,400 690,330Z','#4b3a48')
# testa sombra
f+=P('M532,290 Q528,212 580,180 Q620,166 666,166 Q660,220 672,268 Q630,252 596,256 Q556,262 534,300Z','#4b3a48')
# sobrancelhas
f+=P('M552,282 Q580,256 632,272 L634,281 Q584,272 556,291Z',K)
f+=P('M690,274 Q730,260 756,286 Q726,274 692,283Z','#33283a')
# olho esq (leitor): olhando para baixo
f+=P('M560,316 Q588,294 630,318 Q600,334 574,328Z','#e9e6ea')+C(606,325,12,'#2a1b1c')+C(606,326,6,K)+C(601,327,3,'#fff')
f+=P('M553,318 Q586,290 634,322 Q594,314 566,322Z',K)+P('M574,329 Q600,336 628,320','none',K,2.5)+P('M562,300 Q590,284 628,298','none','#33232b',2.5)
# olho dir
f+=P('M692,318 Q720,298 750,318 Q724,332 692,318Z','#8d93a8')+C(722,325,11,K)+C(717,326,2.6,'#fff')+P('M688,320 Q720,290 756,318 Q722,306 700,320Z',K)
# nariz
f+=P('M640,300 Q634,346 622,372 Q618,390 634,392 Q650,402 668,394','none',K,3.5)+P('M628,384 q10,-8 18,3 q-8,7 -18,-3Z',K)+P('M640,396 Q652,404 666,396 L664,390 Q650,396 640,390Z','#e8cdc6')
# boca
f+=P('M606,440 Q632,426 652,432 Q676,428 694,442 Q668,444 650,444 Q626,446 606,440Z','#6b3d48')+P('M604,441 Q632,442 652,444 Q676,443 698,443','none',K,4)+P('M618,449 Q650,470 682,449 Q650,454 618,449Z','#b07a7c')
f+=hatch(548,200,90,60,22,2.2,K,2)+hatch(700,440,30,40,8,2.2,'#4b3a48')
# microfone
f+=P('M492,420 Q500,486 590,470','none',K,10)+P('M492,418 Q500,482 588,467','none','#7C8494',3.5)+f'<ellipse cx="594" cy="468" rx="13" ry="9" fill="{K}"/>'
g+=f'<g clip-path="url(#vis)">{f}</g>'
g+=P(vis,'none','#0b0c13',14)+P('M404,300 Q410,96 640,66','none',L,5)
# reflexos
g+='<g clip-path="url(#vis)">'+P('M420,250 Q440,120 560,82 L600,78 Q470,140 452,262Z','#fff',x='opacity=".30"')+P('M470,170 Q500,120 600,90 L612,92 Q520,130 486,180Z','#fff',x='opacity=".35"')
g+='<g transform="translate(838,418) rotate(-14) skewX(-10) scale(.8)" opacity=".95">'
for i,c in enumerate([L,A,L,L]):
    y=-48+i*26
    g+=R(38,y,16,16,c if c==A else 'none',c,3)+R(-38,y+5,66-(i*9)%25,6,c,e='opacity=".8"')
g+='</g></g>'
g+=R(318,596,78,22,'#2B3A5C',K,3)
b+=ink(g);panel(4,200,1460,1300,640,b)

# ---------- 5 lista
b=R(0,0,900,360,'#12131d');g=''
g+='<g transform="rotate(-3 450 180)">'
g+=R(20,-20,860,420,'#4b5269',K,8,'rx="22"')+R(20,-20,860,26,'#7C8494')+R(62,24,700,330,'#0f1626',K,9,'rx="12"')
for x,y in [(40,40),(40,300),(800,34)]: g+=C(x,y,11,M,'stroke="#0E0F14" stroke-width="4"')+ln(x-6,y-5,x+6,y+5,K,3)
g+=hatch(770,20,90,300,30,.9,'#23283a')+hatch(770,40,80,200,10,.8,L,1.6)
for i,(t,c) in enumerate([('PRESSURIZAÇÃO',1),('COMBUSTÍVEL',1),('COMUNICAÇÃO',0),('TRAJETÓRIA',1)]):
    y=46+i*76;col='#9fb6d6' if c else A
    if not c: g+=R(70,y-9,684,64,'#2b2420')
    g+=R(94,y,44,44,'none',col,6)+(P(f'M103,{y+22} l12,13 l24,-34','none','#e6edf6',7) if c else '')
    g+=f'<text x="168" y="{y+38}" font-family="Roboto" font-weight="600" font-stretch="75%" style="font-stretch:75%" font-size="46" letter-spacing="3" fill="{col}">{t}</text>'
g+='</g>'
g+=f'<g transform="rotate(7 800 80)">{R(742,52,140,50,"#b9b29a",K,2)}<text x="754" y="86" font-family="Caveat" font-weight="700" font-size="31" fill="#23222a">válv. 3 ok</text></g>'
# luva
g+=P('M900,172 Q800,180 730,216 Q640,244 560,268 Q524,282 534,306 Q546,322 584,314 Q650,304 702,300 Q680,322 694,340 L700,360 L900,360Z','#7C8494',K,8)
g+=P('M900,172 Q800,180 730,216 Q640,244 560,268 Q540,276 534,290 Q600,268 700,250 Q800,220 900,214Z','#dfe7f2')+P('M900,300 Q800,290 702,300 Q680,322 694,340 L700,360 L900,360Z','#2b3350')
g+=P('M622,250 q16,24 8,52 M690,230 q22,30 14,66 M770,202 q30,50 16,92','none',K,5)+P('M534,290 q-4,20 20,24 l8,-34Z','#39415c',K,3)+hatch(720,240,150,100,26,2.3)
b+=ink(g)+f'<ellipse cx="300" cy="215" rx="330" ry="70" fill="{A}" opacity=".10" filter="url(#bl)"/>';panel(5,400,2140,900,360,b)

defs='''<defs>
<filter id="ink" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="3" seed="4"/><feDisplacementMap in="SourceGraphic" scale="7" xChannelSelector="R" yChannelSelector="G"/></filter>
<filter id="ink1" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".06" numOctaves="2" seed="9"/><feDisplacementMap in="SourceGraphic" scale="3.5" xChannelSelector="R" yChannelSelector="G"/></filter>
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2"/><feColorMatrix values="0 0 0 0 .05  0 0 0 0 .05  0 0 0 0 .08  0 0 0 -3.2 2.0"/></filter>
<filter id="bl"><feGaussianBlur stdDeviation="30"/></filter>
<pattern id="dots" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><circle cx="3.5" cy="3.5" r="1.7" fill="#05060a"/></pattern></defs>'''
open(__import__('sys').argv[1] if len(__import__('sys').argv)>1 else 'rascunho_pagina.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1700 2600" width="1700" height="2600">{defs}<rect width="1700" height="2600" fill="{K}"/>'+''.join(o)+'</svg>')
