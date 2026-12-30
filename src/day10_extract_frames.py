"""Day 10: OpenCV 读视频抽帧（基础版）。

参考手册第 10 天要求：学习 cv2.VideoCapture 读取视频、cap.read() 逐帧读取、
cv2.imwrite 保存图片；把一段视频每 10 帧保存 1 张图片，并打印总帧数与帧率。

默认读取 data/sample_vibration.mp4（可先运行 make_sample_video.py 生成）；
也可传入自己的手机视频路径作为第一个参数。

运行：
    python src/day10_extract_frames.py
    python src/day10_extract_frames.py data/my_video.mp4
"""

import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_VIDEO = ROOT / "data" / "sample_vibration.mp4"
DEFAULT_OUTDIR = ROOT / "data" / "frames_day10"
INTERVAL = 10


def main() -> None:
    video_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_VIDEO
    if not video_path.exists():
        print(f"找不到视频: {video_path}")
        print("请先运行 python src/make_sample_video.py 生成示例视频，或传入自己的视频路径")
        sys.exit(1)

    DEFAULT_OUTDIR.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"无法打开视频: {video_path}")
        sys.exit(1)

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"视频总帧数: {total_frames} | 帧率: {fps:.2f} fps | 分辨率: {width}x{height}")
    print(f"抽帧间隔: 每 {INTERVAL} 帧保存 1 张 | 输出目录: {DEFAULT_OUTDIR}")

    frame_index = 0
    saved = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_index % INTERVAL == 0:
            out_file = DEFAULT_OUTDIR / f"frame_{frame_index:05d}.jpg"
            cv2.imwrite(str(out_file), frame)
            saved += 1
        frame_index += 1

    cap.release()
    print(f"实际读取 {frame_index} 帧，保存 {saved} 张图片")


if __name__ == "__main__":
    main()
