#!/usr/bin/env python3
# simple_auto_import.py - Simplified PacSwim meet importer

import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime, timedelta
import subprocess
import time
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pacswim_import.log'),
        logging.StreamHandler()
    ]
)

def get_pacswim_meet_links(year=None, months_back=3):
    """Scrape PacSwim results page for meet result links"""
    base_url = "https://www.pacswim.org"
    
    if year is None:
        year = datetime.now().year
    
    results_url = f"{base_url}/swim-meet-results?year={year}"
    
    try:
        logging.info(f"Fetching meets from {results_url}")
        response = requests.get(results_url)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        meet_links = []
        
        # Find all tables with meet results
        tables = soup.find_all('table')
        
        for table in tables:
            rows = table.find_all('tr')[1:]  # Skip header row
            
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 5:  # Date, Classes/Courses, Meet/Host, Location, Results
                    date_cell = cells[0].get_text(strip=True)
                    meet_cell = cells[2].get_text(strip=True)
                    results_cell = cells[4]
                    
                    # Find HTML results link
                    html_link = results_cell.find('a', string=re.compile(r'Results|HTML'))
                    
                    if html_link and html_link.get('href'):
                        href = html_link['href']
                        full_url = f"{base_url}{href}" if href.startswith('/') else href
                        
                        # Parse date from the date cell (e.g., "Feb. 14 - Feb. 16")
                        date_match = re.search(r'(\w+)\.\s*(\d+)', date_cell)
                        meet_date = None
                        
                        if date_match:
                            month_str = date_match.group(1)
                            day = int(date_match.group(2))
                            
                            # Convert month abbreviation to number
                            month_map = {
                                'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
                                'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
                            }
                            month = month_map.get(month_str, 1)
                            
                            try:
                                meet_date = datetime(year, month, day)
                            except ValueError:
                                meet_date = datetime(year, month, min(day, 28))
                        
                        # Check if meet is within our time window
                        if months_back > 0:
                            cutoff_date = datetime.now() - timedelta(days=months_back * 30)
                            if meet_date and meet_date < cutoff_date:
                                continue
                        
                        meet_links.append({
                            'url': full_url,
                            'title': meet_cell,
                            'date': meet_date.strftime('%Y-%m-%d') if meet_date else None,
                            'year': year,
                            'raw_date': date_cell
                        })
        
        logging.info(f"Found {len(meet_links)} meet links for {year}")
        return meet_links
        
    except Exception as e:
        logging.error(f"Error scraping PacSwim website for year {year}: {e}")
        return []

def import_meet(meet_url, meet_title, meet_date):
    """Import a single meet using the PacSwim importer"""
    try:
        logging.info(f"Importing meet: {meet_title}")
        logging.info(f"Date: {meet_date}")
        logging.info(f"URL: {meet_url}")
        
        # Run the import script
        result = subprocess.run([
            'python3', './import_pacswim.py', meet_url  
        ], capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            logging.info(f"✅ Successfully imported: {meet_title}")
            return True
        else:
            logging.error(f"❌ Failed to import {meet_title}")
            logging.error(f"Error output: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        logging.error(f"⏱️ Timeout importing {meet_title}")
        return False
    except Exception as e:
        logging.error(f"❌ Error importing {meet_title}: {e}")
        return False

def simple_import(months_back=1, dry_run=False):
    """Simple import without complex database checking"""
    logging.info(f"🏊 Starting simple import (last {months_back} months)")
    
    # Get recent meet links for current year
    current_year = datetime.now().year
    meet_links = get_pacswim_meet_links(current_year, months_back)
    
    logging.info(f"Found {len(meet_links)} recent meets")
    
    if dry_run:
        logging.info("🧪 DRY RUN MODE - Not actually importing")
        for meet in meet_links:
            logging.info(f"Would import: {meet['title']} ({meet['date']}) - {meet['url']}")
        return {'potential_meets': len(meet_links)}
    
    # Import meets
    successful_imports = 0
    failed_imports = 0
    
    for meet in meet_links:
        success = import_meet(meet['url'], meet['title'], meet['date'])
        if success:
            successful_imports += 1
        else:
            failed_imports += 1
        
        # Delay between imports
        time.sleep(3)
    
    logging.info(f"🎉 Import complete!")
    logging.info(f"✅ Successful imports: {successful_imports}")
    logging.info(f"❌ Failed imports: {failed_imports}")
    
    return {
        'successful': successful_imports,
        'failed': failed_imports
    }

def historical_import(start_year, end_year=None, dry_run=False):
    """Import historical meets"""
    if end_year is None:
        end_year = datetime.now().year
    
    logging.info(f"🏊 Historical import for years {start_year}-{end_year}")
    
    all_meets = []
    
    for year in range(end_year, start_year - 1, -1):
        year_meets = get_pacswim_meet_links(year, months_back=0)  # Get all meets for the year
        all_meets.extend(year_meets)
        time.sleep(1)  # Be nice to the server
    
    logging.info(f"Found {len(all_meets)} total meets")
    
    if dry_run:
        logging.info("🧪 DRY RUN MODE - Not actually importing")
        for meet in all_meets[:10]:  # Show first 10
            logging.info(f"Would import: {meet['title']} ({meet['date']}) - {meet['url']}")
        if len(all_meets) > 10:
            logging.info(f"... and {len(all_meets) - 10} more meets")
        return {'total_meets': len(all_meets)}
    
    # Import all meets
    successful_imports = 0
    failed_imports = 0
    
    for i, meet in enumerate(all_meets, 1):
        logging.info(f"📥 [{i}/{len(all_meets)}] Importing: {meet['title']}")
        success = import_meet(meet['url'], meet['title'], meet['date'])
        if success:
            successful_imports += 1
        else:
            failed_imports += 1
        
        time.sleep(2)
    
    logging.info(f"🎉 Historical import complete!")
    logging.info(f"✅ Successful: {successful_imports}")
    logging.info(f"❌ Failed: {failed_imports}")
    
    return {'successful': successful_imports, 'failed': failed_imports}

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "check":
            months = int(sys.argv[2]) if len(sys.argv) > 2 else 1
            simple_import(months_back=months)
            
        elif command == "dry-run":
            months = int(sys.argv[2]) if len(sys.argv) > 2 else 1
            simple_import(months_back=months, dry_run=True)
            
        elif command == "historical":
            start_year = int(sys.argv[2]) if len(sys.argv) > 2 else 2020
            end_year = int(sys.argv[3]) if len(sys.argv) > 3 else None
            dry_run = len(sys.argv) > 4 and sys.argv[4].lower() == 'dry-run'
            historical_import(start_year, end_year, dry_run)
            
        else:
            print("Usage:")
            print("  python3 simple_auto_import.py check [months]")
            print("  python3 simple_auto_import.py dry-run [months]")
            print("  python3 simple_auto_import.py historical [start] [end] [dry-run]")
            print("")
            print("Examples:")
            print("  python3 simple_auto_import.py dry-run 3")
            print("  python3 simple_auto_import.py check 1")
            print("  python3 simple_auto_import.py historical 2024 2024 dry-run")
    else:
        simple_import(months_back=1)