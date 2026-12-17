from PIL import Image, ImageDraw
R={"3.3":{"916":(60,1420,700,420),"169":(1060,300,780,480)},"9.4":{"916":(560,1300,460,520),"169":(1240,280,620,520)},
"13.5":{"916":("c",420,1190,375),"169":("c",445,635,210)}}
for a,(w,h) in (("916",(1080,1920)),("169",(1920,1080))):
  ims=[]
  for t in ["2.7","3.3","3.9","8.8","9.4","10.0","12.9","13.5","14.1","32.9"]:
    im=Image.open(f"f_{a}_{t}.jpg").convert("RGB"); d=ImageDraw.Draw(im)
    r=R.get(t)
    if r:
      b=r[a]
      if b[0]=="c": d.ellipse((b[1]-b[3],b[2]-b[3],b[1]+b[3],b[2]+b[3]),outline=(0,255,0),width=4)
      else: d.rectangle((b[0],b[1],b[0]+b[2],b[1]+b[3]),outline=(0,255,0),width=4)
    ims.append(im.resize((w//4,h//4)))
  cols=5; S=Image.new("RGB",(cols*(w//4+4),2*(h//4+4)),"gray")
  for i,im in enumerate(ims): S.paste(im,((i%cols)*(w//4+4),(i//cols)*(h//4+4)))
  S.save(f"rooms_{a}.jpg",quality=85)
