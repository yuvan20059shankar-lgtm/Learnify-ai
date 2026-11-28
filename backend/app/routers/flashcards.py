"""
Learnify AI 2.0 - AI Flashcard Generator & Spaced Repetition Router
"""
from typing import List, Optional
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.academic import Subject
from app.models.ai_learning import FlashcardCollection, Flashcard
from app.schemas.ai_learning import (
    FlashcardGenerateRequest,
    FlashcardReviewRequest,
    FlashcardOut,
    FlashcardCollectionOut
)
from app.services.ai_service import generate_flashcards

router = APIRouter(prefix="/flashcards", tags=["AI Spaced Repetition Flashcards"])


@router.get("", response_model=List[FlashcardOut])
def get_user_flashcards(
    collection_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve flashcards with optional collection filter."""
    query = db.query(Flashcard).filter(Flashcard.user_id == current_user.id)
    if collection_id:
        query = query.filter(Flashcard.collection_id == collection_id)

    cards = query.order_by(Flashcard.box.asc(), Flashcard.created_at.desc()).all()

    if not cards and not collection_id:
        # Seed an initial collection and cards
        col = FlashcardCollection(
            user_id=current_user.id,
            title="Data Structures & Algorithms Core Deck",
            description="High-frequency active recall flashcards for algorithms and complexity analysis."
        )
        db.add(col)
        db.flush()

        raw_cards = generate_flashcards("Algorithms", "QuickSort & Graph Traversal", count=4)
        for rc in raw_cards:
            fc = Flashcard(
                collection_id=col.id,
                user_id=current_user.id,
                question=rc["question"],
                answer=rc["answer"],
                difficulty=rc.get("difficulty", "Medium"),
                box=1,
                repetitions=0
            )
            db.add(fc)
        db.commit()
        cards = db.query(Flashcard).filter(Flashcard.user_id == current_user.id).all()

    return cards


@router.get("/collections", response_model=List[FlashcardCollectionOut])
def get_user_collections(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List student flashcard decks and collections."""
    collections = (
        db.query(FlashcardCollection)
        .filter(FlashcardCollection.user_id == current_user.id)
        .order_by(FlashcardCollection.created_at.desc())
        .all()
    )
    return collections


@router.post("/generate", response_model=List[FlashcardOut], status_code=status.HTTP_201_CREATED)
def generate_flashcards_endpoint(
    data: FlashcardGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate and persist a set of active-recall flashcards."""
    # Find or create collection
    title = data.collection_title or f"{data.topic} Deck"
    col = (
        db.query(FlashcardCollection)
        .filter(FlashcardCollection.title == title, FlashcardCollection.user_id == current_user.id)
        .first()
    )
    if not col:
        col = FlashcardCollection(
            user_id=current_user.id,
            subject_id=data.subject_id,
            title=title,
            description=f"Active recall deck for {data.topic} in {data.subject}"
        )
        db.add(col)
        db.flush()

    raw_cards = generate_flashcards(data.subject, data.topic, count=data.count)
    persisted = []
    for rc in raw_cards:
        card = Flashcard(
            collection_id=col.id,
            user_id=current_user.id,
            question=rc["question"],
            answer=rc["answer"],
            difficulty=rc.get("difficulty", "Medium"),
            box=1,
            repetitions=0,
            next_review=datetime.now(timezone.utc) + timedelta(days=1)
        )
        db.add(card)
        persisted.append(card)

    db.commit()
    for c in persisted:
        db.refresh(c)

    return persisted


@router.patch("/{card_id}/review", response_model=FlashcardOut)
def review_flashcard(
    card_id: str,
    data: FlashcardReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Apply Leitner Spaced Repetition update based on student rating (1-5)."""
    card = (
        db.query(Flashcard)
        .filter(Flashcard.id == card_id, Flashcard.user_id == current_user.id)
        .first()
    )
    if not card:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flashcard not found or access denied.")

    card.repetitions = (card.repetitions or 0) + 1
    card.last_reviewed = datetime.now(timezone.utc)

    # Leitner Box progression
    if data.rating >= 3:
        card.box = min(5, card.box + 1)
        # Next review interval: 1 day, 3 days, 7 days, 14 days, 30 days
        interval_days = [1, 3, 7, 14, 30][card.box - 1]
        card.next_review = datetime.now(timezone.utc) + timedelta(days=interval_days)
    else:
        # Reset to Box 1 for difficult / missed cards
        card.box = 1
        card.next_review = datetime.now(timezone.utc) + timedelta(hours=12)

    # Award 10 XP on successful review
    if current_user.profile:
        current_user.profile.xp_points = (current_user.profile.xp_points or 0) + 10

    db.commit()
    db.refresh(card)
    return card


@router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_flashcard(
    card_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete flashcard."""
    card = (
        db.query(Flashcard)
        .filter(Flashcard.id == card_id, Flashcard.user_id == current_user.id)
        .first()
    )
    if not card:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flashcard not found or access denied.")

    db.delete(card)
    db.commit()
    return None
