from typing import Annotated

from pydantic import BaseModel, StringConstraints
from sqlalchemy import Column, Identity, Integer, String, select, text
from sqlalchemy.orm import declarative_base
from sqlmodel import SQLModel

Base = declarative_base()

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
    # id = Column(Integer,Identity(always=True), primary_key=True, index=True)
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    class Config:
        orm_mode = True

class UserInfo(BaseModel):
    id: int
    name: str

    class Config:
        orm_mode = True

class UserRequest(BaseModel):
    id: int
    name: Username

class CreateUserRequest(BaseModel):
    name: Username