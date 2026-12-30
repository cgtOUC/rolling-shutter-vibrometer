# rolling-shutter-vibrometer

面向轮机设备振动监测的卷帘快门测振与分析软件开发（课题学习与实现仓库）。

## 课题简介

开发 Python 桌面软件：把相机（手机或工业相机）拍摄的轮机设备振动视频导入软件，自动计算设备振动位移、绘制频谱图、标出振动频率与幅值，最后导出一份分析报告。

软件计划包含五个模块：
1. 视频采集/导入模块（打开摄像头或读取视频文件，显示帧率、分辨率、总帧数等参数）
2. ROI 与参考点设置模块（画面上框选被测设备区域，设置固定参考点用于消除相机自身晃动）
3. 位移提取模块（模板匹配 / 相位分析等方法提取振动位移，输出位移—时间曲线）
4. 频谱与幅值分析模块（对位移信号做 FFT，得到振动频率与幅值）
5. 可视化与报告导出模块（显示曲线与频谱图，导出 CSV 数据与分析报告）

## 环境要求与安装

- Python 3.x（推荐 Anaconda 发行版）
- VS Code + Python 扩展
- Git

依赖库安装（在新电脑上只需执行一次）：

```bash
pip install numpy matplotlib opencv-python scipy
```

本项目已验证版本：Python 3.14.6、NumPy 2.4.6、Matplotlib 3.11.0、SciPy 1.18.0、OpenCV 5.1.0。

## 快速开始（按顺序跑通）

在项目根目录执行：

```bash
# 第 1 天：环境验证
python hello.py

# 第 8 天：1–100 求和与素数判断
python src/day08_basics.py

# 第 9 天：生成 10 Hz 正弦信号并画图（输出 docs/figures/day09_sine_10Hz.png）
python src/day09_sine_wave.py

# 第 10 天：先生成一段仿真振动视频，再每 10 帧抽 1 张
python src/make_sample_video.py
python src/day10_extract_frames.py

# 第 11 天：命令行参数化抽帧（可换成你自己的视频）
python src/extract_frames.py --video data/sample_vibration.mp4 --outdir data/frames --interval 10

# 第 12 天：模板匹配（--roi 为 x,y,w,h；不填则弹出窗口交互框选）
python src/day12_template_match.py --video data/sample_vibration.mp4 --roi 265,185,110,110 --frames 20
```

### 各脚本说明

| 脚本 | 作用 | 主要参数 |
|---|---|---|
| `src/day08_basics.py` | 1–100 求和、`is_prime(n)` 素数判断及自检 | 无 |
| `src/day09_sine_wave.py` | 10 Hz / 1000 Hz 采样 / 1 s 正弦信号与波形图 | 常量 `FREQUENCY_HZ` 等 |
| `src/make_sample_video.py` | 生成 5 s 仿真振动视频（10 Hz、6 px 幅值） | `--output --fps --duration --freq --amplitude --rolling-shutter` |
| `src/day10_extract_frames.py` | 基础抽帧，打印总帧数与帧率 | 第一个位置参数为视频路径 |
| `src/extract_frames.py` | 参数化抽帧（函数化整理版） | `--video --outdir --interval --start --prefix --jpeg-quality` |
| `src/day12_template_match.py` | `cv2.selectROI` + `cv2.matchTemplate` 位移跟踪 | `--video --roi --frames --method --csv` |

用自己的手机视频时，把视频放到 `data/` 下并把 `--video` 指向它即可；`--roi` 不填时会打开第一帧窗口，用鼠标框选振动部件后按 Enter 确认。

## 目录结构

```
.
├── hello.py            # 第 1 天环境验证脚本
├── first commit.py     # 初始 hello 脚本（保留自远端仓库）
├── src/                # 源代码
│   ├── day08_basics.py
│   ├── day09_sine_wave.py
│   ├── make_sample_video.py
│   ├── day10_extract_frames.py
│   ├── extract_frames.py
│   └── day12_template_match.py
├── docs/               # 文献笔记、题目笔记、实验记录、图片与 CSV
│   ├── figures/        # 波形图、模板匹配结果 CSV
│   └── literature/     # 文献精读与泛读笔记
└── data/               # 视频与抽帧图片（不纳入版本控制）
```

## docs/ 目录

- `文献笔记清单.md`：14 条必读文献核实清单与手册引文更正
- `题目笔记.md`：卷帘快门测振原理、误差三类框架、关键概念与 12 条问题清单
- `literature/01_wadhwa2013_phase_based_video_motion_processing.md`：相位法运动处理精读
- `literature/02_liang2008_rolling_shutter_effect.md`：卷帘快门建模与补偿精读
- `literature/泛读笔记.md`：中文相位法、英文综述与应用案例泛读
- `figures/day09_sine_10Hz.png`：10 Hz 正弦波形图（10 个完整周期）
- `figures/day12_template_match.csv`：模板匹配连续帧坐标变化记录
- `第8-12天实验记录.md`：代码运行与验证记录
- `第13天问题清单.md`：按三类整理的两周问题清单（公式概念 / 代码报错 / 资料缺口）

## 学习进度

- [x] Day 1：安装 Anaconda、VS Code Python 扩展、Git，建立本地仓库并跑通 hello.py
- [x] Day 2–7：文献调研（跳过假设的导师论文），核实 14 条文献元数据，完成 2 篇完整精读笔记、5 篇泛读笔记、文献清单与题目笔记
- [x] Day 8：Python 基础语法（求和、素数判断脚本）
- [x] Day 9：NumPy + Matplotlib，10 Hz 正弦信号与波形图
- [x] Day 10：OpenCV 读视频抽帧，安装 opencv-python 并实跑
- [x] Day 11：抽帧脚本命令行参数化与函数化，完善 README
- [x] Day 12：`cv2.selectROI` + `cv2.matchTemplate` 模板匹配初体验（使用仿真视频验证，待替换为手机实拍视频）
- [x] Day 13：按三类整理两周问题清单（公式概念 / 代码报错 / 资料缺口）
