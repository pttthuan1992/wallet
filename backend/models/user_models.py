from typing import Annotated

from pydantic import BaseModel, StringConstraints
from sqlalchemy import Column, String, text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


UserId = Annotated[
    str,
    StringConstraints(strip_whitespace=True, pattern=r"^\d{12}$"),
]

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=30,
        pattern=r"^[A-Za-z][A-Za-z0-9_]*$",
    ),
]


class User(Base):
    __tablename__ = 'users'
    id = Column(
        String(12),
        primary_key=True,
        index=True,
        server_default=text("nextval('user_id_seq')::text"),
    )
    name = Column(String, index=True)
    class Config:
        orm_mode = True

class UserInfo(BaseModel):
    id: UserId
    name: str

    class Config:
        orm_mode = True

class UserRequest(BaseModel):
    id: UserId
    name: Username

class CreateUserRequest(BaseModel):
    name: Username