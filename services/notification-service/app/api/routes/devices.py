"""Device registration routes for FCM push notifications."""

from __future__ import annotations

from typing import Annotated

from app.api.deps import CurrentUser, get_fcm_client
from app.fcm_client import FCMClient
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/notifications/devices", tags=["devices"])


class DeviceRegisterRequest(BaseModel):
    token: str = Field(..., min_length=10, description="Token d'enregistrement FCM du terminal mobile")
    platform: str = Field(default="android", description="android ou ios")


class DeviceRegisterResponse(BaseModel):
    status: str
    user_id: str


@router.post(
    "",
    response_model=DeviceRegisterResponse,
    status_code=status.HTTP_200_OK,
    summary="Enregistrer le token FCM d'un terminal mobile",
)
async def register_device(
    data: DeviceRegisterRequest,
    current_user: CurrentUser,
    fcm: Annotated[FCMClient, Depends(get_fcm_client)],
) -> DeviceRegisterResponse:
    fcm.register_device(user_id=current_user.sub, token=data.token)
    return DeviceRegisterResponse(status="registered", user_id=current_user.sub)

