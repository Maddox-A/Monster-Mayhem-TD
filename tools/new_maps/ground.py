# Change 249: used to fit the game to the new map pictures (the pictures are assets/Maps/Map 1-4.png now).
import os, sys
sys.path.insert(0, os.getcwd())
import pygame, settings
from collections import Counter
S=os.path.dirname(os.path.abspath(__file__))+"/../newmaps"
PIC={0:"C",1:"B",2:"D",3:"A"}
names={0:"Map 1 pond",1:"Map 2 pond",2:"Map 3 river",3:"Map 4 river"}
for m in range(4):
    img=pygame.transform.smoothscale(pygame.image.load(S+"/"+PIC[m]+".png"),(1280,720))
    small=pygame.transform.smoothscale(img,(160,90)); bl=pygame.transform.smoothscale(small,(1280,720))
    # keep away from path, water, portals
    avoid=pygame.Surface((1280,720),pygame.SRCALPHA)
    pts=settings.MAP_PATHS[m]
    for i in range(len(pts)-1): pygame.draw.line(avoid,(255,255,255,255),pts[i],pts[i+1],90)
    for (cx,cy,w,h,k) in settings.PORTALS[m]: pygame.draw.circle(avoid,(255,255,255,255),(cx,cy),60)
    w=pygame.image.load("assets/Maps/Effects/"+names[m]+".png"); w=pygame.transform.smoothscale(w,(1280,720))
    am=pygame.mask.from_surface(avoid); wm=pygame.mask.from_surface(w)
    c=Counter(); n=0
    for x in range(8,1100,5):
        for y in range(70,712,5):
            if am.get_at((x,y)) or wm.get_at((x,y)): continue
            p=bl.get_at((x,y)); c[(p[0]//12*12+6,p[1]//12*12+6,p[2]//12*12+6)]+=1; n+=1
    print("map",m+1,"samples",n)
    cum=0
    for k,v in c.most_common(12):
        cum+=v; print("  ",k,v,"%.0f%%"%(100*cum/n))
