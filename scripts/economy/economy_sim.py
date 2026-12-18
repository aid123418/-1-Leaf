"""+1 Leaf economy test: a simulated player over 24 hours. Plain Python, no installs.
Run:  python scripts/economy/economy_sim.py            (compares OLD and NEW prices for 3 kinds of player)
Change the numbers in OLD / NEW / SHARED and run it again. A free player: no Robux items."""
import random, statistics as st, copy, json, sys

# ---------- numbers shared by both price lists ----------
COLOUR = [("Green",1,.60),("Yellow",3,.25),("Red",10,.10),("Purple",40,.04),("Gold",200,.01)]
SHAPE  = [("Oval",1,.55),("Chestnut",1.5,.25),("White Oak",2,.12),("Red Oak",3,.06),("Blackjack",5,.02)]
MUTATION = {"Dewy":(1.5,.10),"Frosted":(2,.05),"GoldMut":(5,.01),"Rainbow":(10,.002)}
TREES = ["Sapling","Sprigling","Youngwood","Oakheart","Grand Elder"]
CAP = [50,100,200,350,500]
TREE_COLOUR = [1,1.3,1.7,2.3,3.2]          # colour luck from the tree
TREE_SHAPE  = [1,1.15,1.35,1.65,2.0]         # shape luck from the tree
# upgrade: effect per level, max level
UP = {"prices":(.05,10),"branches":(10,10),"pruner":(1,5),"colour":(.05,10),"shape":(.05,10),"mutation":(.10,10)}
PRUNER_EVERY = [None,60,45,30,20,10]
# plants, Green amounts: growth, colour luck, shape luck, mutation luck, away minutes, away luck
PLANT = {"Daisy":(.05,.01,0,0,5,0),"Sunflower":(.03,0,0,.02,10,0),"Tulip":(.01,0,.02,0,20,0),
         "Clover":(0,.03,.02,0,0,.01),"Lotus":(0,0,.01,.03,0,.02)}
PLANT_HOURS = [2,4,8,12,24]
FERT = [(1.25,300),(1.5,300),(2,300),(3,300),(5,120)]
CAN  = [(.10,1800),(.20,2700),(.35,3600),(.50,7200),(.75,10800)]
BIOME = [("Rainy",.20,180),("Snowfall",.15,180),("Windy",.15,180),("Golden Hour",.06,300),("Starfall",.03,480),("Rainbow Sky",.005,120)]

OLD = dict(tree=[0,500,5000,50000,500000], up={"prices":300,"branches":450,"pruner":3500,"colour":2000,"shape":2500,"mutation":3000},
    up_step=2.0, fert=[100,400,1500,6000,25000], can=[150,600,2000,8000,30000],
    plant={"Daisy":200,"Sunflower":300,"Tulip":400,"Clover":300,"Lotus":400}, plant_tier=[1,5,20,100,400], pot=[0,1000,10000,50000,250000],
    offline_speed=1.0, growth=[1,1,1,1,1])   # growth = leaves per second for each tree
NEW = copy.deepcopy(OLD)
try: NEW.update(json.load(open(__file__.rsplit("economy_sim.py",1)[0] + "new_prices.json")))
except FileNotFoundError: pass

# play sessions in hours from first joining; reaction = seconds between visits to the tree
PLAYERS = {"casual":([(0,.5),(6,6.35),(22,22.5)],(60,150)),
           "normal":([(0,.75),(3,3.67),(5.5,6.25),(16.5,17),(21,21.67)],(35,90)),
           "heavy":([(0,3),(4,7),(8,10.5),(19,24)],(20,50))}

def top_down(table, luck):
    """Best three get luck; they fill from the top. The two commons share what is left."""
    left, out = 1.0, {}
    for n,v,p in reversed(table[2:]):
        q = min(p*luck, left); out[n]=q; left-=q
    a,b = table[0][2],table[1][2]
    out[table[0][0]]=left*a/(a+b); out[table[1][0]]=left*b/(a+b)
    return out
def avg(table,luck):
    o=top_down(table,luck); return sum(v*o[n] for n,v,_ in table)
def avg_mut(luck,biome):
    left,total=1.0,0
    for n in ("Rainbow","GoldMut","Frosted","Dewy"):
        v,p=MUTATION[n]; k={"Rainy":("Dewy",3),"Snowfall":("Frosted",3),"Golden Hour":("GoldMut",3),"Rainbow Sky":("Rainbow",5)}.get(biome)
        q=min(p*luck*(k[1] if k and k[0]==n else 1),left); left-=q; total+=q*v
    return total+left

class Player:
    def __init__(s,price,seed,kind,days=1):
        s.P,s.r=price,random.Random(seed); day,s.react=PLAYERS[kind]; s.days=days; s.sessions=[(a+24*d,b+24*d) for d in range(days) for a,b in day]
        s.t=0.0; s.bucks=0.0; s.tier=0; s.up={k:0 for k in UP}; s.pots=1; s.plants=[]   # plant: [name,tier,seconds left]
        s.fert=None; s.can=None; s.tree=0.0; s.log=[]; s.curve=[]; s.earn={"playing":0.0,"away":0.0}; s.biome=None; s.biome_end=0; s.roll=300; s.spent={}
    # ---- totals
    def plant_sum(s,i): return sum(PLANT[n][i]*(k+1) for n,k,_ in s.plants)
    def growth(s): return s.P["growth"][s.tier]*(1+s.plant_sum(0))*(FERT[s.fert[0]][0] if s.fert else 1)*(1.25 if s.biome=="Windy" else 1)
    def cap(s): return (CAP[s.tier]+UP["branches"][0]*s.up["branches"])*(1+(CAN[s.can[0]][0] if s.can else 0))
    def lucks(s):
        star=1.5 if s.biome=="Starfall" else 1
        return (TREE_COLOUR[s.tier]*(1+UP["colour"][0]*s.up["colour"]+s.plant_sum(1))*star,
                TREE_SHAPE[s.tier]*(1+UP["shape"][0]*s.up["shape"]+s.plant_sum(2))*star,
                (1+UP["mutation"][0]*s.up["mutation"]+s.plant_sum(3))*star)
    def value(s,m=1.0):
        c,h,u=s.lucks(); return avg(COLOUR,c*m)*avg(SHAPE,h*m)*avg_mut(u*m,s.biome)*(1+UP["prices"][0]*s.up["prices"])
    def away_seconds(s): return 7200+60*s.plant_sum(4)
    def wait(s):
        w=sum(s.react)/2; return min(w,PRUNER_EVERY[s.up["pruner"]]) if s.up["pruner"] else w
    def income(s):
        """expected Tree Bucks per second while playing"""
        return min(s.growth(),s.cap()/s.wait())*s.value()*.93
    def worth(s):
        """what a player feels they earn: playing, plus a share of being away"""
        away=s.value(min(1,.5+s.plant_sum(5)))*s.P["offline_speed"]*s.P["growth"][s.tier]*(1+s.plant_sum(0))*s.away_seconds()/14400 if s.up["pruner"] else 0
        return s.income()+.35*away
    # ---- shopping
    def options(s):
        o=[]; P=s.P
        if s.tier<4: o.append(("tree",P["tree"][s.tier+1],lambda p:setattr(p,"tier",p.tier+1),1.5))
        for k,(e,m) in UP.items():
            if s.up[k]<m:
                o.append(("up:"+k,P["up"][k]*P["up_step"]**s.up[k],lambda p,k=k:p.up.__setitem__(k,p.up[k]+1),1))
        if s.pots<5 and len(s.plants)==s.pots: o.append(("pot",P["pot"][s.pots],None,1))
        return o
    def gain(s,f):
        q=copy.copy(s); q.up=dict(s.up); q.plants=list(s.plants); b=q.worth(); f(q); return q.worth()-b
    def plant_best(s):
        best=None
        for n in PLANT:
            for k in range(5):
                c=s.P["plant"][n]*s.P["plant_tier"][k]
                if c>s.bucks*.4: continue
                life=PLANT_HOURS[k]*3600
                use=min(life,3*3600+.25*life)
                g=s.gain(lambda p:p.plants.append([n,k,life]))*use
                if g>1.5*c and (best is None or g-c>best[0]): best=(g-c,n,k,c,life)
        return best
    def buy(s,name,c): s.bucks-=c; s.spent[name]=s.spent.get(name,0)+c
    def shop(s):
        for _ in range(12):
            if len(s.plants)<s.pots:
                b=s.plant_best()
                if b: s.buy("plants",b[3]); s.plants.append([b[1],b[2],b[4]]); continue
            if not s.fert:
                w=[(s.value()*.93*max(0,min(s.growth()*m,s.cap()/s.wait())-min(s.growth(),s.cap()/s.wait()))*d-c,i,c) for i,((m,d),c) in enumerate(zip(FERT,s.P["fert"])) if c<s.bucks*.25]
                w=[x for x in w if x[0]>.5*x[2]]
                if w: x=max(w); s.buy("fertilizer",x[2]); s.fert=[x[1],FERT[x[1]][1]]; continue
            if not s.can and s.growth()*s.wait()>s.cap():
                w=[(c,i) for i,c in enumerate(s.P["can"]) if c<s.bucks*.1 and s.gain(lambda p:setattr(p,"can",[i,1]))*min(CAN[i][1],1800)>1.3*c]
                if w: c,i=max(w); s.buy("cans",c); s.can=[i,CAN[i][1]]; continue
            o=[]; w0=max(s.worth(),.1)
            for n,c,f,like in s.options():
                if f is None: g=s.worth()*.03
                else: g=s.gain(f)*like
                if g<=0: continue
                o.append((c/w0+c/g,n,c,f))
            if not o: return
            o.sort(key=lambda x:x[0]); target=o[0]; pick=None
            if target[2]<=s.bucks: pick=target
            else:
                small=[x for x in o if x[2]<=s.bucks and x[2]<.15*target[2]]
                if small: pick=small[0]
            if not pick: return
            _,n,c,f=pick; s.buy(n.split(":")[-1],c)
            if f is None: s.pots+=1; s.log.append((s.t/3600,s.played,"Pot %d"%s.pots))
            else:
                f(s)
                if n=="tree": s.log.append((s.t/3600,s.played,TREES[s.tier]))
                elif n=="up:pruner" and s.up["pruner"]==1: s.log.append((s.t/3600,s.played,"Auto Pruner"))
    # ---- time
    def tick(s,dt):
        for b in ("fert","can"):
            x=getattr(s,b)
            if x: x=[x[0],x[1]-dt]; setattr(s,b,x if x[1]>0 else None)
        s.age(dt)
        if s.biome and s.t>=s.biome_end: s.biome=None; s.roll=s.t+300
        if not s.biome and s.t>=s.roll:
            s.roll=s.t+300; x=s.r.random()
            for n,p,d in BIOME:
                if x<p: s.biome=n; s.biome_end=s.t+d; break
                x-=p
    def age(s,dt): s.plants=[[n,k,l-dt] for n,k,l in s.plants if l-dt>0]
    def run(s):
        s.played=0.0
        for a,b in s.sessions:
            if a: s.leave(a*3600-s.t)
            s.t=a*3600; s.biome=None; s.roll=s.t+300; basket=0.0; sell=s.t+60; s.shop()
            while s.t<b*3600:
                dt=s.r.uniform(*s.react)
                every=PRUNER_EVERY[s.up["pruner"]]
                steps=max(1,round(dt/every)) if every else 1
                got=0
                for _ in range(steps): got+=min(s.cap(),s.growth()*dt/steps+(s.tree if _==0 else 0)); s.tree=0
                basket+=got*s.value(); s.t+=dt; s.played+=dt/3600; s.tick(dt)
                if s.t>=sell:
                    s.bucks+=basket; s.earn["playing"]+=basket; basket=0
                    s.t+=15; s.played+=15/3600; s.tick(15); sell=s.t+s.r.uniform(60,150 if s.tier==0 else 300); s.shop()
                s.curve.append((s.t/3600,s.bucks+basket))
            s.bucks+=basket; s.earn["playing"]+=basket; s.shop()
        end=86400*s.days
        if s.t<end: s.leave(end-s.t); s.t=end
        return s
    def leave(s,gap):
        s.fert=s.can=s.biome=None
        if s.up["pruner"]:
            d=min(gap,s.away_seconds(),86400); m=min(1,.5+s.plant_sum(5))
            got=d*s.P["growth"][s.tier]*(1+s.plant_sum(0))*s.P["offline_speed"]*s.value(m); s.age(d)
            s.bucks+=got; s.earn["away"]+=got
        else: s.tree=s.cap()

def report(price,kind,n=60,days=1):
    runs=[Player(price,i,kind,days).run() for i in range(n)]; out={}
    for m in TREES[1:]+["Auto Pruner"]+["Pot %d"%i for i in range(2,6)]:
        h=[[(a,b) for a,b,x in r.log if x==m] for r in runs]; h=[x[0] for x in h if x]
        out[m]=(len(h)/n, st.median(x[0] for x in h), st.median(x[1] for x in h)) if len(h)*2>=n else (len(h)/n,None,None)
    out["away share"]=st.median(r.earn["away"]/sum(r.earn.values()) for r in runs)
    out["earned"]=st.median(sum(r.earn.values()) for r in runs); out["left"]=st.median(r.bucks for r in runs)
    out["income/s"]=st.median(r.income() for r in runs); out["leaf value"]=st.median(r.value() for r in runs)
    out["upgrades"]={k:st.median(r.up[k] for r in runs) for k in UP}; out["lucks"]=[round(st.median(r.lucks()[i] for r in runs),2) for i in range(3)]
    tot=[sum(r.spent.values()) for r in runs]; out["spent"]={k:round(st.mean(r.spent.get(k,0)/x for r,x in zip(runs,tot)),3) for k in ["tree","plants","fertilizer","cans","pot"]+list(UP)}
    return out,runs
def clock(h): return "%dh %02dm"%(int(h),round(h%1*60)%60) if h>=1 else "%d min"%max(1,round(h*60))
if __name__=="__main__":
    for title,price in (("OLD PRICES",OLD),("NEW PRICES",NEW)):
        for kind in PLAYERS:
            o,_=report(price,kind); print("\n%s, %s player"%(title,kind))
            for k,v in o.items():
                if isinstance(v,tuple): print("  %-12s %3d%% of players%s"%(k,v[0]*100,"" if v[1] is None else ", after %s (%s of playing)"%(clock(v[1]),clock(v[2]))))
                else: print("  %-12s %s"%(k,v if not isinstance(v,float) else round(v,2)))
