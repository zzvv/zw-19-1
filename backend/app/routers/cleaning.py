from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import CleaningTask, User, Room
from app.schemas.schemas import CleaningTaskOut, CleaningTaskCreate, CleaningTaskAssign, CleaningTaskUpdate, CleanerOut
from app.routers.auth import get_current_user, require_role

router = APIRouter()

@router.get("", response_model=List[CleaningTaskOut])
def list_cleaning_tasks(
    status: Optional[str] = None,
    room_id: Optional[int] = None,
    cleaner_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    q = db.query(CleaningTask)
    if status: q = q.filter(CleaningTask.status == status)
    if room_id: q = q.filter(CleaningTask.room_id == room_id)
    if cleaner_id: q = q.filter(CleaningTask.cleaner_id == cleaner_id)
    return q.order_by(CleaningTask.created_at.desc()).all()

@router.get("/cleaners", response_model=List[CleanerOut])
def list_cleaners(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return db.query(User).filter(User.role == 'housekeeper', User.is_active == True).all()

@router.post("", response_model=CleaningTaskOut)
def create_cleaning_task(
    data: CleaningTaskCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin", "manager", "receptionist"))
):
    room = db.query(Room).filter(Room.id == data.room_id).first()
    if not room:
        raise HTTPException(status_code=400, detail="房间不存在")
    existing = db.query(CleaningTask).filter(
        CleaningTask.room_id == data.room_id,
        CleaningTask.status.in_(['pending', 'cleaning', 'completed'])
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该房间已有未完成的清洁任务")
    task = CleaningTask(**data.dict())
    if data.cleaner_id:
        cleaner = db.query(User).filter(User.id == data.cleaner_id, User.role == 'housekeeper').first()
        if not cleaner:
            raise HTTPException(status_code=400, detail="保洁员不存在")
    room.status = 'cleaning'
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

@router.post("/{tid}/assign", response_model=CleaningTaskOut)
def assign_cleaner(
    tid: int,
    data: CleaningTaskAssign,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin", "manager", "receptionist"))
):
    task = db.query(CleaningTask).filter(CleaningTask.id == tid).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status not in ['pending', 'completed']:
        raise HTTPException(status_code=400, detail="当前状态不能指派保洁员")
    cleaner = db.query(User).filter(User.id == data.cleaner_id, User.role == 'housekeeper').first()
    if not cleaner:
        raise HTTPException(status_code=400, detail="保洁员不存在")
    task.cleaner_id = data.cleaner_id
    db.commit()
    db.refresh(task)
    return task

@router.post("/{tid}/start", response_model=CleaningTaskOut)
def start_cleaning(
    tid: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin", "manager", "housekeeper"))
):
    task = db.query(CleaningTask).filter(CleaningTask.id == tid).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status != 'pending':
        raise HTTPException(status_code=400, detail="当前状态不能开始打扫")
    if not task.cleaner_id:
        raise HTTPException(status_code=400, detail="请先指派保洁员")
    if current_user.role == 'housekeeper' and current_user.id != task.cleaner_id:
        raise HTTPException(status_code=403, detail="只能开始分配给自己的任务")
    task.status = 'cleaning'
    task.start_time = datetime.now()
    db.commit()
    db.refresh(task)
    return task

@router.post("/{tid}/complete", response_model=CleaningTaskOut)
def complete_cleaning(
    tid: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin", "manager", "housekeeper"))
):
    task = db.query(CleaningTask).filter(CleaningTask.id == tid).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status != 'cleaning':
        raise HTTPException(status_code=400, detail="当前状态不能完成打扫")
    if current_user.role == 'housekeeper' and current_user.id != task.cleaner_id:
        raise HTTPException(status_code=403, detail="只能完成分配给自己的任务")
    task.status = 'completed'
    task.end_time = datetime.now()
    db.commit()
    db.refresh(task)
    return task

@router.post("/{tid}/pass", response_model=CleaningTaskOut)
def pass_inspection(
    tid: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin", "manager"))
):
    task = db.query(CleaningTask).filter(CleaningTask.id == tid).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status != 'completed':
        raise HTTPException(status_code=400, detail="当前状态不能进行查房")
    task.status = 'inspected'
    task.inspect_time = datetime.now()
    task.inspector_id = current_user.id
    if task.room:
        task.room.status = 'available'
    db.commit()
    db.refresh(task)
    return task

@router.post("/{tid}/fail", response_model=CleaningTaskOut)
def fail_inspection(
    tid: int,
    data: CleaningTaskUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin", "manager"))
):
    task = db.query(CleaningTask).filter(CleaningTask.id == tid).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status != 'completed':
        raise HTTPException(status_code=400, detail="当前状态不能进行查房")
    task.status = 'pending'
    task.inspect_time = datetime.now()
    task.inspector_id = current_user.id
    task.remark = data.remark or task.remark
    db.commit()
    db.refresh(task)
    return task

@router.put("/{tid}", response_model=CleaningTaskOut)
def update_cleaning_task(
    tid: int,
    data: CleaningTaskUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin", "manager"))
):
    task = db.query(CleaningTask).filter(CleaningTask.id == tid).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    task.remark = data.remark or task.remark
    db.commit()
    db.refresh(task)
    return task

@router.delete("/{tid}")
def delete_cleaning_task(
    tid: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin", "manager"))
):
    task = db.query(CleaningTask).filter(CleaningTask.id == tid).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status in ['pending', 'cleaning', 'completed']:
        other_active = db.query(CleaningTask).filter(
            CleaningTask.room_id == task.room_id,
            CleaningTask.id != tid,
            CleaningTask.status.in_(['pending', 'cleaning', 'completed'])
        ).first()
        if not other_active and task.room and task.room.status == 'cleaning':
            raise HTTPException(
                status_code=400,
                detail="该房间无其他活动清洁任务，删除后房间将无法正常流转。请先完成查房（通过/不通过）或指派新的清洁任务后再删除"
            )
    db.delete(task)
    db.commit()
    return {"message": "任务已删除"}
