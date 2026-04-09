import sqlite3, shutil, os
from collections import defaultdict

DB = 'swim_tracker.db'
BACKUP = 'swim_tracker_before_merge.db'

def normalize_name(name):
    name = name.strip()
    if ',' in name:
        parts = name.split(',', 1)
        last = parts[0].strip().lower()
        first = parts[1].strip().split()[0].lower() if parts[1].strip() else ''
    else:
        words = name.strip().split()
        last = words[-1].lower() if words else ''
        first = words[0].lower() if len(words) > 1 else ''
    return (last, first)

def run():
    if not os.path.exists(DB):
        print(f"ERROR: {DB} not found. Run this script from your backend folder.")
        return

    # Backup first
    shutil.copy2(DB, BACKUP)
    print(f"✅ Backup created: {BACKUP}")

    conn = sqlite3.connect(DB)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA synchronous=OFF')
    c = conn.cursor()

    # Add team_history column if not exists
    try:
        c.execute('ALTER TABLE swimmers ADD COLUMN team_history TEXT DEFAULT ""')
        conn.commit()
        print("✅ Added team_history column")
    except:
        print("ℹ️  team_history column already exists")

    # Precompute avg birth year per swimmer
    print("Computing birth years...")
    c.execute('''SELECT st.swimmer_id,
        AVG(CAST(SUBSTR(m.meet_date,1,4) AS INTEGER) - st.age_at_meet)
        FROM swim_times st JOIN meets m ON st.meet_id=m.id
        GROUP BY st.swimmer_id''')
    birth_year_map = dict(c.fetchall())

    # Precompute time counts
    c.execute('SELECT swimmer_id, COUNT(*) FROM swim_times GROUP BY swimmer_id')
    counts = dict(c.fetchall())

    # Load all swimmers with team names
    c.execute('''SELECT s.id, s.name, s.gender, COALESCE(t.name,"") as team_name
        FROM swimmers s LEFT JOIN teams t ON s.team_id = t.id''')
    groups = defaultdict(list)
    for sid, name, gender, team_name in c.fetchall():
        k = normalize_name(name) + (gender or '',)
        groups[k].append({'id': sid, 'team': team_name})

    print("Building merge plan...")
    id_map = {}           # old_id -> canonical_id
    team_additions = {}   # canonical_id -> set of team names

    for key, group in groups.items():
        if len(group) < 2:
            continue
        sorted_g = sorted(group, key=lambda s: counts.get(s['id'], 0), reverse=True)
        canonical = sorted_g[0]
        cid = canonical['id']
        by1 = birth_year_map.get(cid)

        for s in sorted_g[1:]:
            sid = s['id']
            by2 = birth_year_map.get(sid)
            if by1 is None or by2 is None or abs(by1 - (by2 or by1)) <= 2:
                id_map[sid] = cid
                if s['team']:
                    team_additions.setdefault(cid, set()).add(s['team'])

    print(f"Merging {len(id_map)} duplicate records across {len(team_additions)} swimmer groups...")

    # Update team_history on canonical swimmers
    for cid, teams in team_additions.items():
        c.execute('SELECT COALESCE(t.name,""), COALESCE(s.team_history,"") FROM swimmers s LEFT JOIN teams t ON s.team_id=t.id WHERE s.id=?', (cid,))
        row = c.fetchone()
        if row:
            existing = set(filter(None, row[1].split('|')))
            if row[0]: existing.add(row[0])
            existing.update(teams)
            c.execute('UPDATE swimmers SET team_history=? WHERE id=?', ('|'.join(sorted(existing)), cid))

    # Reassign swim_times via temp table
    c.execute('CREATE TEMP TABLE merge_map (old_id INTEGER PRIMARY KEY, new_id INTEGER)')
    c.executemany('INSERT INTO merge_map VALUES (?,?)', id_map.items())

    c.execute('''UPDATE swim_times
        SET swimmer_id=(SELECT new_id FROM merge_map WHERE old_id=swimmer_id)
        WHERE swimmer_id IN (SELECT old_id FROM merge_map)''')
    print(f"✅ Reassigned {c.rowcount} swim_times")

    c.execute('DELETE FROM swimmers WHERE id IN (SELECT old_id FROM merge_map)')
    print(f"✅ Deleted {c.rowcount} duplicate swimmer records")

    conn.commit()

    c.execute('SELECT COUNT(*) FROM swimmers')
    print(f"✅ Swimmers remaining: {c.fetchone()[0]}")
    c.execute('SELECT COUNT(*) FROM time_standards')
    print(f"✅ Time standards intact: {c.fetchone()[0]}")
    c.execute('SELECT COUNT(*) FROM swim_times')
    print(f"✅ Swim times intact: {c.fetchone()[0]}")

    conn.close()
    print("\n🎉 Done! Your DB has been updated. Restart uvicorn to apply changes.")

if __name__ == '__main__':
    run()
