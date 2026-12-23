# Change 249: used to fit the game to the new map pictures (the pictures are assets/Maps/Map 1-4.png now).
"""Makes the water masks (where the ripples show) from the new map pictures (change 250)."""
import os, sys
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame
S=os.path.dirname(os.path.abspath(__file__))+"/../newmaps"
OUT="assets/Maps/Effects/"
PIC={0:"C",1:"B",2:"D",3:"A"}
def load(m): return pygame.transform.smoothscale(pygame.image.load(S+"/"+PIC[m]+".png"),(1280,720))
def colour_mask(img, test, window=None):
    surf=pygame.Surface((1280,720),pygame.SRCALPHA)
    x0,y0,x1,y1=(0,0,1280,720) if window is None else window
    for x in range(x0,x1):
        for y in range(y0,y1):
            r,g,b,_=img.get_at((x,y))
            if test(r,g,b): surf.set_at((x,y),(255,255,255,255))
    return pygame.mask.from_surface(surf)
def tight(r,g,b): return g>=105 and g-r>=45 and g-b>=65
def loose(r,g,b): return g>=85 and g-r>=30 and g-b>=40
def grow(mask, n=1):
    out=mask.copy()
    for dx in range(-n,n+1):
        for dy in range(-n,n+1):
            out.draw(mask,(dx,dy))
    return out
def fill_holes(mask, biggest=250):
    inv=mask.copy(); inv.invert()
    out=mask.copy()
    for c in inv.connected_components():
        if c.count()<=biggest: out.draw(c,(0,0))
    return out
def keep(mask, wanted):
    out=pygame.mask.Mask((1280,720))
    for c in mask.connected_components():
        r=c.get_bounding_rects()[0]
        if wanted(c.count(),r): out.draw(c,(0,0))
    return out
def ellipse_fill(mask):
    """the pond's dark middle isn't green enough, so fill the ellipse that fits the outline of what was found"""
    boxes=mask.get_bounding_rects()
    box=boxes[0].unionall(boxes[1:]) if len(boxes)>1 else boxes[0]
    surf=pygame.Surface((1280,720),pygame.SRCALPHA)
    pygame.draw.ellipse(surf,(255,255,255,255),box.inflate(-2,-2))
    print("pond box",tuple(box))
    return pygame.mask.from_surface(surf)
def save(mask,name):
    surf=mask.to_surface(setcolor=(255,255,255,255),unsetcolor=(0,0,0,0))
    pygame.image.save(surf,OUT+name); print(name,mask.count(),mask.get_bounding_rects()[0] if mask.count() else None)
def clip(mask,rect):
    out=pygame.mask.Mask((1280,720)); r=pygame.Rect(rect)
    sub=pygame.mask.Mask(r.size,fill=True); out.draw(sub,r.topleft)
    out.draw(mask,(0,0)) if False else None
    res=pygame.mask.Mask((1280,720))
    res.draw(mask,(0,0)); res.erase(inverse(out),(0,0))
    return res
def inverse(m):
    c=m.copy(); c.invert(); return c
# Map 1 pond
img=load(0)
m=colour_mask(img,loose,(655,180,945,340))
m=keep(m,lambda n,r: n>1500)
surf=pygame.Surface((1280,720),pygame.SRCALPHA)
pygame.draw.ellipse(surf,(255,255,255,255),pygame.Rect(685,200,242,115).inflate(-2,-2))      # (measured on the picture)
save(pygame.mask.from_surface(surf),"Map 1 pond.png")
# Map 2 pond
img=load(1)
m=colour_mask(img,loose,(695,495,965,620))
m=keep(m,lambda n,r: n>1500)
m=ellipse_fill(m)
save(m,"Map 2 pond.png")
# Map 3 river + waterfall
img=load(2)
m=colour_mask(img,tight)
m=keep(m,lambda n,r: n>=1500 and not pygame.Rect(230,90,80,80).contains(r) and not pygame.Rect(5,325,75,80).contains(r))      # (drops the portals, the barrels and the crystals)
m=fill_holes(m,120)
wf=colour_mask(img,lambda r,g,b:False)
water=pygame.mask.Mask((1280,720)); fall=pygame.mask.Mask((1280,720))
box_fall=pygame.mask.Mask((180,193),fill=True)
fall.draw(m,(0,0)); fall.erase(inverse_box:=None,(0,0)) if False else None
# split: the waterfall is the part above y 193 and left of x 180
top=pygame.mask.Mask((1280,720)); top.draw(pygame.mask.Mask((180,193),fill=True),(0,0))
fall=pygame.mask.Mask((1280,720)); 
tmp=m.copy(); 
notTop=top.copy(); notTop.invert()
tmp.erase(notTop,(0,0))          # tmp = m inside the top-left box
fall=tmp
river=m.copy(); river.erase(fall,(0,0))
save(grow(river,1),"Map 3 river.png"); save(grow(fall,1),"Map 3 waterfall.png")
# Map 4 river
img=load(3)
m=colour_mask(img,tight)
m=keep(m,lambda n,r: n>=3000)
m=fill_holes(m,120)
save(grow(m,1),"Map 4 river.png")
