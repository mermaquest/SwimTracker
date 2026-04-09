# import_table_meet.py
from bs4 import BeautifulSoup
from datetime import datetime
from database import SessionLocal, Team, Swimmer, Meet, Event, SwimTime
import re
import sys

def parse_time_to_seconds(time_str):
    """Convert time format MM:SS.ss to seconds"""
    time_str = str(time_str).strip()
    
    if time_str.upper() in ['DQ', 'NS', 'SCR', 'DNF', 'X', '', 'BUTTON 1', 'BUTTON 2', 'BUTTON 3']:
        return None
    
    time_str = re.sub(r'[^0-9:.]', '', time_str)
    
    if not time_str:
        return None
    
    try:
        if ':' in time_str:
            parts = time_str.split(':')
            minutes = int(parts[0])
            seconds = float(parts[1])
            return minutes * 60 + seconds
        return float(time_str)
    except:
        return None

def parse_table_meet(filepath):
    """Parse a table-based HTML meet file"""
    print(f"Reading file: {filepath}...")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    soup = BeautifulSoup(content, 'html.parser')
    
    # Get meet info
    text = soup.get_text()
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    meet_name = "PSL Meet"
    meet_date = datetime.today().date()
    
    for line in lines[:20]:
        if 'psl' in line.lower() or 'meet' in line.lower():
            meet_name = line
            break
    
    print(f"Meet: {meet_name}")
    print(f"Date: {meet_date}\n")
    
    db = SessionLocal()
    
    try:
        # Create meet
        meet = db.query(Meet).filter(Meet.name == meet_name, Meet.meet_date == meet_date).first()
        if not meet:
            meet = Meet(name=meet_name, meet_date=meet_date)
            db.add(meet)
            db.commit()
            db.refresh(meet)
        
        # Find all tables
        tables = soup.find_all('table')
        print(f"Found {len(tables)} tables\n")
        
        current_event = None
        current_gender = None
        current_course = 'SCY'
        
        # Look for event headers in text before tables
        for i, line in enumerate(lines):
            # Look for event pattern
            event_match = re.match(r'Event\s+\d+\s+(Girls|Boys|Women|Men|Mixed)\s+.*?(\d+)\s+(Yard|Meter)\s+(.*)', line, re.IGNORECASE)
            
            if event_match:
                gender_text = event_match.group(1)
                distance = int(event_match.group(2))
                stroke_text = event_match.group(4)
                
                if gender_text.lower() == 'mixed':
                    # Skip mixed events for now
                    current_event = None
                    continue
                
                current_gender = 'Female' if gender_text.lower() in ['girls', 'women'] else 'Male'
                
                # Map strokes
                stroke_map = {
                    'Freestyle': 'Free',
                    'Backstroke': 'Back',
                    'Breaststroke': 'Breast',
                    'Butterfly': 'Fly',
                    'Individual Medley': 'IM',
                    'IM': 'IM'
                }
                
                stroke = None
                for key, value in stroke_map.items():
                    if key.lower() in stroke_text.lower():
                        stroke = value
                        break
                
                if not stroke:
                    continue
                
                # Find event in database
                current_event = db.query(Event).filter(
                    Event.distance == distance,
                    Event.stroke == stroke,
                    Event.course == current_course
                ).first()
                
                if current_event:
                    print(f"Processing: {distance} {stroke} ({current_course}) - {current_gender}")
                    
                    # Find the next table after this event header
                    # Look through tables for swimmer data
                    for table in tables[i:i+5]:  # Check next few tables
                        rows = table.find_all('tr')
                        
                        for row in rows:
                            cells = row.find_all('td')
                            if len(cells) < 4:
                                continue
                            
                            # Extract text from cells
                            cell_texts = [cell.get_text().strip() for cell in cells]
                            
                            # Try to parse: place/name, age, team, times...
                            first_cell = cell_texts[0]
                            
                            # Check if first cell has place and name (e.g., "1 Chan, Zoe")
                            name_match = re.match(r'(\d+)\s+([A-Za-z\-\',.\s]+)', first_cell)
                            
                            if name_match and len(cell_texts) >= 4:
                                place = int(name_match.group(1))
                                name = name_match.group(2).strip()
                                
                                # Second cell should be age
                                try:
                                    age = int(cell_texts[1])
                                except:
                                    continue
                                
                                # Third cell should be team
                                team_code = cell_texts[2].strip()
                                
                                # Remaining cells are times - take the best one
                                times = []
                                for cell_text in cell_texts[3:]:
                                    time_sec = parse_time_to_seconds(cell_text)
                                    if time_sec:
                                        times.append((time_sec, cell_text))
                                
                                if not times:
                                    continue
                                
                                # Use best (fastest) time
                                best_time = min(times, key=lambda x: x[0])
                                time_seconds = best_time[0]
                                time_str = best_time[1]
                                
                                # Create/get team
                                team = db.query(Team).filter(Team.name == team_code).first()
                                if not team:
                                    team = Team(name=team_code)
                                    db.add(team)
                                    db.commit()
                                    db.refresh(team)
                                
                                # Create/get swimmer
                                swimmer = db.query(Swimmer).filter(
                                    Swimmer.name == name,
                                    Swimmer.team_id == team.id
                                ).first()
                                
                                if not swimmer:
                                    birth_year = meet_date.year - age
                                    birth_date = datetime(birth_year, 6, 15).date()
                                    
                                    swimmer = Swimmer(
                                        name=name,
                                        birth_date=birth_date,
                                        team_id=team.id,
                                        gender=current_gender
                                    )
                                    db.add(swimmer)
                                    db.commit()
                                    db.refresh(swimmer)
                                
                                # Check existing
                                existing = db.query(SwimTime).filter(
                                    SwimTime.swimmer_id == swimmer.id,
                                    SwimTime.event_id == current_event.id,
                                    SwimTime.meet_id == meet.id
                                ).first()
                                
                                if not existing:
                                    swim_time = SwimTime(
                                        swimmer_id=swimmer.id,
                                        event_id=current_event.id,
                                        meet_id=meet.id,
                                        time_seconds=time_seconds,
                                        formatted_time=time_str,
                                        age_at_meet=age,
                                        placement=place
                                    )
                                    db.add(swim_time)
                                    print(f"  {place}. {name} ({team_code}): {time_str}")
                                    db.commit()
        
        print("\n✅ Import completed!")
        
    except Exception as e:
        print(f"\n❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 import_table_meet.py <filepath>")
        sys.exit(1)
    
    parse_table_meet(sys.argv[1])
