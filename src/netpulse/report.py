"""
Report Generator Module - Comprehensive diagnostic report generation

Combines DNS, ping, traceroute, and port scan results into a unified
diagnostic report with multiple output format support.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from netpulse.dns import DNSResolver
from netpulse.ping import Pinger, PingStats
from netpulse.portscan import PortScanner
from netpulse.traceroute import Tracerouter


@dataclass
class DiagnosticReport:
    """Complete diagnostic report data."""
    host: str
    timestamp: str = ""
    dns: dict = field(default_factory=dict)
    ping: dict = field(default_factory=dict)
    traceroute: dict = field(default_factory=dict)
    ports: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> dict:
        return {
            "host": self.host,
            "timestamp": self.timestamp,
            "dns": self.dns,
            "ping": self.ping,
            "traceroute": self.traceroute,
            "ports": self.ports,
        }


class ReportGenerator:
    """
    Generates comprehensive network diagnostic reports.

    Runs DNS resolution, ping test, traceroute, and port scan
    asynchronously and combines results into a unified report.
    """

    def __init__(self, host: str, ping_count: int = 5, scan_top_ports: int = 20):
        self.host = host
        self.ping_count = ping_count
        self.scan_top_ports = scan_top_ports

    async def generate(self) -> dict:
        """Generate a full diagnostic report."""
        report = DiagnosticReport(host=self.host)

        # Run all diagnostics concurrently
        dns_task = asyncio.create_task(self._run_dns())
        ping_task = asyncio.create_task(self._run_ping())
        trace_task = asyncio.create_task(self._run_traceroute())
        port_task = asyncio.create_task(self._run_portscan())

        report.dns = await dns_task
        report.ping = await ping_task
        report.traceroute = await trace_task
        report.ports = await port_task

        return report.to_dict()

    async def _run_dns(self) -> dict:
        """Run DNS resolution."""
        resolver = DNSResolver()
        records = await resolver.resolve(self.host, "A")

        # Also try AAAA
        aaaa_records = await resolver.resolve(self.host, "AAAA")
        records.extend(aaaa_records)

        ip = ""
        for r in records:
            if r["type"] == "A" and not ip:
                ip = r["value"]

        return {
            "hostname": self.host,
            "ip": ip,
            "records": records,
        }

    async def _run_ping(self) -> dict:
        """Run ping test."""
        pinger = Pinger(self.host, timeout=2.0, interval=0.5)
        stats = PingStats()

        for _ in range(self.ping_count):
            result = await pinger.ping_once()
            stats.add(result)
            await asyncio.sleep(0.5)

        loss = (stats.lost / stats.total * 100) if stats.total > 0 else 100

        return {
            "sent": stats.total,
            "received": stats.total - stats.lost,
            "loss": f"{loss:.1f}%",
            "min": f"{stats.min_latency:.1f}" if stats.min_latency else "N/A",
            "avg": f"{stats.avg_latency:.1f}" if stats.avg_latency else "N/A",
            "max": f"{stats.max_latency:.1f}" if stats.max_latency else "N/A",
            "jitter": f"{stats.jitter:.1f}" if stats.jitter else "N/A",
        }

    async def _run_traceroute(self) -> dict:
        """Run traceroute."""
        tracer = Tracerouter(self.host, max_hops=20, timeout=0.8, queries=2)
        hops = await tracer.trace()

        successful_hops = [h for h in hops if h["success"]]

        return {
            "hops": len(hops),
            "successful_hops": len(successful_hops),
            "path": hops,
        }

    async def _run_portscan(self) -> dict:
        """Run port scan."""
        scanner = PortScanner(self.host, timeout=0.8)
        ports = scanner.get_top_ports(self.scan_top_ports)
        results = await scanner.scan(ports)

        return {
            "scanned": len(ports),
            "open_count": len(results),
            "open_ports": results,
        }
