"""Day 9: NumPy 与 Matplotlib 练习。

参考手册第 9 天要求：生成一个 10 Hz 正弦信号（采样率 1000 Hz，时长 1 秒），
用 Matplotlib 画出波形并保存为 PNG 图片；图中正好包含 10 个完整周期。

运行：
    python src/day09_sine_wave.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 无窗口后端，便于命令行直接保存图片
import matplotlib.pyplot as plt
import numpy as np

FREQUENCY_HZ = 10.0
SAMPLE_RATE_HZ = 1000.0
DURATION_S = 1.0
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "docs" / "figures" / "day09_sine_10Hz.png"


def generate_sine(freq_hz: float = FREQUENCY_HZ,
                  sample_rate_hz: float = SAMPLE_RATE_HZ,
                  duration_s: float = DURATION_S) -> tuple[np.ndarray, np.ndarray]:
    """生成正弦信号，返回 (时间数组 t, 幅值数组 y)。"""
    n_samples = int(round(sample_rate_hz * duration_s))
    t = np.arange(n_samples, dtype=float) / sample_rate_hz
    y = np.sin(2.0 * np.pi * freq_hz * t)
    return t, y


def plot_and_save(t: np.ndarray, y: np.ndarray, output: Path = OUTPUT_PATH) -> Path:
    """绘制波形并保存 PNG。"""
    output.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(10, 4))
    plt.plot(t, y, linewidth=1.8, color="#1f77b4")
    plt.title("10 Hz Sine Wave (fs = 1000 Hz, duration = 1 s, 10 cycles)")
    plt.xlabel("Time (s)")
    plt.ylabel("Amplitude")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, t[-1])
    plt.xticks(np.arange(0, 1.01, 0.1))
    plt.tight_layout()
    plt.savefig(output, dpi=150)
    plt.close()
    return output


def main() -> None:
    t, y = generate_sine()
    cycles = FREQUENCY_HZ * DURATION_S
    print(f"采样点数: {len(t)} | 采样率: {SAMPLE_RATE_HZ:.0f} Hz | 时长: {DURATION_S:.1f} s")
    print(f"信号频率: {FREQUENCY_HZ:.0f} Hz | 完整周期数: {cycles:.0f}")
    assert len(t) == 1000
    assert abs(cycles - 10.0) < 1e-9
    assert np.isclose(y.max(), 1.0) and np.isclose(y.min(), -1.0)

    out = plot_and_save(t, y)
    print(f"波形图已保存: {out}")


if __name__ == "__main__":
    main()
