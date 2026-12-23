# Change 249: used to fit the game to the new map pictures (the pictures are assets/Maps/Map 1-4.png now).
import os, sys
sys.path.insert(0, os.getcwd())
import pygame, settings
S=os.path.dirname(os.path.abspath(__file__))+"/../newmaps"
PIC={0:"C",1:"B",2:"D",3:"A"}
for m in range(4):
    img=pygame.transform.smoothscale(pygame.image.load(S+"/"+PIC[m]+".png"),(1280,720))
    for (cx,cy,w,h,kind) in settings.PORTALS[m]:
        # bright green ring pixels near the old position
        ring=pygame.Surface((1280,720),pygame.SRCALPHA)
        for x in range(max(0,cx-90),min(1280,cx+90)):
            for y in range(max(0,cy-90),min(720,cy+90)):
                r,g,b,_=img.get_at((x,y))
                if g>170 and g>r+50 and g>b+90: ring.set_at((x,y),(255,255,255,255))
        mk=pygame.mask.from_surface(ring)
        comps=mk.connected_components(30)
        best=None
        for c in comps:
            r=c.get_bounding_rects()[0]
            d=((r.centerx-cx)**2+(r.centery-cy)**2)**.5
            if best is None or c.count()>best[0].count() and d<80: best=(c,r,d)
        if best: 
            r=best[1]; print(m+1,kind,"old",(cx,cy,w,h),"ring box",tuple(r),"centre",r.center)
        else: print(m+1,kind,"old",(cx,cy,w,h),"no ring found")
