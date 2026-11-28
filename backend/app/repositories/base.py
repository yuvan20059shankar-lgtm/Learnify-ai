"""
Generic SQLAlchemy Repository Layer with Pagination & Ownership Enforcement
"""
from typing import Any, Dict, Generic, List, Optional, Tuple, Type, TypeVar
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

ModelType = TypeVar("ModelType")


class BaseRepository(Generic[ModelType]):
    """Reusable repository providing safe, parameterized CRUD and pagination."""

    def __init__(self, model: Type[ModelType]):
        self.model = model

    def get(self, db: Session, record_id: str) -> Optional[ModelType]:
        return db.query(self.model).filter(self.model.id == record_id).first()

    def get_owned(self, db: Session, record_id: str, user_id: str) -> ModelType:
        obj = (
            db.query(self.model)
            .filter(self.model.id == record_id, self.model.user_id == user_id)
            .first()
        )
        if not obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{self.model.__name__} not found.",
            )
        return obj

    def list_paginated(
        self,
        db: Session,
        *,
        user_id: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
        order_by: Any = None,
    ) -> Tuple[List[ModelType], int]:
        query = db.query(self.model)
        if user_id is not None and hasattr(self.model, "user_id"):
            query = query.filter(self.model.user_id == user_id)
        total = query.count()
        if order_by is not None:
            query = query.order_by(order_by)
        items = query.offset(max(skip, 0)).limit(min(max(limit, 1), 100)).all()
        return items, total

    def create(self, db: Session, obj_in: Dict[str, Any]) -> ModelType:
        db_obj = self.model(**obj_in)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, db_obj: ModelType, updates: Dict[str, Any]) -> ModelType:
        for field, value in updates.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, db_obj: ModelType) -> None:
        db.delete(db_obj)
        db.commit()
