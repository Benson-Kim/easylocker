from app.features.parcels.router import addresses, parcels, recipients

ROUTERS = (parcels.router, recipients.router, addresses.router)
