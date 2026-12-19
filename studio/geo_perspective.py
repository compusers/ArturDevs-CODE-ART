"""CPU perspective cartography. Pitched camera, regional elevation mesh and explicit building extrusions."""
import math
from PIL import Image,ImageDraw
from studio.geo_draw import COLORS,camera_at,font,overlay,route_prefix
from studio.geo_terrain import elevation,cells
M_PER_DEG=111195

def project_factory(cam,size):
    w,h=size;lon,lat=cam["center"];pitch=math.radians(cam["pitch"]);heading=math.radians(cam["heading"])
    cp,sp=math.cos(pitch),math.sin(pitch);ch,sh=math.cos(heading),math.sin(heading)
    scale=w/(cam["span"]*M_PER_DEG);distance=1.2/scale*w
    def project(p):
        x=(p[0]-lon)*M_PER_DEG*max(.087,math.cos(math.radians(lat)));y=(p[1]-lat)*M_PER_DEG;z=p[2]
        u=x*ch-y*sh;v=x*sh+y*ch;depth=v*sp-z*cp
        den=max(distance*.12,distance+depth);f=distance/den*scale
        # Prevent enormous off-screen polygons from pathological input.
        return (max(-w*50,min(w*51,w/2+u*f)),max(-h*50,min(h*51,h/2-(v*cp+z*sp)*f)),depth)
    return project

def paint_perspective(plan,size,frame):
    im=Image.new("RGB",size,COLORS["background"]);d=ImageDraw.Draw(im);w,h=size
    project=project_factory(camera_at(plan["camera"],frame),size);terrain=plan.get("terrain");unit=max(2,round(min(w,h)*.006))
    def ground(p,z=0):return project((p[0],p[1],elevation(terrain,p)+z))
    def polygon(points,color,outline=None):
        d.polygon([(x,y) for x,y,_ in points],fill=color,outline=outline)
    features=plan["features"]
    for role in ("land","water"):
        for feature in features:
            if feature["role"]==role:
                rings=[[ground(p) for p in r] for r in feature["coords"]]
                polygon(rings[0],COLORS[role],"#54727a")
                for ring in rings[1:]:polygon(ring,COLORS["background"])
    # Mesh cells ordered back-to-front; illustrative shading, not calibrated elevation imaging.
    if terrain:
        mesh=[]
        for cell in cells(terrain):
            pts=[project(p) for p in cell];slope=max(-20,min(20,(cell[2][2]-cell[0][2])/50));alt=sum(p[2] for p in cell)/4
            shade=int(max(0,min(55,alt/90))+slope);color=(max(0,49+shade),max(0,75+shade),max(0,82+shade))
            mesh.append((sum(p[2] for p in pts)/4,pts,color))
        for _,pts,color in sorted(mesh,key=lambda v:v[0],reverse=True):polygon(pts,color,"#38535a")
    # Road/route geometry draped at supplied vertices.
    for role in ("road","route"):
        for feature in features:
            if feature["role"]!=role:continue
            pts=[ground(p)[:2] for p in feature["coords"]]
            if role=="route" and plan["route_progress"]:pts=route_prefix(pts,frame/max(1,plan["frames"]-1))
            if len(pts)>1:d.line(pts,fill=COLORS[role],width=unit*(2 if role=="route" else 1),joint="curve")
    faces=[]
    for feature in features:
        if feature["role"]!="building":continue
        height=feature["height_m"];rings=feature["coords"]
        bottom=[ground(p) for p in rings[0]];top=[ground(p,height) for p in rings[0]]
        if height:
            for i in range(len(bottom)-1):
                face=[bottom[i],bottom[i+1],top[i+1],top[i]]
                faces.append((sum(p[2] for p in face)/4,face,"#466675" if i%2 else "#365568"))
        faces.append((sum(p[2] for p in top)/len(top),top,"#91acb4"))
    for _,pts,color in sorted(faces,key=lambda v:v[0],reverse=True):polygon(pts,color,"#334b58")
    for feature in features:
        if feature["role"]!="poi":continue
        x,y,_=ground(feature["coords"])
        if not 0<=x<=w or not 0<=y<=h:continue
        d.ellipse((x-unit*2,y-unit*2,x+unit*2,y+unit*2),fill=COLORS["poi"],outline="#101d2d")
        if feature["name"]:d.text((x+unit*3,y),feature["name"],font=font(max(12,round(min(w,h)*.035))),fill="white",stroke_width=1,stroke_fill="#101d2d")
    return overlay(im,plan["title"],plan["metadata"]["credit"])
