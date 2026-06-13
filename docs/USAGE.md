# Usage Guide

## Table of Contents
- [Getting Started](#getting-started)
- [Interface Overview](#interface-overview)
- [Monitoring Hosts](#monitoring-hosts)
- [Understanding Statistics](#understanding-statistics)
- [Exporting Data](#exporting-data)
- [System Tray](#system-tray)
- [Troubleshooting](#troubleshooting)

## Getting Started

After launching the application, you will see two default tabs:
- **Google DNS** (8.8.8.8)
- **Cloudflare** (1.1.1.1)

Click `▶ Start` to begin monitoring.

## Interface Overview

### Settings Panel
- **Host**: IP address or domain name to ping
- **Interval**: Time between pings (100-5000ms)
- **Warning Threshold**: Ping value that triggers warning state
- **Packet Size**: ICMP packet size in bytes

### Statistics Panel
Shows real-time metrics with color coding:
- 🟢 Green: Good (below threshold)
- 🟡 Yellow: Warning (1-2x threshold)
- 🔴 Red: Critical (above 2x threshold)

### Charts
- **Top**: Ping values (green) + Jitter (orange dashed)
- **Bottom**: Packet loss percentage (red)
- **Lines**: Warning (yellow dashed) and Critical (red dashed) thresholds

## Monitoring Hosts

### Adding a Host
1. Click `+ Add Host` in the top-right corner
2. Enter IP address or domain name
3. Click OK

### Removing a Host
1. Select the tab you want to close
2. Click `✕ Close Tab`

## Understanding Statistics

| Metric | Description |
|--------|-------------|
| Current Ping | Most recent ping value |
| Jitter | Standard deviation of last 10 pings |
| Packet Loss | Percentage of lost packets |
| Average | Mean of all recorded pings |
| Min/Max | Lowest and highest ping values |
| 95th Percentile | 95% of pings are below this value |
| 99th Percentile | 99% of pings are below this value |

## Exporting Data

1. Click `📊 Export CSV` while monitoring is active
2. Choose save location
3. Data includes: Index, Timestamp, Ping, Jitter, Packet Loss

## System Tray

- **Minimize**: Close the window to minimize to tray
- **Restore**: Double-click the tray icon
- **Menu**: Right-click for Show/About/Quit options

## Troubleshooting

### "No module named 'PyQt6'"
```bash
pip install -r requirements.txt
```

### "Permission denied" on Linux/Mac
Run with sudo for ICMP ping:
```bash
sudo python src/main.py
```

### High packet loss on Windows
Windows may block ICMP. Run as Administrator or allow in firewall settings.
