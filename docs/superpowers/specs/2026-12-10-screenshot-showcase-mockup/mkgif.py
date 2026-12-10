import os,sys,math
from PIL import Image, ImageDraw
W,H=int(sys.argv[1]),int(sys.argv[2]); N=int(sys.argv[3]); C=int(sys.argv[4]); OUT=sys.argv[5]
sl=[Image.open(f'slide{n}.png').convert('RGB').resize((W,H),Image.LANCZOS) for n in (1,2,3,4)]
def ease(t): return t*t*(3-2*t)
def wipe(a,b,t):          # soft-edged left-to-right wipe: only a strip changes per frame
    m=Image.new('L',(W,H),0); x=int((W+80)*t)
    d=ImageDraw.Draw(m)
    if x>80: d.rectangle((0,0,x-80,H),fill=255)
    for i in range(80): d.line((x-80+i,0,x-80+i,H),fill=255-int(255*i/80))
    return Image.composite(b,a,m)
def iris(a,b,t):          # circle opening from the centre
    m=Image.new('L',(W,H),0); r=int(math.hypot(W,H)/2*t)
    ImageDraw.Draw(m).ellipse((W/2-r,H/2-r,W/2+r,H/2+r),fill=255); return Image.composite(b,a,m)
def cover(a,b,t):         # new slide slides in over the old one
    f=a.copy(); f.paste(b,(int(W*(1-t)),0)); return f
TR=[wipe,iris,cover,wipe]
frames=[];dur=[]
for i,a in enumerate(sl):
    b=sl[(i+1)%len(sl)]; frames.append(a); dur.append(2800)
    for k in range(1,N): frames.append(TR[i](a,b,ease(k/N))); dur.append(45)
strip=Image.new('RGB',(W,H*len(sl)))
for i,s in enumerate(sl): strip.paste(s,(0,H*i))
pal=strip.quantize(colors=C,method=Image.Quantize.MEDIANCUT)
q=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
q[0].save(OUT,save_all=True,append_images=q[1:],duration=dur,loop=0,optimize=False,disposal=1)
print(OUT,len(frames),'frames',round(os.path.getsize(OUT)/1e6,2),'MB')
