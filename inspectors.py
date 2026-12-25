import cv2
import numpy as np
from geometry import detect_holes, landmarks, PAIRS


def sample(mode):
    if mode == 0:
        img = np.full((1600, 1400), 255, np.uint8)
        for offset, thickness in [(50, 60), (850, 84)]:
            part = img[offset:offset+700]
            part[:, 300:1100] = 50
            part[330:430, 100:1300] = 50
            part[470:520, 165:1235] = 50
            part[-thickness:, 300:1100] = 20
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if mode == 1:
        img = np.full((640,640,3),245,np.uint8)
        for x in range(80,600,60):
            for y in range(80,600,60):
                cv2.circle(img,(x,y),6,(0,0,220),-1)
        return img
    img = np.tile(np.linspace(80,130,720,dtype=np.uint8),(480,1))
    cv2.putText(img, "VISION", (45,280), cv2.FONT_HERSHEY_SIMPLEX, 5, 150, 16)
    return cv2.cvtColor(img,cv2.COLOR_GRAY2BGR)


def analyze(image, mode, scale, nominal, tolerance, method):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    rows = []
    output = image.copy()
    if mode == 2:
        if method == 0:
            output = cv2.equalizeHist(gray)
        elif method == 1:
            output = gray
        elif method == 2:
            output = cv2.GaussianBlur(gray,(7,7),0)
        else:
            output = cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
        rows = [[name, int(a.min()),int(a.max()),round(float(a.std()),2)]
                for name,a in [("输入",gray),("输出",output)]]
        return output, rows, ["阶段","最低灰度","最高灰度","标准差"], "完成", "对比度 σ", f"{output.std():.1f}"
    if mode == 1:
        holes, mask = detect_holes(image)
        for i, hole in enumerate(holes,1):
            x,y,r = (hole[k] for k in ("x","y","radius_area"))
            cv2.circle(output,(round(x),round(y)),round(r)+2,(65,170,0),2)
            rows.append([i,round(x,2),round(y,2),round(float(r),3)])
        return output,rows,["编号","X / px","Y / px","R / px"], "已检测" if rows else "复核","候选孔数",str(len(rows))
    _, mask = cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
    mask = cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    parts = sorted((s for s in cv2.connectedComponentsWithStats(mask)[2][1:] if s[4]>10000),key=lambda s:s[1])
    for i,(x,y,w,h,_) in enumerate(parts,1):
        try:
            edges = landmarks(gray[y:y+h,x:x+w],mask[y:y+h,x:x+w])
        except (IndexError, ValueError):
            rows.append([i,"—","—","复核"])
            cv2.rectangle(output,(x,y),(x+w,y+h),(0,140,255),6)
            continue
        for a,b in PAIRS:
            mm = abs(int(edges[a])-int(edges[b]))*scale
            state = "—"
            if a==442:
                state = "OK" if abs(mm-nominal)<=tolerance+1e-9 else "NG"
                color = (100,166,0) if state=="OK" else (30,55,230)
                cv2.putText(output,f"#{i}   {state}   {mm:.3f} mm",(x+int(.21*w),y+int(h*.29)),
                            cv2.FONT_HERSHEY_SIMPLEX, max(.6,w/760),color,max(2,w//310),cv2.LINE_AA)
            rows.append([i,f"{a}-{b}",f"{mm:.4f}",state])
        for k,dy in edges.items():
            yy = y+int(dy)
            cv2.line(output,(x,yy),(x+w,yy),(235,160,40),max(1,w//520))
            cv2.putText(output,str(k),(max(0,x-int(w*.08)),yy+8),cv2.FONT_HERSHEY_SIMPLEX,
                        max(.5,w/1250),(150,70,5),2)
    states = [r[-1] for r in rows]
    status = "NG" if "NG" in states else ("复核" if not rows or "复核" in states else "OK")
    return output, rows, ["工件","边缘对","距离 mm","判定"], status, "工件数", str(len(parts))
