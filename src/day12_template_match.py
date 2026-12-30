"""Day 12: 模板匹配初体验（cv2.selectROI + cv2.matchTemplate）。

参考手册第 12 天要求：学习 cv2.selectROI 框选区域和 cv2.matchTemplate 模板匹配；
对视频中相邻两帧做一次模板匹配，打印模板在第二帧（及连续几帧）中的位置变化。

运行示例：
    # 交互框选 ROI：打开窗口后拖动鼠标框选目标，按 Enter 确认 / Space 取消
    python src/day12_template_match.py --video data/sample_vibration.mp4

    # 指定 ROI（自动化/无界面环境）：x,y,w,h
    python src/day12_template_match.py --video data/sample_vibration.mp4 --roi 265,185,110,110
"""

import argparse
import csv
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_VIDEO = ROOT / "data" / "sample_vibration.mp4"


def select_roi_interactive(frame, window: str = "Select ROI - Enter confirm, Space cancel") -> tuple[int, int, int, int]:
    """在第一帧上交互式框选模板区域。"""
    roi = cv2.selectROI(window, frame, fromCenter=False, showCrosshair=True)
    cv2.destroyAllWindows()
    x, y, w, h = (int(v) for v in roi)
    if w <= 0 or h <= 0:
        raise ValueError("未框选有效的 ROI")
    return x, y, w, h


def match_template(frame, template, method: int = cv2.TM_CCOEFF_NORMED) -> tuple[int, int, float]:
    """在 frame 中查找 template，返回最佳匹配左上角 (x, y) 与相关系数。"""
    result = cv2.matchTemplate(frame, template, method)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    return max_loc[0], max_loc[1], max_val


def parse_roi(text: str) -> tuple[int, int, int, int]:
    """解析 'x,y,w,h' 字符串。"""
    parts = [int(p.strip()) for p in text.split(",")]
    if len(parts) != 4:
        raise ValueError("--roi 格式应为 x,y,w,h")
    return parts[0], parts[1], parts[2], parts[3]


def track_template(video_path: Path, roi: tuple[int, int, int, int] | None,
                   n_frames: int = 20, method_name: str = "TM_CCOEFF_NORMED",
                   csv_path: Path | None = None) -> list[dict]:
    """读取视频前若干帧，逐帧输出模板位置及相对第一帧的位移。"""
    if not video_path.exists():
        raise FileNotFoundError(f"找不到视频: {video_path}")
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频: {video_path}")
    method = getattr(cv2, method_name)

    try:
        ok, first = cap.read()
        if not ok:
            raise RuntimeError("视频为空或第一帧读取失败")
        if roi is None:
            x, y, w, h = select_roi_interactive(first)
        else:
            x, y, w, h = roi
        template = first[y:y + h, x:x + w]
        if template.size == 0:
            raise ValueError(f"ROI 超出画面范围: {roi}")

        records = []
        for idx in range(n_frames):
            if idx > 0:
                ok, frame = cap.read()
                if not ok:
                    break
            else:
                frame = first
            mx, my, score = match_template(frame, template, method)
            records.append({
                "frame": idx,
                "x": mx,
                "y": my,
                "dx": mx - x,
                "dy": my - y,
                "score": round(score, 4),
            })
    finally:
        cap.release()

    if csv_path is not None:
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["frame", "x", "y", "dx", "dy", "score"])
            writer.writeheader()
            writer.writerows(records)
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="模板匹配：打印模板在连续帧中的坐标变化")
    parser.add_argument("--video", type=Path, default=DEFAULT_VIDEO, help="输入视频路径")
    parser.add_argument("--roi", type=str, default=None, help="模板区域 x,y,w,h；不填则交互框选")
    parser.add_argument("--frames", type=int, default=20, help="跟踪前 N 帧")
    parser.add_argument("--method", type=str, default="TM_CCOEFF_NORMED", help="OpenCV 匹配方法")
    parser.add_argument("--csv", type=Path, default=ROOT / "docs" / "figures" / "day12_template_match.csv",
                        help="结果 CSV 保存路径")
    args = parser.parse_args()

    roi = parse_roi(args.roi) if args.roi else None
    records = track_template(args.video, roi, args.frames, args.method, args.csv)
    print(f"视频: {args.video} | 匹配方法: {args.method} | 模板 ROI: {roi if roi else '交互框选'}")
    print(f"{'帧号':>4} {'x':>6} {'y':>6} {'dx':>6} {'dy':>6} {'相关系数':>8}")
    for r in records:
        print(f"{r['frame']:>4} {r['x']:>6} {r['y']:>6} {r['dx']:>6} {r['dy']:>6} {r['score']:>8.4f}")
    print(f"结果已保存: {args.csv}")


if __name__ == "__main__":
    main()
