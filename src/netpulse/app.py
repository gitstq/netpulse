"""
NetPulse TUI Application - Interactive Network Diagnostics Dashboard

Provides a beautiful terminal-based dashboard for network diagnostics
using the Textual framework. Features real-time ping monitoring,
quick diagnostic actions, and a clean tabbed interface.
"""

from __future__ import annotations

import asyncio
from datetime import datetime

from rich.text import Text
from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.reactive import reactive
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    Static,
    TabbedContent,
    TabPane,
)


class PingDisplay(Static):
    """Real-time ping statistics display."""

    host: reactive[str] = reactive("")
    ping_count: reactive[int] = reactive(0)
    ping_received: reactive[int] = reactive(0)
    ping_avg: reactive[str] = reactive("-")
    ping_min: reactive[str] = reactive("-")
    ping_max: reactive[str] = reactive("-")
    ping_loss: reactive[str] = reactive("-")
    ping_jitter: reactive[str] = reactive("-")

    def watch_host(self, old: str, new: str) -> None:
        self.update(self._build_content())

    def watch_ping_count(self, old: int, new: int) -> None:
        self.update(self._build_content())

    def _build_content(self) -> Text:
        text = Text()
        text.append("  📡 Ping Monitor\n\n", style="bold cyan")

        if not self.host:
            text.append("  Enter a host above and click Start to begin monitoring.\n", style="dim")
            return text

        text.append(f"  Target: ", style="dim")
        text.append(f"{self.host}\n\n", style="bold yellow")

        text.append("  ┌─────────────────────────────────────┐\n", style="cyan")
        text.append(f"  │  Packets Sent:    ", style="dim")
        text.append(f"{self.ping_count:>8}", style="bold")
        text.append("                  │\n", style="cyan")

        text.append(f"  │  Packets Received:", style="dim")
        text.append(f"{self.ping_received:>8}", style="bold green")
        text.append("                  │\n", style="cyan")

        text.append(f"  │  Packet Loss:     ", style="dim")
        loss_color = "bold green" if self.ping_count == 0 or float(self.ping_loss.rstrip('%') or '0') < 10 else "bold red"
        text.append(f"{self.ping_loss:>8}", style=loss_color)
        text.append("                  │\n", style="cyan")

        text.append("  ├─────────────────────────────────────┤\n", style="cyan")

        text.append(f"  │  Min Latency:     ", style="dim")
        text.append(f"{self.ping_min:>8}", style="green")
        text.append("                  │\n", style="cyan")

        text.append(f"  │  Avg Latency:     ", style="dim")
        text.append(f"{self.ping_avg:>8}", style="bold yellow")
        text.append("                  │\n", style="cyan")

        text.append(f"  │  Max Latency:     ", style="dim")
        text.append(f"{self.ping_max:>8}", style="red")
        text.append("                  │\n", style="cyan")

        text.append(f"  │  Jitter:          ", style="dim")
        text.append(f"{self.ping_jitter:>8}", style="magenta")
        text.append("                  │\n", style="cyan")

        text.append("  └─────────────────────────────────────┘\n", style="cyan")

        return text


class QuickActions(Static):
    """Quick diagnostic action buttons."""

    def compose(self) -> ComposeResult:
        yield Label("⚡ Quick Actions", classes="section-title")
        with Horizontal(classes="action-row"):
            yield Button("🔍 DNS Lookup", id="btn-dns", variant="primary")
            yield Button("📡 Traceroute", id="btn-trace", variant="success")
            yield Button("🔌 Port Scan", id="btn-port", variant="warning")
        with Horizontal(classes="action-row"):
            yield Button("📊 Full Report", id="btn-report", variant="error")


class OutputPanel(Static):
    """Output display panel for diagnostic results."""

    def set_content(self, content: str) -> None:
        self.update(content)


class NetPulseApp(App):
    """
    NetPulse - Interactive Network Diagnostics Dashboard

    A beautiful TUI application for real-time network diagnostics.
    """

    CSS = """
    Screen {
        background: $surface;
    }

    #main-container {
        padding: 1 2;
    }

    .section-title {
        color: $text;
        text-style: bold;
        margin: 1 0 0 0;
    }

    .input-row {
        height: 3;
        margin-bottom: 1;
    }

    .input-row Input {
        width: 1fr;
    }

    .input-row Button {
        width: 16;
        margin-left: 1;
    }

    .action-row {
        height: 3;
        margin-bottom: 1;
    }

    .action-row Button {
        width: 1fr;
        margin-right: 1;
    }

    .action-row Button:last-child {
        margin-right: 0;
    }

    #output-panel {
        border: round $primary;
        padding: 1;
        height: 1fr;
        margin-top: 1;
    }

    PingDisplay {
        border: round $accent;
        padding: 1;
        margin-top: 1;
    }

    .status-bar {
        color: $text-muted;
        dock: bottom;
        height: 1;
        padding: 0 2;
    }
    """

    TITLE = "NetPulse"
    SUB_TITLE = "Network Diagnostics"
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("d", "focus_input", "Focus Input"),
        Binding("ctrl+c", "quit", "Quit"),
    ]

    _ping_running: bool = False
    _current_host: str = ""

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Container(id="main-container"):
            with Horizontal(classes="input-row"):
                yield Input(placeholder="Enter hostname or IP address...", id="host-input")
                yield Button("▶ Start", id="btn-start", variant="success")
                yield Button("⏹ Stop", id="btn-stop", variant="error")
            with TabbedContent():
                with TabPane("📡 Ping Monitor", id="tab-ping"):
                    yield PingDisplay(id="ping-display")
                with TabPane("⚡ Quick Actions", id="tab-actions"):
                    yield QuickActions()
                with TabPane("📋 Output", id="tab-output"):
                    yield OutputPanel(id="output-panel")
            yield Label(
                f"NetPulse v1.0.0 | {datetime.now().strftime('%Y-%m-%d')} | Press q to quit",
                classes="status-bar",
            )
        yield Footer()

    @on(Button.Pressed, "#btn-start")
    async def start_ping(self) -> None:
        """Start ping monitoring."""
        host_input = self.query_one("#host-input", Input)
        host = host_input.value.strip()
        if not host:
            self.query_one("#output-panel", OutputPanel).set_content(
                "[bold red]❌ Please enter a hostname or IP address.[/]"
            )
            return

        self._current_host = host
        self._ping_running = True

        display = self.query_one("#ping-display", PingDisplay)
        display.host = host
        display.ping_count = 0
        display.ping_received = 0
        display.ping_avg = "-"
        display.ping_min = "-"
        display.ping_max = "-"
        display.ping_loss = "-"
        display.ping_jitter = "-"

        # Switch to ping tab
        self.query_one(TabbedContent).active = "tab-ping"

        # Start background ping
        asyncio.create_task(self._ping_loop(host))

    @on(Button.Pressed, "#btn-stop")
    def stop_ping(self) -> None:
        """Stop ping monitoring."""
        self._ping_running = False

    @on(Button.Pressed, "#btn-dns")
    async def run_dns(self) -> None:
        """Run DNS lookup."""
        host = self._get_host()
        if not host:
            return

        self.query_one(TabbedContent).active = "tab-output"
        output = self.query_one("#output-panel", OutputPanel)
        output.set_content(f"[cyan]🔍 Resolving DNS for {host}...[/]")

        from netpulse.dns import DNSResolver
        resolver = DNSResolver()
        records = await resolver.resolve(host, "A")
        aaaa_records = await resolver.resolve(host, "AAAA")
        records.extend(aaaa_records)

        if not records:
            output.set_content(f"[bold red]❌ No DNS records found for {host}[/]")
            return

        lines = [f"[bold cyan]🔍 DNS Results for {host}[/]\n"]
        for r in records:
            lines.append(f"  [dim]{r['type']}[/]  [green]{r['value']}[/]  [dim](TTL: {r.get('ttl', '-')})[/]")
        output.set_content("\n".join(lines))

    @on(Button.Pressed, "#btn-trace")
    async def run_trace(self) -> None:
        """Run traceroute."""
        host = self._get_host()
        if not host:
            return

        self.query_one(TabbedContent).active = "tab-output"
        output = self.query_one("#output-panel", OutputPanel)
        output.set_content(f"[cyan]📡 Tracing route to {host}...[/]")

        from netpulse.traceroute import Tracerouter
        tracer = Tracerouter(host, max_hops=20, timeout=0.8, queries=2)
        hops = await tracer.trace()

        lines = [f"[bold cyan]📡 Traceroute to {host}[/]\n"]
        for hop in hops:
            if hop["success"]:
                avg = hop["avg_latency"]
                if avg < 50:
                    color = "green"
                elif avg < 150:
                    color = "yellow"
                else:
                    color = "red"
                lines.append(
                    f"  [dim]{hop['hop']:>2}[/]  {hop['ip']:<20}  [{color}]{avg:.1f}ms[/{color}]"
                )
            else:
                lines.append(f"  [dim]{hop['hop']:>2}[/]  {'*':<20}  [dim]timeout[/]")
        output.set_content("\n".join(lines))

    @on(Button.Pressed, "#btn-port")
    async def run_portscan(self) -> None:
        """Run port scan."""
        host = self._get_host()
        if not host:
            return

        self.query_one(TabbedContent).active = "tab-output"
        output = self.query_one("#output-panel", OutputPanel)
        output.set_content(f"[cyan]🔌 Scanning top 20 ports on {host}...[/]")

        from netpulse.portscan import PortScanner
        scanner = PortScanner(host, timeout=0.8)
        ports = scanner.get_top_ports(20)
        results = await scanner.scan(ports)

        if not results:
            output.set_content(f"[bold yellow]⚠️ No open ports found on {host}[/]")
            return

        lines = [f"[bold cyan]🔌 Open Ports on {host}[/]\n"]
        for r in sorted(results, key=lambda x: x["port"]):
            lines.append(
                f"  [bold green]{r['port']:>5}/tcp[/]  [cyan]{r['service']:<20}[/]  [dim]{r['latency']:.0f}ms[/]"
            )
        lines.append(f"\n[bold green]✅ {len(results)} open port(s) found[/]")
        output.set_content("\n".join(lines))

    @on(Button.Pressed, "#btn-report")
    async def run_report(self) -> None:
        """Run full diagnostic report."""
        host = self._get_host()
        if not host:
            return

        self.query_one(TabbedContent).active = "tab-output"
        output = self.query_one("#output-panel", OutputPanel)
        output.set_content(f"[cyan]📊 Generating diagnostic report for {host}...[/]\nThis may take a moment...")

        from netpulse.report import ReportGenerator
        generator = ReportGenerator(host, ping_count=5, scan_top_ports=20)
        report = await generator.generate()

        lines = [
            f"[bold cyan]📊 Diagnostic Report: {host}[/]",
            f"[dim]Generated: {report['timestamp']}[/]\n",
        ]

        # DNS
        dns = report.get("dns", {})
        lines.append("[bold]DNS Resolution[/]")
        lines.append(f"  IP: [green]{dns.get('ip', 'N/A')}[/]")
        for r in dns.get("records", []):
            lines.append(f"  {r['type']}: {r['value']}")
        lines.append("")

        # Ping
        ping = report.get("ping", {})
        lines.append("[bold]Ping Statistics[/]")
        lines.append(f"  Sent: {ping.get('sent', 0)} | Received: {ping.get('received', 0)} | Loss: {ping.get('loss', 'N/A')}")
        lines.append(f"  Latency: min={ping.get('min', 'N/A')}ms avg={ping.get('avg', 'N/A')}ms max={ping.get('max', 'N/A')}ms")
        lines.append("")

        # Traceroute
        trace = report.get("traceroute", {})
        lines.append(f"[bold]Traceroute[/] ({trace.get('hops', 0)} hops)")
        for hop in trace.get("path", [])[:10]:
            if hop["success"]:
                lines.append(f"  {hop['hop']}: {hop['ip']} ({hop['avg_latency']:.1f}ms)")
        if trace.get("hops", 0) > 10:
            lines.append(f"  ... and {trace['hops'] - 10} more hops")
        lines.append("")

        # Ports
        ports = report.get("ports", {})
        lines.append(f"[bold]Port Scan[/] ({ports.get('open_count', 0)} open)")
        for p in ports.get("open_ports", []):
            lines.append(f"  {p['port']}/tcp ({p.get('service', 'unknown')})")

        output.set_content("\n".join(lines))

    def _get_host(self) -> str:
        """Get the current host from input field."""
        host_input = self.query_one("#host-input", Input)
        host = host_input.value.strip()
        if not host:
            self.query_one("#output-panel", OutputPanel).set_content(
                "[bold red]❌ Please enter a hostname or IP address first.[/]"
            )
            return ""
        self._current_host = host
        return host

    async def _ping_loop(self, host: str) -> None:
        """Background ping loop."""
        from netpulse.ping import Pinger, PingStats

        pinger = Pinger(host, timeout=2.0, interval=1.0)
        stats = PingStats()
        display = self.query_one("#ping-display", PingDisplay)

        while self._ping_running:
            result = await pinger.ping_once()
            stats.add(result)

            display.ping_count = stats.total
            display.ping_received = stats.total - stats.lost
            display.ping_avg = f"{stats.avg_latency:.1f}ms" if stats.avg_latency else "-"
            display.ping_min = f"{stats.min_latency:.1f}ms" if stats.min_latency else "-"
            display.ping_max = f"{stats.max_latency:.1f}ms" if stats.max_latency else "-"
            loss = (stats.lost / stats.total * 100) if stats.total > 0 else 0
            display.ping_loss = f"{loss:.1f}%"
            display.ping_jitter = f"{stats.jitter:.1f}ms" if stats.jitter else "-"

            await asyncio.sleep(1.0)

    def action_focus_input(self) -> None:
        """Focus the host input field."""
        self.query_one("#host-input", Input).focus()
