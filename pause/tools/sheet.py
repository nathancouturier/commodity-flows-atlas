"""Contact sheet: sheet.py <out.png> <width of each> <img> <img> ..."""
import sys
from PIL import Image
out,w=sys.argv[1],int(sys.argv[2]); ims=[Image.open(p).convert("RGB") for p in sys.argv[3:]]
ims=[i.resize((w,int(i.height*w/i.width))) if i.width!=w else i for i in ims]
W=sum(i.width+8 for i in ims); H=max(i.height for i in ims); s=Image.new("RGB",(W,H),(60,60,60)); x=0
for i in ims: s.paste(i,(x,0)); x+=i.width+8
s.save(out); print(W,H)
