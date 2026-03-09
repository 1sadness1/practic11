from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app import models, schemas
from app.database import get_db
from app.auth.dependencies import get_current_active_user, get_project_owner

router = APIRouter(tags=["tasks"])

@router.get("/projects/{project_id}/tasks", response_model=List[schemas.TaskResponse])
def get_tasks(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    get_project_owner(project_id, db, current_user.id)
    
    tasks = db.query(models.Task).filter(
        models.Task.project_id == project_id
    ).order_by(
        models.Task.created_at.desc()
    ).all()
    
    result = []
    for task in tasks:
        assignee_username = task.assignee.username if task.assignee else None
        result.append(schemas.TaskResponse(
            id=task.id,
            title=task.title,
            description=task.description,
            status=task.status,
            project_id=task.project_id,
            assignee_id=task.assignee_id,
            assignee_username=assignee_username,
            created_at=task.created_at,
            updated_at=task.updated_at
        ))
    
    return result

@router.post("/projects/{project_id}/tasks", status_code=status.HTTP_201_CREATED, response_model=schemas.TaskResponse)
def create_task(
    project_id: int,
    task_data: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    get_project_owner(project_id, db, current_user.id)
    
    if task_data.assignee_id:
        assignee = db.query(models.User).filter(models.User.id == task_data.assignee_id).first()
        if not assignee:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assignee user not found"
            )
    
    new_task = models.Task(
        title=task_data.title,
        description=task_data.description,
        status="todo",
        project_id=project_id,
        assignee_id=task_data.assignee_id
    )
    
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    
    assignee_username = new_task.assignee.username if new_task.assignee else None
    return schemas.TaskResponse(
        id=new_task.id,
        title=new_task.title,
        description=new_task.description,
        status=new_task.status,
        project_id=new_task.project_id,
        assignee_id=new_task.assignee_id,
        assignee_username=assignee_username,
        created_at=new_task.created_at,
        updated_at=new_task.updated_at
    )

@router.patch("/tasks/{task_id}", response_model=schemas.TaskResponse)
def update_task(
    task_id: int,
    task_data: schemas.TaskUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    get_project_owner(task.project_id, db, current_user.id)
    
    if task_data.assignee_id is not None:
        if task_data.assignee_id is not None:
            assignee = db.query(models.User).filter(models.User.id == task_data.assignee_id).first()
            if not assignee:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Assignee user not found"
                )
    
    update_data = task_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)
    
    db.commit()
    db.refresh(task)
    
    assignee_username = task.assignee.username if task.assignee else None
    return schemas.TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        status=task.status,
        project_id=task.project_id,
        assignee_id=task.assignee_id,
        assignee_username=assignee_username,
        created_at=task.created_at,
        updated_at=task.updated_at
    )

@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    get_project_owner(task.project_id, db, current_user.id)
    
    db.delete(task)
    db.commit()
    
    return None