from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    users = relationship("User", back_populates="role")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    login = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    fio = Column(String(150), nullable=False)
    phone = Column(String(30), nullable=False)
    email = Column(String(100), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    role = relationship("Role", back_populates="users")
    requests = relationship("Request", back_populates="user")

class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    requests = relationship("Request", back_populates="course")

class Status(Base):
    __tablename__ = "statuses"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    requests = relationship("Request", back_populates="status")

class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True)
    method = Column(String(100), nullable=False)
    requests = relationship("Request", back_populates="payment")

class Review(Base):
    __tablename__ = "reviews"
    id = Column(Integer, primary_key=True)
    comment = Column(Text, nullable=True)
    stars = Column(Integer, default=5)

class Request(Base):
    __tablename__ = "requests"
    id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    status_id = Column(Integer, ForeignKey("statuses.id"), default=1)
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=False)
    data_nach = Column(String(20), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    review_id = Column(Integer, ForeignKey("reviews.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="requests")
    course = relationship("Course", back_populates="requests")
    status = relationship("Status", back_populates="requests")
    payment = relationship("Payment", back_populates="requests")
    review = relationship("Review")
