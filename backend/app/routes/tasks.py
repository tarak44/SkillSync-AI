import asyncio

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.core.database import get_db, SessionLocal
from app.core.dependencies import get_current_user, get_task_service
from app.models.processing_task import ProcessingTask
from app.models.user import User
from app.schemas.task import ProcessingTaskResponse
from app.services.tasks import TaskService


router = APIRouter(tags=["Tasks"])


@router.get("/tasks/{task_id}", response_model=ProcessingTaskResponse)
def get_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
) -> ProcessingTaskResponse:
    task = task_service.get_task(db, current_user.organization_id, task_id)
    return ProcessingTaskResponse.model_validate(task)


@router.websocket("/ws/tasks/{task_id}")
async def task_updates(websocket: WebSocket, task_id: str):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401)
        return

    await websocket.accept()
    db = SessionLocal()
    try:
        payload = decode_access_token(token)
        user = db.scalar(
            select(User).where(
                User.id == payload["sub"],
                User.organization_id == payload["org"],
            )
        )
        if user is None:
            await websocket.send_json({"detail": "Unauthorized"})
            await websocket.close(code=4401)
            return

        while True:
            task = db.scalar(
                select(ProcessingTask).where(
                    ProcessingTask.id == task_id,
                    ProcessingTask.organization_id == user.organization_id,
                )
            )
            if task is None:
                await websocket.send_json({"detail": "Task not found"})
                break
            await websocket.send_json(ProcessingTaskResponse.model_validate(task).model_dump(mode="json"))
            if task.status in {"completed", "failed"}:
                break
            await asyncio.sleep(1)
            db.expire_all()
    except WebSocketDisconnect:
        return
    finally:
        db.close()
