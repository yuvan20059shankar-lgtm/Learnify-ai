"""
Learnify AI 2.0 - AI Mind Map Generator Router
"""
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.ai_learning import MindMap
from app.schemas.ai_learning import (
    MindMapGenerateRequest,
    MindMapOut
)
from app.services.ai_service import generate_mind_map

router = APIRouter(prefix="/mindmaps", tags=["AI Mind Map Generator"])


def _format_mindmap(mm: MindMap) -> dict:
    nodes = {}
    if mm.nodes_json:
        try:
            nodes = json.loads(mm.nodes_json)
        except Exception:
            nodes = {}
    return {
        "id": mm.id,
        "user_id": mm.user_id,
        "subject_id": mm.subject_id,
        "title": mm.title,
        "central_concept": mm.central_concept,
        "nodes": nodes,
        "created_at": mm.created_at
    }


@router.get("", response_model=List[MindMapOut])
def get_user_mindmaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all saved hierarchical mind maps."""
    mindmaps = (
        db.query(MindMap)
        .filter(MindMap.user_id == current_user.id)
        .order_by(MindMap.created_at.desc())
        .all()
    )

    if not mindmaps:
        # Seed an initial mind map
        init_nodes = generate_mind_map("Computer Networks", "OSI 7-Layer Reference Model & TCP/IP")
        mm = MindMap(
            user_id=current_user.id,
            title="OSI Model & Protocol Stack Architecture",
            central_concept="OSI Reference Model",
            nodes_json=json.dumps(init_nodes)
        )
        db.add(mm)
        db.commit()
        db.refresh(mm)
        mindmaps = [mm]

    return [_format_mindmap(mm) for mm in mindmaps]


@router.post("/generate", response_model=MindMapOut, status_code=status.HTTP_201_CREATED)
def generate_mindmap_endpoint(
    data: MindMapGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate and persist a hierarchical concept mind map."""
    nodes = generate_mind_map(data.subject, data.topic)
    mm = MindMap(
        user_id=current_user.id,
        subject_id=data.subject_id,
        title=f"{data.topic} Mind Map",
        central_concept=data.topic,
        nodes_json=json.dumps(nodes)
    )
    db.add(mm)
    db.commit()
    db.refresh(mm)
    return _format_mindmap(mm)


@router.delete("/{mindmap_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mindmap(
    mindmap_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a mind map."""
    mm = (
        db.query(MindMap)
        .filter(MindMap.id == mindmap_id, MindMap.user_id == current_user.id)
        .first()
    )
    if not mm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mind map not found or access denied.")

    db.delete(mm)
    db.commit()
    return None
