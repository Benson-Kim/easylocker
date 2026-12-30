from typing import Annotated

from fastapi import Depends, Request

from app.features.parcels.wiring import ParcelPartners


def connected_partners(request: Request) -> ParcelPartners:
    partners: ParcelPartners = request.app.state.parcel_partners
    return partners


Partners = Annotated[ParcelPartners, Depends(connected_partners)]
