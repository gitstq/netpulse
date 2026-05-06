<p align="center">
  <h1 align="center">🌐 NetPulse</h1>
  <p align="center">
    <strong>Lightweight Cross-Platform Network Diagnostics TUI Tool</strong>
  </p>
  <p align="center">
    <a href="#-简体中文">简体中文</a> •
    <a href="#-繁體中文">繁體中文</a> •
    <a href="#-english">English</a>
  </p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey.svg" alt="Cross Platform">
  <img src="https://img.shields.io/badge/Status-Active-brightgreen.svg" alt="Active">
</p>

---

<a id="-简体中文"></a>

## 🎉 项目介绍

**NetPulse** 是一款轻量级跨平台网络诊断终端工具，将 **Ping、Traceroute、DNS查询、端口扫描** 四大核心网络诊断功能融合在一个精美的终端界面中。

### 🔥 解决的痛点

- 传统网络诊断工具（ping、traceroute、nslookup、nmap）分散独立，切换繁琐
- 现有TUI工具（如Trippy）依赖Rust编译，安装门槛高
- 缺乏统一的诊断报告输出能力
- 中文用户界面支持不足

### ✨ 自研差异化亮点

- **零编译依赖**：纯Python实现，`pip install` 一键安装，无需Rust/Go编译环境
- **四合一诊断**：Ping + Traceroute + DNS + 端口扫描，一个工具覆盖全部需求
- **交互式TUI仪表盘**：基于Textual框架的精美终端界面，实时Ping监控
- **多格式报告导出**：支持文本、JSON、Markdown三种格式的诊断报告
- **中文友好**：内置中文界面支持，国内DNS服务器别名（阿里DNS、DNSPod等）

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 📡 **实时Ping监控** | 支持ICMP/TCP双模式，实时延迟、抖动、丢包率统计 |
| 🛤️ **智能Traceroute** | UDP/TCP自适应探测，逐跳延迟可视化，自动反向DNS解析 |
| 🔍 **DNS深度查询** | 支持A/AAAA/CNAME/MX/NS/TXT/SOA/PTR记录类型，可指定DNS服务器 |
| 🔌 **高速端口扫描** | 内置Top100常用端口库，支持自定义端口范围，异步并发扫描 |
| 📊 **诊断报告生成** | 一键生成包含DNS/Ping/Traceroute/端口扫描的完整诊断报告 |
| 🖥️ **交互式TUI** | 基于Textual的精美终端界面，标签页切换，实时数据刷新 |
| 🌍 **跨平台兼容** | Linux / macOS / Windows 全平台支持 |
| 📦 **零外部依赖** | 仅依赖 `rich` 和 `textual`，pip一键安装 |

---

## 🚀 快速开始

### 环境要求

- **Python**: >= 3.9
- **操作系统**: Linux / macOS / Windows
- **权限**: ICMP Ping需要root/管理员权限（自动降级为TCP Ping）

### 安装

```bash
# 从PyPI安装（推荐）
pip install netpulse

# 从源码安装
git clone https://github.com/gitstq/netpulse.git
cd netpulse
pip install -e .
```

### 快速使用

```bash
# 启动交互式TUI仪表盘
netpulse

# Ping测试
netpulse ping google.com
netpulse ping google.com -c 10          # 发送10个包
netpulse ping google.com -t 3 -i 0.5    # 超时3秒，间隔0.5秒

# Traceroute
netpulse trace google.com
netpulse trace google.com -m 20         # 最大20跳

# DNS查询
netpulse dns google.com
netpulse dns google.com --type AAAA     # 查询AAAA记录
netpulse dns google.com -s cloudflare   # 使用Cloudflare DNS

# 端口扫描
netpulse port google.com
netpulse port google.com -p 80,443,8080 # 扫描指定端口
netpulse port google.com --top 20       # 扫描Top20端口

# 生成诊断报告
netpulse report google.com
netpulse report google.com -f json -o report.json
netpulse report google.com -f markdown -o report.md
```

---

## 📖 详细使用指南

### Ping命令详解

```bash
netpulse ping <host> [选项]

选项:
  -c, --count     发送包数量（0=无限，默认: 0）
  -t, --timeout   每次Ping超时时间，秒（默认: 2.0）
  -i, --interval  Ping间隔时间，秒（默认: 1.0）
```

**输出示例：**
```
🌐 NetPulse Ping → google.com

┏━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━┓
┃ Seq  ┃ Host      ┃ IP         ┃    Latency ┃        TTL ┃ Status ┃
┡━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━┩
│ 1    │ google.com│ 142.250.x.x│    15.2 ms │        128 │   OK   │
│ 2    │ google.com│ 142.250.x.x│    14.8 ms │        128 │   OK   │
├──────┼───────────┼────────────┼────────────┼────────────┼────────┤
│      │ Summary   │ Packets: 2 │ Avg: 15.0ms│ Loss: 0.0% │        │
└──────┴───────────┴────────────┴────────────┴────────────┴────────┘
```

### DNS查询详解

支持指定DNS服务器别名：
- `google` → 8.8.8.8
- `cloudflare` → 1.1.1.1
- `ali` → 223.5.5.5（阿里DNS）
- `dnspod` → 119.29.29.29（DNSPod）

```bash
# 使用阿里DNS查询
netpulse dns example.com -s ali

# 查询MX记录
netpulse dns example.com --type MX

# 查询TXT记录
netpulse dns example.com --type TXT
```

### 端口扫描详解

```bash
# 扫描端口范围
netpulse port example.com -p 1-1024

# 混合指定端口
netpulse port example.com -p 80,443,3000-3010,8080

# 调整并发和超时
netpulse port example.com --top 50 -t 0.5
```

### 诊断报告

诊断报告聚合所有诊断结果，支持三种输出格式：

```bash
# 终端输出（默认）
netpulse report example.com

# JSON格式（适合程序处理）
netpulse report example.com -f json -o report.json

# Markdown格式（适合文档分享）
netpulse report example.com -f markdown -o report.md
```

---

## 💡 设计思路与迭代规划

### 设计理念

NetPulse 的设计遵循 **"轻量、统一、实用"** 三大原则：

1. **轻量优先**：纯Python实现，零编译依赖，降低用户使用门槛
2. **统一入口**：将分散的网络诊断工具统一到一个CLI和TUI中
3. **实用导向**：每个功能都经过实际场景验证，确保输出信息清晰有用

### 技术选型原因

| 技术 | 选型原因 |
|------|----------|
| **Python 3.9+** | 跨平台兼容性最佳，异步IO成熟，社区生态丰富 |
| **Rich** | 终端美化的事实标准，表格/进度条/面板支持完善 |
| **Textual** | 新一代Python TUI框架，支持CSS样式、组件化、响应式布局 |
| **asyncio** | 原生异步IO，端口扫描/并发Ping性能优异 |

### 后续迭代计划

- [ ] **v1.1**: 增加历史数据对比功能，支持保存和对比多次诊断结果
- [ ] **v1.2**: 增加WebSocket实时监控模式，支持浏览器查看诊断数据
- [ ] **v1.3**: 增加SNMP协议支持，扩展网络设备监控能力
- [ ] **v2.0**: 增加Web UI界面，提供非技术用户友好的图形化操作

---

## 📦 打包与部署

### 从源码安装

```bash
git clone https://github.com/gitstq/netpulse.git
cd netpulse
pip install -e .
```

### 开发环境配置

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest tests/ -v

# 代码检查
# (可集成 flake8 / mypy / black)
```

### Docker部署（规划中）

```bash
# 未来支持
docker pull gitstq/netpulse
docker run -it --net=host gitstq/netpulse ping google.com
```

---

## 🤝 贡献指南

欢迎社区贡献！请遵循以下规范：

### 提交PR流程

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交代码：`git commit -m "feat: 添加新特性"`
4. 推送分支：`git push origin feature/your-feature`
5. 提交Pull Request

### 提交信息规范

遵循 Angular 提交规范：
- `feat:` 新功能
- `fix:` 修复Bug
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具相关

### Issue反馈

提交Issue时请包含：
- 操作系统及版本
- Python版本
- 复现步骤
- 期望行为与实际行为

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

```
MIT License

Copyright (c) 2026 SOLO Dev

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software...
```

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">SOLO Dev</a>
</p>

---

<a id="-繁體中文"></a>

## 🎉 專案介紹

**NetPulse** 是一款輕量級跨平台網路診斷終端工具，將 **Ping、Traceroute、DNS查詢、連接埠掃描** 四大核心網路診斷功能融合在一個精美的終端介面中。

### 🔥 解決的痛點

- 傳統網路診斷工具（ping、traceroute、nslookup、nmap）分散獨立，切換繁瑣
- 現有TUI工具（如Trippy）依賴Rust編譯，安裝門檻高
- 缺乏統一的診斷報告輸出能力
- 中文使用者介面支援不足

### ✨ 自研差異化亮點

- **零編譯依賴**：純Python實現，`pip install` 一鍵安裝，無需Rust/Go編譯環境
- **四合一診斷**：Ping + Traceroute + DNS + 連接埠掃描，一個工具覆蓋全部需求
- **互動式TUI儀表板**：基於Textual框架的精美終端介面，即時Ping監控
- **多格式報告匯出**：支援文字、JSON、Markdown三種格式的診斷報告
- **中文友善**：內建中文介面支援，國內DNS伺服器別名（阿里DNS、DNSPod等）

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 📡 **即時Ping監控** | 支援ICMP/TCP雙模式，即時延遲、抖動、丟包率統計 |
| 🛤️ **智慧Traceroute** | UDP/TCP自適應探測，逐跳延遲視覺化，自動反向DNS解析 |
| 🔍 **DNS深度查詢** | 支援A/AAAA/CNAME/MX/NS/TXT/SOA/PTR記錄類型，可指定DNS伺服器 |
| 🔌 **高速連接埠掃描** | 內建Top100常用連接埠庫，支援自訂連接埠範圍，非同步並發掃描 |
| 📊 **診斷報告生成** | 一鍵生成包含DNS/Ping/Traceroute/連接埠掃描的完整診斷報告 |
| 🖥️ **互動式TUI** | 基於Textual的精美終端介面，標籤頁切換，即時資料刷新 |
| 🌍 **跨平台相容** | Linux / macOS / Windows 全平台支援 |
| 📦 **零外部依賴** | 僅依賴 `rich` 和 `textual`，pip一鍵安裝 |

---

## 🚀 快速開始

### 環境要求

- **Python**: >= 3.9
- **作業系統**: Linux / macOS / Windows
- **權限**: ICMP Ping需要root/管理員權限（自動降級為TCP Ping）

### 安裝

```bash
# 從PyPI安裝（推薦）
pip install netpulse

# 從原始碼安裝
git clone https://github.com/gitstq/netpulse.git
cd netpulse
pip install -e .
```

### 快速使用

```bash
# 啟動互動式TUI儀表板
netpulse

# Ping測試
netpulse ping google.com
netpulse ping google.com -c 10          # 發送10個封包
netpulse ping google.com -t 3 -i 0.5    # 超時3秒，間隔0.5秒

# Traceroute
netpulse trace google.com
netpulse trace google.com -m 20         # 最大20跳

# DNS查詢
netpulse dns google.com
netpulse dns google.com --type AAAA     # 查詢AAAA記錄
netpulse dns google.com -s cloudflare   # 使用Cloudflare DNS

# 連接埠掃描
netpulse port google.com
netpulse port google.com -p 80,443,8080 # 掃描指定連接埠
netpulse port google.com --top 20       # 掃描Top20連接埠

# 生成診斷報告
netpulse report google.com
netpulse report google.com -f json -o report.json
netpulse report google.com -f markdown -o report.md
```

---

## 📖 詳細使用指南

### Ping命令詳解

```bash
netpulse ping <host> [選項]

選項:
  -c, --count     發送封包數量（0=無限，預設: 0）
  -t, --timeout   每次Ping逾時時間，秒（預設: 2.0）
  -i, --interval  Ping間隔時間，秒（預設: 1.0）
```

### DNS查詢詳解

支援指定DNS伺服器別名：
- `google` → 8.8.8.8
- `cloudflare` → 1.1.1.1
- `ali` → 223.5.5.5（阿里DNS）
- `dnspod` → 119.29.29.29（DNSPod）

### 診斷報告

診斷報告聚合所有診斷結果，支援三種輸出格式：

```bash
# 終端輸出（預設）
netpulse report example.com

# JSON格式（適合程式處理）
netpulse report example.com -f json -o report.json

# Markdown格式（適合文件分享）
netpulse report example.com -f markdown -o report.md
```

---

## 💡 設計思路與迭代規劃

### 設計理念

NetPulse 的設計遵循 **「輕量、統一、實用」** 三大原則：

1. **輕量優先**：純Python實現，零編譯依賴，降低使用者使用門檻
2. **統一入口**：將分散的網路診斷工具統一到一個CLI和TUI中
3. **實用導向**：每個功能都經過實際場景驗證，確保輸出資訊清晰有用

### 後續迭代計劃

- [ ] **v1.1**: 增加歷史資料對比功能，支援儲存和對比多次診斷結果
- [ ] **v1.2**: 增加WebSocket即時監控模式，支援瀏覽器查看診斷資料
- [ ] **v1.3**: 增加SNMP協議支援，擴展網路設備監控能力
- [ ] **v2.0**: 增加Web UI介面，提供非技術使用者友善的圖形化操作

---

## 🤝 貢獻指南

歡迎社群貢獻！請遵循以下規範：

### 提交PR流程

1. Fork 本倉庫
2. 建立特性分支：`git checkout -b feature/your-feature`
3. 提交程式碼：`git commit -m "feat: 新增新特性"`
4. 推送分支：`git push origin feature/your-feature`
5. 提交Pull Request

### 提交資訊規範

遵循 Angular 提交規範：
- `feat:` 新功能
- `fix:` 修復Bug
- `docs:` 文件更新
- `refactor:` 程式碼重構
- `test:` 測試相關
- `chore:` 建構/工具相關

---

## 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">SOLO Dev</a>
</p>

---

<a id="-english"></a>

## 🎉 Introduction

**NetPulse** is a lightweight cross-platform network diagnostics TUI tool that combines **Ping, Traceroute, DNS Lookup, and Port Scanning** into one beautiful terminal interface.

### 🔥 Problems Solved

- Traditional network diagnostic tools (ping, traceroute, nslookup, nmap) are scattered and require constant context switching
- Existing TUI tools (like Trippy) require Rust compilation, creating a high installation barrier
- Lack of unified diagnostic report output capabilities
- Insufficient Chinese language interface support

### ✨ Key Differentiators

- **Zero Compilation Dependencies**: Pure Python implementation, `pip install` in one step, no Rust/Go build environment needed
- **4-in-1 Diagnostics**: Ping + Traceroute + DNS + Port Scanning — one tool covers all your needs
- **Interactive TUI Dashboard**: Beautiful terminal interface based on the Textual framework with real-time Ping monitoring
- **Multi-format Report Export**: Supports Text, JSON, and Markdown diagnostic report formats
- **China-friendly DNS**: Built-in aliases for Chinese DNS servers (AliDNS, DNSPod, etc.)

---

## ✨ Core Features

| Feature | Description |
|---------|-------------|
| 📡 **Real-time Ping** | ICMP/TCP dual mode, live latency, jitter, and packet loss statistics |
| 🛤️ **Smart Traceroute** | UDP/TCP adaptive probing, per-hop latency visualization, automatic reverse DNS |
| 🔍 **Deep DNS Query** | Supports A/AAAA/CNAME/MX/NS/TXT/SOA/PTR record types with custom DNS servers |
| 🔌 **Fast Port Scanner** | Built-in Top 100 common ports database, custom port ranges, async concurrent scanning |
| 📊 **Report Generator** | One-click full diagnostic report combining DNS/Ping/Traceroute/Port Scan |
| 🖥️ **Interactive TUI** | Beautiful terminal UI with tabbed interface and real-time data refresh |
| 🌍 **Cross-Platform** | Full support for Linux / macOS / Windows |
| 📦 **Minimal Dependencies** | Only requires `rich` and `textual`, install via pip |

---

## 🚀 Quick Start

### Requirements

- **Python**: >= 3.9
- **OS**: Linux / macOS / Windows
- **Permissions**: ICMP Ping requires root/admin (auto-falls back to TCP Ping)

### Installation

```bash
# Install from PyPI (recommended)
pip install netpulse

# Install from source
git clone https://github.com/gitstq/netpulse.git
cd netpulse
pip install -e .
```

### Usage

```bash
# Launch interactive TUI dashboard
netpulse

# Ping test
netpulse ping google.com
netpulse ping google.com -c 10          # Send 10 packets
netpulse ping google.com -t 3 -i 0.5    # Timeout 3s, interval 0.5s

# Traceroute
netpulse trace google.com
netpulse trace google.com -m 20         # Max 20 hops

# DNS lookup
netpulse dns google.com
netpulse dns google.com --type AAAA     # Query AAAA records
netpulse dns google.com -s cloudflare   # Use Cloudflare DNS

# Port scan
netpulse port google.com
netpulse port google.com -p 80,443,8080 # Scan specific ports
netpulse port google.com --top 20       # Scan Top 20 ports

# Generate diagnostic report
netpulse report google.com
netpulse report google.com -f json -o report.json
netpulse report google.com -f markdown -o report.md
```

---

## 📖 Detailed Guide

### Ping Command

```bash
netpulse ping <host> [options]

Options:
  -c, --count     Number of packets (0=unlimited, default: 0)
  -t, --timeout   Timeout per ping in seconds (default: 2.0)
  -i, --interval  Interval between pings in seconds (default: 1.0)
```

### DNS Lookup

Supported DNS server aliases:
- `google` → 8.8.8.8
- `cloudflare` → 1.1.1.1
- `ali` → 223.5.5.5 (AliDNS)
- `dnspod` → 119.29.29.29 (DNSPod)

### Diagnostic Report

The report aggregates all diagnostic results in three output formats:

```bash
# Terminal output (default)
netpulse report example.com

# JSON format (for programmatic use)
netpulse report example.com -f json -o report.json

# Markdown format (for documentation)
netpulse report example.com -f markdown -o report.md
```

---

## 💡 Design Philosophy & Roadmap

### Design Principles

NetPulse follows three core principles: **"Lightweight, Unified, Practical"**

1. **Lightweight First**: Pure Python, zero compilation dependencies, lowest possible barrier to entry
2. **Unified Entry Point**: Consolidates scattered network diagnostic tools into one CLI and TUI
3. **Practical by Design**: Every feature is validated against real-world scenarios

### Technology Choices

| Technology | Reason |
|------------|--------|
| **Python 3.9+** | Best cross-platform compatibility, mature async IO, rich ecosystem |
| **Rich** | De facto standard for terminal beautification with excellent table/progress support |
| **Textual** | Next-gen Python TUI framework with CSS styling, components, and reactive layout |
| **asyncio** | Native async IO for excellent port scanning and concurrent ping performance |

### Roadmap

- [ ] **v1.1**: Historical data comparison — save and compare multiple diagnostic sessions
- [ ] **v1.2**: WebSocket real-time monitoring — view diagnostics in a browser
- [ ] **v1.3**: SNMP protocol support — extended network device monitoring
- [ ] **v2.0**: Web UI — graphical interface for non-technical users

---

## 📦 Build & Deploy

### Install from Source

```bash
git clone https://github.com/gitstq/netpulse.git
cd netpulse
pip install -e .
```

### Development Setup

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v
```

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

### PR Workflow

1. Fork this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "feat: add new feature"`
4. Push to the branch: `git push origin feature/your-feature`
5. Submit a Pull Request

### Commit Convention

Follow the Angular commit convention:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation update
- `refactor:` Code refactoring
- `test:` Test related
- `chore:` Build/tooling related

### Issue Reporting

When submitting an issue, please include:
- OS and version
- Python version
- Steps to reproduce
- Expected vs actual behavior

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">SOLO Dev</a>
</p>
