import asyncio

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.auth.security import decode_access_token
from app.tools.system_tools import get_status


router = APIRouter()


@router.websocket("/ws/status")
async def websocket_status(websocket: WebSocket) -> None:
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401)
        return
    try:
        decode_access_token(token)
    except jwt.PyJWTError:
        await websocket.close(code=4401)
        return
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(get_status())
            await asyncio.sleep(3)
    except WebSocketDisconnect:
        return

