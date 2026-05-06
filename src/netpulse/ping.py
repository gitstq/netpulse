"""
Ping Module - ICMP Echo Request/Reply diagnostics

Provides async ping functionality with statistics tracking.
Uses raw sockets for ICMP on platforms that support it,
with fallback to TCP connect-based ping.
"""

import asyncio
import socket
import struct
import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PingResult:
    """Result of a single ping attempt."""
    success: bool
    host: str = ""
    ip: str = ""
    latency: float = 0.0
    ttl: int = 0
    error: str = ""

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "host": self.host,
            "ip": self.ip,
            "latency": self.latency,
            "ttl": self.ttl,
            "error": self.error,
        }


@dataclass
class PingStats:
    """Accumulated ping statistics."""
    results: list = field(default_factory=list)
    total: int = 0
    lost: int = 0
    _latencies: list = field(default_factory=list)

    @property
    def avg_latency(self) -> Optional[float]:
        if not self._latencies:
            return None
        return sum(self._latencies) / len(self._latencies)

    @property
    def min_latency(self) -> Optional[float]:
        return min(self._latencies) if self._latencies else None

    @property
    def max_latency(self) -> Optional[float]:
        return max(self._latencies) if self._latencies else None

    @property
    def jitter(self) -> Optional[float]:
        if len(self._latencies) < 2:
            return None
        diffs = [abs(self._latencies[i] - self._latencies[i - 1])
                 for i in range(1, len(self._latencies))]
        return sum(diffs) / len(diffs)

    def add(self, result: PingResult) -> None:
        self.total += 1
        self.results.append(result.to_dict())
        if result.success:
            self._latencies.append(result.latency)
        else:
            self.lost += 1


class Pinger:
    """
    Async ICMP pinger with TCP fallback.

    Attempts to use raw ICMP sockets for accurate latency measurement.
    Falls back to TCP connect-based ping on platforms without raw socket support.
    """

    # ICMP Echo Request constants
    ICMP_ECHO_REQUEST = 8
    ICMP_ECHO_REPLY = 0

    def __init__(self, host: str, timeout: float = 2.0, interval: float = 1.0):
        self.host = host
        self.timeout = timeout
        self.interval = interval
        self._sequence = 0
        self._resolved_ip: Optional[str] = None
        self._use_icmp = self._check_icmp_support()

    def _check_icmp_support(self) -> bool:
        """Check if raw ICMP sockets are available."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
            s.close()
            return True
        except (OSError, PermissionError):
            return False

    def _resolve_host(self) -> Optional[str]:
        """Resolve hostname to IP address."""
        if self._resolved_ip:
            return self._resolved_ip
        try:
            addrinfo = socket.getaddrinfo(self.host, None, socket.AF_INET)
            if addrinfo:
                self._resolved_ip = addrinfo[0][4][0]
                return self._resolved_ip
        except socket.gaierror:
            pass
        return None

    def _build_icmp_packet(self) -> bytes:
        """Build an ICMP Echo Request packet."""
        self._sequence += 1
        # Header: type(1) + code(1) + checksum(2) + id(2) + sequence(2)
        header = struct.pack(
            "!BBHHH",
            self.ICMP_ECHO_REQUEST, 0, 0,
            id(self) % 65535,
            self._sequence,
        )
        # Payload: 56 bytes of data (standard ping payload)
        data = bytes(range(56)) * 4
        packet = header + data

        # Calculate checksum
        checksum = self._calculate_checksum(packet)
        packet = struct.pack("!BBHHH", self.ICMP_ECHO_REQUEST, 0, checksum,
                             id(self) % 65535,
                             self._sequence) + data
        return packet

    @staticmethod
    def _calculate_checksum(data: bytes) -> int:
        """Calculate ICMP checksum."""
        if len(data) % 2:
            data += b'\x00'
        total = 0
        for i in range(0, len(data), 2):
            word = (data[i] << 8) + data[i + 1]
            total += word
            total = (total & 0xFFFF) + (total >> 16)
        return ~total & 0xFFFF

    async def ping_once(self) -> PingResult:
        """Execute a single ping and return the result."""
        ip = self._resolve_host()
        if not ip:
            return PingResult(success=False, host=self.host, error="DNS resolution failed")

        if self._use_icmp:
            return await self._ping_icmp(ip)
        else:
            return await self._ping_tcp(ip)

    async def _ping_icmp(self, ip: str) -> PingResult:
        """Ping using raw ICMP sockets."""
        try:
            loop = asyncio.get_event_loop()
            packet = self._build_icmp_packet()

            start_time = time.monotonic()

            # Create raw socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
            sock.settimeout(self.timeout)

            await loop.run_in_executor(None, sock.sendto, packet, (ip, 0))

            try:
                data, addr = await asyncio.wait_for(
                    loop.run_in_executor(None, sock.recvfrom, 1024),
                    timeout=self.timeout,
                )
                end_time = time.monotonic()
                latency = (end_time - start_time) * 1000

                # Parse ICMP reply
                if len(data) >= 20:
                    ttl = data[8]  # TTL from IP header
                else:
                    ttl = 0

                sock.close()
                return PingResult(
                    success=True,
                    host=self.host,
                    ip=ip,
                    latency=latency,
                    ttl=ttl,
                )
            except asyncio.TimeoutError:
                sock.close()
                return PingResult(success=False, host=self.host, ip=ip, error="Timeout")

        except PermissionError:
            # Fall back to TCP ping
            return await self._ping_tcp(ip)
        except OSError as e:
            return PingResult(success=False, host=self.host, ip=ip, error=str(e))

    async def _ping_tcp(self, ip: str, port: int = 80) -> PingResult:
        """Ping using TCP connect (fallback method)."""
        try:
            start_time = time.monotonic()
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port),
                timeout=self.timeout,
            )
            end_time = time.monotonic()
            latency = (end_time - start_time) * 1000
            writer.close()
            await writer.wait_closed()
            return PingResult(success=True, host=self.host, ip=ip, latency=latency)
        except asyncio.TimeoutError:
            return PingResult(success=False, host=self.host, ip=ip, error="Timeout")
        except OSError as e:
            return PingResult(success=False, host=self.host, ip=ip, error=str(e))
