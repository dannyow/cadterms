import numpy as np
from math import sin,cos,radians
import ctypes
from PIL import Image,ImageColor,ImageDraw,ImageFilter
from geometry import palette
from fonts import font, family

# Annotation line, dash and outline colours for a light and a dark page.
LIGHT=('#192f50','#273f52','#ffffff')
DARK=('#f5f5f7','#f5f5f7','#1c1c1e')

def picture(i,tri,col,notes,caption,size=(900,512),angles=(27,29),margin=(136,116),blur=16):
    w,h=size
    a,e=map(radians,angles)
    eye=np.array([sin(a)*cos(e),-cos(a)*cos(e),sin(e)])
    right=np.array([cos(a),sin(a),0])
    mat=np.array([right,np.cross(right,eye),eye]).T
    pts=tri@mat
    allpts=np.vstack([pts.reshape(-1,3)]+[np.array(n[:2])@mat for n in notes])
    lo=allpts.min(0); hi=allpts.max(0)
    scale=min((w-margin[0])/(hi[0]-lo[0]),(h-margin[1])/(hi[1]-lo[1]))
    offset=np.array([w/2,h/2-8,0])-scale*(lo+hi)/2
    pts=np.ascontiguousarray(pts*scale+offset,'f')
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normals/=np.maximum(1e-12,np.linalg.norm(normals,axis=1)[:,None])
    # Average incident normals within a crease, retaining sharp machined edges.
    _, ids=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    ids=ids.ravel()
    face_ids=np.arange(len(ids))//3
    smooth=np.zeros((len(ids),3),'f')
    order=np.argsort(ids)
    k=0
    while len(order)>k:
        a,b=order[k:],order[:len(ids)-k]
        same=ids[a]==ids[b]
        if not same.any():break
        a,b=a[same],b[same]
        good=(normals[face_ids[a]]*normals[face_ids[b]]).sum(1)>.91
        a,b=a[good],b[good]
        smooth[a]+=normals[face_ids[b]]
        if k:smooth[b]+=normals[face_ids[a]]
        k+=1
    smooth/=np.maximum(1e-12,np.linalg.norm(smooth,axis=1)[:,None])
    u,v,z=smooth.T
    lum=.70+.12*z+.26*np.maximum(0,-.53*u-.5*v+.70*z)+.10*np.maximum(0,u+v)
    spec=np.where(col[face_ids]==0,18,54)*np.maximum(0,smooth@np.array([-.27,-.82,.5]))**16
    rgb=np.ascontiguousarray(np.array([ImageColor.getrgb(c) for c in palette])[col[face_ids]]*lum[:,None]+spec[:,None],'f')
    buf=np.zeros((h,w,4),'B')
    ctypes.CDLL('.tmp/raster.so').draw(w,h,len(tri),*[ctypes.c_void_p(x.ctypes.data) for x in (pts,rgb,normals,col,buf)],i)
    floor=tri[tri[:,:,2].min(1)<tri[:,:,2].min()+8/scale].copy()
    floor[:,:,2]=tri[:,:,2].min()
    shadow=Image.new("L",(w,h))
    pen=ImageDraw.Draw(shadow)
    for poly in ((floor@mat*scale+offset)[:,:,:2]).astype(int):
        pen.polygon(poly.ravel().tolist(),60)
    layer=Image.new("RGBA",(w,h),"#24334b")
    layer.putalpha(shadow.filter(ImageFilter.GaussianBlur(blur)))
    base=Image.alpha_composite(layer,Image.fromarray(buf))
    return [annotate(base.copy(),notes,mat*scale,offset,caption,i,*inks) for inks in
            ((LIGHT,DARK) if notes else (LIGHT,))]


def annotate(im,notes,mat,offset,caption,i,ink,dash,halo):
    w,h=im.size
    d=ImageDraw.Draw(im)
    # Outlines of plain lines go first, so they never notch the joints of a circle.
    for a,b,_,kind in notes:
        if kind=='line':
            d.line([tuple((np.array(x)@mat+offset)[:2]) for x in (a,b)],halo,12)
    for a,b,label,kind in notes:
        p,q=np.array([a,b])@mat+offset;p=p[:2];q=q[:2]
        length=np.linalg.norm(q-p); l=(q-p)/max(.001,length); t=np.array([-l[1],l[0]])
        c=ink
        if kind=='dash':
            for fill,width,pad in ([(halo,11,3)] if ink!=LIGHT[0] else [])+[(dash,5,0)]:
                for j in np.arange(0,length,19):
                    d.line([tuple(p+(j-pad)*l),tuple(p+(min(j+10,length)+pad)*l)],fill,width)
        elif kind!='text':
            if kind!='line':d.line([tuple(p),tuple(q)],halo,12)
            d.line([tuple(p),tuple(q)],c,6)
            for x,r in ([] if kind=="line" else [(q,-l)])+([(p,l)] if kind=='dim' else []):
                for pad,fill in [(4,halo),(0,c)]:
                    base=x+(min(30,length*.35)+pad)*r
                    wing=t*(13+pad)
                    d.polygon([tuple(x-pad*r),tuple(base+wing),tuple(base-wing)],fill)
        if label:
            label=caption
            f=font(52,580,family(label)); x,y=(p+q)/2
            x=np.clip(x,10+f.getlength(label)/2,w-10-f.getlength(label)/2)
            y=np.clip(y-(44 if kind!='text' else 0),42,h-42)
            d.text((x,y),label,font=f,anchor='mm',fill=ink,stroke_width=7,stroke_fill=halo)
            box=d.textbbox((x,y),label,font=f,anchor="mm",stroke_width=7)
            if box[0]<0 or box[1]<0 or box[2]>w or box[3]>h:
                raise ValueError(f"{i} picture label does not fit: {label}")
    return im
