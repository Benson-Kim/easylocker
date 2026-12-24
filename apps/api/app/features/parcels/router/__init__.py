from app.features.parcels.router import addresses, parcels, recipients, selling

ROUTERS = (parcels.router, recipients.router, addresses.router, selling.router)
