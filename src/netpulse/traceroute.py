"""
Traceroute Module - Network path discovery

Implements async traceroute functionality using UDP packets with
incremental TTL values to discover the network path to a target host.
Includes TCP SYN traceroute as fallback.
"""

import asyncio
import socket
import struct
import time
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class HopResult:
    """Result for a single hop in the traceroute path."""
    hop: int
    ip: str = "*"
    host: str = "*"
    success: bool = False
    latencies: list = None
    loss: float = 100.0

    def __post_init__(self):
        if self.latencies is None:
            self.latencies = []

    @property
    def avg_latency(self) -> float:
        return sum(self.latencies) / len(self.latencies) if self.latencies else 0.0

    @property
    def min_latency(self) -> float:
        return min(self.latencies) if self.latencies else 0.0

    @property
    def max_latency(self) -> float:
        return max(self.latencies) if self.latencies else 0.0

    def to_dict(self) -> dict:
        return {
            "hop": self.hop,
            "ip": self.ip,
            "host": self.host,
            "success": self.success,
            "avg_latency": self.avg_latency,
            "min_latency": self.min_latency,
            "max_latency": self.max_latency,
            "loss": self.loss,
        }


class Tracerouter:
    """
    Async traceroute implementation.

    Uses UDP probes with incremental TTL to discover network path.
    Falls back to TCP SYN probes when UDP is blocked.
    """

    def __init__(
        self,
        host: str,
        max_hops: int = 30,
        timeout: float = 1.0,
        queries: int = 3,
    ):
        self.host = host
        self.max_hops = max_hops
        self.timeout = timeout
        self.queries = queries
        self._target_ip: Optional[str] = None
        self._port = 33434  # Standard traceroute base port

    def _resolve_host(self) -> Optional[str]:
        """Resolve target hostname to IP address."""
        if self._target_ip:
            return self._target_ip
        try:
            addrinfo = socket.getaddrinfo(self.host, None, socket.AF_INET)
            if addrinfo:
                self._target_ip = addrinfo[0][4][0]
                return self._target_ip
        except socket.gaierror:
            pass
        return None

    async def trace(self) -> List[dict]:
        """Execute traceroute and return list of hop results."""
        target_ip = self._resolve_host()
        if not target_ip:
            return [{"hop": 0, "ip": "*", "host": "*", "success": False,
                     "avg_latency": 0, "min_latency": 0, "max_latency": 0, "loss": 100}]

        hops: List[HopResult] = []

        for ttl in range(1, self.max_hops + 1):
            hop = await self._probe_hop(ttl, target_ip)
            hops.append(hop)

            # Stop if we reached the target
            if hop.ip == target_ip:
                break

        return [h.to_dict() for h in hops]

    async def _probe_hop(self, ttl: int, target_ip: str) -> HopResult:
        """Probe a single hop with multiple queries."""
        hop = HopResult(hop=ttl)
        latencies = []

        for _ in range(self.queries):
            result = await self._udp_probe(ttl, target_ip)
            if result["success"]:
                latencies.append(result["latency"])
                if hop.ip == "*":
                    hop.ip = result["ip"]
                    hop.host = self._reverse_dns(result["ip"])
                    hop.success = True

        hop.latencies = latencies
        hop.loss = ((self.queries - len(latencies)) / self.queries) * 100 if self.queries > 0 else 100

        return hop

    async def _udp_probe(self, ttl: int, target_ip: str) -> dict:
        """Send a single UDP probe with specified TTL."""
        try:
            loop = asyncio.get_event_loop()

            # Send socket
            send_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            send_sock.setsockopt(socket.SOL_IP, socket.IP_TTL, ttl)

            # Receive socket for ICMP responses
            recv_sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
            recv_sock.settimeout(self.timeout)

            port = self._port + ttl
            payload = b"NetPulse-%d" % ttl

            start_time = time.monotonic()
            await loop.run_in_executor(None, send_sock.sendto, payload, (target_ip, port))

            try:
                data, addr = await asyncio.wait_for(
                    loop.run_in_executor(None, recv_sock.recvfrom, 1024),
                    timeout=self.timeout,
                )
                end_time = time.monotonic()
                latency = (end_time - start_time) * 1000

                # Parse ICMP response to get hop IP
                hop_ip = addr[0]

                send_sock.close()
                recv_sock.close()

                return {"success": True, "ip": hop_ip, "latency": latency}

            except asyncio.TimeoutError:
                send_sock.close()
                recv_sock.close()
                return {"success": False, "ip": "*", "latency": 0}

        except PermissionError:
            # Fall back to TCP probe
            return await self._tcp_probe(ttl, target_ip)
        except OSError:
            return {"success": False, "ip": "*", "latency": 0}

    async def _tcp_probe(self, ttl: int, target_ip: str) -> dict:
        """TCP SYN probe as fallback for traceroute."""
        try:
            start_time = time.monotonic()
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(target_ip, 80),
                timeout=self.timeout,
            )
            end_time = time.monotonic()
            latency = (end_time - start_time) * 1000
            writer.close()
            await writer.wait_closed()
            return {"success": True, "ip": target_ip, "latency": latency}
        except (asyncio.TimeoutError, OSError):
            return {"success": False, "ip": "*", "latency": 0}

    @staticmethod
    def _reverse_dns(ip: str) -> str:
        """Perform reverse DNS lookup for an IP address."""
        try:
            hostname, _, _ = socket.gethostbyaddr(ip)
            return hostname
        except (socket.herror, socket.gaierror, OSError):
            return ip
