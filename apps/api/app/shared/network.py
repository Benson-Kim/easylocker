from dataclasses import dataclass
from ipaddress import IPv6Address, ip_address, ip_network

UNKNOWN = "unknown"


@dataclass(frozen=True)
class ClientAddress:
    """Where a request came from, or None when the server cannot tell."""

    value: str | None

    @property
    def neighbourhood(self) -> str:
        """What to count attempts by. One subscriber holds a whole IPv6 /64, so it counts once."""
        if self.value is None:
            return UNKNOWN
        found = ip_address(self.value)
        if isinstance(found, IPv6Address):
            return str(ip_network(f"{found}/64", strict=False))
        return str(found)
