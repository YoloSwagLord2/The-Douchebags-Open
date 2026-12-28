import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_admin
from app.core.config import get_settings
from app.db.session import get_db
from app.models.entities import (
    Course,
    Hole,
    Round,
    Score,
    ScoreRevision,
    User,
)
from app.models.enums import (
    UserRole,
)
from app.schemas.api import (
    CourseCreate,
    CourseResponse,
    CourseUpdate,
    HoleInput,
)
from app.services.media import store_hole_image

router = APIRouter()


@router.get("/courses", response_model=list[CourseResponse])
def list_courses(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    courses = db.scalars(select(Course).options(joinedload(Course.holes)).order_by(Course.name.asc())).unique().all()
    return courses


@router.post("/courses", response_model=CourseResponse)
def create_course(payload: CourseCreate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    course = Course(**payload.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.patch("/courses/{course_id}", response_model=CourseResponse)
def update_course(course_id: uuid.UUID, payload: CourseUpdate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    course = db.scalar(select(Course).options(joinedload(Course.holes)).where(Course.id == course_id))
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(course, field, value)
    db.commit()
    db.refresh(course)
    return course


@router.delete("/courses/{course_id}")
def delete_course(course_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    course = db.scalar(select(Course).where(Course.id == course_id))
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    used_by_round = db.scalar(select(Round.id).where(Round.course_id == course_id).limit(1))
    if used_by_round:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Course is used by one or more rounds and cannot be deleted",
        )
    db.delete(course)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Course cannot be deleted") from exc
    return {"status": "ok"}


@router.put("/courses/{course_id}/holes", response_model=CourseResponse)
def replace_holes(
    course_id: uuid.UUID,
    holes: list[HoleInput],
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    course = db.scalar(select(Course).options(joinedload(Course.holes)).where(Course.id == course_id))
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    existing_by_number = {hole.hole_number: hole for hole in course.holes}
    requested_numbers = {hole_payload.hole_number for hole_payload in holes}
    removed_holes = [hole for hole in course.holes if hole.hole_number not in requested_numbers]
    removed_hole_ids = [hole.id for hole in removed_holes]
    if removed_hole_ids:
        has_scores = db.scalar(select(Score.id).where(Score.hole_id.in_(removed_hole_ids)).limit(1))
        has_revisions = db.scalar(select(ScoreRevision.id).where(ScoreRevision.hole_id.in_(removed_hole_ids)).limit(1))
        if has_scores or has_revisions:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Course has scores on removed holes; create a new course instead",
            )

    # Temporarily offset stroke_index on existing holes to avoid unique constraint
    # conflicts when swapping values across multiple UPDATE statements.
    for hole in course.holes:
        hole.stroke_index = 10000 + hole.hole_number
    db.flush()

    for hole_payload in holes:
        existing_hole = existing_by_number.get(hole_payload.hole_number)
        if existing_hole:
            for field, value in hole_payload.model_dump().items():
                setattr(existing_hole, field, value)
        else:
            course.holes.append(Hole(**hole_payload.model_dump()))

    for removed_hole in removed_holes:
        db.delete(removed_hole)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Course holes could not be updated") from exc
    db.refresh(course)
    return course


def _course_with_holes_or_404(db: Session, course_id: uuid.UUID) -> Course:
    course = db.scalar(select(Course).options(joinedload(Course.holes)).where(Course.id == course_id))
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    return course


@router.post("/holes/{hole_id}/image", response_model=CourseResponse)
async def upload_hole_image(
    hole_id: uuid.UUID,
    file: UploadFile = File(...),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> CourseResponse:
    hole = db.scalar(select(Hole).where(Hole.id == hole_id))
    if not hole:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hole not found")
    hole.image_path = await store_hole_image(hole.id, file)
    db.commit()
    return _course_with_holes_or_404(db, hole.course_id)


@router.patch("/holes/{hole_id}/pin")
def update_hole_pin(
    hole_id: uuid.UUID,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if current_user.role != UserRole.ADMIN and not current_user.may_edit_pins:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Pin editing not allowed")
    hole = db.scalar(select(Hole).where(Hole.id == hole_id))
    if not hole:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hole not found")
    hole.pin_lat = payload.get("pin_lat")
    hole.pin_lng = payload.get("pin_lng")
    db.commit()
    return {"status": "ok", "pin_lat": hole.pin_lat, "pin_lng": hole.pin_lng}


@router.delete("/holes/{hole_id}/image", response_model=CourseResponse)
def delete_hole_image(hole_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)) -> CourseResponse:
    hole = db.scalar(select(Hole).where(Hole.id == hole_id))
    if not hole:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hole not found")
    if hole.image_path:
        media_path = get_settings().media_root / hole.image_path
        if media_path.exists():
            try:
                media_path.unlink()
            except OSError:
                pass
    hole.image_path = None
    db.commit()
    return _course_with_holes_or_404(db, hole.course_id)
