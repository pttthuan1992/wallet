from pydantic import BaseModel
from sqlalchemy import Column, Identity, Integer, String, select, text
from sqlalchemy.orm import declarative_base
from sqlmodel import SQLModel

Base = declarative_base()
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
    name: str

class CreateUserRequest(BaseModel):
    name: str