"""Paints the plot textures: tilled soil, studded grass, and one shared atlas (wood, cream, yellow, greens, clay, pebble).
Run: python assets/blender/build_plot_textures.py assets/textures   (needs numpy and pillow, takes a few minutes)"""
import sys, numpy as np
from PIL import Image
OUT=sys.argv[1]; rg=np.random.default_rng(4)
H=lambda h:np.array([int(h[i:i+2],16) for i in (1,3,5)],float)/255
K,C,SOIL,WOOD,Y,G,GM,CLAY=map(H,("#3B2F4A","#FFF6E0","#8A5B41","#B5733C","#FFD93D","#7ED957","#4FBF3A","#FF9F45"))
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def lay(im,col,a): im+= (col-im)*a[...,None]
def wnoise(n,k,seed):                       # smooth noise that tiles, about -1..1
    r=np.random.default_rng(seed); t=np.arange(n)/n*2*np.pi; o=np.zeros((n,n))
    for _ in range(14):
        a,b=r.integers(-k,k+1,2); o+=np.sin(a*t[None]+b*t[:,None]+r.uniform(0,6.28))
    return o/3.2
def save(im,n,name): Image.fromarray((np.clip(im,0,1)*255).round().astype(np.uint8)).resize((n,n),Image.LANCZOS).save(f"{OUT}/{name}.png")
def normal(h,px,n,name,wrap=True):          # h in studs, px = pixels per stud
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*px/2; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*px/2      # image y points down, so green (up) = +dy
    v=np.dstack([-dx,dy,np.ones_like(h)]); v/=np.linalg.norm(v,axis=2,keepdims=True); save(v*.5+.5,n,name)
# ---------- soil: 15 x 15 studs, tiles, 6 rows. wave() is copied in build_plot.py so the mesh rows sit under the painted ones
N=2048; T=15; px=N/T; x=(np.arange(N)+.5)/px; X=x[None].repeat(N,0); Yy=T-X.T      # Yy up
wave=lambda x:.22*np.sin(2*np.pi*x*2/T+.6)+.13*np.sin(2*np.pi*x*5/T+2)
ph=((Yy+wave(X))/2.5)%1; n1,n2=wnoise(N,9,1),wnoise(N,26,2); d=ph-.5+n2*.018
im=np.ones((N,N,3))*SOIL; lay(im,K,np.clip(n1,0,1)*.10); lay(im,C,np.clip(-n1,0,1)*.05)
fur=ss(.30,.40,np.abs(d)); lay(im,K,fur*.36); lay(im,K,ss(.43,.47,np.abs(d))*.22)           # furrow between the rows
hi=ss(.045,.02,np.abs(d-.16+n1*.02))*ss(-.5,.1,n2+n1*.5); lay(im,C,hi*.24)                     # light brush stroke on the sunny side
hgt=.16*np.cos((ph-.5)*2*np.pi)
def blob(cx,cy,a,b,rot,wob,seed):           # signed 0 at edge, 1 in the middle, wraps
    dx=(X-cx+T/2)%T-T/2; dy=(Yy-cy+T/2)%T-T/2; c,s=np.cos(rot),np.sin(rot); u,v=(dx*c+dy*s)/a,(-dx*s+dy*c)/b; t=np.arctan2(v,u)
    return 1-np.hypot(u,v)/(1+wob*np.sin(3*t+seed)+wob*.6*np.sin(5*t+seed*2)),dy/b
for i in range(60):                          # clumps
    r=rg.uniform(.16,.36); q,vy=blob(rg.uniform(0,T),rg.uniform(0,T),r*1.25,r,rg.uniform(-.4,.4),.035,i); q=np.where(q<-1,-1,q)
    lay(im,K,ss(-.45,.05,q)*ss(.9,-.5,vy)*.34); lay(im,SOIL*.90+C*.10,ss(-.03,.12,q)); lay(im,K,ss(.0,.12,q)*ss(.35,-.8,vy)*.34); lay(im,C,ss(.2,.34,q)*ss(.05,.5,vy)*.20); hgt+=np.clip(q,0,1)**.5*.10
PEB=C*.88+SOIL*.12
for i in range(9):                           # pebbles
    r=rg.uniform(.17,.27); q,vy=blob(rg.uniform(0,T),rg.uniform(0,T),r*1.35,r,rg.uniform(-.3,.3),.04,i+50); q=np.where(q<-1,-1,q)
    lay(im,K,ss(-.30,-.10,q)*.6); lay(im,PEB,ss(-.02,.06,q)); lay(im,SOIL,ss(0,.08,q)*ss(-.1,-.7,vy)*.4); lay(im,C,ss(.25,.4,q)*ss(0,.4,vy)*.7); hgt+=np.clip(q,0,1)**.5*.12
save(im,1024,"Plot_Soil_Color"); normal(hgt*.6,px,1024,"Plot_Soil_Normal")
if "soil" in sys.argv: sys.exit()
# ---------- grass: 8 x 8 studs, tiles, a 2-stud grid of soft round studs
N=1024; T=8; px=N/T; x=(np.arange(N)+.5)/px; X=x[None].repeat(N,0); Yy=T-X.T; n1,n2=wnoise(N,4,5),wnoise(N,12,6)
im=np.ones((N,N,3))*G; lay(im,GM,np.clip(n1,0,1)*.16); lay(im,C,np.clip(-n1,0,1)*.07)
u,v=X%2-1,Yy%2-1; r=np.hypot(u,v); sh=np.hypot(u-.05,v+.09)
lay(im,GM,ss(.68,.58,sh)*.42); st=ss(.60,.565,r); lay(im,G*.9+C*.1,st); lay(im,C,st*ss(.44,.54,r)*ss(-.1,.5,v-u*.5)*.22); lay(im,GM,st*ss(.44,.55,r)*ss(.1,-.5,v-u*.5)*.22)
for i in range(46):                          # little painted grass ticks between the studs
    cx,cy=rg.integers(0,4)*2+rg.uniform(-.28,.28),rg.integers(0,4)*2+rg.uniform(-.28,.28)
    dx=(X-cx+T/2)%T-T/2; dy=(Yy-cy+T/2)%T-T/2; L=rg.uniform(.16,.26); s=rg.uniform(-.5,.5); t=np.clip(dy/L,0,1); lay(im,(GM if i%3 else C),ss(.035,.018,np.abs(dx-s*t*L)+.02*t)*((dy>0)&(dy<L))*(.5 if i%3 else .35))
save(im,512,"Plot_Grass_Color"); normal(ss(.62,.50,r)*.10,px,512,"Plot_Grass_Normal")
# ---------- atlas 1024: left half wood (8 wide x 16 long, grain runs up), right half flat painted swatches
N=2048; px=N/16; im=np.ones((N,N,3))*C; hgt=np.zeros((N,N)); X=((np.arange(N)+.5)/px)[None].repeat(N,0); Yy=16-X.T; nz=wnoise(N,7,8)
w=X<8; lay(im,WOOD,w*1.); lay(im,K,w*np.clip(nz,0,1)*.07); lay(im,C,w*np.clip(-nz,0,1)*.07)
for i in range(150):
    cx,cy,L=rg.uniform(0,8),rg.uniform(0,16),rg.uniform(1.2,4.2); a,f,p=rg.uniform(.02,.08),rg.uniform(.6,1.2),rg.uniform(0,6.28)
    dx=(X-cx-a*np.sin(f*Yy+p)+4)%8-4; dy=(Yy-cy+8)%16-8; t=np.clip(1-(2*dy/L)**2,0,1)**.5; wd=rg.uniform(.035,.085)*t
    m=w*ss(0,.03,wd-np.abs(dx))*(t>0); lay(im,(K if i%5<3 else C),m*(.34 if i%5<3 else .24)); hgt-=m*(i%5<3)*.03
for i in range(5):                           # knots
    cx,cy=rg.uniform(.6,7.4),rg.uniform(1,15); q=np.hypot((X-cx)/.30,(Yy-cy)/.5); lay(im,K,w*ss(1,.85,q)*.38); lay(im,WOOD,w*ss(.72,.6,q)); lay(im,K,w*ss(.42,.3,q)*.35)
def sw(x0,y0,s,h,col,base=.16,top=.0):        # swatch, darker at the foot, lighter at the top
    m=(X>=x0)&(X<x0+s)&(Yy>=y0)&(Yy<y0+h); v=(Yy-y0)/h; lay(im,col,m*1.); lay(im,K,m*(ss(.45,0,v)*base+np.clip(nz,0,1)*.035)); lay(im,C,m*(ss(.6,1,v)*top+np.clip(-nz,0,1)*.05))
sw(8,8,4,8,C,.13); sw(12,12,4,4,Y,.10,.15); sw(12,8,4,4,G,.30,.15); sw(8,4,4,4,GM,.18,.05); sw(12,4,4,4,CLAY,.16,.12); sw(8,0,4,4,PEB,.12,.30); sw(12,0,4,4,C,0)
for i in range(16):                           # faint brush strokes on the cream boards
    cx,cy,L=rg.uniform(8.2,11.8),rg.uniform(8.5,15.5),rg.uniform(1,3); dy=Yy-cy; t=np.clip(1-(2*dy/L)**2,0,1)**.5; lay(im,WOOD,(X>8)*(X<12)*(Yy>8)*ss(0,.03,.04*t-np.abs(X-cx-.04*np.sin(Yy)))*(t>0)*.16)
save(im,1024,"Plot_Props_Color"); normal(hgt,px,1024,"Plot_Props_Normal")
