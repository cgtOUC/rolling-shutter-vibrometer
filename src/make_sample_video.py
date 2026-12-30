"""生成仿真振动视频，用于在没有手机实拍视频时练习抽帧与模板匹配。

画面内容：固定背景（带网格与角点纹理）+ 振动目标块（棋盘纹理）。
目标块按 10 Hz 正弦在 x 方向振动，幅值 6 px；若开启 --rolling-shutter，
则按行施加曝光时间偏移，模拟卷帘快门造成的"果冻效应"。

运行：
    python src/make_sample_video.py
    python src/make_sample_video.py --rolling-shutter
"""

import argparse
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data" / "sample_vibration.mp4"


def make_background(width: int, height: int) -> np.ndarray:
    """构造带纹理的静态背景，便于模板匹配与视觉核对。"""
    bg = np.full((height, width, 3), 215, dtype=np.uint8)
    for x in range(0, width, 40):
        cv2.line(bg, (x, 0), (x, height - 1), (185, 185, 185), 1)
    for y in range(0, height, 40):
        cv2.line(bg, (0, y), (width - 1, y), (185, 185, 185), 1)
    # 固定参考标记（模拟机架上的参考点）
    cv2.drawMarker(bg, (40, 40), (0, 0, 220), cv2.MARKER_CROSS, 18, 2)
    cv2.putText(bg, "FIXED REF", (60, 46), cv2.FONT_HERSHEY_SIMPLEX,
                0.45, (0, 0, 180), 1, cv2.LINE_AA)
    return bg


def make_target(size: int = 110) -> np.ndarray:
    """构造带棋盘纹理的目标块（模拟设备上的特征区域）。"""
    target = np.zeros((size, size, 3), dtype=np.uint8)
    cell = size // 10
    for r in range(10):
        for c in range(10):
            color = (40, 40, 40) if (r + c) % 2 == 0 else (235, 235, 235)
            target[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] = color
    cv2.rectangle(target, (0, 0), (size - 1, size - 1), (0, 120, 255), 3)
    return target


def build_frame(bg: np.ndarray, target: np.ndarray, t: float,
                freq_hz: float, amplitude_px: float,
                rolling_shutter: bool, fps: float) -> np.ndarray:
    """在背景上叠加按正弦振动的目标块。"""
    frame = bg.copy()
    height = frame.shape[0]
    size = target.shape[0]
    cx0, cy0 = 320, 240
    ts = np.arange(height, dtype=float) / max(fps, 1.0) if rolling_shutter else np.zeros(height)

    # 逐行计算位移：卷帘快门下每一行对应不同曝光时刻
    dx_by_row = amplitude_px * np.sin(2.0 * np.pi * freq_hz * (t + ts))
    dy_by_row = 1.5 * np.sin(2.0 * np.pi * 2.0 * (t + ts))

    if not rolling_shutter:
        x = int(round(cx0 - size / 2 + dx_by_row[cy0]))
        yy = int(round(cy0 - size / 2 + dy_by_row[cy0]))
        frame[yy:yy + size, x:x + size] = target
    else:
        y0 = int(round(cy0 - size / 2))
        for row in range(size):
            gy = y0 + row
            if 0 <= gy < height:
                x = int(round(cx0 - size / 2 + dx_by_row[gy]))
                frame[gy:gy + 1, x:x + size] = target[row:row + 1, :]
    return frame


def generate_video(output: Path = DEFAULT_OUTPUT, fps: float = 30.0,
                   duration_s: float = 5.0, freq_hz: float = 10.0,
                   amplitude_px: float = 6.0, rolling_shutter: bool = False) -> Path:
    """生成 MP4 仿真视频。"""
    width, height = 640, 480
    output.parent.mkdir(parents=True, exist_ok=True)
    bg = make_background(width, height)
    target = make_target(110)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(output), fourcc, fps, (width, height))
    if not writer.isOpened():
        raise RuntimeError("无法创建视频写入器，请检查 OpenCV 编码器支持")

    n_frames = int(round(fps * duration_s))
    for i in range(n_frames):
        t = i / fps
        frame = build_frame(bg, target, t, freq_hz, amplitude_px, rolling_shutter, fps)
        writer.write(frame)
    writer.release()
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="生成仿真振动视频")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--fps", type=float, default=30.0)
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--freq", type=float, default=10.0, help="振动频率 Hz")
    parser.add_argument("--amplitude", type=float, default=6.0, help="振动幅值 px")
    parser.add_argument("--rolling-shutter", action="store_true", help="模拟卷帘快门逐行曝光")
    args = parser.parse_args()

    out = generate_video(args.output, args.fps, args.duration,
                         args.freq, args.amplitude, args.rolling_shutter)
    print(f"仿真视频已生成: {out}")
    print(f"帧率 {args.fps:.0f} fps | 时长 {args.duration:.1f} s | "
          f"振动 {args.freq:.0f} Hz, 幅值 {args.amplitude:.1f} px | "
          f"卷帘快门: {'开' if args.rolling_shutter else '关'}")


if __name__ == "__main__":
    main()
