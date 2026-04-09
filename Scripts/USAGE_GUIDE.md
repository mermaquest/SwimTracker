# PacSwim Auto-Import Usage Guide

## 🚀 Quick Start

1. **Setup (one-time)**:
   ```bash
   chmod +x setup_auto_import.sh
   bash setup_auto_import.sh
   ```

2. **Test it first**:
   ```bash
   python3 auto_import_pacswim.py dry-run 3
   ```

3. **Import recent meets**:
   ```bash
   python3 auto_import_pacswim.py check
   ```

## 📋 Commands

### Recent Meets
- `python3 auto_import_pacswim.py check` - Import new meets from last month
- `python3 auto_import_pacswim.py check 3` - Import new meets from last 3 months
- `python3 auto_import_pacswim.py dry-run 6` - See what would be imported (last 6 months)

### Historical Data
- `python3 auto_import_pacswim.py historical 2024 2024 dry-run` - See all 2024 meets
- `python3 auto_import_pacswim.py historical 2024` - Import all 2024+ meets
- `python3 auto_import_pacswim.py historical 2020 2023` - Import 2020-2023 meets
- `python3 auto_import_pacswim.py historical 2013` - Import ALL meets (2013-present)

### Continuous Monitoring
- `python3 auto_import_pacswim.py monitor` - Check every 6 hours
- `python3 auto_import_pacswim.py monitor 12` - Check every 12 hours

## 🎯 Usage Examples

### First Time Setup - Get All Historical Data
```bash
# See what's available (safe test)
python3 auto_import_pacswim.py historical 2020 dry-run

# Import last 4 years of meets
python3 auto_import_pacswim.py historical 2020

# Or import everything since 2013
python3 auto_import_pacswim.py historical 2013
```

### Regular Usage - Keep Up to Date
```bash
# Set up automatic checking every 6 hours
bash setup_auto_import.sh
# (Choose option 1 for cron job)

# Or check manually when you want
python3 auto_import_pacswim.py check
```

### Emergency - Catch Up After Downtime
```bash
# Check last 6 months for any missed meets
python3 auto_import_pacswim.py check 6
```

## 📊 What Gets Imported

The system automatically finds and imports:
- **All PacSwim meet results** from https://www.pacswim.org/swim-meet-results
- **Multiple years** (2013-present available)
- **All meet types**: Age Group, Senior, Invitational, etc.
- **All courses**: SCY, LCM, SCM
- **All zones**: Z1N, Z1S, Z2, Z3, Z4, PC

## 🔍 Duplicate Prevention

The system is smart about duplicates:
- ✅ Won't import the same meet twice
- ✅ Checks by meet name, date, and URL
- ✅ Safe to run multiple times
- ✅ Logs what was skipped vs imported

## 📝 Monitoring

- **Logs**: Check `pacswim_auto_import.log` for details
- **Status**: Use `auto_import_monitor.html` for web dashboard
- **Database**: Check swimmer count before/after imports

## ⚠️ Important Notes

1. **First run takes time**: Historical imports can take hours for multiple years
2. **Internet required**: Script downloads meet results from PacSwim
3. **Server friendly**: Built-in delays prevent overwhelming PacSwim
4. **Safe testing**: Always use `dry-run` first to see what would happen

## 🛠️ Troubleshooting

- **No meets found**: Check your internet connection and PacSwim website
- **Import fails**: Check that `import_pacswim.py` is in the same directory
- **Duplicates appearing**: The script should prevent this - check logs
- **Script won't run**: Make sure Python 3 and required packages are installed

## 📅 Recommended Workflow

1. **Initial setup**: Import last 2-3 years of historical data
2. **Set up cron job**: Automatic checking every 6-12 hours
3. **Monitor logs**: Check periodically to ensure everything's working
4. **Manual catch-up**: Run manual checks after any downtime

Example initial setup:
```bash
# Test what's available
python3 auto_import_pacswim.py historical 2022 dry-run

# Import last few years
python3 auto_import_pacswim.py historical 2022

# Set up automatic updates
bash setup_auto_import.sh
# Choose option 1 (cron job)
```

Now your database will automatically stay current with new PacSwim meets!
