from datetime import timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from . import auth, crud, models, schemas
from .database import SessionLocal, engine

models.Base.metadata.create_all(bind=engine)

app = FastAPI()


# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/token", response_model=schemas.Token)
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
):
    user = auth.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/users/invite", response_model=schemas.User)
def invite_user(
    user: schemas.UserCreate,
    db: Annotated[Session, Depends(get_db)],
    _current_user: Annotated[models.User, Depends(auth.get_current_active_user)],
):
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    return crud.create_user(db=db, user=user)


@app.delete("/users/{user_id}", response_model=schemas.User)
def delete_user(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[models.User, Depends(auth.get_current_active_user)],
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot delete yourself.")

    user_to_delete = crud.get_user(db, user_id=user_id)
    if not user_to_delete:
        raise HTTPException(status_code=404, detail="User not found")

    return crud.delete_user(db=db, user_id=user_id)


@app.get("/users/", response_model=list[schemas.User])
def read_users(
    db: Annotated[Session, Depends(get_db)], skip: int = 0, limit: int = 100
):
    users = crud.get_users(db, skip=skip, limit=limit)
    return users


@app.get("/users/me/", response_model=schemas.User)
async def read_users_me(
    current_user: Annotated[schemas.User, Depends(auth.get_current_active_user)]
):
    return current_user


@app.post("/items/", response_model=schemas.Item)
def create_item_for_current_user(
    item: schemas.ItemCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[models.User, Depends(auth.get_current_active_user)],
):
    return crud.create_user_item(
        db=db, item=item, user_id=getattr(current_user, "id")
    )


@app.get("/items/", response_model=list[schemas.Item])
def read_items(
    db: Annotated[Session, Depends(get_db)], skip: int = 0, limit: int = 100
):
    items = crud.get_items(db, skip=skip, limit=limit)
    return items
