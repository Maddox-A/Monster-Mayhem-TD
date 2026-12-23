# Change 249: used to fit the game to the new map pictures (the pictures are assets/Maps/Map 1-4.png now).
import os, sys, math
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame, settings, snap
S=os.path.dirname(os.path.abspath(__file__))+"/../newmaps"
PIC={0:"C",1:"B",2:"D",3:"A"}
rough={}
old2=settings.MAP_PATHS[2]
i0=old2.index((792,309)); i1=old2.index((725,392))
rough[2]=old2[:i0]+[(792,290),(770,275),(753,264),(720,259),(693,257),(660,258),(630,258),(600,263),(580,272),(565,288),(570,306),(590,320),(617,328),(645,334),(667,340),(692,348),(712,358),(728,372),(737,388),(735,408)]+old2[i1+1:]
rough[1]=[(22,228),(40,256),(120,258),(300,258),(410,258),(428,258),(520,258),(590,256),(625,240),(640,205),(640,170),(625,140),(590,125),(520,124),(460,125),(432,140),(428,165),(428,200),(428,258),(428,300),(428,345),(428,395),(425,440),(405,470),(375,483),(330,483),(260,480),(222,455),(212,420),(212,385),(230,355),(262,345),(300,345),(360,345),(428,345),(500,345),(600,345),(700,345),(760,345),(790,335),(805,305),(808,265),(820,230),(850,208),(900,205),(945,212),(965,240),(968,280),(968,340),(968,390),(955,420),(930,430),(860,430),(780,430),(700,430),(640,430),(600,432),(570,455),(565,490),(577,540),(577,600),(578,640),(578,665)]
res={}
for m in range(4):
    img=pygame.transform.smoothscale(pygame.image.load(S+"/"+PIC[m]+".png"),(1280,720))
    base=rough.get(m, settings.MAP_PATHS[m])
    new,off=snap.snap(img,base,4)
    th=snap.thin(new)
    vis=img.copy(); pygame.draw.lines(vis,(255,0,255),False,th,3)
    for p in th: pygame.draw.circle(vis,(0,255,255),p,3)
    pygame.image.save(vis,S+"/../fit/final_map%d.png"%(m+1))
    res[m]=th
    print(m+1,len(th))
open(S+"/../fit/paths.txt","w").write(repr(res))
