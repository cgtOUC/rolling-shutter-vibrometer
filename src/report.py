"""分析报告导出模块（M5）。

导出内容：
- 位移时间序列 CSV（复用 displacement.save_csv）
- Markdown 分析报告：视频信息、ROI 与算法参数、峰值频率与幅值、
  GSD 换算（可选）、信号质量与误差说明
"""

from datetime import datetime
from pathlib import Path

from displacement import DisplacementResult, save_csv


def build_report_text(result: DisplacementResult, spec: dict, meta: dict,
                      gsd_mm_per_px: float | None = None) -> str:
    """生成 Markdown 分析报告文本。"""
    peak_freq = spec["peak_freq"]
    peak_amp_px = spec["peak_amp"]
    amp_mm = peak_amp_px * gsd_mm_per_px if gsd_mm_per_px else None
    disp_mm = result.corrected_dx * gsd_mm_per_px if gsd_mm_per_px else None

    lines = [
        "# 振动视频分析报告",
        "",
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## 1. 视频信息",
        "",
        f"- 视频文件：`{meta.get('video', '')}`",
        f"- 分辨率：{meta.get('width', '-')} × {meta.get('height', '-')}",
        f"- 帧率：{meta.get('fps', result.fps):.2f} fps",
        f"- 总帧数：{meta.get('total_frames', len(result.frames))}",
        f"- 分析时长：{spec['duration_s']:.2f} s（Nyquist {spec['nyquist']:.2f} Hz）",
        "",
        "## 2. ROI 与算法参数",
        "",
        f"- 目标 ROI：`{meta.get('roi', '-')}`（x, y, w, h）",
        f"- 参考点 ROI：`{meta.get('ref_roi', '-')}`（用于消除相机晃动）",
        f"- 匹配方法：`{meta.get('method', 'TM_CCOEFF_NORMED')}`"
        f"；亚像素插值：{'开' if meta.get('subpixel', True) else '关'}",
        f"- 低通滤波：{meta.get('lowpass', '未启用')}",
        f"- 频谱加窗：`{meta.get('window', 'hann')}`；频率分辨率 `df = {spec['df']:.3f} Hz`",
        f"- 峰值搜索范围：{meta.get('fmin', 1.0)} – {meta.get('fmax', spec['nyquist'] - 1):.2f} Hz",
        "",
        "## 3. 测量结果",
        "",
        f"- **主振动频率：{peak_freq:.3f} Hz**",
        f"- **位移幅值（x 方向）：{peak_amp_px:.3f} px**",
    ]
    if amp_mm is not None:
        lines.append(f"- **位移幅值（换算后）：{amp_mm:.4f} mm**（GSD = {gsd_mm_per_px:.6f} mm/px）")
    lines += [
        f"- 平均模板匹配相关系数：{result.score.mean():.4f}",
        f"- 参考点位移范围：x [{result.ref_dx.min():.2f}, {result.ref_dx.max():.2f}] px，"
        f"y [{result.ref_dy.min():.2f}, {result.ref_dy.max():.2f}] px",
    ]
    if disp_mm is not None:
        lines.append(f"- 消晃后位移范围（mm）：[{disp_mm.min():.4f}, {disp_mm.max():.4f}] mm")
    lines += [
        "",
        "## 4. 误差与可信度说明",
        "",
        "- 频率分辨率受采样时长限制：`df = fps / N`；峰值落在 DFT 频点时频率估计最准确。",
        "- 像素幅值受 MP4 有损压缩、整像素量化、亚像素插值、加窗修正与晃动补偿残余影响；"
        "仿真验证中典型幅值相对误差约 3%–14%，频率误差 0.000 Hz（详见 `docs/精度验证报告.md`）。",
        "- 若未填写 GSD，报告仅给出像素幅值；填写后可换算为毫米，此时 GSD 标定误差会线性传递。",
        "",
        "## 5. 附件",
        "",
        "- 位移时间序列 CSV（含原始、参考点与消晃后位移）",
        "- 位移—时间曲线与幅值谱图",
        "",
    ]
    return "\n".join(lines)


def export_report(result: DisplacementResult, spec: dict, meta: dict,
                  report_path: Path, csv_path: Path | None = None,
                  gsd_mm_per_px: float | None = None) -> Path:
    """导出 Markdown 分析报告（可选同时导出 CSV）。"""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(build_report_text(result, spec, meta, gsd_mm_per_px),
                           encoding="utf-8")
    if csv_path is not None:
        save_csv(result, csv_path)
    return report_path
