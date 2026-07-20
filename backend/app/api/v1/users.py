from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.schemas.user import UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(
    role: UserRole | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[User]:
    query = select(User).where(User.is_active.is_(True))
    if role is not None:
        query = query.where(User.role == role)
    return list(db.scalars(query.order_by(User.full_name)))
