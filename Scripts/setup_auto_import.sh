#!/bin/bash
# setup_auto_import.sh - Easy setup script for automatic PacSwim importing

echo "🏊 Setting up automatic PacSwim meet importing..."

# Get the current directory (should be swim-website root)
PROJECT_DIR=$(pwd)
SCRIPT_PATH="$PROJECT_DIR/Importers/auto_import_pacswim.py"

echo "Project directory: $PROJECT_DIR"
echo "Script path: $SCRIPT_PATH"

# Check if the auto_import_pacswim.py script exists
if [ ! -f "$SCRIPT_PATH" ]; then
    echo "❌ Error: auto_import_pacswim.py not found in Importers folder"
    echo "Please make sure auto_import_pacswim.py is in: $PROJECT_DIR/Importers/"
    exit 1
fi

# Make the Python script executable
chmod +x "$SCRIPT_PATH"

echo "Choose your automation method:"
echo "1) Cron job (runs every 6 hours)"
echo "2) Manual running only"
read -p "Enter choice (1 or 2): " choice

if [ "$choice" == "1" ]; then
    # Set up cron job - cd into Importers directory to run
    CRON_JOB="0 */6 * * * cd $PROJECT_DIR/Importers && /usr/bin/python3 auto_import_pacswim.py check 1 >> ../pacswim_import.log 2>&1"
    
    # Check if cron job already exists
    if crontab -l 2>/dev/null | grep -q "auto_import_pacswim.py"; then
        echo "⚠️  Cron job already exists. Removing old one..."
        crontab -l 2>/dev/null | grep -v "auto_import_pacswim.py" | crontab -
    fi
    
    # Add new cron job
    (crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -
    
    echo "✅ Cron job installed! Will check for new meets every 6 hours."
    echo "📝 Logs will be written to: $PROJECT_DIR/pacswim_import.log"
    echo ""
    echo "To view logs: tail -f $PROJECT_DIR/pacswim_import.log"
    echo "To remove cron job: crontab -e (then delete the line with auto_import_pacswim.py)"
    
elif [ "$choice" == "2" ]; then
    echo "✅ Setup complete! Run manually with:"
    echo ""
    echo "Recent meets:"
    echo "  cd Importers && python3 auto_import_pacswim.py check           # Check last month"
    echo "  cd Importers && python3 auto_import_pacswim.py dry-run 3       # Test mode (last 3 months)"
    echo ""
    echo "Historical imports:"
    echo "  cd Importers && python3 auto_import_pacswim.py historical 2024 2025 dry-run  # See all meets 2024-2025"
    echo "  cd Importers && python3 auto_import_pacswim.py historical 2020               # Import all 2020+ meets"
    echo "  cd Importers && python3 auto_import_pacswim.py historical 2023 2023          # Import just 2023 meets"
    echo ""
    echo "Continuous monitoring:"
    echo "  cd Importers && python3 auto_import_pacswim.py monitor 6       # Check every 6 hours"
    
else
    echo "❌ Invalid choice. Exiting."
    exit 1
fi

echo ""
echo "🎯 Test the importer now:"
echo "cd Importers && python3 auto_import_pacswim.py dry-run 3"
echo ""
echo "This will show you what meets would be imported from the last 3 months."
echo ""
echo "📁 File locations:"
echo "  Auto-import script: Importers/auto_import_pacswim.py"
echo "  Import logs: pacswim_import.log (in project root)"
echo "  Database: backend/swim_tracker.db"
