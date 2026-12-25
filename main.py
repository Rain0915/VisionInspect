from desktop import *
from inspectors import analyze, sample
from html import escape
import xlsxwriter


class Camera(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle("相机采集")
        self.camera = cv2.VideoCapture(0,cv2.CAP_DSHOW)
        self.image = None
        lay = QVBoxLayout(self)
        self.view = label("正在连接默认摄像头…")
        self.view.setMinimumSize(480,320)
        lay.addWidget(self.view)
        self.capture = button("拍摄并使用",self.accept,"primary")
        self.capture.setEnabled(False)
        lay.addWidget(self.capture)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.frame)
        self.timer.start(40)

    def frame(self):
        ok, img = self.camera.read()
        if ok:
            self.image = img
            self.view.setPixmap(pix(img).scaled(640,480,Qt.KeepAspectRatio))
            self.capture.setEnabled(True)
        else:
            self.view.setText("无法读取摄像头，请检查设备权限或改用本地图片。")
            self.timer.stop()


class Vision(Window):
    def __init__(self):
        super().__init__("VisionInspect","工业视觉检测","#00796b",["模式","判定","统计","设置"])
        self.image = self.output = None
        self.example = False
        self.zoom = 1
        band, tools = box(True)
        self.main.addWidget(band)
        self.mode = QComboBox()
        self.mode.addItems(["工件尺寸测量","红色孔洞检测","图像预处理"])
        tools.addWidget(self.mode)
        for name,fn in [("打开图片",self.select),("相机",self.camera),("示例",self.demo),("批量处理",self.batch)]:
            tools.addWidget(button(name,fn))
        tools.addStretch()
        tools.addWidget(button("开始检测",self.run,"primary"))
        area, panels = box(True)
        self.main.addWidget(area,1)
        left,l = box(False,"card",12)
        panels.addWidget(left,6)
        strip,h = box(True)
        self.view = QComboBox()
        self.view.addItems(["检测结果","原始图像"])
        self.view.currentIndexChanged.connect(self.refresh)
        h.addWidget(self.view)
        h.addStretch()
        for name,fn in [("−",lambda:self.scale_view(.8)),("适应",lambda:self.scale_view(0)),("+",lambda:self.scale_view(1.25))]:
            h.addWidget(button(name,fn))
        l.addWidget(strip)
        self.scroll = QScrollArea()
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setStyleSheet("background:#12243a;border-radius:9px")
        self.canvas = label("拖入图片或点击示例","preview")
        self.canvas.setAlignment(Qt.AlignCenter)
        self.scroll.setWidget(self.canvas)
        l.addWidget(self.scroll,1)
        self.caption = label("","muted")
        l.addWidget(self.caption)
        right,r = box(False,"card",14,9)
        panels.addWidget(right,5)
        self.params,pl = box()
        self.nums = []
        for name,value,step in [("垂直标定  mm/px",.025,.001),("442–443 标准值  mm",1.5,.05),("允许偏差 ± mm",.2,.01)]:
            line,h = box(True)
            h.addWidget(label(name))
            h.addStretch()
            spin = QDoubleSpinBox()
            spin.setDecimals(4)
            spin.setRange(.0001 if not self.nums else 0,9999)
            spin.setSingleStep(step)
            spin.setValue(value)
            spin.valueChanged.connect(self.invalidate)
            self.nums.append(spin)
            h.addWidget(spin)
            pl.addWidget(line)
        r.addWidget(self.params)
        self.method = QComboBox()
        self.method.addItems(["直方图均衡化","灰度化","高斯滤波","Otsu 二值化"])
        self.method.currentIndexChanged.connect(self.invalidate)
        r.addWidget(self.method)
        self.tip = label("","muted")
        self.tip.setWordWrap(True)
        r.addWidget(self.tip)
        metrics, h = box(True)
        self.key = label("","muted")
        self.value = label("—","metric")
        self.status = label("","value")
        h.addWidget(self.key)
        h.addWidget(self.value)
        h.addStretch()
        h.addWidget(self.status)
        r.addWidget(metrics)
        self.grid = table(["工件","边缘对","距离 mm","判定"])
        r.addWidget(self.grid,1)
        actions,al = box(True,gap=5)
        for text,fn in [("标注图",self.save),("CSV",self.details),("Excel",self.excel),("PDF",self.report)]:
            al.addWidget(button(text,fn))
        r.addWidget(actions)
        self.mode.currentIndexChanged.connect(self.change)
        self.change()
        self.demo(False)

    def change(self):
        mode = self.mode.currentIndex()
        self.params.setVisible(mode==0)
        self.method.setVisible(mode==2)
        self.tip.setText(["仅判定 442–443。切换设备后请先校准。","提取红色标记，筛选 3–500 px² 连通域。","比较处理前后的灰度分布。"][mode])
        if self.example:
            self.demo(False)
        else:
            self.invalidate()

    def invalidate(self):
        self.output = None
        self.grid.setRowCount(0)
        self.key.setText("待检测")
        self.value.setText("—")
        self.status.setText("")
        self.view.setCurrentIndex(1)
        self.refresh()
        self.note.setText("点击「开始检测」应用当前参数")

    def camera(self):
        cam = Camera(self)
        try:
            if cam.exec():
                self.set_image(cam.image,"相机采集")
        finally:
            cam.timer.stop()
            cam.camera.release()
            cam.deleteLater()

    def demo(self,record=True):
        self.set_image(sample(self.mode.currentIndex()),"内置示例",True,record)

    def load(self,path):
        self.set_image(read(path),str(path))

    def set_image(self,image,source,demo=False,record=True):
        self.source,self.image,self.example = source,image,demo
        self.zoom = 1
        self.caption.setText(f"{Path(source).name[:24]}   ·   {image.shape[1]} × {image.shape[0]} px")
        self.invalidate()
        self.run(record)

    def settings(self):
        return (self.mode.currentIndex(),*[n.value() for n in self.nums],self.method.currentIndex())

    def config(self):
        mode,s,n,t,_ = self.settings()
        return [f"{s:g} mm/px | {n:g} ± {t:g} mm","红色 · 3–500 px²",self.method.currentText()][mode]

    def run(self,record=True):
        if self.image is None:
            return
        self.output,self.rows,self.cols,status,key,val = analyze(self.image,*self.settings())
        self.grid.setRowCount(0)
        self.grid.setHorizontalHeaderLabels(self.cols)
        for values in self.rows:
            row(self.grid,values)
        self.value.setText(val)
        self.key.setText(key)
        self.status.setText(status)
        self.status.setStyleSheet("color:#c44225" if status in ("NG","复核") else "color:#00796b")
        self.view.setCurrentIndex(0)
        self.refresh()
        if record:
            self.records([[self.source,self.mode.currentText(),status,key+" "+val,self.config()]])
        self.note.setText(("合成示例  ·  " if self.example else "")+"检测完成  ·  "+self.config())

    def analyzer(self):
        args,title,cfg = self.settings(),self.mode.currentText(),self.config()
        def inspect(img,p):
            _,_,_,status,key,value = analyze(img,*args)
            return [title,status,key+" "+value,cfg]
        return inspect

    def summary(self,items):
        return "   ".join(f"{k} {sum(v[2]==k for v in items)}" for k in ("OK","NG","复核"))

    def scale_view(self,factor):
        self.zoom = min(6,max(.4,self.zoom*factor)) if factor else 1
        self.refresh()

    def refresh(self):
        img = self.output if self.view.currentIndex()==0 and self.output is not None else self.image
        if img is None:
            return
        size = self.scroll.viewport().size()
        pm = pix(img).scaled(max(1,int((size.width()-4)*self.zoom)),
                             max(1,int((size.height()-4)*self.zoom)),Qt.KeepAspectRatio,Qt.SmoothTransformation)
        self.canvas.setPixmap(pm)
        self.canvas.resize(pm.size())

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,"scroll"):
            QTimer.singleShot(0,self.refresh)

    def destination(self,ext):
        if self.output is None:
            self.note.setText("请先开始检测")
            return None
        return QFileDialog.getSaveFileName(self,"保存结果","Inspection."+ext,f"{ext.upper()} (*.{ext})")[0]

    def save(self):
        f = self.destination("png")
        if f:
            cv2.imencode(".png",self.output)[1].tofile(f)
            self.note.setText("已保存检测图")

    def details(self):
        f = self.destination("csv")
        if f:
            with open(f,"w",newline="",encoding="utf-8-sig") as dest:
                writer = csv.writer(dest)
                writer.writerow(self.cols)
                writer.writerows(self.rows)
            self.note.setText("已保存明细")

    def excel(self):
        f = self.destination("xlsx")
        if f:
            self.workbook(f)
            self.note.setText("已导出 Excel 明细和历史统计")

    def workbook(self, path):
        with xlsxwriter.Workbook(path, {"strings_to_formulas": False, "strings_to_urls": False}) as book:
            head = book.add_format({"bg_color":"#00796B", "font_color":"white", "bold":True})
            sheet = book.add_worksheet("当前明细")
            sheet.set_column(0, 3, 20)
            sheet.merge_range("A1:D1",self.mode.currentText()+"   "+self.status.text(),head)
            sheet.merge_range("A2:D2",self.config())
            sheet.write_row(3,0,self.cols,head)
            for i,values in enumerate(self.rows,4):
                values=list(values)
                if self.mode.currentIndex()==0 and values[2]!="—":
                    values[2]=float(values[2])
                sheet.write_row(i,0,values)
            sheet.freeze_panes(4,0)
            hist=book.add_worksheet("历史汇总")
            hist.set_column(0,5,27)
            hist.write_row(0,0,self.headers,head)
            counts={}
            for i,(stamp,payload) in enumerate(self.db.execute("SELECT * FROM log ORDER BY rowid DESC"),1):
                data=json.loads(payload)
                data[0]=Path(data[0]).name
                hist.write_row(i,0,[stamp,*data],None)
                key="失败" if data[1]=="失败" else data[2]
                counts[key]=counts.get(key,0)+1
            hist.freeze_panes(1,0)
            hist.write_row(0,7,["判定","记录数"],head)
            for i,entry in enumerate(counts.items(),1):
                hist.write_row(i,7,entry)

    def report(self):
        f = self.destination("pdf")
        if f:
            self.pdf(f)
            self.note.setText("已保存 PDF 报告")

    def pdf(self,f):
        writer = QPdfWriter(f)
        writer.setResolution(96)
        doc = QTextDocument()
        doc.setDefaultFont(QFont("Microsoft YaHei UI",10))
        html = "<h1>VisionInspect / "+self.mode.currentText()+"</h1>"
        html += f"<p>{escape(Path(self.source).name)} · {datetime.now():%Y-%m-%d %H:%M}</p>"
        html += f"<p>{self.config()} · {self.status.text()} · {self.key.text()} {self.value.text()}</p>"
        html += "<p>"+self.tip.text()+"</p><table border='1' cellspacing='0' cellpadding='5'>"
        for values in [self.cols,*self.rows]:
            html += "<tr>"+"".join("<td>"+escape(str(v))+"</td>" for v in values)+"</tr>"
        doc.setHtml(html+"</table>")
        doc.print_(writer)

    def check(self):
        for i in [1,2,0]:
            self.mode.setCurrentIndex(i)
            self.run()
            assert len(self.rows)==[8,81,2][i]
        assert self.rows[0][-1]=="OK" and self.rows[4][-1]=="NG"
        self.pdf("test.pdf")
        self.workbook("test.xlsx")
        self.refresh()


if __name__=="__main__":
    launch(Vision)
