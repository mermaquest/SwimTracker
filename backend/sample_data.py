# sample_data.py
from datetime import date

# Sample swimmers data - easy to edit!
SAMPLE_SWIMMERS = [
    {
        "id": 1,
        "name": "John Doe",
        "birth_date": date(2008, 5, 15),
        "team": "Swimmyswims",
        "gender": "Male",
        "times": [
            {	
                "event": "50 Free",
                "course": "SCY",
                "formatted_time": "23.45",
                "meet": "Winter Championships",
                "meet_date": date(2025, 7, 15),
                "placement": 2
            },	
            {
                "event": "100 Free",
                "course": "SCY",
                "formatted_time": "51.20",
                "meet": "Winter Championships",
                "meet_date": date(2025, 7, 15),
                "placement": 1
            },
        ]
    }
]

def load_sample_data_to_db(db):
    """Load sample data into the database"""
    from database import Team, Swimmer, Meet, Event, SwimTime
    
    for swimmer_data in SAMPLE_SWIMMERS:
        # Check if swimmer already exists
        existing = db.query(Swimmer).filter(Swimmer.id == swimmer_data["id"]).first()
        if existing:
            continue
        
        # Create or get team
        team = db.query(Team).filter(Team.name == swimmer_data["team"]).first()
        if not team:
            team = Team(name=swimmer_data["team"])
            db.add(team)
            db.commit()
            db.refresh(team)
        
        # Create swimmer
        swimmer = Swimmer(
            id=swimmer_data["id"],
            name=swimmer_data["name"],
            birth_date=swimmer_data["birth_date"],
            team_id=team.id,
            gender=swimmer_data["gender"]
        )
        db.add(swimmer)
        db.commit()
        db.refresh(swimmer)
        
        # Add times
        for time_data in swimmer_data["times"]:
            # Create or get meet
            meet = db.query(Meet).filter(
                Meet.name == time_data["meet"],
                Meet.meet_date == time_data["meet_date"]
            ).first()
            if not meet:
                meet = Meet(name=time_data["meet"], meet_date=time_data["meet_date"])
                db.add(meet)
                db.commit()
                db.refresh(meet)
            
            # Get event
            event = db.query(Event).filter(
                Event.name == time_data["event"],
                Event.course == time_data["course"]
            ).first()
            
            if event:
                # Calculate time_seconds from formatted_time
                formatted_time = time_data["formatted_time"]
                if ":" in formatted_time:
                    parts = formatted_time.split(":")
                    minutes = int(parts[0])
                    seconds = float(parts[1])
                    time_seconds = minutes * 60 + seconds
                else:
                    time_seconds = float(formatted_time)
                
                # Calculate age at meet
                meet_date = time_data["meet_date"]
                birth_date = swimmer_data["birth_date"]
                age_at_meet = meet_date.year - birth_date.year
                if (meet_date.month, meet_date.day) < (birth_date.month, birth_date.day):
                    age_at_meet -= 1
                
                swim_time = SwimTime(
                    swimmer_id=swimmer.id,
                    event_id=event.id,
                    meet_id=meet.id,
                    time_seconds=time_seconds,
                    formatted_time=formatted_time,
                    age_at_meet=age_at_meet,
                    placement=time_data.get("placement")
                )
                db.add(swim_time)
        
        db.commit()
    
    print(f"✅ Loaded {len(SAMPLE_SWIMMERS)} sample swimmers")