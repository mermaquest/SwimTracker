# import_pacswim.py
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from database import SessionLocal, Team, Swimmer, Meet, Event, SwimTime
import re

def parse_time_to_seconds(time_str):
    """Convert time string to seconds"""
    time_str = time_str.strip()
    
    # Handle DQ, NS, SCR
    if time_str.upper() in ['DQ', 'NS', 'SCR', 'DNF', 'X', '']:
        return None
    
    # Remove any non-time characters except : and .
    time_str = re.sub(r'[^0-9:.]', '', time_str)
    
    if not time_str:
        return None
    
    if ':' in time_str:
        parts = time_str.split(':')
        try:
            minutes = int(parts[0])
            seconds = float(parts[1])
            return minutes * 60 + seconds
        except:
            return None
    else:
        try:
            return float(time_str)
        except:
            return None

def parse_pacswim_meet(url):
    """Scrape and import a PacSwim meet"""
    print(f"Fetching meet data from {url}...")
    
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Get all pre tags
    pre_tags = soup.find_all('pre')
    
    if not pre_tags:
        print("No results found")
        return
    
    full_text = '\n'.join([pre.text for pre in pre_tags])
    lines = full_text.split('\n')
    
    # Extract meet name and date from header
    meet_name = "Unknown Meet"
    meet_date = datetime.today().date()
    
    for line in lines[:10]:
        if 'Meet' in line or 'Championship' in line:
            meet_name = line.strip()
        date_match = re.search(r'(\d{1,2}/\d{1,2}/\d{4})', line)
        if date_match:
            try:
                meet_date = datetime.strptime(date_match.group(1), "%m/%d/%Y").date()
            except:
                pass
    
    print(f"Meet: {meet_name}")
    print(f"Date: {meet_date}\n")
    
    db = SessionLocal()
    
    try:
        # Create or get meet
        meet = db.query(Meet).filter(Meet.name == meet_name, Meet.meet_date == meet_date).first()
        if not meet:
            meet = Meet(name=meet_name, meet_date=meet_date)
            db.add(meet)
            db.commit()
            db.refresh(meet)
        
        # Parse events
        current_event = None
        current_gender = None
        current_course = 'SCY'  # Default
        
        for line in lines:
            line_stripped = line.strip()
            
            # Look for event headers (e.g., "Girls 50 Yard Freestyle")
            # Remove "Event X" prefix if present
            line_stripped = re.sub(r'^Event\s+\d+\s+', '', line_stripped, flags=re.IGNORECASE)

            # Then match the event
            event_match = re.match(r'(Girls|Boys|Women|Men)\s+.*?(\d+)\s+(Yard|Meter)\s+(.*)', line_stripped, re.IGNORECASE)
            
            if event_match:
                gender_text = event_match.group(1)
                distance = int(event_match.group(2))
                course_text = event_match.group(3)
                stroke_text = event_match.group(4).strip()
                
                current_gender = 'Female' if gender_text.lower() in ['girls', 'women'] else 'Male'
                current_course = 'SCY' if 'Yard' in course_text else 'LCM'
                
                # Map stroke names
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
                    print(f"\nProcessing: {distance} {stroke} ({current_course}) - {current_gender}")
                else:
                    print(f"\n⚠️  Event not found in database: {distance} {stroke} ({current_course})")
                
                continue
            
            # Parse result lines
            # Format: "  1 Scobie, Mckinley          16 TRIV-PC                24.00      24.08 SRII"
            # Parse result lines
            # Format 1: "  1 Scobie, Mckinley          16 TRIV-PC                24.00      24.08 SRII"
            # Format 2: "  1 Wang, Amy                 10 SCSC-PC                27.47      27.08 AGC"
            if current_event and current_gender:
                # Skip separator lines
                if '---' in line or '===' in line or line.strip() == '':
                    continue
                # Skip section headers
                if line.strip() in ['Finals', 'Preliminaries', 'Consolation', 'Timed Finals']:
                    continue
                
                # Skip division headers (A - Division, B - Division, etc.)
                if re.match(r'^[A-C]\s*-\s*Division', line.strip()):
                    continue
                
                # Skip split time lines
                if re.match(r'\s{10,}\d+\.\d+', line):
                    continue
                
                
                # Try multiple patterns to handle different formats
                result_match = None
                
                # Pattern 1: With points column (place name age team seed finals points)
                result_match = re.match(r'\s*(\d+|--)\s+([A-Za-z\-\',.\s]+?)\s+(\d+)\s+([A-Z0-9\-]+)\s+[\d:.NT\s]+\s+([\d:.]+)\s+[\d.]+', line)
                
                # Pattern 2: Without points, two time columns (place name age team time1 time2)
                if not result_match:
                    result_match = re.match(r'\s*(\d+)\s+([A-Za-z\-\',.\s]+?)\s+(\d+)\s+([A-Z0-9\-]+)\s+([\d:.]+)\s+([\d:.]+)', line)
                    if result_match:
                        # Use the last time column (finals)
                        place_str = result_match.group(1)
                        name = result_match.group(2).strip()
                        age = int(result_match.group(3))
                        team_code = result_match.group(4).strip()
                        time_str = result_match.group(6).strip()
                else:
                    # Pattern 1 matched
                    place_str = result_match.group(1)
                    name = result_match.group(2).strip()
                    age = int(result_match.group(3))
                    team_code = result_match.group(4).strip()
                    time_str = result_match.group(5).strip()
                 # Pattern 3: Single time column only (place name age team time)
                if not result_match:
                    result_match = re.match(r'\s*(\d+)\s+([A-Za-z\-\',.\s]+?)\s+(\d+)\s+([A-Z0-9\-]+)\s+([\d:.]+)', line)
                    if result_match:
                        place_str = result_match.group(1)
                        name = result_match.group(2).strip()
                        age = int(result_match.group(3))
                        team_code = result_match.group(4).strip()
                        time_str = result_match.group(5).strip()
                if not result_match:
                    continue
                
                # Remove qualifier prefixes
                time_str = re.sub(r'^[qJ]', '', time_str)
                time_str = re.sub(r'\s+[ABC]$', '', time_str)  # Remove A, B, C suffixes
                
                # Skip DQ times
                if 'DQ' in time_str.upper():
                    continue
                
                # Parse placement (-- means exhibition/no place)
                placement = int(place_str) if place_str.isdigit() else None
                
                # Parse time
                time_seconds = parse_time_to_seconds(time_str)
                if time_seconds is None:
                    continue
                
                # Create or get team
                team = db.query(Team).filter(Team.name == team_code).first()
                if not team:
                    team = Team(name=team_code)
                    db.add(team)
                    db.commit()
                    db.refresh(team)
                
                # Create or get swimmer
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
                
                # Check if time exists
                existing_time = db.query(SwimTime).filter(
                    SwimTime.swimmer_id == swimmer.id,
                    SwimTime.event_id == current_event.id,
                    SwimTime.meet_id == meet.id
                ).first()
                
                if existing_time:
                    if time_seconds < existing_time.time_seconds:
                        existing_time.time_seconds = time_seconds
                        existing_time.formatted_time = time_str
                        existing_time.placement = placement
                        db.commit()
                        print(f"  Updated: {name} ({team_code}): {time_str}")
                else:
                    swim_time = SwimTime(
                        swimmer_id=swimmer.id,
                        event_id=current_event.id,
                        meet_id=meet.id,
                        time_seconds=time_seconds,
                        formatted_time=time_str,
                        age_at_meet=age,
                        placement=placement
                    )
                    db.add(swim_time)
                    print(f"  {placement}. {name} ({team_code}): {time_str}")
                    db.commit()
        
        print("\n✅ Import completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Import failed: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python3 import_pacswim.py <meet_url>")
        sys.exit(1)
    
    url = sys.argv[1]
    parse_pacswim_meet(url)