# 🎮 Advanced Gaming Network Monitor

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![PyQt6](https://img.shields.io/badge/PyQt6-6.0%2B-green)](https://riverbankcomputing.com/software/pyqt)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

> A professional network monitoring tool built for gamers, with real-time ping analysis, jitter tracking, packet loss detection, and beautiful dark-themed visualizations.

![Screenshot](screenshots/app-preview.png)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🌐 **Multi-Host Monitoring** | Monitor multiple hosts simultaneously in separate tabs |
| 📊 **Real-time Graphs** | Live ping, jitter & packet loss visualization with matplotlib |
| 📈 **Advanced Statistics** | Current, Average, Min, Max, 95th & 99th percentile |
| ⚠️ **Smart Thresholds** | Customizable warning levels with visual alerts |
| 🎨 **Dark Gaming Theme** | Eye-friendly dark UI designed for long gaming sessions |
| 💾 **CSV Export** | Export all data for further analysis |
| 📝 **Auto Logging** | Automatic CSV logging with timestamps |
| 🔔 **System Tray** | Minimize to tray and continue monitoring in background |
| ⚡ **Customizable Interval** | Set ping interval from 100ms to 5000ms |
| 📦 **Packet Size Control** | Adjust ICMP packet size for testing |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- pip package manager

### Installation

```bash
# Clone the repository
git clone https://github.com/stcarleone/network-monitor.git
cd network-monitor

# Install dependencies
pip install -r requirements.txt

# Run the application
python src/main.py
```

### Windows (Executable)

Download the latest release from [Releases](https://github.com/stcarleone/network-monitor/releases) page.

---

## 📖 Usage

1. **Start Monitoring**: Click `▶ Start` to begin pinging the default host (8.8.8.8)
2. **Add Hosts**: Click `+ Add Host` to monitor additional servers
3. **Adjust Settings**: Change interval, threshold, or packet size in real-time
4. **Export Data**: Click `📊 Export CSV` to save your data
5. **System Tray**: Close the window to minimize to tray (double-click tray icon to restore)

---

## 🛠️ Development

### Project Structure

```
network-monitor/
├── src/
│   └── main.py              # Main application entry point
├── assets/
│   └── icon.png             # Application icon
├── screenshots/
│   └── app-preview.png      # App screenshots
├── docs/
│   └── USAGE.md             # Detailed usage guide
├── tests/
│   └── test_monitor.py      # Unit tests
├── requirements.txt         # Python dependencies
├── LICENSE                  # MIT License
└── README.md                # This file
```

### Building from Source

```bash
# Install dev dependencies
pip install -r requirements.txt
pip install pyinstaller

# Build executable
pyinstaller --onefile --windowed --icon=assets/icon.ico src/main.py
```

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**stcarleone**

- GitHub: [@stcarleone](https://github.com/stcarleone)
- Created: 2026

---

## 🙏 Acknowledgments

- [PyQt6](https://riverbankcomputing.com/software/pyqt) - GUI Framework
- [matplotlib](https://matplotlib.org) - Visualization
- [ping3](https://github.com/kyan001/ping3) - ICMP Ping
- [numpy](https://numpy.org) - Numerical Computing
