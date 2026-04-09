# migrate_data.py
from database import engine, SessionLocal, Team, Event, Swimmer, Meet, SwimTime, StandardsType, TimeStandard, create_tables
from datetime import date
import pandas as pd
import os

def convert_time_to_seconds(time_str):
    """Convert time format MM:SS.ss to seconds"""
    # Convert to string and strip whitespace
    time_str = str(time_str).strip()
    
    # Handle TBA and empty values
    if time_str.upper() in ['TBA', 'N/A', 'NA', '']:
        return None
    
    # Remove any special characters like *, #, etc
    time_str = ''.join(c for c in time_str if c.isdigit() or c in [':', '.'])
    
    # Handle empty result after cleaning
    if not time_str:
        return None
    
    try:
        if ":" in time_str:
            parts = time_str.split(":")
            minutes = int(parts[0])
            seconds = float(parts[1])
            return minutes * 60 + seconds
        return float(time_str)
    except (ValueError, IndexError):
        return None

def seed_events(db):
    """Seed the events table with SCY and LCM events"""
    events_data = [
        # SCY Events
        {"name": "50 Free", "distance": 50, "stroke": "Free", "course": "SCY", "order": 1},
        {"name": "100 Free", "distance": 100, "stroke": "Free", "course": "SCY", "order": 2},
        {"name": "200 Free", "distance": 200, "stroke": "Free", "course": "SCY", "order": 3},
        {"name": "500 Free", "distance": 500, "stroke": "Free", "course": "SCY", "order": 4},
        {"name": "1000 Free", "distance": 1000, "stroke": "Free", "course": "SCY", "order": 5},
        {"name": "1650 Free", "distance": 1650, "stroke": "Free", "course": "SCY", "order": 6},
        {"name": "50 Back", "distance": 50, "stroke": "Back", "course": "SCY", "order": 7},
        {"name": "100 Back", "distance": 100, "stroke": "Back", "course": "SCY", "order": 8},
        {"name": "200 Back", "distance": 200, "stroke": "Back", "course": "SCY", "order": 9},
        {"name": "50 Breast", "distance": 50, "stroke": "Breast", "course": "SCY", "order": 10},
        {"name": "100 Breast", "distance": 100, "stroke": "Breast", "course": "SCY", "order": 11},
        {"name": "200 Breast", "distance": 200, "stroke": "Breast", "course": "SCY", "order": 12},
        {"name": "50 Fly", "distance": 50, "stroke": "Fly", "course": "SCY", "order": 13},
        {"name": "100 Fly", "distance": 100, "stroke": "Fly", "course": "SCY", "order": 14},
        {"name": "200 Fly", "distance": 200, "stroke": "Fly", "course": "SCY", "order": 15},
        {"name": "100 IM", "distance": 100, "stroke": "IM", "course": "SCY", "order": 16},
        {"name": "200 IM", "distance": 200, "stroke": "IM", "course": "SCY", "order": 17},
        {"name": "400 IM", "distance": 400, "stroke": "IM", "course": "SCY", "order": 18},
        # LCM Events
        {"name": "50 Free", "distance": 50, "stroke": "Free", "course": "LCM", "order": 1},
        {"name": "100 Free", "distance": 100, "stroke": "Free", "course": "LCM", "order": 2},
        {"name": "200 Free", "distance": 200, "stroke": "Free", "course": "LCM", "order": 3},
        {"name": "400 Free", "distance": 400, "stroke": "Free", "course": "LCM", "order": 4},
        {"name": "800 Free", "distance": 800, "stroke": "Free", "course": "LCM", "order": 5},
        {"name": "1500 Free", "distance": 1500, "stroke": "Free", "course": "LCM", "order": 6},
        {"name": "50 Back", "distance": 50, "stroke": "Back", "course": "LCM", "order": 7},
        {"name": "100 Back", "distance": 100, "stroke": "Back", "course": "LCM", "order": 8},
        {"name": "200 Back", "distance": 200, "stroke": "Back", "course": "LCM", "order": 9},
        {"name": "50 Breast", "distance": 50, "stroke": "Breast", "course": "LCM", "order": 10},
        {"name": "100 Breast", "distance": 100, "stroke": "Breast", "course": "LCM", "order": 11},
        {"name": "200 Breast", "distance": 200, "stroke": "Breast", "course": "LCM", "order": 12},
        {"name": "50 Fly", "distance": 50, "stroke": "Fly", "course": "LCM", "order": 13},
        {"name": "100 Fly", "distance": 100, "stroke": "Fly", "course": "LCM", "order": 14},
        {"name": "200 Fly", "distance": 200, "stroke": "Fly", "course": "LCM", "order": 15},
        {"name": "200 IM", "distance": 200, "stroke": "IM", "course": "LCM", "order": 16},
        {"name": "400 IM", "distance": 400, "stroke": "IM", "course": "LCM", "order": 17}
    ]
    
    for event_data in events_data:
        # Check if event already exists
        existing_event = db.query(Event).filter(
            Event.name == event_data["name"],
            Event.course == event_data["course"]
        ).first()
        
        if not existing_event:
            event = Event(
                name=event_data["name"],
                distance=event_data["distance"],
                stroke=event_data["stroke"],
                course=event_data["course"],
                event_order=event_data["order"]
            )
            db.add(event)
    
    db.commit()
    print("✅ Events seeded successfully")

def seed_standards_types(db):
    """Seed the standards types table"""
    standards_types = [
        {"name": "Motivational", "description": "USA Swimming Motivational Times"},
        {"name": "AGC", "description": "Age Group Championships"},
        {"name": "Far Western", "description": "Far Western Championships"},
        {"name": "Senior", "description": "Senior Championships"}
    ]
    
    for st_data in standards_types:
        # Check if standards type already exists
        existing_type = db.query(StandardsType).filter(StandardsType.name == st_data["name"]).first()
        
        if not existing_type:
            standards_type = StandardsType(
                name=st_data["name"],
                description=st_data["description"]
            )
            db.add(standards_type)
    
    db.commit()
    print("✅ Standards types seeded successfully")

def migrate_time_standards(db):
    """Migrate time standards from CSV to database"""
    csv_path = "motivational_times.csv"
    if not os.path.exists(csv_path):
        print(f"⚠️  Time standards CSV not found at {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    
    # Get standards types
    motivational_type = db.query(StandardsType).filter(StandardsType.name == "Motivational").first()
    agc_type = db.query(StandardsType).filter(StandardsType.name == "AGC").first()
    far_western_type = db.query(StandardsType).filter(StandardsType.name == "Far Western").first()
    senior_type = db.query(StandardsType).filter(StandardsType.name == "Senior").first()
    
    # Map standard names to types
    standards_mapping = {
        "AAAA": motivational_type.id, "AAA": motivational_type.id, "AA": motivational_type.id,
        "A": motivational_type.id, "BB": motivational_type.id, "B": motivational_type.id,
        "AGC": agc_type.id,
        "Far Westerns": far_western_type.id, "Far Westerns Bonus": far_western_type.id,
        "Olympic trials (2024 LCM)": senior_type.id, "Senior Open": senior_type.id, "Senior 2": senior_type.id,
        "Western Zone Senior Meet": senior_type.id, "Sectionals": senior_type.id, "Futures": senior_type.id,
        "Winter Juniors": senior_type.id, "Summer Juniors": senior_type.id, "U.S. Open": senior_type.id,
        "Nationals": senior_type.id
    }
    
    # Convert stroke names
    stroke_map = {"FR": "Free", "BK": "Back", "BR": "Breast", "FL": "Fly", "IM": "IM"}
    
    count = 0
    for _, row in df.iterrows():
        # Skip rows with missing required data
        if pd.isna(row['Gender']) or pd.isna(row['Event']) or pd.isna(row['Age_group']) or pd.isna(row['Standard']):
            continue
        
        # Parse event name
        event_parts = str(row['Event']).split(' ')
        if len(event_parts) < 2:
            continue
            
        distance = int(event_parts[0])
        csv_stroke = event_parts[1]
        stroke = stroke_map.get(csv_stroke, csv_stroke)
        
        # Find matching event
        event = db.query(Event).filter(
            Event.distance == distance,
            Event.stroke == stroke,
            Event.course == row['Course']
        ).first()
        
        if not event:
            continue
        
        # Get standards type ID
        standards_type_id = standards_mapping.get(row['Standard'])
        if not standards_type_id:
            continue
        
        # Check if this time standard already exists
        existing_standard = db.query(TimeStandard).filter(
            TimeStandard.standards_type_id == standards_type_id,
            TimeStandard.event_id == event.id,
            TimeStandard.gender == str(row['Gender']),
            TimeStandard.age_group == str(row['Age_group']),
            TimeStandard.standard_name == str(row['Standard'])
        ).first()
        
        if existing_standard:
            continue  # Skip if already exists
        
        # Convert time - handle NaN for formatted_time too
        formatted_time = str(row['Time']) if not pd.isna(row['Time']) else 'TBA'
        time_seconds = convert_time_to_seconds(row['Time'])
        is_tba = time_seconds is None
        
        time_standard = TimeStandard(
            standards_type_id=standards_type_id,
            event_id=event.id,
            gender=str(row['Gender']),
            age_group=str(row['Age_group']),
            standard_name=str(row['Standard']),
            time_seconds=time_seconds,
            formatted_time=formatted_time,
            is_tba=1 if is_tba else 0
        )
        db.add(time_standard)
        count += 1
    
    db.commit()
    print(f"✅ Time standards migrated successfully ({count} records)")

def migrate_sample_data(db):
    """Load sample swimmers and times from sample_data.py"""
    try:
        from sample_data import load_sample_data_to_db
        load_sample_data_to_db(db)
    except ImportError:
        print("⚠️  sample_data.py not found - skipping sample data migration")
    except Exception as e:
        print(f"⚠️  Error loading sample data: {e}")

def run_migration():
    """Run the complete migration"""
    print("\n🏊 Starting database migration...\n")
    
    # Create tables
    create_tables()
    print("✅ Tables created\n")
    
    # Get database session
    db = SessionLocal()
    
    try:
        # Seed initial data
        seed_events(db)
        seed_standards_types(db)
        
        # Migrate time standards
        migrate_time_standards(db)
        
        # Migrate sample data
        migrate_sample_data(db)
        
        print("\n🎉 Migration completed successfully!\n")
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}\n")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    run_migration()