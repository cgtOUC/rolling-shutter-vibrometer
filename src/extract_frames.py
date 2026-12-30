"""Day 11: 视频转帧脚本进阶（命令行参数化 + 函数化）。

在 Day 10 基础上增加：
- argparse 命令行参数：输入视频路径、输出文件夹、抽帧间隔、起始帧、文件名前缀
- 拆分为 video_info / extract_frames / main 等函数，便于复用

运行示例：
    python src/extract_frames.py --video data/sample_vibration.mp4 --outdir data/frames --interval 10
    python src/extract_frames.py --video data/my_video.mp4 --outdir data/frames --interval 5 --start 30
"""

import argparse
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_VIDEO = ROOT / "data" / "sample_vibration.mp4"
DEFAULT_OUTDIR = ROOT / "data" / "frames"


def video_info(cap: cv2.VideoCapture) -> dict:
    """读取视频元信息。"""
    return {
        "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        "fps": cap.get(cv2.CAP_PROP_FPS),
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
    }


def open_video(video_path: Path) -> cv2.VideoCapture:
    """打开视频并做基本检查。"""
    if not video_path.exists():
        raise FileNotFoundError(f"找不到视频文件: {video_path}")
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频（编码或文件损坏）: {video_path}")
    return cap


def extract_frames(video_path: Path, outdir: Path, interval: int = 10,
                   start: int = 0, prefix: str = "frame", jpeg_quality: int = 95) -> dict:
    """按给定间隔抽帧并保存为 JPG，返回统计信息。"""
    if interval < 1:
        raise ValueError("--interval 必须 >= 1")
    outdir.mkdir(parents=True, exist_ok=True)
    cap = open_video(video_path)
    try:
        info = video_info(cap)
        frame_index = 0
        saved = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if frame_index >= start and (frame_index - start) % interval == 0:
                out_file = outdir / f"{prefix}_{frame_index:05d}.jpg"
                cv2.imwrite(str(out_file), frame, [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality])
                saved += 1
            frame_index += 1
    finally:
        cap.release()
    return {**info, "read_frames": frame_index, "saved_frames": saved, "outdir": outdir}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="按间隔从视频中抽帧并保存为 JPG")
    parser.add_argument("--video", type=Path, default=DEFAULT_VIDEO, help="输入视频路径")
    parser.add_argument("--outdir", type=Path, default=DEFAULT_OUTDIR, help="输出图片文件夹")
    parser.add_argument("--interval", type=int, default=10, help="抽帧间隔（每 N 帧保存 1 张）")
    parser.add_argument("--start", type=int, default=0, help="从第几帧开始抽（默认 0）")
    parser.add_argument("--prefix", type=str, default="frame", help="输出文件名前缀")
    parser.add_argument("--jpeg-quality", type=int, default=95, help="JPG 质量 1-100")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    stats = extract_frames(args.video, args.outdir, args.interval,
                           args.start, args.prefix, args.jpeg_quality)
    print(f"输入视频: {args.video}")
    print(f"总帧数: {stats['total_frames']} | 帧率: {stats['fps']:.2f} fps | "
          f"分辨率: {stats['width']}x{stats['height']}")
    print(f"实际读取: {stats['read_frames']} 帧 | 保存: {stats['saved_frames']} 张")
    print(f"输出目录: {stats['outdir']}")


if __name__ == "__main__":
    main()
