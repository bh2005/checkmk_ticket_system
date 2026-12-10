#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fix script for ticket database - Removes problematic UNIQUE constraint

Run this script as the OMD site user:
    su - SITENAME
    python3 $OMD_ROOT/local/lib/python3/cmk_addons/plugins/ticket_system/fix_database.py

Or from the plugin directory before installation:
    python3 fix_database.py /path/to/tickets.db
"""

import sqlite3
import sys
import os
from datetime import datetime
from pathlib import Path


def fix_database(db_path: str) -> bool:
    """
    Fix the database by removing the UNIQUE constraint

    The bug: UNIQUE(host_name, service_description, status) prevents
    having multiple closed tickets for the same host/service combination,
    which breaks the close functionality.
    """
    print(f"Fixing database: {db_path}")

    if not os.path.exists(db_path):
        print(f"ERROR: Database file not found: {db_path}")
        return False

    # Backup first
    backup_path = f"{db_path}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    print(f"Creating backup: {backup_path}")

    try:
        import shutil
        shutil.copy2(db_path, backup_path)
    except Exception as e:
        print(f"ERROR: Failed to create backup: {e}")
        return False

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # Check if table has the problematic constraint
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='tickets'")
        row = cursor.fetchone()

        if row is None:
            print("ERROR: tickets table not found")
            return False

        table_sql = row[0]
        if "UNIQUE(host_name, service_description, status)" not in table_sql:
            print("Database already fixed (no UNIQUE constraint found)")
            return True

        print("Found problematic UNIQUE constraint, fixing...")

        # Create new table without constraint
        cursor.execute("""
            CREATE TABLE tickets_new (
                ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT NOT NULL,
                priority TEXT NOT NULL,
                category TEXT NOT NULL,

                host_name TEXT NOT NULL,
                service_description TEXT,
                check_plugin TEXT,
                current_state TEXT NOT NULL,
                state_type TEXT DEFAULT 'HARD',
                attempt INTEGER DEFAULT 1,

                output TEXT,
                long_output TEXT,
                perfdata TEXT,

                contact_name TEXT,
                assigned_to TEXT,
                contact_groups TEXT,

                created_at TIMESTAMP NOT NULL,
                updated_at TIMESTAMP NOT NULL,
                resolved_at TIMESTAMP,
                closed_at TIMESTAMP,

                auto_close_on_ok INTEGER DEFAULT 1,
                notification_sent INTEGER DEFAULT 0,

                custom_fields TEXT,
                tags TEXT
            )
        """)

        # Copy data
        cursor.execute("INSERT INTO tickets_new SELECT * FROM tickets")
        rows_copied = cursor.rowcount
        print(f"Copied {rows_copied} tickets")

        # Replace table
        cursor.execute("DROP TABLE tickets")
        cursor.execute("ALTER TABLE tickets_new RENAME TO tickets")

        # Recreate indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_host ON tickets(host_name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_service ON tickets(host_name, service_description)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_priority ON tickets(priority)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_created ON tickets(created_at DESC)")

        # Update schema version
        cursor.execute("""
            INSERT OR REPLACE INTO schema_version (version, applied_at)
            VALUES (2, ?)
        """, (datetime.now(),))

        conn.commit()
        print("Database fixed successfully!")
        print(f"Backup saved at: {backup_path}")
        return True

    except Exception as e:
        print(f"ERROR: {e}")
        conn.rollback()
        return False

    finally:
        conn.close()


def main():
    # Determine database path
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
    else:
        # Try to find it in standard OMD location
        omd_root = os.environ.get('OMD_ROOT')
        if omd_root:
            db_path = os.path.join(omd_root, 'var', 'check_mk', 'ticket_system', 'tickets.db')
        else:
            print("Usage: python3 fix_database.py /path/to/tickets.db")
            print("   or: Run as OMD site user (OMD_ROOT will be detected)")
            sys.exit(1)

    success = fix_database(db_path)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
