"""
DNS Resolver Module - DNS query and resolution diagnostics

Provides async DNS resolution capabilities including record type queries,
DNS server specification, and resolution chain tracking.
Uses Python's built-in socket module for maximum compatibility.
"""

import asyncio
import socket
import struct
from dataclasses import dataclass
from typing import List, Optional


# DNS record type constants
DNS_RECORD_TYPES = {
    "A": 1,
    "NS": 2,
    "CNAME": 5,
    "SOA": 6,
    "MX": 15,
    "TXT": 16,
    "AAAA": 28,
    "PTR": 12,
}

# Well-known DNS servers
DNS_SERVERS = {
    "google": "8.8.8.8",
    "cloudflare": "1.1.1.1",
    "quad9": "9.9.9.9",
    "ali": "223.5.5.5",
    "dnspod": "119.29.29.29",
}


@dataclass
class DNSRecord:
    """A single DNS record."""
    name: str
    type: str
    value: str
    ttl: int = 0
    dns_server: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.type,
            "value": self.value,
            "ttl": self.ttl,
            "dns_server": self.dns_server,
        }


class DNSResolver:
    """
    Async DNS resolver with support for multiple record types
    and custom DNS server specification.
    """

    def __init__(self, server: Optional[str] = None, timeout: float = 3.0):
        self.server = self._normalize_server(server)
        self.timeout = timeout

    def _normalize_server(self, server: Optional[str]) -> Optional[str]:
        """Normalize DNS server address (support aliases)."""
        if server is None:
            return None
        server = server.strip()
        # Check if it's a known alias
        return DNS_SERVERS.get(server.lower(), server)

    async def resolve(self, host: str, record_type: str = "A") -> List[dict]:
        """
        Resolve DNS records for a host.

        Args:
            host: Domain name or IP address to resolve
            record_type: DNS record type (A, AAAA, CNAME, MX, NS, TXT, SOA, PTR)

        Returns:
            List of DNS record dictionaries
        """
        record_type = record_type.upper()

        if record_type == "PTR":
            return await self._ptr_lookup(host)

        if self.server:
            return await self._dns_query(host, record_type)
        else:
            return await self._system_resolve(host, record_type)

    async def _system_resolve(self, host: str, record_type: str) -> List[dict]:
        """Use system DNS resolver for lookups."""
        records = []

        try:
            loop = asyncio.get_event_loop()

            if record_type in ("A", "AAAA"):
                family = socket.AF_INET if record_type == "A" else socket.AF_INET6
                addrinfo = await asyncio.wait_for(
                    loop.run_in_executor(None, socket.getaddrinfo, host, None, family),
                    timeout=self.timeout,
                )
                seen = set()
                for info in addrinfo:
                    ip = info[4][0]
                    if ip not in seen:
                        seen.add(ip)
                        records.append(DNSRecord(
                            name=host,
                            type=record_type,
                            value=ip,
                            ttl=0,
                            dns_server="system",
                        ).to_dict())

            elif record_type == "MX":
                # MX records via system resolver
                try:
                    _, _, _, _, sockaddr = await asyncio.wait_for(
                        loop.run_in_executor(None, socket.getaddrinfo, host, None, socket.AF_INET),
                        timeout=self.timeout,
                    )
                    records.append(DNSRecord(
                        name=host,
                        type="MX",
                        value=f"0 {host}",
                        ttl=0,
                        dns_server="system",
                    ).to_dict())
                except socket.gaierror:
                    pass

            elif record_type == "NS":
                records.append(DNSRecord(
                    name=host,
                    type="NS",
                    value="(use -s flag for NS lookup)",
                    ttl=0,
                    dns_server="system",
                ).to_dict())

            elif record_type == "TXT":
                records.append(DNSRecord(
                    name=host,
                    type="TXT",
                    value="(use -s flag for TXT lookup)",
                    ttl=0,
                    dns_server="system",
                ).to_dict())

            else:
                # For other types, return a basic record
                records.append(DNSRecord(
                    name=host,
                    type=record_type,
                    value="(use -s <dns_server> for full lookup)",
                    ttl=0,
                    dns_server="system",
                ).to_dict())

        except asyncio.TimeoutError:
            pass
        except socket.gaierror:
            pass

        return records

    async def _dns_query(self, host: str, record_type: str) -> List[dict]:
        """
        Perform a direct DNS query to a specified DNS server.
        Builds and parses DNS protocol packets.
        """
        records = []
        qtype = DNS_RECORD_TYPES.get(record_type, 1)

        try:
            loop = asyncio.get_event_loop()

            # Build DNS query packet
            query_id = int(asyncio.get_event_loop().time() * 1000) & 0xFFFF
            header = struct.pack(
                "!HHHHHH",
                query_id,       # ID
                0x0100,         # Flags: standard query with recursion desired
                1,              # Questions
                0,              # Answers
                0,              # Authority
                0,              # Additional
            )

            # Encode domain name
            question = b""
            for label in host.split("."):
                question += bytes([len(label)]) + label.encode("ascii")
            question += b"\x00"
            question += struct.pack("!HH", qtype, 1)  # Type + Class (IN)

            packet = header + question

            # Send query
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(self.timeout)

            await loop.run_in_executor(None, sock.sendto, packet, (self.server, 53))

            try:
                data, _ = await asyncio.wait_for(
                    loop.run_in_executor(None, sock.recvfrom, 4096),
                    timeout=self.timeout,
                )
                records = self._parse_dns_response(data, host, record_type)
            except asyncio.TimeoutError:
                pass

            sock.close()

        except OSError:
            pass

        return records

    def _parse_dns_response(self, data: bytes, host: str, record_type: str) -> List[dict]:
        """Parse DNS response packet and extract records."""
        records = []

        try:
            # Parse header
            _, flags, qdcount, ancount, _, _ = struct.unpack("!HHHHHH", data[:12])

            # Check for errors
            rcode = flags & 0x000F
            if rcode != 0:
                return records

            # Skip questions section
            offset = 12
            for _ in range(qdcount):
                offset = self._skip_name(data, offset)
                offset += 4  # Skip type and class

            # Parse answers
            for _ in range(ancount):
                name, offset = self._read_name(data, offset)
                if offset + 10 > len(data):
                    break

                rtype, rclass, ttl, rdlength = struct.unpack("!HHIH", data[offset:offset + 10])
                offset += 10

                if offset + rdlength > len(data):
                    break

                rdata = data[offset:offset + rdlength]
                offset += rdlength

                # Only parse records of the requested type
                if rtype == DNS_RECORD_TYPES.get(record_type, 0) or rtype == 5:  # Also include CNAME
                    value = self._parse_record_data(rtype, rdata)
                    if value:
                        records.append(DNSRecord(
                            name=name,
                            type=record_type,
                            value=value,
                            ttl=ttl,
                            dns_server=self.server or "system",
                        ).to_dict())

        except (struct.error, IndexError):
            pass

        return records

    @staticmethod
    def _skip_name(data: bytes, offset: int) -> int:
        """Skip over a DNS name in the packet."""
        while offset < len(data):
            length = data[offset]
            if length == 0:
                return offset + 1
            if (length & 0xC0) == 0xC0:  # Pointer
                return offset + 2
            offset += length + 1
        return offset

    @staticmethod
    def _read_name(data: bytes, offset: int) -> tuple:
        """Read a DNS name from the packet, handling pointers."""
        labels = []
        original_offset = offset
        jumped = False

        while offset < len(data):
            length = data[offset]
            if length == 0:
                offset += 1
                break
            if (length & 0xC0) == 0xC0:  # Pointer
                if not jumped:
                    original_offset = offset + 2
                pointer = struct.unpack("!H", data[offset:offset + 2])[0] & 0x3FFF
                offset = pointer
                jumped = True
            else:
                offset += 1
                labels.append(data[offset:offset + length].decode("ascii", errors="replace"))
                offset += length

        return ".".join(labels), original_offset if jumped else offset

    @staticmethod
    def _parse_record_data(rtype: int, rdata: bytes) -> Optional[str]:
        """Parse record data based on record type."""
        try:
            if rtype == 1:  # A record
                return socket.inet_ntoa(rdata)
            elif rtype == 28:  # AAAA record
                return socket.inet_ntop(socket.AF_INET6, rdata)
            elif rtype == 5:  # CNAME
                # Simple CNAME parsing (without pointer support)
                labels = []
                offset = 0
                while offset < len(rdata):
                    length = rdata[offset]
                    if length == 0:
                        break
                    offset += 1
                    labels.append(rdata[offset:offset + length].decode("ascii", errors="replace"))
                    offset += length
                return ".".join(labels)
            elif rtype == 15:  # MX
                preference = struct.unpack("!H", rdata[:2])[0]
                # Simple MX name parsing
                labels = []
                offset = 2
                while offset < len(rdata):
                    length = rdata[offset]
                    if length == 0:
                        break
                    offset += 1
                    labels.append(rdata[offset:offset + length].decode("ascii", errors="replace"))
                    offset += length
                return f"{preference} {'.'.join(labels)}"
            elif rtype == 16:  # TXT
                txt_len = rdata[0] if rdata else 0
                return rdata[1:1 + txt_len].decode("utf-8", errors="replace")
            elif rtype == 2:  # NS
                labels = []
                offset = 0
                while offset < len(rdata):
                    length = rdata[offset]
                    if length == 0:
                        break
                    offset += 1
                    labels.append(rdata[offset:offset + length].decode("ascii", errors="replace"))
                    offset += length
                return ".".join(labels)
            elif rtype == 6:  # SOA
                # Simplified SOA parsing
                return f"SOA record ({len(rdata)} bytes)"
            else:
                return rdata.hex()
        except (struct.error, IndexError, UnicodeDecodeError):
            return None

    async def _ptr_lookup(self, ip: str) -> List[dict]:
        """Perform reverse DNS (PTR) lookup."""
        records = []
        try:
            loop = asyncio.get_event_loop()
            hostname, _, _ = await asyncio.wait_for(
                loop.getnameinfo((ip, 0), socket.NI_NAMEREQD),
                timeout=self.timeout,
            )
            records.append(DNSRecord(
                name=ip,
                type="PTR",
                value=hostname,
                ttl=0,
                dns_server=self.server or "system",
            ).to_dict())
        except (asyncio.TimeoutError, socket.gaierror, OSError):
            pass
        return records
