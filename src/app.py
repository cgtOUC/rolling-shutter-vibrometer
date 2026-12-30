"""卷帘快门测振分析软件（PyQt5 图形界面，对应手册第 7–8 周 M4/M5）。

功能：
- 导入视频，显示帧率、分辨率、总帧数
- 首帧上拖拽框选目标 ROI（红）与固定参考点 ROI（绿），也可手动输入坐标
- 后台线程执行位移提取（亚像素 + 参考点消晃）与 FFT 频谱分析
- 实时显示位移—时间曲线、幅值谱与峰值频率/幅值，支持 GSD 换算为 mm
- 导出位移 CSV、Markdown 分析报告与图像 PNG

运行：
    python src/app.py
    python src/app.py --demo data/sample_shake.mp4   # 自动载入示例视频与默认 ROI
"""

import argparse
import sys
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Qt5Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

# 中文字体（Windows 常用微软雅黑 / 黑体），避免图例出现方框
for _font in ("Microsoft YaHei", "SimHei", "SimSun"):
    if any(f.name == _font for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [_font]
        plt.rcParams["axes.unicode_minus"] = False
        break

import numpy as np
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from PyQt5.QtCore import QThread, Qt, pyqtSignal
from PyQt5.QtGui import QImage, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
                             QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
                             QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
                             QRadioButton, QStatusBar, QVBoxLayout, QWidget)

from displacement import DisplacementResult, parse_roi, track_displacement
from report import export_report
from spectrum import estimate_spectrum, lowpass_filter

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET_ROI = (265, 185, 110, 110)
DEFAULT_REF_ROI = (50, 50, 90, 60)


class RoiLabel(QLabel):
    """可拖拽框选 ROI 的首帧预览控件，红框=目标，绿框=参考点。"""

    roi_selected = pyqtSignal(tuple)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(360, 270)
        # 左上角对齐：居中偏移由 refresh() 手动计算，避免 QLabel 再居中一次导致 ROI 框错位
        self.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.setStyleSheet("background: #202020; border: 1px solid #555;")
        self._qimage = None
        self._offset = (0, 0)
        self._scale = (1.0, 1.0)
        self._drag_start = None
        self._temp_rect = None
        self._rects = {"target": None, "ref": None}
        self._mode = "target"

    def set_mode(self, mode: str) -> None:
        self._mode = mode

    def set_roi(self, kind: str, roi: tuple[int, int, int, int] | None) -> None:
        self._rects[kind] = roi
        self.refresh()

    def set_frame_bgr(self, frame_bgr: np.ndarray) -> None:
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        self._qimage = QImage(rgb.data, w, h, w * 3, QImage.Format_RGB888).copy()
        self.refresh()

    def refresh(self) -> None:
        if self._qimage is None:
            return
        # 在与控件等大的画布上先居中贴视频帧，再叠加 ROI 矩形，保证坐标一一对应
        canvas = QPixmap(self.size())
        canvas.fill(Qt.black)
        video_pm = QPixmap.fromImage(self._qimage).scaled(
            self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._offset = ((self.width() - video_pm.width()) // 2,
                        (self.height() - video_pm.height()) // 2)
        self._scale = (self._qimage.width() / max(video_pm.width(), 1),
                       self._qimage.height() / max(video_pm.height(), 1))

        painter = QPainter(canvas)
        painter.drawPixmap(self._offset[0], self._offset[1], video_pm)
        for kind, color in (("target", Qt.red), ("ref", Qt.green)):
            rect = self._rects[kind]
            if rect:
                x, y, w, h = rect
                px = self._offset[0] + x / self._scale[0]
                py = self._offset[1] + y / self._scale[1]
                pw = w / self._scale[0]
                ph = h / self._scale[1]
                painter.setPen(QPen(color, 2))
                painter.drawRect(int(px), int(py), int(pw), int(ph))
        if self._temp_rect:
            x1, y1, x2, y2 = self._temp_rect
            painter.setPen(QPen(Qt.yellow, 2, Qt.DashLine))
            painter.drawRect(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))
        painter.end()
        self.setPixmap(canvas)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.refresh()

    def _to_original(self, pos) -> tuple[int, int]:
        x = int(round((pos.x() - self._offset[0]) * self._scale[0]))
        y = int(round((pos.y() - self._offset[1]) * self._scale[1]))
        iw, ih = self._qimage.width(), self._qimage.height()
        return max(0, min(iw, x)), max(0, min(ih, y))

    def mousePressEvent(self, event) -> None:
        if self._qimage is None or event.button() != Qt.LeftButton:
            return
        self._drag_start = self._to_original(event.pos())
        self._temp_rect = None

    def mouseMoveEvent(self, event) -> None:
        if self._drag_start is None:
            return
        x2, y2 = self._to_original(event.pos())
        x1, y1 = self._drag_start
        self._temp_rect = (
            int(self._offset[0] + x1 / self._scale[0]),
            int(self._offset[1] + y1 / self._scale[1]),
            int(self._offset[0] + x2 / self._scale[0]),
            int(self._offset[1] + y2 / self._scale[1]),
        )
        self.refresh()

    def mouseReleaseEvent(self, event) -> None:
        if self._drag_start is None:
            return
        x2, y2 = self._to_original(event.pos())
        x1, y1 = self._drag_start
        self._drag_start = None
        self._temp_rect = None
        w, h = abs(x2 - x1), abs(y2 - y1)
        if w >= 8 and h >= 8:
            roi = (min(x1, x2), min(y1, y2), w, h)
            self.set_roi(self._mode, roi)
            self.roi_selected.emit(roi)


class AnalysisThread(QThread):
    """后台执行位移提取与频谱分析，避免阻塞界面。"""

    succeeded = pyqtSignal(object, object)
    failed = pyqtSignal(str)

    def __init__(self, video: Path, target_roi, ref_roi, params: dict, parent=None):
        super().__init__(parent)
        self.video = video
        self.target_roi = target_roi
        self.ref_roi = ref_roi
        self.params = params

    def run(self) -> None:
        try:
            res = track_displacement(
                self.video,
                self.target_roi,
                self.ref_roi,
                subpixel=self.params["subpixel"],
            )
            x = res.corrected_dx
            lowpass = self.params["lowpass"]
            if lowpass and lowpass > 0:
                x = lowpass_filter(x, res.fps, lowpass)
            nyq = res.fps / 2.0
            fmin = self.params["fmin"]
            fmax = min(self.params["fmax"], nyq - 0.05) if self.params["fmax"] else nyq - 0.05
            spec = estimate_spectrum(x, res.fps, window=self.params["window"],
                                     detrend=not bool(lowpass), fmin=fmin, fmax=fmax)
            self.succeeded.emit(res, spec)
        except Exception as exc:  # noqa: BLE001 - 线程内异常需反馈给界面
            self.failed.emit(f"{type(exc).__name__}: {exc}")


class MainWindow(QMainWindow):
    def __init__(self, demo_video: Path | None = None):
        super().__init__()
        self.setWindowTitle("卷帘快门测振分析软件 v0.1")
        self.resize(1180, 720)
        self.video_path = None
        self.video_meta = {}
        self.result = None
        self.spec = None
        self.worker = None
        self.gsd = None

        self._build_ui()
        if demo_video and demo_video.exists():
            self.load_video(demo_video, set_defaults=True)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        # 左侧：视频与参数面板
        left = QVBoxLayout()
        left.setStretch(0, 3)
        left.setStretch(1, 2)

        btn_row = QHBoxLayout()
        self.btn_open = QPushButton("打开视频")
        self.btn_open.clicked.connect(self.on_open_video)
        self.btn_analyze = QPushButton("开始分析")
        self.btn_analyze.clicked.connect(self.on_analyze)
        self.btn_analyze.setEnabled(False)
        btn_row.addWidget(self.btn_open)
        btn_row.addWidget(self.btn_analyze)
        left.addLayout(btn_row)

        self.info_label = QLabel("尚未载入视频")
        self.info_label.setWordWrap(True)
        left.addWidget(self.info_label)

        self.roi_label = RoiLabel()
        self.roi_label.set_roi("target", DEFAULT_TARGET_ROI)
        self.roi_label.set_roi("ref", DEFAULT_REF_ROI)
        left.addWidget(self.roi_label, stretch=3)

        mode_row = QHBoxLayout()
        self.rb_target = QRadioButton("框选目标 ROI（红）")
        self.rb_target.setChecked(True)
        self.rb_target.toggled.connect(lambda: self.roi_label.set_mode("target"))
        self.rb_ref = QRadioButton("框选参考 ROI（绿）")
        self.rb_ref.toggled.connect(lambda: self.roi_label.set_mode("ref"))
        mode_row.addWidget(self.rb_target)
        mode_row.addWidget(self.rb_ref)
        left.addLayout(mode_row)

        roi_box = QGroupBox("ROI 坐标 (x, y, w, h)")
        roi_form = QFormLayout(roi_box)
        self.ed_target = QLineEdit(",".join(map(str, DEFAULT_TARGET_ROI)))
        self.ed_ref = QLineEdit(",".join(map(str, DEFAULT_REF_ROI)))
        roi_form.addRow("目标", self.ed_target)
        roi_form.addRow("参考", self.ed_ref)
        self.ed_target.textChanged.connect(
            lambda: self._sync_roi_text("target", self.ed_target.text()))
        self.ed_ref.textChanged.connect(
            lambda: self._sync_roi_text("ref", self.ed_ref.text()))
        left.addWidget(roi_box)

        param_box = QGroupBox("分析参数")
        param_form = QFormLayout(param_box)
        self.cb_subpixel = QCheckBox("启用亚像素插值")
        self.cb_subpixel.setChecked(True)
        param_form.addRow("", self.cb_subpixel)
        self.sp_lowpass = QDoubleSpinBox()
        self.sp_lowpass.setRange(0, 500)
        self.sp_lowpass.setSingleStep(1)
        self.sp_lowpass.setValue(0)
        self.sp_lowpass.setSuffix(" Hz (0=不滤波)")
        param_form.addRow("低通", self.sp_lowpass)
        self.cb_window = QComboBox()
        self.cb_window.addItems(["hann", "none"])
        param_form.addRow("窗函数", self.cb_window)
        self.sp_fmin = QDoubleSpinBox()
        self.sp_fmin.setRange(0, 1000)
        self.sp_fmin.setValue(1.0)
        self.sp_fmax = QDoubleSpinBox()
        self.sp_fmax.setRange(0, 1000)
        self.sp_fmax.setValue(14.0)
        param_form.addRow("频率范围", self._hlayout(self.sp_fmin, self.sp_fmax))
        self.sp_gsd = QDoubleSpinBox()
        self.sp_gsd.setRange(0, 100)
        self.sp_gsd.setDecimals(6)
        self.sp_gsd.setValue(0)
        self.sp_gsd.setSuffix(" mm/px (0=仅像素)")
        param_form.addRow("GSD 标定", self.sp_gsd)
        left.addWidget(param_box)

        export_row = QHBoxLayout()
        for text, fn in (("导出 CSV", self.on_export_csv),
                         ("导出报告", self.on_export_report),
                         ("导出图像", self.on_export_figure)):
            btn = QPushButton(text)
            btn.clicked.connect(fn)
            export_row.addWidget(btn)
        left.addLayout(export_row)
        root.addLayout(left, stretch=4)

        # 右侧：Matplotlib 画布 + 结果摘要
        right = QVBoxLayout()
        self.figure = plt.Figure(figsize=(7, 6), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        right.addWidget(self.canvas, stretch=4)
        self.result_label = QLabel("分析结果将显示在这里")
        self.result_label.setWordWrap(True)
        self.result_label.setStyleSheet(
            "background: #f4f6f8; padding: 10px; border: 1px solid #d0d7de;")
        right.addWidget(self.result_label, stretch=1)
        root.addLayout(right, stretch=5)

        self.statusBar().showMessage("就绪")

    @staticmethod
    def _hlayout(*widgets) -> QHBoxLayout:
        lay = QHBoxLayout()
        for w in widgets:
            lay.addWidget(w)
        return lay

    def _sync_roi_text(self, kind: str, text: str) -> None:
        try:
            roi = parse_roi(text)
        except ValueError:
            return
        self.roi_label.set_roi(kind, roi)

    def load_video(self, path: Path, set_defaults: bool = False) -> None:
        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            QMessageBox.warning(self, "打开失败", f"无法打开视频：{path}")
            return
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        ok, frame = cap.read()
        cap.release()
        if not ok:
            QMessageBox.warning(self, "读取失败", "无法读取第一帧")
            return

        self.video_path = path
        self.video_meta = {"video": str(path), "total_frames": total,
                           "fps": fps, "width": width, "height": height}
        self.roi_label.set_frame_bgr(frame)
        if set_defaults:
            self.ed_target.setText(",".join(map(str, DEFAULT_TARGET_ROI)))
            self.ed_ref.setText(",".join(map(str, DEFAULT_REF_ROI)))
        self.info_label.setText(
            f"视频：{path.name}\n分辨率 {width}×{height} | 帧率 {fps:.2f} fps | 总帧数 {total}")
        self.btn_analyze.setEnabled(True)
        self.result = None
        self.spec = None
        self.statusBar().showMessage(f"已载入 {path.name}")

    def on_open_video(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "选择振动视频", str(ROOT / "data"), "视频文件 (*.mp4 *.avi *.mov *.mkv)")
        if path:
            self.load_video(Path(path))

    def _params(self) -> dict:
        return {
            "subpixel": self.cb_subpixel.isChecked(),
            "lowpass": self.sp_lowpass.value(),
            "window": self.cb_window.currentText(),
            "fmin": self.sp_fmin.value(),
            "fmax": self.sp_fmax.value(),
        }

    def on_analyze(self) -> None:
        if self.video_path is None:
            return
        try:
            target_roi = parse_roi(self.ed_target.text())
            ref_roi = parse_roi(self.ed_ref.text())
        except ValueError as exc:
            QMessageBox.warning(self, "ROI 格式错误", str(exc))
            return
        self.btn_analyze.setEnabled(False)
        self.statusBar().showMessage("分析中，请稍候…")
        self.worker = AnalysisThread(self.video_path, target_roi, ref_roi, self._params())
        self.worker.succeeded.connect(self.on_analysis_done)
        self.worker.failed.connect(self.on_analysis_failed)
        self.worker.start()

    def on_analysis_failed(self, message: str) -> None:
        self.btn_analyze.setEnabled(True)
        self.statusBar().showMessage("分析失败")
        QMessageBox.critical(self, "分析失败", message)

    def on_analysis_done(self, result: DisplacementResult, spec: dict) -> None:
        self.result = result
        self.spec = spec
        self.gsd = self.sp_gsd.value() or None
        self.btn_analyze.setEnabled(True)
        self.plot_results()
        amp_px = spec["peak_amp"]
        amp_text = f"{amp_px:.3f} px" + (
            f"（{amp_px * self.gsd:.4f} mm）" if self.gsd else "")
        self.result_label.setText(
            f"主振动频率：<b>{spec['peak_freq']:.3f} Hz</b>　|　"
            f"位移幅值：<b>{amp_text}</b><br>"
            f"采样 {result.fps:.2f} fps，{len(result.frames)} 帧，"
            f"频率分辨率 {spec['df']:.3f} Hz，平均相关系数 {result.score.mean():.4f}")
        self.statusBar().showMessage("分析完成")

    def plot_results(self) -> None:
        self.figure.clear()
        res, spec = self.result, self.spec
        ax1, ax2 = self.figure.subplots(2, 1)
        ax1.plot(res.times, res.dx, color="#9ecae1", linewidth=1.0, label="目标原始 dx")
        ax1.plot(res.times, res.ref_dx, color="#70ad47", linewidth=1.0,
                 linestyle="--", label="参考点晃动")
        ax1.plot(res.times, res.corrected_dx, color="#1f77b4", linewidth=1.5,
                 label="消晃后 dx")
        ax1.set_ylabel("Displacement (px)")
        ax1.set_title("Displacement Time Series")
        ax1.grid(True, alpha=0.3)
        ax1.legend(loc="upper right", fontsize=8)

        lowpass = self.sp_lowpass.value()
        signal = res.corrected_dx
        if lowpass and lowpass > 0:
            signal = lowpass_filter(signal, res.fps, lowpass)
        ax2.plot(spec["freqs"], spec["amp"], color="#d62728", linewidth=1.5)
        ax2.axvline(spec["peak_freq"], color="#444444", linestyle="--", linewidth=1.0)
        ax2.set_title(f"Peak: {spec['peak_freq']:.3f} Hz, {spec['peak_amp']:.3f} px")
        ax2.set_xlabel("Frequency (Hz)")
        ax2.set_ylabel("Amplitude (px)")
        ax2.set_xlim(0, min(spec["nyquist"], max(spec["peak_freq"] * 4, 25)))
        ax2.grid(True, alpha=0.3)
        self.figure.tight_layout()
        self.canvas.draw()

    def _require_result(self) -> bool:
        if self.result is None or self.spec is None:
            QMessageBox.information(self, "提示", "请先打开视频并完成分析")
            return False
        return True

    @staticmethod
    def _default_stem(video_path: Path) -> str:
        return video_path.stem or "analysis"

    def on_export_csv(self) -> None:
        if not self._require_result():
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "导出位移 CSV", str(ROOT / "data" / f"{self._default_stem(self.video_path)}_displacement.csv"),
            "CSV (*.csv)")
        if path:
            from displacement import save_csv
            save_csv(self.result, Path(path))
            self.statusBar().showMessage(f"已导出 CSV：{path}")

    def on_export_report(self) -> None:
        if not self._require_result():
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "导出分析报告", str(ROOT / "docs" / f"{self._default_stem(self.video_path)}_report.md"),
            "Markdown (*.md)")
        if path:
            meta = {**self.video_meta,
                    "roi": self.ed_target.text(), "ref_roi": self.ed_ref.text(),
                    "subpixel": self.cb_subpixel.isChecked(),
                    "lowpass": self.sp_lowpass.value() or "未启用",
                    "window": self.cb_window.currentText(),
                    "fmin": self.sp_fmin.value(), "fmax": self.sp_fmax.value()}
            export_report(self.result, self.spec, meta, Path(path),
                          gsd_mm_per_px=self.sp_gsd.value() or None)
            self.statusBar().showMessage(f"已导出报告：{path}")

    def on_export_figure(self) -> None:
        if not self._require_result():
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "导出结果图", str(ROOT / "docs" / "figures" / "gui_result.png"),
            "PNG (*.png)")
        if path:
            self.figure.savefig(path, dpi=150)
            self.statusBar().showMessage(f"已导出图像：{path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="卷帘快门测振分析软件")
    parser.add_argument("--demo", type=Path, default=None, help="启动时载入的示例视频")
    args = parser.parse_args()
    app = QApplication(sys.argv)
    win = MainWindow(args.demo)
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
