# Uso: python3 tinta.py render.png pontos.json saida.png
# Aplica o acabamento de tinta (traco, tons, hachura) sobre o render do Blender.
import sys
IN,PJ,OUT=sys.argv[1:4]
import cv2,numpy as np,json
im=cv2.imread(IN)[:,:,:3].astype(np.float32)/255
h,w=im.shape[:2];pj=json.load(open(PJ));rng=np.random.default_rng(2)
B=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
sm=(im*255).astype(np.uint8)
for _ in range(4): sm=cv2.bilateralFilter(sm,13,30,9)
sm=sm.astype(np.float32)/255
g=cv2.cvtColor(sm,cv2.COLOR_BGR2GRAY)**.55
def xd(g,s,p,e,phi):
    d=(1+p)*B(g,s)-p*B(g,s*1.6);return np.clip(np.where(d>=e,1,1+np.tanh(phi*(d-e))),0,1)
line=xd(g,1.5,16,.27,8)
# olhos e boca: traco mais leve, detalhe do render
m=np.zeros((h,w),np.float32)
for k in('el','er'): cv2.ellipse(m,tuple(int(a) for a in pj[k]),(58,30),0,0,360,1,-1)
cv2.ellipse(m,tuple(int(a) for a in pj['mo']),(92,40),0,0,360,.75,-1)
hs=cv2.cvtColor((im*255).astype(np.uint8),cv2.COLOR_BGR2HSV)
am=(hs[:,:,0]>8)&(hs[:,:,0]<24)&(hs[:,:,1]>215)&(hs[:,:,2]>150);ys,xs=np.where(am);print('lista',xs.min(),xs.max(),ys.min(),ys.max())
x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
cv2.rectangle(m,(int(x0)-14,int(y0)-58),(int(x1)+14,int(y1)+46),1,-1)
m=B(m,9)
hsv=cv2.cvtColor(sm,cv2.COLOR_BGR2HSV)
V=B(cv2.medianBlur((np.clip(hsv[:,:,2],0,1)*255).astype(np.uint8),25).astype(np.float32)/255,5)**.75
n=B(rng.random((h,w)).astype(np.float32),1.6);n=(n-n.mean())/n.std()
v=V
lev=[.085,.21,.37,.56,.76];val=[.03,.15,.30,.48,.69,.93]
o=np.full((h,w),val[0],np.float32)
for i,a in enumerate(lev): o+=(val[i+1]-val[i])*np.clip((v-a)/.02+.5,0,1)
V0=np.clip(hsv[:,:,2],0,1)**.82
hsv[:,:,2]=o*.45+V0*.55
c=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)
# hachura: riscos paralelos com espessura que segue a sombra
yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
P=9.0;th=np.deg2rad(58)
wb=B(rng.random((h,w)).astype(np.float32),25);wb=(wb-wb.mean())/wb.std()*.9
d=xx*np.cos(th)+yy*np.sin(th)+wb
ph=np.abs(((d/P)%1)-.5)*P
VB=B(V,5)
wd=np.clip((.30-VB)/.17,0,1)*2.1*np.clip((VB-.055)/.03,0,1)
br=B(rng.random((h,w)).astype(np.float32),9);br=(br-br.mean())/br.std()
wd=np.clip(wd+br*.22*(wd>0),0,3)
hat=np.clip(wd-ph+.5,0,1)*np.clip(wd*2,0,1)*(1-m)
hat=hat.astype(np.float32)
K=np.array([20,15,14],np.float32)/255
c=c*(1-m[:,:,None])+np.clip(im**.92*1.15,0,1)*m[:,:,None]
ink=np.minimum(line+(1-line)*m*.45,1-hat*.72)[:,:,None]
c=np.maximum(K+(c-K)*ink,K)
c*=1+(rng.random((h,w,1)).astype(np.float32)-.5)*.07
cv2.imwrite(OUT,np.clip(c*255,0,255).astype(np.uint8))
