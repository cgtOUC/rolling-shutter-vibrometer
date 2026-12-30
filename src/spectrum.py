"""频谱与幅值分析模块（对应手册第 5–6 周 M3：SciPy 滤波与 FFT）。

功能：
- 去趋势 / Butterworth 低通滤波（scipy.signal）
- 加窗（Hann）单边幅值谱估计（numpy.fft.rfft）
- 峰值频率与幅值估计、频率分辨率计算
- 绘制位移—时间曲线与幅值谱并保存 PNG

运行示例：
    python src/spectrum.py --csv data/displacement_shake.csv
    python src/spectrum.py --video data/sample_shake.mp4 --roi 265,185,110,110 --ref-roi 50,50,90,60
"""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "docs" / "figures" / "spectrum_result.png"


def detrend_signal(x: np.ndarray, mode: str = "linear") -> np.ndarray:
    """去除均值（constant）或线性趋势（linear），避免低频漂移污染频谱。"""
    return signal.detrend(np.asarray(x, dtype=float), type=mode)


def lowpass_filter(x: np.ndarray, fps: float, cutoff_hz: float,
                   order: int = 4) -> np.ndarray:
    """零相位 Butterworth 低通滤波；截止频率需小于 Nyquist。"""
    nyq = 0.5 * fps
    if cutoff_hz <= 0 or cutoff_hz >= nyq:
        raise ValueError(f"截止频率须在 (0, {nyq:.2f}) Hz 之间")
    sos = signal.butter(order, cutoff_hz / nyq, btype="low", output="sos")
    return signal.sosfiltfilt(sos, np.asarray(x, dtype=float))


def estimate_spectrum(x: np.ndarray, fps: float, window: str = "hann",
                      detrend: bool = True, fmin: float | None = None,
                      fmax: float | None = None) -> dict:
    """计算单边幅值谱并给出峰值频率与幅值（单位与 x 相同，通常为 px）。

    单边幅值修正：非 DC / Nyquist 分量乘 2/N，并除以窗的相干增益 mean(w)。
    """
    x = np.asarray(x, dtype=float)
    if detrend:
        x = detrend_signal(x, "linear")
    n = len(x)
    if n < 2:
        raise ValueError("信号点数必须 >= 2")

    if window and window.lower() != "none":
        w = getattr(signal.windows, window.lower())(n, sym=False)
        xw = x * w
        coherent_gain = float(np.mean(w))
    else:
        xw = x
        coherent_gain = 1.0

    spectrum = np.fft.rfft(xw)
    freqs = np.fft.rfftfreq(n, d=1.0 / fps)
    amp = 2.0 * np.abs(spectrum) / (n * coherent_gain)
    # DC 与 Nyquist 在单边谱中只出现一次，不乘 2
    amp[0] /= 2.0
    if n % 2 == 0:
        amp[-1] /= 2.0

    mask = np.ones_like(freqs, dtype=bool)
    if fmin is not None:
        mask &= freqs >= fmin
    if fmax is not None:
        mask &= freqs <= fmax
    if not np.any(mask):
        raise ValueError("给定的频率范围内没有谱线")

    idx_valid = np.where(mask)[0]
    peak_idx = idx_valid[int(np.argmax(amp[idx_valid]))]
    return {
        "freqs": freqs,
        "amp": amp,
        "peak_freq": float(freqs[peak_idx]),
        "peak_amp": float(amp[peak_idx]),
        "df": float(fps / n),
        "nyquist": float(fps / 2.0),
        "duration_s": float(n / fps),
    }


def load_displacement_csv(path: Path, column: str = "corrected_dx_px") -> tuple[np.ndarray, float]:
    """从 displacement.py 输出的 CSV 读取时间序列，返回 (signal, fps)。"""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("CSV 为空")
    x = np.array([float(r[column]) for r in rows], dtype=float)
    times = np.array([float(r["time_s"]) for r in rows], dtype=float)
    fps = 1.0 / (times[1] - times[0]) if len(times) > 1 else 30.0
    return x, fps


def plot_result(times: np.ndarray, raw: np.ndarray, filtered: np.ndarray,
                spec: dict, output: Path, title: str = "Displacement and Amplitude Spectrum") -> Path:
    """绘制位移—时间曲线与幅值谱双图。"""
    output.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 1, figsize=(10, 7))
    axes[0].plot(times, raw, color="#9ecae1", linewidth=1.0, label="raw")
    axes[0].plot(times, filtered, color="#1f77b4", linewidth=1.6, label="filtered")
    axes[0].set_title(title)
    axes[0].set_ylabel("Displacement (px)")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend(loc="upper right")

    axes[1].plot(spec["freqs"], spec["amp"], color="#d62728", linewidth=1.5)
    axes[1].axvline(spec["peak_freq"], color="#444444", linestyle="--", linewidth=1.0)
    axes[1].set_title(f"Peak: {spec['peak_freq']:.2f} Hz, {spec['peak_amp']:.3f} px "
                      f"(df = {spec['df']:.3f} Hz)")
    axes[1].set_xlabel("Frequency (Hz)")
    axes[1].set_ylabel("Amplitude (px)")
    axes[1].set_xlim(0, min(spec["nyquist"], max(spec["peak_freq"] * 4, 25)))
    axes[1].grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output, dpi=150)
    plt.close()
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="位移信号滤波与 FFT 频谱分析")
    parser.add_argument("--csv", type=Path, default=None, help="位移 CSV 路径")
    parser.add_argument("--video", type=Path, default=None, help="直接分析视频（需配合 --roi/--ref-roi）")
    parser.add_argument("--roi", type=str, default=None)
    parser.add_argument("--ref-roi", type=str, default=None)
    parser.add_argument("--column", type=str, default="corrected_dx_px", help="CSV 中信号列名")
    parser.add_argument("--lowpass", type=float, default=None, help="低通截止频率 Hz（可选）")
    parser.add_argument("--window", type=str, default="hann", help="窗函数：hann / none")
    parser.add_argument("--fmin", type=float, default=None)
    parser.add_argument("--fmax", type=float, default=None)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="输出 PNG 路径")
    args = parser.parse_args()

    if args.video is not None:
        from displacement import parse_roi, track_displacement

        res = track_displacement(
            args.video,
            parse_roi(args.roi) if args.roi else None,
            parse_roi(args.ref_roi) if args.ref_roi else None,
        )
        x = res.corrected_dx
        times = res.times
        fps = res.fps
    elif args.csv is not None:
        x, fps = load_displacement_csv(args.csv, args.column)
        times = np.arange(len(x)) / fps
    else:
        parser.error("请提供 --csv 或 --video 之一")

    filtered = lowpass_filter(x, fps, args.lowpass) if args.lowpass else detrend_signal(x, "linear")
    spec = estimate_spectrum(filtered, fps, args.window, detrend=False,
                             fmin=args.fmin, fmax=args.fmax)
    out = plot_result(times, x, filtered, spec, args.output)

    print(f"信号点数 {len(x)} | 采样率 {fps:.2f} Hz | 时长 {spec['duration_s']:.2f} s | "
          f"Nyquist {spec['nyquist']:.2f} Hz | 频率分辨率 {spec['df']:.3f} Hz")
    print(f"峰值频率: {spec['peak_freq']:.3f} Hz | 峰值幅值: {spec['peak_amp']:.3f} px")
    print(f"图像已保存: {out}")


if __name__ == "__main__":
    main()
