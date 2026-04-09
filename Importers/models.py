from pydantic import BaseModel
from datetime import date
from typing import List, Optional

class Event(BaseModel):
    name: str  # "50 Free", "100 Breast"
    distance: int  # 50, 100, 200, etc.
    stroke: str  # "Free", "Back", "Breast", "Fly", "IM"
    course: str  # "SCY", "LCM"

class SwimTime(BaseModel):
    event: Event
    time_seconds: float  # 23.45
    formatted_time: str  # "23.45"
    meet_name: str
    meet_date: date
    age_at_meet: int
    placement: Optional[int] = None

class Swimmer(BaseModel):
    id: int
    name: str
    birth_date: date
    team: str
    gender: str  # Add this field ("M" or "F")
    times: List[SwimTime] = []

class TimeStandard(BaseModel):
    event: Event
    age_group: str  # "13-14", "15-16", "17-18", "Senior"
    standard_type: str  # "A", "AA", "AAA", "AGC", "Far Western", "Sectionals"
    time_seconds: float
    year: int  # 2024, 2025
    gender: str  # "Male", "Female"