from ipaddress import IPv6Address, ip_address
from typing import Annotated

from fastapi import Depends, Request

from app.shared.network import ClientAddress


def client_address(request: Request) -> ClientAddress:
    """The server rewrites request.client from X-Forwarded-For only for the proxies named in
    FORWARDED_ALLOW_IPS, so the header itself is never read here."""
    host = request.client.host if request.client else ""
    try:
        found = ip_address(host.split("%")[0])
    except ValueError:
        return ClientAddress(None)
    if isinstance(found, IPv6Address) and found.ipv4_mapped:
        found = found.ipv4_mapped
    return ClientAddress(str(found))


CurrentAddress = Annotated[ClientAddress, Depends(client_address)]
