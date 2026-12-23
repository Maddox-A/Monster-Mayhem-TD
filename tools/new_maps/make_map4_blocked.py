# Change 249: used to fit the game to the new map pictures (the pictures are assets/Maps/Map 1-4.png now).
"""Map 4 (the tutorial map): a picture of the big things towers can't be built on (dead trees, gravestones, rocks,
fences, mounds), made from the new map picture. Change 251."""
import os, sys
sys.path.insert(0, os.getcwd())
import pygame, settings
S=os.path.dirname(os.path.abspath(__file__))+"/../newmaps"
img=pygame.transform.smoothscale(pygame.image.load(S+"/A.png"),(1280,720))
avoid=pygame.Surface((1280,720),pygame.SRCALPHA)
pts=settings.MAP_PATHS[3]
for i in range(len(pts)-1): pygame.draw.line(avoid,(255,255,255,255),pts[i],pts[i+1],72)
water=pygame.transform.smoothscale(pygame.image.load("assets/Maps/Effects/Map 4 river.png"),(1280,720))
am=pygame.mask.from_surface(avoid); wm=pygame.mask.from_surface(water)
# bridges are wood too: wherever water meets the path
bridge=pygame.mask.from_surface(avoid); 
wide=pygame.mask.Mask((1280,720))
for dx in range(-14,15,2):
    for dy in range(-14,15,2): wide.draw(wm,(dx,dy))
bridge.overlap_mask(wide,(0,0)) if False else None
obj=pygame.Surface((1280,720),pygame.SRCALPHA)
for x in range(1280):
    for y in range(60,720):
        if am.get_at((x,y)) or wm.get_at((x,y)): continue
        r,g,b,_=img.get_at((x,y)); l=(r*3+g*6+b)/10
        wood = r>g+8 and r-b>=22 and g-b>=10 and 35<l<130
        grey = abs(r-g)<16 and abs(g-b)<16 and 70<l<175
        if wood or grey: obj.set_at((x,y),(255,255,255,255))
m=pygame.mask.from_surface(obj)
out=pygame.mask.Mask((1280,720))
for c in m.connected_components(200):
    out.draw(c,(0,0))
grown=pygame.mask.Mask((1280,720))
for dx in range(-5,6):
    for dy in range(-5,6):
        if dx*dx+dy*dy<=25: grown.draw(out,(dx,dy))
# the portals and the area round the path stay free
for (cx,cy,w,h,k) in settings.PORTALS[3]:
    surf=pygame.Surface((1280,720),pygame.SRCALPHA); pygame.draw.circle(surf,(255,255,255,255),(cx,cy),55); grown.erase(pygame.mask.from_surface(surf),(0,0))
surf=grown.to_surface(setcolor=(255,255,255,255),unsetcolor=(0,0,0,0))
pygame.image.save(surf,"assets/Maps/Effects/Map 4 blocked.png")
print("blocked pixels",grown.count())
vis=img.copy(); tint=pygame.Surface((1280,720),pygame.SRCALPHA); tint.fill((255,0,0,150)); tint.blit(surf,(0,0),None,pygame.BLEND_RGBA_MIN); vis.blit(tint,(0,0))
pygame.image.save(vis,S+"/../fit/blocked4.png")
