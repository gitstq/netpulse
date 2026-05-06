"""
NetPulse Test Suite

Unit tests for core modules: ping, DNS, port scanner, and report generator.
"""

import asyncio
import pytest

from netpulse.ping import PingResult, PingStats, Pinger
from netpulse.dns import DNSResolver, DNSRecord
from netpulse.portscan import PortScanner
from netpulse.traceroute import Tracerouter


class TestPingResult:
    """Tests for PingResult data class."""

    def test_success_result(self):
        result = PingResult(success=True, host="example.com", ip="1.2.3.4", latency=10.5, ttl=64)
        d = result.to_dict()
        assert d["success"] is True
        assert d["host"] == "example.com"
        assert d["ip"] == "1.2.3.4"
        assert d["latency"] == 10.5
        assert d["ttl"] == 64

    def test_failure_result(self):
        result = PingResult(success=False, host="example.com", error="Timeout")
        d = result.to_dict()
        assert d["success"] is False
        assert d["error"] == "Timeout"


class TestPingStats:
    """Tests for PingStats accumulator."""

    def test_empty_stats(self):
        stats = PingStats()
        assert stats.total == 0
        assert stats.avg_latency is None
        assert stats.min_latency is None
        assert stats.max_latency is None
        assert stats.jitter is None

    def test_single_success(self):
        stats = PingStats()
        stats.add(PingResult(success=True, latency=10.0))
        assert stats.total == 1
        assert stats.lost == 0
        assert stats.avg_latency == 10.0
        assert stats.min_latency == 10.0
        assert stats.max_latency == 10.0

    def test_mixed_results(self):
        stats = PingStats()
        stats.add(PingResult(success=True, latency=10.0))
        stats.add(PingResult(success=True, latency=20.0))
        stats.add(PingResult(success=True, latency=30.0))
        stats.add(PingResult(success=False))
        assert stats.total == 4
        assert stats.lost == 1
        assert stats.avg_latency == 20.0
        assert stats.min_latency == 10.0
        assert stats.max_latency == 30.0

    def test_jitter_calculation(self):
        stats = PingStats()
        stats.add(PingResult(success=True, latency=10.0))
        stats.add(PingResult(success=True, latency=15.0))
        stats.add(PingResult(success=True, latency=12.0))
        # Jitter = avg(|10-15|, |15-12|) = avg(5, 3) = 4.0
        assert stats.jitter == pytest.approx(4.0)


class TestPinger:
    """Tests for Pinger class."""

    def test_init(self):
        pinger = Pinger("localhost", timeout=1.0, interval=0.5)
        assert pinger.host == "localhost"
        assert pinger.timeout == 1.0
        assert pinger.interval == 0.5

    def test_resolve_localhost(self):
        pinger = Pinger("localhost")
        ip = pinger._resolve_host()
        assert ip is not None
        assert ip in ("127.0.0.1", "::1")

    @pytest.mark.asyncio
    async def test_ping_localhost(self):
        pinger = Pinger("localhost", timeout=2.0)
        result = await pinger.ping_once()
        assert isinstance(result, PingResult)
        # localhost should be reachable
        assert result.success is True


class TestDNSResolver:
    """Tests for DNS resolver."""

    def test_normalize_server_alias(self):
        resolver = DNSResolver(server="google")
        assert resolver.server == "8.8.8.8"

    def test_normalize_server_ip(self):
        resolver = DNSResolver(server="8.8.4.4")
        assert resolver.server == "8.8.4.4"

    def test_normalize_server_none(self):
        resolver = DNSResolver(server=None)
        assert resolver.server is None

    @pytest.mark.asyncio
    async def test_resolve_localhost(self):
        resolver = DNSResolver()
        records = await resolver.resolve("localhost", "A")
        assert isinstance(records, list)

    @pytest.mark.asyncio
    async def test_resolve_invalid(self):
        resolver = DNSResolver()
        records = await resolver.resolve("this-domain-definitely-does-not-exist-12345.com", "A")
        assert isinstance(records, list)


class TestPortScanner:
    """Tests for Port Scanner."""

    def test_parse_single_port(self):
        scanner = PortScanner("localhost")
        ports = scanner.parse_ports("80")
        assert ports == [80]

    def test_parse_comma_ports(self):
        scanner = PortScanner("localhost")
        ports = scanner.parse_ports("80,443,8080")
        assert ports == [80, 443, 8080]

    def test_parse_range(self):
        scanner = PortScanner("localhost")
        ports = scanner.parse_ports("80-83")
        assert ports == [80, 81, 82, 83]

    def test_parse_mixed(self):
        scanner = PortScanner("localhost")
        ports = scanner.parse_ports("80,443,1000-1002")
        assert ports == [80, 443, 1000, 1001, 1002]

    def test_get_top_ports(self):
        scanner = PortScanner("localhost")
        ports_20 = scanner.get_top_ports(20)
        assert len(ports_20) == 20
        assert 80 in ports_20
        assert 443 in ports_20

    def test_get_top_100_ports(self):
        scanner = PortScanner("localhost")
        ports_100 = scanner.get_top_ports(100)
        assert len(ports_100) <= 100
        assert 80 in ports_100
        assert 22 in ports_100


class TestTracerouter:
    """Tests for Tracerouter."""

    def test_init(self):
        tracer = Tracerouter("localhost", max_hops=10, timeout=0.5)
        assert tracer.host == "localhost"
        assert tracer.max_hops == 10
        assert tracer.timeout == 0.5

    def test_resolve_localhost(self):
        tracer = Tracerouter("localhost")
        ip = tracer._resolve_host()
        assert ip is not None


class TestDNSRecord:
    """Tests for DNSRecord data class."""

    def test_to_dict(self):
        record = DNSRecord(name="example.com", type="A", value="1.2.3.4", ttl=300)
        d = record.to_dict()
        assert d["name"] == "example.com"
        assert d["type"] == "A"
        assert d["value"] == "1.2.3.4"
        assert d["ttl"] == 300
