# database.py
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, ForeignKey, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# Database setup
DATABASE_URL = "sqlite:///./swim_tracker.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class Team(Base):
    __tablename__ = "teams"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    swimmers = relationship("Swimmer", back_populates="team")

class Event(Base):
    __tablename__ = "events"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    distance = Column(Integer, nullable=False)
    stroke = Column(String, nullable=False)
    course = Column(String, nullable=False)
    event_order = Column(Integer)
    
    # Relationships
    swim_times = relationship("SwimTime", back_populates="event")
    time_standards = relationship("TimeStandard", back_populates="event")

class Swimmer(Base):
    __tablename__ = "swimmers"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    birth_date = Column(Date, nullable=False)
    team_id = Column(Integer, ForeignKey("teams.id"))
    gender = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    team = relationship("Team", back_populates="swimmers")
    swim_times = relationship("SwimTime", back_populates="swimmer", cascade="all, delete-orphan")

class Meet(Base):
    __tablename__ = "meets"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    meet_date = Column(Date, nullable=False)
    location = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    swim_times = relationship("SwimTime", back_populates="meet")

class SwimTime(Base):
    __tablename__ = "swim_times"
    
    id = Column(Integer, primary_key=True, index=True)
    swimmer_id = Column(Integer, ForeignKey("swimmers.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    meet_id = Column(Integer, ForeignKey("meets.id"), nullable=False)
    time_seconds = Column(Float, nullable=False)
    formatted_time = Column(String, nullable=False)
    age_at_meet = Column(Integer, nullable=False)
    placement = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    swimmer = relationship("Swimmer", back_populates="swim_times")
    event = relationship("Event", back_populates="swim_times")
    meet = relationship("Meet", back_populates="swim_times")

class StandardsType(Base):
    __tablename__ = "standards_types"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text)
    
    # Relationships
    time_standards = relationship("TimeStandard", back_populates="standards_type")

class TimeStandard(Base):
    __tablename__ = "time_standards"
    
    id = Column(Integer, primary_key=True, index=True)
    standards_type_id = Column(Integer, ForeignKey("standards_types.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    gender = Column(String, nullable=False)
    age_group = Column(String, nullable=False)
    standard_name = Column(String, nullable=False)
    time_seconds = Column(Float)
    formatted_time = Column(String, nullable=False)
    is_tba = Column(Integer, default=0)
    
    # Relationships
    standards_type = relationship("StandardsType", back_populates="time_standards")
    event = relationship("Event", back_populates="time_standards")

# Create tables
def create_tables():
    Base.metadata.create_all(bind=engine)

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
