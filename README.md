# rolling-shutter-vibrometer

面向轮机设备振动监测的卷帘快门测振与分析软件开发（课题学习与实现仓库）。

> 一页纸进度、验收数据与待办总览见 [`docs/项目总览.md`](docs/项目总览.md)。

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
pip install numpy matplotlib opencv-python scipy pyqt5
```

本项目已验证版本：Python 3.14.6、NumPy 2.4.6、Matplotlib 3.11.0、SciPy 1.18.0、OpenCV 5.1.0、PyQt5 5.15.13。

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

# 第 3–6 周核心链路：生成带相机晃动的视频 → 位移提取（亚像素+参考点消晃）→ FFT 频谱
python src/make_sample_video.py --camera-shake 4.0 --output data/sample_shake.mp4
python src/displacement.py --video data/sample_shake.mp4 --roi 265,185,110,110 --ref-roi 50,50,90,60 --csv data/displacement_shake.csv
python src/spectrum.py --csv data/displacement_shake.csv --fmin 1 --fmax 14 --output docs/figures/spectrum_shake.png

# 6 组仿真工况精度验证（输出误差表与 docs/精度验证报告.md）
python src/validate_simulation.py

# 第 7–8 周：启动 PyQt5 图形界面（--demo 可省略，直接启动空界面）
python src/app.py --demo data/sample_shake.mp4
```

### 桌面软件使用流程（M4/M5）

1. 点「打开视频」选择振动视频，画面显示首帧及视频参数
2. 选「框选目标 ROI（红）」在首帧拖拽框住振动部件；选「框选参考 ROI（绿）」框住画面中固定不动的参考物（消除相机晃动）；也可在下方输入框直接填 `x,y,w,h`
3. 设置亚像素、低通截止频率、窗函数、频率搜索范围与 GSD 标定（mm/px，填 0 则仅输出像素幅值）
4. 点「开始分析」，后台线程计算并绘制位移曲线与幅值谱，显示主振动频率与幅值
5. 点「导出 CSV / 导出报告 / 导出图像」保存结果与截图存证

### 各脚本说明

| 脚本 | 作用 | 主要参数 |
|---|---|---|
| `src/day08_basics.py` | 1–100 求和、`is_prime(n)` 素数判断及自检 | 无 |
| `src/day09_sine_wave.py` | 10 Hz / 1000 Hz 采样 / 1 s 正弦信号与波形图 | 常量 `FREQUENCY_HZ` 等 |
| `src/make_sample_video.py` | 生成 5 s 仿真振动视频（10 Hz、6 px 幅值） | `--output --fps --duration --freq --amplitude --rolling-shutter --camera-shake --shake-freq` |
| `src/day10_extract_frames.py` | 基础抽帧，打印总帧数与帧率 | 第一个位置参数为视频路径 |
| `src/extract_frames.py` | 参数化抽帧（函数化整理版） | `--video --outdir --interval --start --prefix --jpeg-quality` |
| `src/day12_template_match.py` | `cv2.selectROI` + `cv2.matchTemplate` 位移跟踪 | `--video --roi --frames --method --csv` |
| `src/displacement.py` | 位移提取核心（亚像素 + 参考点消晃） | `--video --roi --ref-roi --no-subpixel --csv` |
| `src/spectrum.py` | 滤波与 FFT 频谱、峰值频率/幅值 | `--csv/--video --lowpass --window --fmin --fmax --output` |
| `src/validate_simulation.py` | 6 组仿真工况精度验证 | 无 |
| `src/report.py` | 分析报告文本生成与 CSV/Markdown 导出 | 被 `app.py` 调用 |
| `src/app.py` | PyQt5 桌面软件（M4/M5） | `--demo <视频路径>` |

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
│   ├── day12_template_match.py
│   ├── displacement.py
│   ├── spectrum.py
│   ├── validate_simulation.py
│   ├── report.py
│   └── app.py
├── docs/               # 文献笔记、题目笔记、实验记录、需求分析与精度报告
│   ├── figures/        # 波形图、频谱图、模板匹配与精度验证 CSV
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
- `figures/spectrum_shake.png`：消晃后位移曲线与 10 Hz 幅值谱
- `figures/simulation_validation.csv`：6 组仿真工况误差对照表
- `figures/gui_window_main.png`：PyQt5 桌面软件运行截图（ROI 框选对齐存证）
- `figures/gui_result.png`、`figures/gui_report_sample.md`：GUI 分析结果图与报告样例
- `第8-12天实验记录.md`：代码运行与验证记录
- `第13天问题清单.md`：按三类整理的两周问题清单（公式概念 / 代码报错 / 资料缺口）
- `软件需求分析与模块划分.md`：M1–M5 模块划分、数据流与算法选型（对应手册 1–4 周交付物）
- `精度验证报告.md`：6 组仿真工况的频率/幅值/RMSE 误差分析与结论

## 学习进度

- [x] Day 1：安装 Anaconda、VS Code Python 扩展、Git，建立本地仓库并跑通 hello.py
- [x] Day 2–7：文献调研（跳过假设的导师论文），核实 14 条文献元数据，完成 2 篇完整精读笔记、5 篇泛读笔记、文献清单与题目笔记
- [x] Day 8：Python 基础语法（求和、素数判断脚本）
- [x] Day 9：NumPy + Matplotlib，10 Hz 正弦信号与波形图
- [x] Day 10：OpenCV 读视频抽帧，安装 opencv-python 并实跑
- [x] Day 11：抽帧脚本命令行参数化与函数化，完善 README
- [x] Day 12：`cv2.selectROI` + `cv2.matchTemplate` 模板匹配初体验（使用仿真视频验证，待替换为手机实拍视频）
- [x] Day 13：按三类整理两周问题清单（公式概念 / 代码报错 / 资料缺口）
- [x] 第 3–6 周核心链路（M1–M3）：位移提取（亚像素 + 参考点消晃）、SciPy 滤波与 FFT 频谱、6 组仿真精度验证、软件需求分析与模块划分
- [x] 第 7–8 周：PyQt5 图形界面（M4）与报告导出集成（M5），含拖拽 ROI 框选、后台分析、GSD 换算与 CSV/Markdown/PNG 导出
- [ ] 第 9–10 周：实拍视频与传感器参照数据的精度验证（待实测素材）
