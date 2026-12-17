"""grid.py SRC t OUT [act_y0 act_h]: half-res gridded still (5% lines)"""
import sys, subprocess
from PIL import Image, ImageDraw
src, t, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
raw = subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.3f}","-i",src,"-frames:v","1","-vf","scale=1728:1080","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
im = Image.frombytes("RGB",(1728,1080),raw); d = ImageDraw.Draw(im)
for k in range(1,20):
    x=1728*k/20; y=1080*k/20; c=(0,200,255) if k%2==0 else (0,110,160)
    d.line([(x,0),(x,1080)],fill=c); d.line([(0,y),(1728,y)],fill=c); d.text((x+2,2),f'{k*5}',fill='yellow'); d.text((2,y+2),f'{k*5}',fill='yellow')
d.text((1600,1060),f"{t:.2f}",fill="yellow")
im.save(out,quality=88)
