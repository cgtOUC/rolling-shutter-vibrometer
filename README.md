# rolling-shutter-vibrometer

面向轮机设备振动监测的卷帘快门测振与分析软件开发（课题学习与实现仓库）。

## 课题简介

开发 Python 桌面软件：把相机（手机或工业相机）拍摄的轮机设备振动视频导入软件，自动计算设备振动位移、绘制频谱图、标出振动频率与幅值，并导出分析报告。

软件包含五个模块：
1. 视频采集/导入模块（摄像头或读取视频文件，显示帧率、分辨率、总帧数等参数）
2. ROI 与参考点设置模块（画面上框选被测设备区域，设置固定参考点用于消除相机自身晃动）
3. 位移提取模块（模板匹配 / 相位分析等方法提取振动位移，输出位移—时间曲线）
4. 频谱与幅值分析模块（对位移信号做 FFT，得到振动频率与幅值）
5. 可视化与报告导出模块（显示曲线与频谱图，导出 CSV 数据与分析报告）

## 环境要求

- Python 3.x（Anaconda 发行版）
- VS Code + Python 扩展
- Git
- 后续依赖：NumPy、Matplotlib、OpenCV（`opencv-python`）、SciPy

## 快速开始

```bash
python hello.py
```

## 目录结构

```
.
├── hello.py            # 第 1 天环境验证脚本
├── first commit.py     # 初始 hello 脚本（保留自远端仓库）
├── src/                # 源代码
├── docs/               # 文献笔记、题目笔记、组会材料
└── data/               # 视频与实验数据（不纳入版本控制）
```

## docs/ 目录

- `文献笔记清单.md`：14 条必读文献核实清单与手册引文更正
- `题目笔记.md`：卷帘快门测振原理、误差三类框架、关键概念与 12 条问题清单
- `literature/01_wadhwa2013_phase_based_video_motion_processing.md`：相位法运动处理精读
- `literature/02_liang2008_rolling_shutter_effect.md`：卷帘快门建模与补偿精读
- `literature/泛读笔记.md`：中文相位法、英文综述与应用案例泛读

## 学习进度

- [x] Day 1：安装 Anaconda、VS Code Python 扩展、Git，建立本地仓库并跑通 hello.py
- [x] Day 2–7：文献调研（跳过假设的导师论文），核实 14 条文献元数据，完成 2 篇完整精读笔记、5 篇泛读笔记、文献清单与题目笔记
