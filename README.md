# VisionInspect · 工业视觉检测

[**下载 Windows x64 版 · v1.0.0**](https://github.com/Rain0915/VisionInspect/releases/download/v1.0.0/VisionInspect-v1.0.0-Windows-x64.zip) · [发布说明](https://github.com/Rain0915/VisionInspect/releases/tag/v1.0.0)

基于 OpenCV 和 Qt 的离线视觉工作台，提供工件尺寸测量、红色孔洞统计和图像预处理。

![检测工作台](preview.png)

## 使用

1. 切换顶部模式，点击「示例」加载对应合成图。默认工件示例包含一个合格件和一个超差件，整图显示 NG。
2. 打开图片、拖入本地文件或选择「相机」调用默认摄像头。改变参数后点击「开始检测」。可在原图和结果间切换，放大后使用滚动条移动。
3. 尺寸模式针对课程给定的水平工件轮廓，按竖直像素距离乘以标定值计算。用已知长度除以对应的像素距离设置 mm/px。只有 442–443 按标准值与双侧偏差判定，其他三组仅记录。未检测到工件或边缘定位失败需要复核。更换物距、工件或相机后请重新标定。仅用于实验演示。
4. 孔洞模式提取红色标记，筛选 3–500 平方像素的连通域，列出中心坐标和等效半径。预处理模式可选均衡化、灰度、高斯滤波、Otsu 二值化。
5. 标注图、CSV 和 PDF 输出当前结果。Excel 的第二张表含本机历史汇总，分享前请检查。批量处理使用当前模式与设置，递归扫描文件夹，每图保存一条摘要。批量后导出全部 CSV 可查看路径和参数。

## 样本复测

4 张课程工件图共检测出 16 个工件，输出 64 条距离。5 张孔洞图分别检出 943、945、946、651、650 个候选孔。合成样本使用 1.50 mm 和 2.10 mm 验证两种判定，未做独立量具精度鉴定。相机需要 Windows 授权和可用的默认设备。

## Windows 运行

本机完整版双击 dist/VisionInspect/VisionInspect.exe。请保留旁边的 _internal 目录，移动软件时复制整个 VisionInspect 文件夹。历史保存在 %LOCALAPPDATA%/RainApps/VisionInspect/history.db，可能含图片路径，可在「历史记录」中清空。

源代码版在 Windows 64 位 Python 3.11 虚拟环境内运行。源代码 ZIP 不含 EXE。

```
python -m pip install -r requirements.txt
python main.py
```

安装 pyinstaller==6.22.3 后运行 build.cmd 生成桌面程序。运行 python main.py --check 可自动进行界面自检并在当前目录产生测试输出。请在空白测试目录运行自检，避免覆盖之前的测试文件。
