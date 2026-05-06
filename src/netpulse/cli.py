"""
NetPulse CLI Entry Point

Provides the command-line interface for NetPulse network diagnostics tool.
Supports multiple diagnostic modes: ping, traceroute, dns, portscan, and full TUI.
"""

import argparse
import asyncio
import sys

from netpulse import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser with all supported commands and options."""
    parser = argparse.ArgumentParser(
        prog="netpulse",
        description="🌐 NetPulse - Lightweight Network Diagnostics TUI Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  netpulse                          Launch interactive TUI dashboard
  netpulse ping google.com          Ping a host with live statistics
  netpulse ping google.com -c 10    Ping with 10 count
  netpulse trace google.com         Traceroute to a host
  netpulse dns google.com           DNS lookup for a domain
  netpulse port google.com          Scan common ports on a host
  netpulse port google.com -p 80,443,8080  Scan specific ports
  netpulse report google.com        Generate full diagnostic report
        """,
    )

    parser.add_argument(
        "-V", "--version",
        action="version",
        version=f"NetPulse v{__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", help="Diagnostic command")

    # Ping command
    ping_parser = subparsers.add_parser(
        "ping", help="Ping a host with live statistics", aliases=["p"]
    )
    ping_parser.add_argument("host", help="Target hostname or IP address")
    ping_parser.add_argument(
        "-c", "--count", type=int, default=0,
        help="Number of packets to send (0 = unlimited, default: 0)",
    )
    ping_parser.add_argument(
        "-t", "--timeout", type=float, default=2.0,
        help="Timeout in seconds for each ping (default: 2.0)",
    )
    ping_parser.add_argument(
        "-i", "--interval", type=float, default=1.0,
        help="Interval between pings in seconds (default: 1.0)",
    )

    # Traceroute command
    trace_parser = subparsers.add_parser(
        "trace", help="Traceroute to a host", aliases=["tr"]
    )
    trace_parser.add_argument("host", help="Target hostname or IP address")
    trace_parser.add_argument(
        "-m", "--max-hops", type=int, default=30,
        help="Maximum number of hops (default: 30)",
    )
    trace_parser.add_argument(
        "-t", "--timeout", type=float, default=1.0,
        help="Timeout per hop in seconds (default: 1.0)",
    )
    trace_parser.add_argument(
        "-q", "--queries", type=int, default=3,
        help="Number of queries per hop (default: 3)",
    )

    # DNS command
    dns_parser = subparsers.add_parser(
        "dns", help="DNS lookup for a domain", aliases=["d"]
    )
    dns_parser.add_argument("host", help="Target hostname or IP address")
    dns_parser.add_argument(
        "-s", "--server", default=None,
        help="DNS server to use (default: system default)",
    )
    dns_parser.add_argument(
        "--type", dest="query_type", default="A",
        choices=["A", "AAAA", "CNAME", "MX", "NS", "TXT", "SOA", "PTR"],
        help="DNS record type (default: A)",
    )

    # Port scan command
    port_parser = subparsers.add_parser(
        "port", help="Scan ports on a host", aliases=["ps"]
    )
    port_parser.add_argument("host", help="Target hostname or IP address")
    port_parser.add_argument(
        "-p", "--ports", default=None,
        help="Comma-separated port list or range (e.g., 80,443,8080 or 1-1024)",
    )
    port_parser.add_argument(
        "-t", "--timeout", type=float, default=1.0,
        help="Timeout per port in seconds (default: 1.0)",
    )
    port_parser.add_argument(
        "--top", type=int, default=100,
        help="Scan top N common ports (default: 100, used when -p not specified)",
    )

    # Report command
    report_parser = subparsers.add_parser(
        "report", help="Generate full diagnostic report", aliases=["r"]
    )
    report_parser.add_argument("host", help="Target hostname or IP address")
    report_parser.add_argument(
        "-o", "--output", default=None,
        help="Output file path (default: stdout)",
    )
    report_parser.add_argument(
        "-f", "--format", default="text",
        choices=["text", "json", "markdown"],
        help="Output format (default: text)",
    )

    return parser


def main() -> None:
    """Main entry point for the NetPulse CLI."""
    parser = build_parser()
    args = parser.parse_args()

    if args.command is None:
        # Launch TUI dashboard
        _launch_tui()
        return

    # Dispatch to appropriate handler
    command_map = {
        "ping": _run_ping,
        "p": _run_ping,
        "trace": _run_trace,
        "tr": _run_trace,
        "dns": _run_dns,
        "d": _run_dns,
        "port": _run_portscan,
        "ps": _run_portscan,
        "report": _run_report,
        "r": _run_report,
    }

    handler = command_map.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)


def _launch_tui() -> None:
    """Launch the interactive TUI dashboard."""
    try:
        from netpulse.app import NetPulseApp
        app = NetPulseApp()
        app.run()
    except ImportError as e:
        print(f"Error: Failed to load TUI components: {e}")
        print("Make sure all dependencies are installed: pip install netpulse")
        sys.exit(1)


def _run_ping(args) -> None:
    """Execute ping diagnostic and display results."""
    from rich.console import Console
    from rich.live import Live
    from rich.table import Table
    from netpulse.ping import Pinger, PingStats

    console = Console()
    console.print(f"\n[bold cyan]🌐 NetPulse Ping[/] → [bold yellow]{args.host}[/]\n")

    pinger = Pinger(args.host, timeout=args.timeout, interval=args.interval)
    stats = PingStats()

    def build_table() -> Table:
        table = Table(title="Ping Statistics", show_lines=False)
        table.add_column("Seq", style="dim", width=6)
        table.add_column("Host", style="cyan")
        table.add_column("IP", style="green")
        table.add_column("Latency", style="bold yellow", justify="right")
        table.add_column("TTL", style="dim", justify="right")
        table.add_column("Status", justify="center")

        for i, result in enumerate(stats.results[-15:], 1):
            if result["success"]:
                status = "[bold green]OK[/]"
                latency = f"{result['latency']:.1f} ms"
                ttl = str(result.get("ttl", "-"))
            else:
                status = "[bold red]TIMEOUT[/]"
                latency = "-"
                ttl = "-"

            table.add_row(
                str(i),
                result.get("host", args.host),
                result.get("ip", "-"),
                latency,
                ttl,
                status,
            )

        # Summary row
        if stats.total > 0:
            loss = (stats.lost / stats.total) * 100
            table.add_section()
            table.add_row(
                "",
                "[bold]Summary[/]",
                f"Packets: {stats.total}",
                f"Avg: {stats.avg_latency:.1f}ms" if stats.avg_latency else "-",
                f"Loss: {loss:.1f}%",
                "",
            )
        return table

    try:
        with Live(build_table(), console=console, refresh_per_second=4) as live:
            async def _ping_loop():
                count = 0
                while args.count == 0 or count < args.count:
                    result = await pinger.ping_once()
                    stats.add(result)
                    live.update(build_table())
                    count += 1
                    if args.count > 0 and count >= args.count:
                        break
                    await asyncio.sleep(args.interval)

            asyncio.run(_ping_loop())
    except KeyboardInterrupt:
        console.print("\n[dim]Ping interrupted by user.[/]")

    console.print(f"\n[bold green]✅ Ping complete:[/] {stats.total} sent, "
                  f"{stats.total - stats.lost} received, "
                  f"{stats.avg_latency:.1f}ms avg\n")


def _run_trace(args) -> None:
    """Execute traceroute and display hop-by-hop results."""
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from netpulse.traceroute import Tracerouter

    console = Console()
    console.print(f"\n[bold cyan]🌐 NetPulse Traceroute[/] → [bold yellow]{args.host}[/]\n")

    tracer = Tracerouter(args.host, max_hops=args.max_hops, timeout=args.timeout)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Tracing route...", total=None)
        hops = asyncio.run(tracer.trace())

    table = Table(title=f"Traceroute to {args.host}", show_lines=False)
    table.add_column("#", style="dim", width=4, justify="right")
    table.add_column("Host", style="cyan", min_width=20)
    table.add_column("IP", style="green")
    table.add_column("Avg Latency", style="bold yellow", justify="right")
    table.add_column("Min/Max", style="dim", justify="right")
    table.add_column("Loss%", justify="right")

    for hop in hops:
        if hop["success"]:
            avg = hop["avg_latency"]
            if avg < 50:
                lat_style = "bold green"
            elif avg < 150:
                lat_style = "bold yellow"
            else:
                lat_style = "bold red"

            table.add_row(
                str(hop["hop"]),
                hop.get("host", "*"),
                hop["ip"],
                f"[{lat_style}]{avg:.1f} ms[/{lat_style}]",
                f"{hop['min_latency']:.1f}/{hop['max_latency']:.1f} ms",
                f"{hop['loss']:.0f}%",
            )
        else:
            table.add_row(
                str(hop["hop"]), "*", "[dim]timeout[/]", "-", "-", "100%"
            )

    console.print(table)
    console.print()


def _run_dns(args) -> None:
    """Execute DNS lookup and display results."""
    from rich.console import Console
    from rich.table import Table
    from netpulse.dns import DNSResolver

    console = Console()
    console.print(f"\n[bold cyan]🌐 NetPulse DNS Lookup[/] → [bold yellow]{args.host}[/]\n")

    resolver = DNSResolver(server=args.server)
    results = asyncio.run(resolver.resolve(args.host, args.query_type))

    if not results:
        console.print("[bold red]❌ No DNS records found.[/]")
        return

    table = Table(title=f"DNS {args.query_type} Records for {args.host}")
    table.add_column("#", style="dim", width=4, justify="right")
    table.add_column("Name", style="cyan")
    table.add_column("Type", style="bold")
    table.add_column("Value", style="green")
    table.add_column("TTL", style="dim", justify="right")

    for i, record in enumerate(results, 1):
        table.add_row(
            str(i),
            record.get("name", args.host),
            record["type"],
            record["value"],
            str(record.get("ttl", "-")),
        )

    console.print(table)
    console.print()


def _run_portscan(args) -> None:
    """Execute port scan and display results."""
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, BarColumn, TextColumn
    from netpulse.portscan import PortScanner

    console = Console()
    console.print(f"\n[bold cyan]🌐 NetPulse Port Scanner[/] → [bold yellow]{args.host}[/]\n")

    scanner = PortScanner(args.host, timeout=args.timeout)

    # Parse port specification
    if args.ports:
        ports = scanner.parse_ports(args.ports)
    else:
        ports = scanner.get_top_ports(args.top)

    console.print(f"[dim]Scanning {len(ports)} ports...[/]\n")

    with Progress(
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    ) as progress:
        task = progress.add_task("Scanning...", total=len(ports))
        results = asyncio.run(scanner.scan(ports, progress, task))

    if not results:
        console.print("[bold yellow]⚠️ No open ports found.[/]")
        return

    # Sort by port number
    results.sort(key=lambda x: x["port"])

    table = Table(title=f"Open Ports on {args.host}")
    table.add_column("Port", style="bold cyan", justify="right")
    table.add_column("State", justify="center")
    table.add_column("Service", style="green")
    table.add_column("Latency", style="dim", justify="right")

    for r in results:
        state_style = "[bold green]OPEN[/]" if r["open"] else "[dim]CLOSED[/]"
        table.add_row(
            str(r["port"]),
            state_style,
            r.get("service", "unknown"),
            f"{r['latency']:.0f}ms" if r.get("latency") else "-",
        )

    console.print(table)
    console.print(f"\n[bold green]✅ Found {len(results)} open port(s)[/]\n")


def _run_report(args) -> None:
    """Generate a comprehensive diagnostic report."""
    from rich.console import Console
    from rich.panel import Panel
    from netpulse.report import ReportGenerator

    console = Console()
    console.print(f"\n[bold cyan]🌐 NetPulse Diagnostic Report[/] → [bold yellow]{args.host}[/]\n")

    generator = ReportGenerator(args.host)
    report = asyncio.run(generator.generate())

    if args.format == "json":
        import json
        output = json.dumps(report, indent=2, ensure_ascii=False)
    elif args.format == "markdown":
        output = _format_markdown_report(report, args.host)
    else:
        output = _format_text_report(report, args.host)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        console.print(f"[bold green]✅ Report saved to {args.output}[/]\n")
    else:
        console.print(Panel(output, title=f"Diagnostic Report: {args.host}", border_style="cyan"))
        console.print()


def _format_text_report(report: dict, host: str) -> str:
    """Format report as plain text."""
    lines = [
        f"NetPulse Diagnostic Report - {host}",
        "=" * 50,
        "",
        f"Timestamp: {report.get('timestamp', 'N/A')}",
        "",
    ]

    # DNS section
    dns = report.get("dns", {})
    lines.append("--- DNS Resolution ---")
    lines.append(f"Hostname: {dns.get('hostname', host)}")
    lines.append(f"IP Address: {dns.get('ip', 'N/A')}")
    for record in dns.get("records", []):
        lines.append(f"  {record['type']}: {record['value']}")
    lines.append("")

    # Ping section
    ping = report.get("ping", {})
    lines.append("--- Ping Statistics ---")
    lines.append(f"Packets Sent: {ping.get('sent', 0)}")
    lines.append(f"Packets Received: {ping.get('received', 0)}")
    lines.append(f"Packet Loss: {ping.get('loss', 'N/A')}")
    lines.append(f"Min Latency: {ping.get('min', 'N/A')} ms")
    lines.append(f"Avg Latency: {ping.get('avg', 'N/A')} ms")
    lines.append(f"Max Latency: {ping.get('max', 'N/A')} ms")
    lines.append("")

    # Traceroute section
    trace = report.get("traceroute", {})
    lines.append("--- Traceroute ---")
    lines.append(f"Hops: {trace.get('hops', 0)}")
    for hop in trace.get("path", []):
        lines.append(f"  {hop['hop']}: {hop.get('ip', '*')} ({hop.get('avg_latency', 0):.1f}ms)")
    lines.append("")

    # Port scan section
    ports = report.get("ports", {})
    lines.append("--- Port Scan ---")
    lines.append(f"Open Ports: {ports.get('open_count', 0)}")
    for p in ports.get("open_ports", []):
        lines.append(f"  {p['port']}/tcp ({p.get('service', 'unknown')})")
    lines.append("")

    return "\n".join(lines)


def _format_markdown_report(report: dict, host: str) -> str:
    """Format report as Markdown."""
    lines = [
        f"# NetPulse Diagnostic Report: {host}",
        "",
        f"> Generated: {report.get('timestamp', 'N/A')}",
        "",
        "## DNS Resolution",
        "",
        f"| Field | Value |",
        f"|-------|-------|",
        f"| Hostname | `{report.get('dns', {}).get('hostname', host)}` |",
        f"| IP Address | `{report.get('dns', {}).get('ip', 'N/A')}` |",
        "",
    ]

    records = report.get("dns", {}).get("records", [])
    if records:
        lines.append("| Type | Value | TTL |")
        lines.append("|------|-------|-----|")
        for r in records:
            lines.append(f"| {r['type']} | `{r['value']}` | {r.get('ttl', '-')} |")
        lines.append("")

    ping = report.get("ping", {})
    lines.extend([
        "## Ping Statistics",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Packets Sent | {ping.get('sent', 0)} |",
        f"| Packets Received | {ping.get('received', 0)} |",
        f"| Packet Loss | {ping.get('loss', 'N/A')} |",
        f"| Min Latency | {ping.get('min', 'N/A')} ms |",
        f"| Avg Latency | {ping.get('avg', 'N/A')} ms |",
        f"| Max Latency | {ping.get('max', 'N/A')} ms |",
        "",
    ])

    trace = report.get("traceroute", {})
    lines.extend([
        "## Traceroute",
        "",
        f"Total Hops: {trace.get('hops', 0)}",
        "",
        "| Hop | IP | Avg Latency |",
        "|-----|-----|-------------|",
    ])
    for hop in trace.get("path", []):
        lines.append(f"| {hop['hop']} | `{hop.get('ip', '*')}` | {hop.get('avg_latency', 0):.1f} ms |")
    lines.append("")

    ports = report.get("ports", {})
    lines.extend([
        "## Port Scan",
        "",
        f"Open Ports Found: {ports.get('open_count', 0)}",
        "",
    ])
    open_ports = ports.get("open_ports", [])
    if open_ports:
        lines.append("| Port | Service |")
        lines.append("|------|---------|")
        for p in open_ports:
            lines.append(f"| {p['port']}/tcp | {p.get('service', 'unknown')} |")
        lines.append("")

    lines.extend([
        "---",
        "*Generated by [NetPulse](https://github.com/gitstq/netpulse)*",
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    main()
