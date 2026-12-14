import csv, sys, cv2, numpy as np
video, csvf, out = sys.argv[1:4]
rows = list(csv.reader(open(csvf, encoding='utf-8')))
# find header row
i = next(k for k,r in enumerate(rows) if r and r[0].startswith('Scene Number'))
scenes = [(int(r[1]), int(r[4])) for r in rows[i+1:] if r]  # start frame, end frame
cap = cv2.VideoCapture(video)
def frame(n):
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0,n-1)); ok, f = cap.read()
    return cv2.resize(f, (256,144)) if ok else np.zeros((144,256,3),np.uint8)
tiles=[]
for idx,(s,e) in enumerate(scenes,1):
    mid=(s+e)//2
    row=[frame(s+3), frame(mid), frame(e-3)]
    for t,f in zip(['bas','orta','son'],row):
        cv2.putText(f,f'#{idx} {t}',(5,20),cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,255,255),2)
    tiles.append(np.hstack(row))
# two columns of scenes
half=(len(tiles)+1)//2
left=tiles[:half]; right=tiles[half:]+[np.zeros_like(tiles[0])]*(half-len(tiles[half:]))
sheet=np.hstack([np.vstack(left), np.full((144*half,10,3),255,np.uint8), np.vstack(right)])
cv2.imwrite(out, sheet)
