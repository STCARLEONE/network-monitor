#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║   🎮 Advanced Gaming Network Monitor                                         ║
║                                                                              ║
║   Developed by: stcarleone                                                    ║
║   Created: 2026                                                              ║
║                                                                              ║
║   Features:                                                                  ║
║   • Multi-host monitoring with tabs                                          ║
║   • Real-time ping, jitter & packet loss graphs                              ║
║   • 95th & 99th percentile statistics                                        ║
║   • Customizable warning thresholds & intervals                              ║
║   • System tray integration                                                  ║
║   • CSV logging & export                                                     ║
║   • Dark gaming theme                                                        ║
║                                                                              ║
║   Contact: stcarleone                                                        ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import sys
from collections import deque
from statistics import mean, stdev
from datetime import datetime
import csv

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QAction, QFont
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTabWidget, QSpinBox, QDoubleSpinBox,
    QGroupBox, QFormLayout, QSystemTrayIcon, QMenu, QMessageBox,
    QStyle, QFileDialog, QFrame, QSizePolicy, QComboBox, QGridLayout
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from ping3 import ping
import numpy as np


class NetworkMonitorTab(QWidget):
    """Each tab monitors one host independently."""

    def __init__(self, host="8.8.8.8", interval=250, threshold=100, parent=None):
        super().__init__(parent)
        self.host = host
        self.interval = interval
        self.warning_threshold = threshold
        self.pings = deque(maxlen=200)
        self.jitters = deque(maxlen=200)
        self.loss_history = deque(maxlen=200)
        self.timestamps = deque(maxlen=200)
        self.total_sent = 0
        self.total_lost = 0
        self.running = False
        self.log_file = None
        self.log_writer = None
        self.init_ui()
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_network)

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)

        # Settings Panel
        settings_group = QGroupBox("⚙️ Settings")
        settings_group.setStyleSheet(self._groupbox_style())
        settings_layout = QGridLayout()

        # Host input
        settings_layout.addWidget(QLabel("Host:"), 0, 0)
        self.host_input = QLineEdit(self.host)
        self.host_input.setPlaceholderText("e.g. 8.8.8.8 or google.com")
        self.host_input.setStyleSheet(self._input_style())
        settings_layout.addWidget(self.host_input, 0, 1)

        # Interval
        settings_layout.addWidget(QLabel("Interval (ms):"), 0, 2)
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(100, 5000)
        self.interval_spin.setValue(self.interval)
        self.interval_spin.setSingleStep(50)
        settings_layout.addWidget(self.interval_spin, 0, 3)

        # Threshold
        settings_layout.addWidget(QLabel("Warning Threshold (ms):"), 1, 0)
        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(1, 2000)
        self.threshold_spin.setValue(self.warning_threshold)
        self.threshold_spin.setSingleStep(10)
        self.threshold_spin.setDecimals(0)
        settings_layout.addWidget(self.threshold_spin, 1, 1)

        # Packet size
        settings_layout.addWidget(QLabel("Packet Size:"), 1, 2)
        self.packet_size_spin = QSpinBox()
        self.packet_size_spin.setRange(1, 65500)
        self.packet_size_spin.setValue(56)
        settings_layout.addWidget(self.packet_size_spin, 1, 3)

        # Buttons
        self.start_btn = QPushButton("▶ Start")
        self.stop_btn = QPushButton("⏹ Stop")
        self.export_btn = QPushButton("📊 Export CSV")

        for btn in [self.start_btn, self.stop_btn, self.export_btn]:
            btn.setStyleSheet(self._button_style())

        self.start_btn.clicked.connect(self.start_monitoring)
        self.stop_btn.clicked.connect(self.stop_monitoring)
        self.export_btn.clicked.connect(self.export_data)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addWidget(self.export_btn)
        btn_layout.addStretch()
        settings_layout.addLayout(btn_layout, 2, 0, 1, 4)

        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)

        # Stats Panel
        stats_group = QGroupBox("📈 Live Statistics")
        stats_group.setStyleSheet(self._groupbox_style())
        stats_layout = QGridLayout()
        stats_layout.setSpacing(8)

        self.stat_labels = {}
        stat_names = [
            ("ping", "Current Ping", "-- ms", "#00ff88"),
            ("jitter", "Jitter", "-- ms", "#ffaa00"),
            ("loss", "Packet Loss", "-- %", "#ff4444"),
            ("avg", "Average", "-- ms", "#00ccff"),
            ("min", "Min", "-- ms", "#00ff88"),
            ("max", "Max", "-- ms", "#ff6666"),
            ("p95", "95th Percentile", "-- ms", "#ff00ff"),
            ("p99", "99th Percentile", "-- ms", "#aa00ff"),
            ("sent", "Total Sent", "--", "#cccccc"),
            ("lost", "Total Lost", "--", "#ff4444"),
        ]

        for i, (key, name, default, color) in enumerate(stat_names):
            row = i // 5
            col = i % 5
            container = self._stat_card(name, default, color)
            self.stat_labels[key] = container[1]
            stats_layout.addWidget(container[0], row, col)

        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)

        # Charts
        charts_group = QGroupBox("📊 Charts")
        charts_group.setStyleSheet(self._groupbox_style())
        charts_layout = QVBoxLayout()

        self.figure = Figure(figsize=(10, 4), dpi=100)
        self.figure.patch.set_facecolor('#121212')
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setStyleSheet("background-color: #121212;")

        self.ax_ping = self.figure.add_subplot(211)
        self.ax_jitter = self.ax_ping.twinx()
        self.ax_loss = self.figure.add_subplot(212, sharex=self.ax_ping)

        self._setup_axes()
        self.figure.tight_layout(pad=3.0)
        charts_layout.addWidget(self.canvas)
        charts_group.setLayout(charts_layout)
        layout.addWidget(charts_group, stretch=1)

        self.setLayout(layout)

    def _groupbox_style(self):
        return """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #444;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                color: #ccc;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """

    def _input_style(self):
        return """
            QLineEdit {
                background-color: #1f1f1f;
                color: white;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 6px;
            }
            QLineEdit:focus {
                border-color: #00ff88;
            }
        """

    def _button_style(self):
        return """
            QPushButton {
                background-color: #2a2a2a;
                color: white;
                border: 1px solid #555;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3a3a3a;
                border-color: #777;
            }
            QPushButton:pressed {
                background-color: #444;
            }
            QPushButton:disabled {
                background-color: #1a1a1a;
                color: #666;
            }
        """

    def _stat_card(self, name, default, color):
        container = QFrame()
        container.setStyleSheet(f"""
            QFrame {{
                background-color: #1a1a1a;
                border-radius: 8px;
                border: 1px solid #333;
            }}
        """)
        container_layout = QVBoxLayout(container)
        container_layout.setSpacing(2)
        container_layout.setContentsMargins(10, 8, 10, 8)

        title = QLabel(name)
        title.setStyleSheet("color: #888; font-size: 10px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        value = QLabel(default)
        value.setStyleSheet(f"color: {color}; font-size: 16px; font-weight: bold;")
        value.setAlignment(Qt.AlignmentFlag.AlignCenter)

        container_layout.addWidget(title)
        container_layout.addWidget(value)

        return (container, value)

    def _setup_axes(self):
        for ax in [self.ax_ping, self.ax_loss]:
            ax.set_facecolor('#1a1a1a')
            ax.tick_params(colors='white')
            for spine in ax.spines.values():
                spine.set_color('#444')
            ax.grid(True, alpha=0.2, color='white')

        self.ax_ping.set_ylabel("Ping (ms)", color='white')
        self.ax_ping.set_title("Live Ping & Jitter", color='white', fontsize=12, fontweight='bold')

        self.ax_jitter.set_ylabel("Jitter (ms)", color='#ffaa00')
        self.ax_jitter.tick_params(colors='#ffaa00')
        self.ax_jitter.spines['right'].set_color('#ffaa00')

        self.ax_loss.set_ylabel("Loss %", color='#ff4444')
        self.ax_loss.set_xlabel("Sample", color='white')
        self.ax_loss.set_title("Packet Loss History", color='white', fontsize=12, fontweight='bold')
        self.ax_loss.set_ylim(0, 100)

    def start_monitoring(self):
        self.host = self.host_input.text().strip()
        self.interval = self.interval_spin.value()
        self.warning_threshold = self.threshold_spin.value()

        self.total_sent = 0
        self.total_lost = 0
        self.pings.clear()
        self.jitters.clear()
        self.loss_history.clear()
        self.timestamps.clear()

        if self.log_file:
            self.log_file.close()
        log_filename = f"ping_log_{self.host.replace('.', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        self.log_file = open(log_filename, "w", newline="")
        self.log_writer = csv.writer(self.log_file)
        self.log_writer.writerow(["Timestamp", "Host", "Ping_ms", "Jitter_ms", "Packet_Loss_%", "Status"])

        self.running = True
        self.timer.start(self.interval)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.host_input.setEnabled(False)

    def stop_monitoring(self):
        self.running = False
        self.timer.stop()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.host_input.setEnabled(True)
        if self.log_file:
            self.log_file.close()
            self.log_file = None

    def update_network(self):
        if not self.running:
            return

        self.total_sent += 1
        timestamp = datetime.now()

        try:
            result = ping(self.host, timeout=2, unit="ms", size=self.packet_size_spin.value())

            if result is None or result is False:
                self.total_lost += 1
                self.handle_timeout(timestamp)
                return

            self.pings.append(result)
            self.timestamps.append(timestamp)

            recent_pings = list(self.pings)[-10:]
            jitter = stdev(recent_pings) if len(recent_pings) > 1 else 0
            self.jitters.append(jitter)

            packet_loss = (self.total_lost / self.total_sent) * 100
            self.loss_history.append(packet_loss)

            current_ping = result
            avg_ping = mean(self.pings)
            min_ping = min(self.pings)
            max_ping = max(self.pings)

            pings_array = np.array(list(self.pings))
            p95 = np.percentile(pings_array, 95)
            p99 = np.percentile(pings_array, 99)

            status_color = "#00ff88" if current_ping < self.warning_threshold else "#ffaa00" if current_ping < self.warning_threshold * 2 else "#ff4444"
            status_text = "Good" if current_ping < self.warning_threshold else "Warning" if current_ping < self.warning_threshold * 2 else "Critical"

            self.stat_labels["ping"].setText(f"{current_ping:.1f} ms")
            self.stat_labels["ping"].setStyleSheet(f"color: {status_color}; font-size: 16px; font-weight: bold;")
            self.stat_labels["jitter"].setText(f"{jitter:.1f} ms")
            self.stat_labels["loss"].setText(f"{packet_loss:.1f}%")
            self.stat_labels["avg"].setText(f"{avg_ping:.1f} ms")
            self.stat_labels["min"].setText(f"{min_ping:.1f} ms")
            self.stat_labels["max"].setText(f"{max_ping:.1f} ms")
            self.stat_labels["p95"].setText(f"{p95:.1f} ms")
            self.stat_labels["p99"].setText(f"{p99:.1f} ms")
            self.stat_labels["sent"].setText(str(self.total_sent))
            self.stat_labels["lost"].setText(str(self.total_lost))

            if self.log_writer:
                self.log_writer.writerow([
                    timestamp.isoformat(), self.host, f"{current_ping:.2f}",
                    f"{jitter:.2f}", f"{packet_loss:.2f}", status_text
                ])

            self.draw_chart()

        except Exception as e:
            self.total_lost += 1
            print(f"Error pinging {self.host}: {e}")
            self.handle_timeout(timestamp)

    def handle_timeout(self, timestamp):
        self.timestamps.append(timestamp)
        self.loss_history.append((self.total_lost / self.total_sent) * 100)

        self.stat_labels["ping"].setText("TIMEOUT")
        self.stat_labels["ping"].setStyleSheet("color: #ff4444; font-size: 16px; font-weight: bold;")

        packet_loss = (self.total_lost / self.total_sent) * 100
        self.stat_labels["loss"].setText(f"{packet_loss:.1f}%")
        self.stat_labels["sent"].setText(str(self.total_sent))
        self.stat_labels["lost"].setText(str(self.total_lost))

        if self.log_writer:
            self.log_writer.writerow([timestamp.isoformat(), self.host, "TIMEOUT", "N/A", f"{packet_loss:.2f}", "Timeout"])

        self.draw_chart()

    def draw_chart(self):
        self.ax_ping.clear()
        self.ax_jitter.clear()
        self.ax_loss.clear()
        self._setup_axes()

        if len(self.pings) > 0:
            x = range(len(self.pings))
            pings_list = list(self.pings)

            self.ax_ping.plot(x, pings_list, linewidth=2, color='#00ff88', alpha=0.8, label='Ping')
            self.ax_ping.fill_between(x, pings_list, alpha=0.2, color='#00ff88')

            self.ax_ping.axhline(y=self.warning_threshold, color='#ffaa00', linestyle='--', alpha=0.7, linewidth=1.5, label=f'Warning ({self.warning_threshold:.0f}ms)')
            self.ax_ping.axhline(y=self.warning_threshold * 2, color='#ff4444', linestyle='--', alpha=0.7, linewidth=1.5, label=f'Critical ({self.warning_threshold * 2:.0f}ms)')

            if len(self.jitters) > 0:
                self.ax_jitter.plot(x, list(self.jitters), linewidth=1.5, color='#ffaa00', alpha=0.7, linestyle='--', label='Jitter')

            self.ax_ping.legend(loc='upper left', facecolor='#1a1a1a', edgecolor='#444', labelcolor='white')

            if len(self.loss_history) > 0:
                loss_list = list(self.loss_history)
                self.ax_loss.fill_between(range(len(loss_list)), loss_list, alpha=0.3, color='#ff4444')
                self.ax_loss.plot(range(len(loss_list)), loss_list, linewidth=2, color='#ff4444', label='Packet Loss %')
                self.ax_loss.legend(loc='upper left', facecolor='#1a1a1a', edgecolor='#444', labelcolor='white')

        self.figure.tight_layout(pad=3.0)
        self.canvas.draw()

    def export_data(self):
        if not self.pings:
            QMessageBox.warning(self, "No Data", "No data to export. Start monitoring first.")
            return

        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Data",
            f"network_data_{self.host}_{datetime.now().strftime('%Y%m%d')}.csv",
            "CSV Files (*.csv)"
        )

        if filename:
            with open(filename, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["Index", "Timestamp", "Ping_ms", "Jitter_ms", "Packet_Loss_%"])
                pings_list = list(self.pings)
                jitters_list = list(self.jitters) if self.jitters else [0] * len(pings_list)
                loss_list = list(self.loss_history) if self.loss_history else [0] * len(pings_list)
                timestamps_list = list(self.timestamps) if self.timestamps else [""] * len(pings_list)

                for i in range(len(pings_list)):
                    writer.writerow([
                        i, timestamps_list[i] if i < len(timestamps_list) else "",
                        f"{pings_list[i]:.2f}",
                        f"{jitters_list[i]:.2f}" if i < len(jitters_list) else "0",
                        f"{loss_list[i]:.2f}" if i < len(loss_list) else "0"
                    ])
            QMessageBox.information(self, "Export Complete", f"Data exported to {filename}")

    def closeEvent(self, event):
        self.stop_monitoring()
        event.accept()


class AboutDialog(QWidget):
    """About dialog showing developer signature."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About")
        self.setFixedSize(500, 400)
        self.setStyleSheet("""
            QWidget { background-color: #121212; color: white; }
            QLabel { color: #ccc; }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        logo = QLabel("🎮")
        logo.setStyleSheet("font-size: 64px;")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo)

        title = QLabel("Advanced Gaming Network Monitor")
        title.setStyleSheet("color: #00ff88; font-size: 18px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        sig_frame = QFrame()
        sig_frame.setStyleSheet("""
            QFrame {
                background-color: #1a1a1a;
                border: 2px solid #00ff88;
                border-radius: 10px;
                padding: 15px;
            }
        """)
        sig_layout = QVBoxLayout(sig_frame)

        dev = QLabel("👨‍💻 Developed by")
        dev.setStyleSheet("color: #888; font-size: 12px;")
        dev.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sig_layout.addWidget(dev)

        name = QLabel("stcarleone")
        name.setStyleSheet("color: #00ff88; font-size: 28px; font-weight: bold;")
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sig_layout.addWidget(name)

        year = QLabel("© 2026")
        year.setStyleSheet("color: #666; font-size: 14px;")
        year.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sig_layout.addWidget(year)

        layout.addWidget(sig_frame)

        features_text = """• Multi-host monitoring with tabs
• Real-time ping, jitter & packet loss graphs
• 95th & 99th percentile statistics
• Customizable warning thresholds & intervals
• System tray integration
• CSV logging & export
• Dark gaming theme"""

        features = QLabel(features_text)
        features.setStyleSheet("color: #aaa; font-size: 11px; line-height: 1.5;")
        features.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(features)

        layout.addStretch()

        close_btn = QPushButton("✕ Close")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #2a2a2a; color: white;
                border: 1px solid #555; border-radius: 6px;
                padding: 10px 30px; font-weight: bold;
            }
            QPushButton:hover { background-color: #3a3a3a; border-color: #00ff88; }
        """)
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.setLayout(layout)


class MainWindow(QTabWidget):
    """Main window with tabbed interface and system tray."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("🎮 Advanced Gaming Network Monitor")
        self.resize(1200, 800)

        self.setTabPosition(QTabWidget.TabPosition.North)
        self.setDocumentMode(True)
        self.setStyleSheet(self._tab_style())

        self.add_tab("8.8.8.8", "Google DNS")
        self.add_tab("1.1.1.1", "Cloudflare")

        self.add_tab_btn = QPushButton("+ Add Host")
        self.add_tab_btn.setStyleSheet(self._corner_btn_style("#00ff88"))
        self.add_tab_btn.clicked.connect(self.show_add_tab_dialog)

        self.remove_tab_btn = QPushButton("✕ Close Tab")
        self.remove_tab_btn.setStyleSheet(self._corner_btn_style("#ff4444"))
        self.remove_tab_btn.clicked.connect(self.remove_current_tab)

        self.about_btn = QPushButton("ⓘ About")
        self.about_btn.setStyleSheet(self._corner_btn_style("#00ccff"))
        self.about_btn.clicked.connect(self.show_about)

        corner = QWidget()
        corner_layout = QHBoxLayout(corner)
        corner_layout.setContentsMargins(5, 0, 5, 0)
        corner_layout.addWidget(self.add_tab_btn)
        corner_layout.addWidget(self.remove_tab_btn)
        corner_layout.addWidget(self.about_btn)

        self.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        self.setup_tray()
        self.close_to_tray = True

    def _tab_style(self):
        return """
            QTabWidget::pane { border: 1px solid #333; background-color: #121212; }
            QTabBar::tab {
                background-color: #1a1a1a; color: #888;
                padding: 10px 20px;
                border-top-left-radius: 6px; border-top-right-radius: 6px;
                border: 1px solid #333; border-bottom: none;
                font-weight: bold;
            }
            QTabBar::tab:selected { background-color: #2a2a2a; color: #00ff88; border-color: #00ff88; }
            QTabBar::tab:hover { background-color: #252525; color: #ccc; }
        """

    def _corner_btn_style(self, color):
        return f"""
            QPushButton {{
                background-color: #1a1a1a; color: {color};
                border: 1px solid {color}; border-radius: 4px;
                padding: 6px 12px; font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {color}; color: #121212;
            }}
        """

    def add_tab(self, host, name):
        tab = NetworkMonitorTab(host=host)
        index = self.addTab(tab, f"🌐 {name}")
        self.setCurrentIndex(index)
        return tab

    def show_add_tab_dialog(self):
        from PyQt6.QtWidgets import QInputDialog
        host, ok = QInputDialog.getText(self, "Add Host", "Enter host IP or domain:")
        if ok and host.strip():
            self.add_tab(host.strip(), host.strip())

    def remove_current_tab(self):
        current = self.currentIndex()
        if current >= 0 and self.count() > 1:
            tab = self.widget(current)
            tab.stop_monitoring()
            self.removeTab(current)

    def show_about(self):
        dialog = AboutDialog(self)
        dialog.show()

    def setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        self.tray_icon = QSystemTrayIcon(self)
        style = self.style()
        icon = style.standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
        self.tray_icon.setIcon(icon)
        self.tray_icon.setToolTip("Network Monitor - Running")

        self.tray_menu = QMenu()

        self.show_action = QAction("Show Window", self)
        self.show_action.triggered.connect(self.show_normal)
        self.tray_menu.addAction(self.show_action)

        self.about_tray_action = QAction("About", self)
        self.about_tray_action.triggered.connect(self.show_about)
        self.tray_menu.addAction(self.about_tray_action)

        self.tray_menu.addSeparator()

        self.quit_action = QAction("Quit", self)
        self.quit_action.triggered.connect(self.quit_app)
        self.tray_menu.addAction(self.quit_action)

        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self.tray_activated)
        self.tray_icon.setVisible(True)

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_normal()

    def show_normal(self):
        self.show()
        self.raise_()
        self.activateWindow()
        self.close_to_tray = True

    def closeEvent(self, event):
        if self.close_to_tray and hasattr(self, 'tray_icon') and self.tray_icon.isVisible():
            self.hide()
            self.tray_icon.showMessage(
                "Network Monitor",
                "Running in system tray. Double-click to restore.",
                QSystemTrayIcon.MessageIcon.Information, 3000
            )
            event.ignore()
        else:
            self.quit_app()
            event.accept()

    def quit_app(self):
        self.close_to_tray = False
        for i in range(self.count()):
            tab = self.widget(i)
            if isinstance(tab, NetworkMonitorTab):
                tab.stop_monitoring()
        if hasattr(self, 'tray_icon'):
            self.tray_icon.hide()
        QApplication.quit()


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet("""
        QWidget {
            background-color: #121212;
            color: white;
            font-size: 11pt;
            font-family: 'Segoe UI', 'Helvetica Neue', sans-serif;
        }
        QLineEdit {
            background-color: #1f1f1f; color: white;
            border: 1px solid #444; border-radius: 4px; padding: 6px;
        }
        QLineEdit:focus { border-color: #00ff88; }
        QSpinBox, QDoubleSpinBox {
            background-color: #1f1f1f; color: white;
            border: 1px solid #444; border-radius: 4px; padding: 5px;
        }
        QGroupBox { font-weight: bold; color: #ccc; }
        QLabel { color: #ccc; }
    """)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
