"""位移提取核心模块：逐帧模板匹配 + 亚像素精化 + 参考点消晃。

对应手册第 3–6 周「位移提取模块（M2）」：
- 从第一帧框选目标 ROI 作为模板，逐帧用 cv2.matchTemplate 求位置
- 在相关峰附近用三点抛物线插值求亚像素坐标（分辨率优于 1 px）
- 可选指定固定参考点 ROI，用参考点的全局位移补偿相机自身晃动

运行示例：
    python src/displacement.py --video data/sample_vibration.mp4 \
        --roi 265,185,110,110 --ref-roi 50,50,90,60 --csv data/displacement.csv
"""

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_VIDEO = ROOT / "data" / "sample_vibration.mp4"
Roi = tuple[int, int, int, int]


@dataclass
class DisplacementResult:
    """位移提取结果，各数组长度等于实际读取帧数。"""
    frames: np.ndarray
    times: np.ndarray
    fps: float
    dx: np.ndarray                 # 目标相对第一帧的 x 位移（px）
    dy: np.ndarray                 # 目标相对第一帧的 y 位移（px）
    score: np.ndarray              # 模板匹配相关系数
    ref_dx: np.ndarray | None = None
    ref_dy: np.ndarray | None = None
    corrected_dx: np.ndarray | None = None
    corrected_dy: np.ndarray | None = None


def parse_roi(text: str) -> Roi:
    """解析 'x,y,w,h' 字符串。"""
    parts = [int(p.strip()) for p in text.split(",")]
    if len(parts) != 4:
        raise ValueError("--roi / --ref-roi 格式应为 x,y,w,h")
    return parts[0], parts[1], parts[2], parts[3]


def select_roi_interactive(frame, title: str) -> Roi:
    """在画面上交互框选 ROI，按 Enter 确认。"""
    roi = cv2.selectROI(title, frame, fromCenter=False, showCrosshair=True)
    cv2.destroyAllWindows()
    x, y, w, h = (int(v) for v in roi)
    if w <= 0 or h <= 0:
        raise ValueError("未框选有效的 ROI")
    return x, y, w, h


def _parabola_offset(left: float, center: float, right: float) -> float:
    """三点抛物线顶点相对 center 的偏移量（范围约 [-0.5, 0.5]）。"""
    denom = left - 2.0 * center + right
    if abs(denom) < 1e-12:
        return 0.0
    return float(np.clip(0.5 * (left - right) / denom, -0.5, 0.5))


def subpixel_peak(response: np.ndarray, x: int, y: int) -> tuple[float, float]:
    """对相关面峰值做 x、y 方向的抛物线亚像素插值。"""
    h, w = response.shape
    dx = dy = 0.0
    if 1 <= x < w - 1:
        dx = _parabola_offset(float(response[y, x - 1]),
                              float(response[y, x]),
                              float(response[y, x + 1]))
    if 1 <= y < h - 1:
        dy = _parabola_offset(float(response[y - 1, x]),
                              float(response[y, x]),
                              float(response[y + 1, x]))
    return x + dx, y + dy


def match_in_frame(frame: np.ndarray, template: np.ndarray,
                   method: int = cv2.TM_CCOEFF_NORMED,
                   subpixel: bool = True) -> tuple[float, float, float]:
    """在单帧中匹配模板，返回 (x, y, score)，x/y 可为亚像素。"""
    result = cv2.matchTemplate(frame, template, method)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    x, y = max_loc
    if subpixel:
        x, y = subpixel_peak(result, x, y)
    return x, y, float(max_val)


def track_displacement(video_path: Path, roi: Roi | None = None,
                       ref_roi: Roi | None = None,
                       method: int = cv2.TM_CCOEFF_NORMED,
                       subpixel: bool = True,
                       max_frames: int | None = None) -> DisplacementResult:
    """逐帧跟踪目标 ROI，可选同时跟踪参考点做相机晃动补偿。"""
    if not video_path.exists():
        raise FileNotFoundError(f"找不到视频: {video_path}")
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS)

    try:
        ok, first = cap.read()
        if not ok:
            raise RuntimeError("视频为空或第一帧读取失败")
        if roi is None:
            roi = select_roi_interactive(first, "Select TARGET ROI - Enter confirm")
        if ref_roi is None:
            print("请选择固定参考点 ROI（用于消除相机晃动）")
            ref_roi = select_roi_interactive(first, "Select REFERENCE ROI - Enter confirm")

        tx, ty, tw, th = roi
        rx, ry, rw, rh = ref_roi
        template = first[ty:ty + th, tx:tx + tw]
        ref_template = first[ry:ry + rh, rx:rx + rw]
        if template.size == 0 or ref_template.size == 0:
            raise ValueError(f"ROI 超出画面范围: target={roi}, ref={ref_roi}")

        dx_list, dy_list, score_list = [], [], []
        ref_dx_list, ref_dy_list = [], []
        idx = 0
        while True:
            if max_frames is not None and idx >= max_frames:
                break
            frame = first if idx == 0 else None
            if frame is None:
                ok, frame = cap.read()
                if not ok:
                    break
            x, y, score = match_in_frame(frame, template, method, subpixel)
            dx_list.append(x - tx)
            dy_list.append(y - ty)
            score_list.append(score)
            rx_cur, ry_cur, _ = match_in_frame(frame, ref_template, method, subpixel)
            ref_dx_list.append(rx_cur - rx)
            ref_dy_list.append(ry_cur - ry)
            idx += 1
    finally:
        cap.release()

    dx = np.asarray(dx_list, dtype=float)
    dy = np.asarray(dy_list, dtype=float)
    ref_dx = np.asarray(ref_dx_list, dtype=float)
    ref_dy = np.asarray(ref_dy_list, dtype=float)
    frames = np.arange(len(dx), dtype=int)
    return DisplacementResult(
        frames=frames,
        times=frames / fps if fps > 0 else frames.astype(float),
        fps=fps,
        dx=dx, dy=dy,
        score=np.asarray(score_list, dtype=float),
        ref_dx=ref_dx, ref_dy=ref_dy,
        corrected_dx=dx - ref_dx,
        corrected_dy=dy - ref_dy,
    )


def save_csv(result: DisplacementResult, path: Path) -> None:
    """保存位移时间序列为 CSV。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["frame", "time_s", "dx_px", "dy_px", "score",
              "ref_dx_px", "ref_dy_px", "corrected_dx_px", "corrected_dy_px"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i in range(len(result.frames)):
            writer.writerow({
                "frame": int(result.frames[i]),
                "time_s": round(float(result.times[i]), 6),
                "dx_px": round(float(result.dx[i]), 4),
                "dy_px": round(float(result.dy[i]), 4),
                "score": round(float(result.score[i]), 4),
                "ref_dx_px": round(float(result.ref_dx[i]), 4),
                "ref_dy_px": round(float(result.ref_dy[i]), 4),
                "corrected_dx_px": round(float(result.corrected_dx[i]), 4),
                "corrected_dy_px": round(float(result.corrected_dy[i]), 4),
            })


def main() -> None:
    parser = argparse.ArgumentParser(description="逐帧模板匹配提取位移（支持参考点消晃）")
    parser.add_argument("--video", type=Path, default=DEFAULT_VIDEO)
    parser.add_argument("--roi", type=str, default=None, help="目标 ROI x,y,w,h；不填则交互框选")
    parser.add_argument("--ref-roi", type=str, default=None, help="参考点 ROI x,y,w,h；不填则交互框选")
    parser.add_argument("--method", type=str, default="TM_CCOEFF_NORMED")
    parser.add_argument("--no-subpixel", action="store_true", help="关闭亚像素插值")
    parser.add_argument("--max-frames", type=int, default=None)
    parser.add_argument("--csv", type=Path, default=ROOT / "data" / "displacement.csv")
    args = parser.parse_args()

    result = track_displacement(
        args.video,
        parse_roi(args.roi) if args.roi else None,
        parse_roi(args.ref_roi) if args.ref_roi else None,
        getattr(cv2, args.method),
        not args.no_subpixel,
        args.max_frames,
    )
    save_csv(result, args.csv)
    print(f"视频: {args.video} | 帧率 {result.fps:.2f} fps | 帧数 {len(result.frames)}")
    print(f"目标 ROI: {args.roi} | 参考 ROI: {args.ref_roi}")
    print(f"目标 dx 范围: [{result.dx.min():.2f}, {result.dx.max():.2f}] px | "
          f"平均相关系数: {result.score.mean():.4f}")
    print(f"参考点 dx 范围: [{result.ref_dx.min():.2f}, {result.ref_dx.max():.2f}] px")
    print(f"消晃后 dx 范围: [{result.corrected_dx.min():.2f}, {result.corrected_dx.max():.2f}] px")
    print(f"位移序列已保存: {args.csv}")


if __name__ == "__main__":
    main()
