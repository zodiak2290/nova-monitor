from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass

import psutil
from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont, QLinearGradient
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QSizePolicy
)


@dataclass
class Metrics:
    cpu: float = 0.0
    cpu_freq: float = 0.0
    ram: float = 0.0
    ram_used: float = 0.0
    ram_total: float = 0.0
    disk: float = 0.0
    disk_used: float = 0.0
    disk_total: float = 0.0
    disk_read: float = 0.0
    disk_write: float = 0.0
    net_down: float = 0.0
    net_up: float = 0.0
    gpu: float | None = None
    gpu_temp: float | None = None
    gpu_memory: float | None = None
    battery: float | None = None
    charging: bool | None = None


class GaugeWidget(QWidget):
    """Compact circular usage gauge drawn with Qt (no external assets)."""

    def __init__(self, accent: str):
        super().__init__()
        self.accent = QColor(accent)
        self.value: float | None = 0
        self.setFixedSize(82, 82)

    def set_value(self, value: float | None) -> None:
        self.value = None if value is None else max(0.0, min(100.0, value))
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height()) - 10
        rect = self.rect().adjusted(5, 5, -5, -5)
        pen = QPen(QColor(100, 112, 130, 65), 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(rect, 135 * 16, -270 * 16)

        if self.value is not None:
            pen = QPen(self.accent, 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawArc(rect, 135 * 16, int(-270 * 16 * self.value / 100))

        painter.setPen(QColor("#eef2f8"))
        font = QFont("Segoe UI", 13, QFont.Weight.Bold)
        painter.setFont(font)
        text = "N/A" if self.value is None else f"{self.value:.0f}%"
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, text)
        painter.end()


class MetricCard(QFrame):
    def __init__(self, title: str, accent: str = "#8bd5a8"):
        super().__init__()
        self.setObjectName("metricCard")
        self.setStyleSheet("""
            QFrame#metricCard {
                background: rgba(38, 44, 56, 158);
                border: 1px solid rgba(205, 218, 238, 38);
                border-radius: 12px;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 9, 10, 9)
        layout.setSpacing(4)

        self.title = QLabel(title.upper())
        self.title.setStyleSheet("color:#7d8796;font-size:9px;font-weight:700;letter-spacing:1px;")
        self.gauge = GaugeWidget(accent)
        self.detail = QLabel("")
        self.detail.setStyleSheet("color:#87909e;font-size:9px;")
        self.detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.detail.setWordWrap(True)

        layout.addWidget(self.title)
        layout.addWidget(self.gauge, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.detail)

    def set_metric(self, value: float | None, detail: str = "") -> None:
        self.gauge.set_value(value)
        self.detail.setText(detail)


class NovaMonitor(QWidget):
    BG = "#101216"
    GREEN = "#8bd5a8"
    MUTED = "#87909e"

    def __init__(self):
        super().__init__()
        self.setWindowTitle("NOVA Monitor")
        self.setFixedWidth(350)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.drag_position: QPoint | None = None
        self._last_disk = psutil.disk_io_counters()
        self._last_net = psutil.net_io_counters()

        self._build_ui()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh_metrics)
        self._timer.start(1000)
        self.refresh_metrics()

    def paintEvent(self, event) -> None:
        # A translucent, rounded glass surface. The alpha channel lets the desktop
        # subtly show through without sacrificing text contrast.
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(1, 1, -1, -1)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0.0, QColor(30, 36, 48, 224))
        gradient.setColorAt(0.55, QColor(18, 22, 30, 218))
        gradient.setColorAt(1.0, QColor(25, 31, 42, 226))
        painter.setPen(QPen(QColor(210, 225, 245, 55), 1))
        painter.setBrush(QBrush(gradient))
        painter.drawRoundedRect(rect, 18, 18)
        # A faint highlight along the top edge gives the panel a glass-like rim.
        painter.setPen(QPen(QColor(235, 243, 255, 34), 1))
        painter.drawLine(18, 2, self.width() - 18, 2)
        painter.end()

    def _build_ui(self) -> None:
        self.setStyleSheet(f"""
            QWidget#root {{
                background: transparent;
                border: none;
                color: #e7eaf0;
                font-family: 'Segoe UI';
            }}
            QLabel {{ background: transparent; }}
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 14)
        root.setSpacing(10)

        header = QHBoxLayout()
        brand = QLabel("NOVA")
        brand.setStyleSheet("font-size:16px;font-weight:800;letter-spacing:2px;color:#e8edf4;")
        subtitle = QLabel("SYSTEM MONITOR")
        subtitle.setStyleSheet("font-size:8px;font-weight:700;letter-spacing:1px;color:#6f7886;")
        brand_box = QVBoxLayout()
        brand_box.setSpacing(0)
        brand_box.addWidget(brand)
        brand_box.addWidget(subtitle)
        header.addLayout(brand_box)
        header.addStretch()

        self.status = QLabel("● LIVE")
        self.status.setStyleSheet(f"color:{self.GREEN};font-size:9px;font-weight:700;")
        header.addWidget(self.status)

        minimize = self._window_button("—")
        minimize.clicked.connect(self.showMinimized)
        close = self._window_button("×")
        close.clicked.connect(self.close)
        header.addWidget(minimize)
        header.addWidget(close)
        root.addLayout(header)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color:#282d36;")
        root.addWidget(divider)

        grid = QHBoxLayout()
        grid.setSpacing(8)
        left = QVBoxLayout()
        right = QVBoxLayout()
        left.setSpacing(8)
        right.setSpacing(8)

        self.cpu_card = MetricCard("CPU", "#8bd5a8")
        self.ram_card = MetricCard("Memory", "#8bb8f0")
        self.gpu_card = MetricCard("GPU", "#c4a7e7")
        self.disk_card = MetricCard("SSD / C:", "#f2c38b")
        left.addWidget(self.cpu_card)
        left.addWidget(self.ram_card)
        right.addWidget(self.gpu_card)
        right.addWidget(self.disk_card)
        grid.addLayout(left)
        grid.addLayout(right)
        root.addLayout(grid)

        net_card = QFrame()
        net_card.setStyleSheet("background:rgba(38,44,56,150);border:1px solid rgba(205,218,238,38);border-radius:12px;")
        net_layout = QVBoxLayout(net_card)
        net_layout.setContentsMargins(12, 10, 12, 10)
        net_layout.setSpacing(6)
        net_title = QLabel("NETWORK")
        net_title.setStyleSheet("color:#7d8796;font-size:9px;font-weight:700;letter-spacing:1px;border:none;")
        net_layout.addWidget(net_title)
        net_row = QHBoxLayout()
        self.download_label = QLabel("↓  --")
        self.upload_label = QLabel("↑  --")
        for label, color in ((self.download_label, "#8bb8f0"), (self.upload_label, "#c4a7e7")):
            label.setStyleSheet(f"color:{color};font-size:12px;font-weight:700;border:none;")
            net_row.addWidget(label)
        net_row.addStretch()
        net_layout.addLayout(net_row)
        root.addWidget(net_card)

        footer = QHBoxLayout()
        self.battery_label = QLabel("BATTERY  --")
        self.battery_label.setStyleSheet("color:#697381;font-size:8px;font-weight:700;letter-spacing:1px;")
        footer.addWidget(self.battery_label)
        footer.addStretch()
        self.updated_label = QLabel("UPDATING EVERY 1S")
        self.updated_label.setStyleSheet("color:#555e6b;font-size:8px;")
        footer.addWidget(self.updated_label)
        root.addLayout(footer)

        self.setObjectName("root")
        self.setMinimumHeight(455)

    def _window_button(self, text: str):
        from PySide6.QtWidgets import QPushButton
        button = QPushButton(text)
        button.setFixedSize(22, 22)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setStyleSheet("""
            QPushButton { color:#aab4c3;background:rgba(125,139,160,42);border:1px solid rgba(220,230,245,24);border-radius:7px;font-size:12px; }
            QPushButton:hover { color:#ffffff;background:rgba(150,165,190,85); }
        """)
        return button

    @staticmethod
    def _format_bytes(value: float) -> str:
        units = ("B/s", "KB/s", "MB/s", "GB/s")
        for unit in units:
            if value < 1024 or unit == units[-1]:
                return f"{value:.1f} {unit}"
            value /= 1024
        return f"{value:.1f} GB/s"

    @staticmethod
    def _query_nvidia() -> tuple[float | None, float | None, float | None]:
        if not shutil.which("nvidia-smi"):
            return None, None, None
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu,memory.used",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=2, check=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            values = [v.strip() for v in result.stdout.strip().split(",")]
            if len(values) >= 3:
                return float(values[0]), float(values[1]), float(values[2])
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        return None, None, None

    def refresh_metrics(self) -> None:
        try:
            cpu = psutil.cpu_percent(interval=None)
            freq = psutil.cpu_freq()
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
            disk_io = psutil.disk_io_counters()
            net = psutil.net_io_counters()

            disk_read = disk_write = net_down = net_up = 0.0
            if self._last_disk and disk_io:
                disk_read = max(0, disk_io.read_bytes - self._last_disk.read_bytes)
                disk_write = max(0, disk_io.write_bytes - self._last_disk.write_bytes)
            if self._last_net and net:
                net_down = max(0, net.bytes_recv - self._last_net.bytes_recv)
                net_up = max(0, net.bytes_sent - self._last_net.bytes_sent)
            self._last_disk, self._last_net = disk_io, net

            self.cpu_card.set_metric(cpu, f"{freq.current:.2f} GHz" if freq else "Frequency unavailable")
            self.ram_card.set_metric(memory.percent, f"{memory.used / 1024**3:.1f} GB used · {memory.available / 1024**3:.1f} GB free")
            self.disk_card.set_metric(disk.percent, f"{self._format_bytes(disk_read)} read · {self._format_bytes(disk_write)} write")

            gpu, gpu_temp, gpu_mem = self._query_nvidia()
            gpu_value = f"{gpu:.0f}%" if gpu is not None else "N/A"
            gpu_detail = f"{gpu_temp:.0f}°C · {gpu_mem:.0f} MB VRAM" if gpu_temp is not None and gpu_mem is not None else "NVIDIA telemetry unavailable"
            self.gpu_card.set_metric(gpu, gpu_detail)

            self.download_label.setText("↓  " + self._format_bytes(net_down))
            self.upload_label.setText("↑  " + self._format_bytes(net_up))

            battery = psutil.sensors_battery()
            if battery:
                state = "CHARGING" if battery.power_plugged else "ON BATTERY"
                self.battery_label.setText(f"BATTERY  {battery.percent:.0f}% · {state}")
            else:
                self.battery_label.setText("BATTERY  N/A")

            self.updated_label.setText("LIVE · 1 SECOND")
        except Exception as exc:
            self.status.setText("● CHECK")
            self.updated_label.setText(f"Metric error: {type(exc).__name__}")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self.drag_position is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self.drag_position = None
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("NOVA Monitor")
    window = NovaMonitor()
    window.move(40, 80)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
