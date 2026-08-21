from fastapi import APIRouter

from app.api.v1 import admin, auth, bot, buildings, elevators, files, health, tickets, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router, prefix="/api/v1")
api_router.include_router(users.router, prefix="/api/v1")
api_router.include_router(tickets.router, prefix="/api/v1")
api_router.include_router(buildings.router, prefix="/api/v1")
api_router.include_router(elevators.router, prefix="/api/v1")
api_router.include_router(admin.router, prefix="/api/v1")
api_router.include_router(bot.router, prefix="/api/v1")
api_router.include_router(files.router, prefix="/api/v1")
