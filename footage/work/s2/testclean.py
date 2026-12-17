import sys; sys.path.insert(0,'/Users/mosiho/Projects/Moonshid/tools')
import seq, cv2, numpy as np
P='/Users/mosiho/Projects/Moonshid/footage/src/PD_full_4k.webm'
rows=[]
for t in (186.3,160.5,193.5,136.8):
    s=seq.Source(P,(3840,2160,0),t,t+0.6,clean=True)
    raw=seq.Source(P,(3840,2160,0),t,t+0.02)
    a=raw.frames[0][1720:2140]; b=s.frames[0][1720:2140]
    rows.append(np.vstack([a,b]))
im=np.vstack(rows)
cv2.imwrite('clean_test.jpg',cv2.cvtColor(cv2.resize(im,(1920,im.shape[0]//2)),cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,85])
