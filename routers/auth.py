from app.security import create_access_token, hash_password, verify_password
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from schemas.user import UserCreate, UserRead
from services.rate_limit import rate_limit
from sqlmodel import Session, select
from app.database import get_session
from app.settings import settings
from schemas.auth import Token
from models.user import User

auth_router = APIRouter(prefix="/auth",tags=["Auth"])

@auth_router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("register", limit=10, window=60))])
def register(payload: UserCreate, session: Session = Depends(get_session)):

    if not settings.allow_registration:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Registration is closed")
    
    email = payload.email.strip().lower()

    existing = session.exec(select(User).where(User.email == email)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@auth_router.post("/login", response_model=Token, dependencies=[Depends(rate_limit("login", limit=10, window=60))])
def login(form_data: OAuth2PasswordRequestForm = Depends(),session: Session = Depends(get_session),):
    
    email = form_data.username.strip().lower()

    user = session.exec(select(User).where(User.email == email)).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    access_token = create_access_token(user.id)
    return {"access_token": access_token, "token_type": "bearer"}