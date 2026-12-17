import sys, subprocess, numpy as np, cv2
M="/Users/mosiho/Projects/Moonshid/footage/src/MM_full_4k.webm"
t0,t1=float(sys.argv[1]),float(sys.argv[2]); W,H=864,540
raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{t0}","-i",M,"-t",f"{t1-t0}","-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
n=len(raw)//(W*H*3)
for i in range(n):
    f=np.frombuffer(raw[i*W*H*3:(i+1)*W*H*3],np.uint8).reshape(H,W,3).astype(int)
    r,g,b=f[...,0],f[...,1],f[...,2]
    m=((r-g)>70)&(r>130)&((r-b)>60)
    m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    nl,lab,st,cen=cv2.connectedComponentsWithStats(m)
    if nl>1:
        k=1+np.argmax(st[1:,4]); cx,cy=cen[k]; a=st[k,4]
        x0,y0,w,h=st[k,:4]
    else: cx=cy=a=w=h=0
    L=f.mean(axis=2); by,bx=np.unravel_index(cv2.GaussianBlur(L.astype(np.float32),(0,0),25).argmax(),L.shape)
    print(f"{t0+i/25:.2f} fruit ({cx/W:.3f},{cy/H:.3f}) size {w/W:.3f}x{h/H:.3f}  brightest ({bx/W:.2f},{by/H:.2f}) L{L.mean():.0f}")
