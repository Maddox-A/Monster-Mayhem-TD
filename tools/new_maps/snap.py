# Change 249: used to fit the game to the new map pictures (the pictures are assets/Maps/Map 1-4.png now).
"""Snap an old waypoint path onto the centre of the stone path in a new picture.
usage: python snap.py <map picture> <map number 1-4> <out png> [passes]"""
import math, os, sys
os.environ["SDL_VIDEODRIVER"]="dummy"
sys.path.insert(0, os.getcwd())
import pygame
import settings

def lum(c): return (c[0]*3+c[1]*6+c[2])/10

def densify(path, gap):
    out=[]
    for i in range(len(path)-1):
        a=path[i]; b=path[i+1]
        d=math.hypot(b[0]-a[0], b[1]-a[1]); n=max(1,int(d//gap))
        for k in range(n): out.append((a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n))
    out.append(path[-1]); return out

def normals(p):
    res=[]
    for i in range(len(p)):
        a=p[max(0,i-2)]; b=p[min(len(p)-1,i+2)]
        dx=b[0]-a[0]; dy=b[1]-a[1]; l=math.hypot(dx,dy) or 1
        res.append((-dy/l, dx/l))
    return res

def is_stone(c):
    r,g,b=c[0],c[1],c[2]
    l=(r*3+g*6+b)/10
    return 60<=l<=205 and -8<=r-b<=72 and g<=r+8

def measure(img, pt, nrm, reach=58, lo=34, hi=92, gap=5):
    """run-based: the centre of the stone run (cracks up to gap px allowed) nearest to pt along the normal"""
    w,h=img.get_size()
    flags=[]
    for t in range(-reach,reach+1):
        x=int(pt[0]+nrm[0]*t); y=int(pt[1]+nrm[1]*t)
        flags.append(0<=x<w and 0<=y<h and is_stone(img.get_at((x,y))))
    runs=[]; start=None; last=None
    for i,f in enumerate(flags):
        if f:
            if start is None: start=i
            last=i
        elif start is not None and i-last>gap:
            runs.append((start,last)); start=None
    if start is not None: runs.append((start,last))
    best=None
    for (a,b) in runs:
        if lo<=b-a+1<=hi:
            c=(a+b)/2-reach
            if best is None or abs(c)<abs(best): best=c
    return best

def measure_outline(img, pt, nrm, dark=46, reach=48, lo=34, hi=84):
    """offset (along the normal) to the middle between the nearest dark outline on each side, or None"""
    w,h=img.get_size()
    def find(sign):
        for t in range(2, reach):
            x=int(pt[0]+nrm[0]*t*sign); y=int(pt[1]+nrm[1]*t*sign)
            if not (0<=x<w and 0<=y<h): return None
            if lum(img.get_at((x,y)))<dark: return t*sign
        return None
    a=find(1); b=find(-1)
    if a is None or b is None: return None
    if not (lo<=abs(a-b)<=hi): return None
    return (a+b)/2

def snap(img, path, passes=4):
    pts=densify(path,6)
    for _ in range(passes):
        nr=normals(pts)
        off=[measure(img,pts[i],nr[i]) for i in range(len(pts))]
        # median filter the known ones (outliers), then interpolate gaps
        n=len(pts); known=[i for i in range(n) if off[i] is not None]
        if not known: break
        smooth=[None]*n
        for i in known:
            win=sorted(off[j] for j in range(max(0,i-4),min(n,i+5)) if off[j] is not None)
            smooth[i]=win[len(win)//2]
        # fill gaps linearly (ends: hold)
        filled=list(smooth)
        for i in range(n):
            if filled[i] is None:
                l=max([j for j in known if j<i], default=None); r=min([j for j in known if j>i], default=None)
                if l is None: filled[i]=smooth[r]
                elif r is None: filled[i]=smooth[l]
                else: filled[i]=smooth[l]+(smooth[r]-smooth[l])*(i-l)/(r-l)
        # blur offsets along the path
        blur=[]
        for i in range(n):
            vals=[filled[j] for j in range(max(0,i-5),min(n,i+6))]
            blur.append(sum(vals)/len(vals))
        pts=[(pts[i][0]+nr[i][0]*blur[i]*0.8, pts[i][1]+nr[i][1]*blur[i]*0.8) for i in range(n)]
    return pts, off

def thin(pts, gap=25):
    out=[pts[0]]; acc=0
    for i in range(1,len(pts)):
        acc+=math.hypot(pts[i][0]-pts[i-1][0], pts[i][1]-pts[i-1][1])
        if acc>=gap: out.append(pts[i]); acc=0
    if out[-1]!=pts[-1]: out.append(pts[-1])
    return [(round(x),round(y)) for x,y in out]

if __name__=="__main__":
    pic=sys.argv[1]; m=int(sys.argv[2])-1; outp=sys.argv[3]
    passes=int(sys.argv[4]) if len(sys.argv)>4 else 4
    img=pygame.transform.smoothscale(pygame.image.load(pic),(1280,720))
    old=settings.MAP_PATHS[m]
    new,off=snap(img,old,passes)
    th=thin(new)
    disp=[math.hypot(new[i][0]-densify(old,6)[i][0], new[i][1]-densify(old,6)[i][1]) for i in range(len(new))]
    print("points",len(th),"max move %.1f"%max(disp),"mean %.1f"%(sum(disp)/len(disp)), "unmeasured %.0f%%"%(100*sum(1 for o in off if o is None)/len(off)))
    vis=img.copy()
    pygame.draw.lines(vis,(255,0,255),False,th,3)
    for p in th: pygame.draw.circle(vis,(0,255,255),p,3)
    pygame.image.save(vis,outp)
    open(outp+".txt","w").write(repr(th))
