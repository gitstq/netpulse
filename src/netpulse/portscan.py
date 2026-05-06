"""
Port Scanner Module - TCP port scanning diagnostics

Provides async TCP connect port scanning with service detection,
common port lists, and configurable concurrency.
"""

import asyncio
import socket
from dataclasses import dataclass
from typing import Callable, List, Optional


# Top 100 most common ports with associated services
COMMON_PORTS_100 = {
    7: "echo", 20: "ftp-data", 21: "ftp", 22: "ssh", 23: "telnet",
    25: "smtp", 53: "dns", 67: "dhcp-server", 68: "dhcp-client",
    69: "tftp", 80: "http", 110: "pop3", 111: "rpcbind",
    119: "nntp", 123: "ntp", 135: "msrpc", 137: "netbios-ns",
    138: "netbios-dgm", 139: "netbios-ssn", 143: "imap",
    161: "snmp", 162: "snmptrap", 179: "bgp", 194: "irc",
    389: "ldap", 443: "https", 445: "smb", 465: "smtps",
    514: "syslog", 515: "lpd", 520: "rip", 523: "ibm-db2",
    530: "rpc", 543: "klogin", 544: "kshell", 548: "afp",
    554: "rtsp", 587: "submission", 631: "ipp", 646: "ldaps",
    873: "rsync", 902: "vmware", 990: "ftps", 993: "imaps",
    995: "pop3s", 1025: "nfs-or-irc", 1080: "socks", 1194: "openvpn",
    1433: "mssql", 1521: "oracle-db", 1723: "pptp", 2049: "nfs",
    2082: "cpanel", 2083: "cpanel-ssl", 2181: "zookeeper",
    2222: "ssh-alt", 2375: "docker", 2376: "docker-ssl",
    3306: "mysql", 3389: "rdp", 3690: "svn", 4369: "epmd",
    5432: "postgresql", 5672: "amqp", 5900: "vnc", 5984: "couchdb",
    6379: "redis", 6443: "kubernetes-api", 7001: "weblogic",
    8080: "http-proxy", 8443: "https-alt", 8888: "http-alt",
    9090: "prometheus", 9200: "elasticsearch", 9300: "es-transport",
    11211: "memcached", 15672: "rabbitmq-mgmt", 27017: "mongodb",
    27018: "mongodb-alt", 28017: "mongodb-web", 29000: "varnish",
    50000: "sap-db", 61616: "activemq",
}

# Top 20 well-known ports for quick scan
COMMON_PORTS_20 = {
    21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp",
    53: "dns", 80: "http", 110: "pop3", 143: "imap",
    443: "https", 445: "smb", 993: "imaps", 995: "pop3s",
    1433: "mssql", 3306: "mysql", 3389: "rdp", 5432: "postgresql",
    6379: "redis", 8080: "http-proxy", 8443: "https-alt", 27017: "mongodb",
}


@dataclass
class PortResult:
    """Result of scanning a single port."""
    port: int
    open: bool = False
    service: str = "unknown"
    latency: float = 0.0

    def to_dict(self) -> dict:
        return {
            "port": self.port,
            "open": self.open,
            "service": self.service,
            "latency": self.latency,
        }


class PortScanner:
    """
    Async TCP connect port scanner with service detection.

    Features:
    - Configurable concurrency for fast scanning
    - Service name detection from well-known port database
    - Custom port ranges and lists
    - Progress tracking support
    """

    def __init__(self, host: str, timeout: float = 1.0, concurrency: int = 100):
        self.host = host
        self.timeout = timeout
        self.concurrency = concurrency
        self._resolved_ip: Optional[str] = None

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

    def parse_ports(self, port_spec: str) -> List[int]:
        """
        Parse port specification string into a list of port numbers.

        Supports:
        - Comma-separated: "80,443,8080"
        - Ranges: "1-1024"
        - Mixed: "80,443,1000-2000"
        """
        ports = set()
        for part in port_spec.split(","):
            part = part.strip()
            if "-" in part:
                try:
                    start, end = part.split("-", 1)
                    start_port = int(start.strip())
                    end_port = int(end.strip())
                    if 1 <= start_port <= 65535 and 1 <= end_port <= 65535:
                        ports.update(range(start_port, end_port + 1))
                except ValueError:
                    continue
            else:
                try:
                    port = int(part)
                    if 1 <= port <= 65535:
                        ports.add(port)
                except ValueError:
                    continue
        return sorted(ports)

    def get_top_ports(self, n: int = 100) -> List[int]:
        """Get the top N most common ports to scan."""
        if n <= 20:
            ports = dict(sorted(COMMON_PORTS_20.items(), key=lambda x: x[0]))
        else:
            ports = dict(sorted(COMMON_PORTS_100.items(), key=lambda x: x[0]))
        return list(ports.keys())[:n]

    async def scan(
        self,
        ports: List[int],
        progress: Optional[Callable] = None,
        task=None,
    ) -> List[dict]:
        """
        Scan specified ports on the target host.

        Args:
            ports: List of port numbers to scan
            progress: Optional Rich Progress object for UI updates
            task: Optional Progress task ID for updating progress bar

        Returns:
            List of port result dictionaries (only open ports)
        """
        ip = self._resolve_host()
        if not ip:
            return []

        results = []
        semaphore = asyncio.Semaphore(self.concurrency)

        async def scan_port(port: int) -> Optional[PortResult]:
            async with semaphore:
                result = await self._scan_single_port(ip, port)
                if progress and task is not None:
                    progress.advance(task)
                return result

        tasks = [scan_port(port) for port in ports]
        port_results = await asyncio.gather(*tasks)

        for result in port_results:
            if result and result.open:
                results.append(result.to_dict())

        return results

    async def _scan_single_port(self, ip: str, port: int) -> PortResult:
        """Scan a single port using TCP connect."""
        result = PortResult(port=port)

        try:
            start_time = asyncio.get_event_loop().time()
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port),
                timeout=self.timeout,
            )
            end_time = asyncio.get_event_loop().time()
            result.open = True
            result.latency = (end_time - start_time) * 1000
            result.service = COMMON_PORTS_100.get(port, "unknown")

            writer.close()
            await writer.wait_closed()

        except asyncio.TimeoutError:
            pass
        except (ConnectionRefusedError, OSError):
            pass

        return result
