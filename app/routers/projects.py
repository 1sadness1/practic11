from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app import models, schemas
from app.database import get_db
from app.auth.dependencies import get_current_active_user, get_project_owner

router = APIRouter(prefix="/projects", tags=["projects"])

@router.get("/", response_model=List[schemas.ProjectResponse])
def get_projects(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    projects = db.query(
        models.Project,
        func.count(models.Task.id).label("task_count")
    ).outerjoin(
        models.Task, models.Task.project_id == models.Project.id
    ).filter(
        models.Project.owner_id == current_user.id
    ).group_by(
        models.Project.id
    ).order_by(
        models.Project.created_at.desc()
    ).all()
    
    result = []
    for project, task_count in projects:
        result.append(schemas.ProjectResponse(
            id=project.id,
            name=project.name,
            description=project.description,
            owner_id=project.owner_id,
            owner_username=current_user.username,
            created_at=project.created_at,
            updated_at=project.updated_at,
            task_count=task_count
        ))
    
    return result

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schemas.ProjectResponse)
def create_project(
    project_data: schemas.ProjectCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    new_project = models.Project(
        name=project_data.name,
        description=project_data.description,
        owner_id=current_user.id
    )
    
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    
    return schemas.ProjectResponse(
        id=new_project.id,
        name=new_project.name,
        description=new_project.description,
        owner_id=new_project.owner_id,
        owner_username=current_user.username,
        created_at=new_project.created_at,
        updated_at=new_project.updated_at,
        task_count=0
    )

@router.get("/{project_id}", response_model=schemas.ProjectDetailResponse)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    project = get_project_owner(project_id, db, current_user.id)
    
    tasks = db.query(models.Task).filter(
        models.Task.project_id == project_id
    ).order_by(
        models.Task.created_at.desc()
    ).all()
    
    tasks_data = []
    for task in tasks:
        assignee_username = task.assignee.username if task.assignee else None
        tasks_data.append(schemas.TaskResponse(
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
    
    return schemas.ProjectDetailResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        owner_id=project.owner_id,
        owner_username=current_user.username,
        created_at=project.created_at,
        updated_at=project.updated_at,
        tasks=tasks_data
    )