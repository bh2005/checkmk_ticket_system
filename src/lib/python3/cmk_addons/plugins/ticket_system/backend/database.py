#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Database layer for CheckMK Ticket System using SQLite"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
import logging

from cmk_addons.plugins.ticket_system.backend.models import (
    Ticket,
    TicketStatus,
    TicketPriority,
    TicketCategory,
)

logger = logging.getLogger("cmk.ticket_system.database")


class TicketDatabase:
    """SQLite database manager for tickets"""

    # Database schema version - Incremented to 2 to fix UNIQUE constraint bug
    SCHEMA_VERSION = 2

    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize the ticket database

        Args:
            db_path: Path to SQLite database file. If None, uses default location.
        """
        if db_path is None:
            # Default to CheckMK local var directory
            try:
                import cmk.utils.paths as paths
                db_path = Path(paths.var_dir) / "ticket_system" / "tickets.db"
            except ImportError:
                # Fallback for testing
                db_path = Path("/tmp/cmk_tickets.db")

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize database
        self._init_database()

    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()

    def _init_database(self) -> None:
        """Initialize database schema"""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Create main tickets table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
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

            # Create history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ticket_history (
                    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_id INTEGER NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    user TEXT NOT NULL,
                    action TEXT NOT NULL,
                    old_value TEXT,
                    new_value TEXT,
                    comment TEXT,
                    FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id) ON DELETE CASCADE
                )
            """)

            # Create indexes for better performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tickets_host
                ON tickets(host_name)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tickets_service
                ON tickets(host_name, service_description)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tickets_status
                ON tickets(status)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tickets_priority
                ON tickets(priority)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tickets_created
                ON tickets(created_at DESC)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_history_ticket
                ON ticket_history(ticket_id)
            """)

            # Schema version table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS schema_version (
                    version INTEGER PRIMARY KEY,
                    applied_at TIMESTAMP NOT NULL
                )
            """)

            # Check and set schema version
            cursor.execute("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1")
            row = cursor.fetchone()
            current_version = row[0] if row else 0

            if current_version < self.SCHEMA_VERSION:
                self._migrate_database(conn, current_version)
                cursor.execute(
                    "INSERT INTO schema_version (version, applied_at) VALUES (?, ?)",
                    (self.SCHEMA_VERSION, datetime.now())
                )

            logger.info(f"Database initialized at {self.db_path}")

    def _migrate_database(self, conn, from_version: int) -> None:
        """
        Migrate database from older versions

        Version 2: Remove UNIQUE constraint on (host_name, service_description, status)
                   that was preventing multiple closed tickets for the same service
        """
        cursor = conn.cursor()

        if from_version < 2:
            logger.info("Migrating database to version 2 (removing UNIQUE constraint)...")

            # SQLite doesn't support DROP CONSTRAINT, so we need to recreate the table
            # 1. Create new table without the constraint
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tickets_new (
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

            # 2. Copy data from old table
            cursor.execute("""
                INSERT INTO tickets_new
                SELECT * FROM tickets
            """)

            # 3. Drop old table
            cursor.execute("DROP TABLE tickets")

            # 4. Rename new table
            cursor.execute("ALTER TABLE tickets_new RENAME TO tickets")

            # 5. Recreate indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_host ON tickets(host_name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_service ON tickets(host_name, service_description)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_priority ON tickets(priority)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_created ON tickets(created_at DESC)")

            logger.info("Migration to version 2 completed successfully")

    def create_ticket(self, ticket: Ticket) -> int:
        """
        Create a new ticket

        Args:
            ticket: Ticket object to create

        Returns:
            ticket_id: ID of created ticket
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO tickets (
                    title, description, status, priority, category,
                    host_name, service_description, check_plugin,
                    current_state, state_type, attempt,
                    output, long_output, perfdata,
                    contact_name, assigned_to, contact_groups,
                    created_at, updated_at, resolved_at, closed_at,
                    auto_close_on_ok, notification_sent,
                    custom_fields, tags
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ticket.title,
                ticket.description,
                ticket.status.value,
                ticket.priority.value,
                ticket.category.value,
                ticket.host_name,
                ticket.service_description,
                ticket.check_plugin,
                ticket.current_state,
                ticket.state_type,
                ticket.attempt,
                ticket.output,
                ticket.long_output,
                ticket.perfdata,
                ticket.contact_name,
                ticket.assigned_to,
                json.dumps(ticket.contact_groups),
                ticket.created_at,
                ticket.updated_at,
                ticket.resolved_at,
                ticket.closed_at,
                1 if ticket.auto_close_on_ok else 0,
                1 if ticket.notification_sent else 0,
                json.dumps(ticket.custom_fields),
                json.dumps(ticket.tags),
            ))

            ticket_id = cursor.lastrowid

            # Insert history entries
            for entry in ticket.history:
                cursor.execute("""
                    INSERT INTO ticket_history (
                        ticket_id, timestamp, user, action, old_value, new_value, comment
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticket_id,
                    entry.timestamp,
                    entry.user,
                    entry.action,
                    entry.old_value,
                    entry.new_value,
                    entry.comment
                ))

            logger.info(f"Created ticket #{ticket_id}: {ticket.title}")
            return ticket_id

    def get_ticket(self, ticket_id: int) -> Optional[Ticket]:
        """Get ticket by ID"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,))
            row = cursor.fetchone()

            if row is None:
                return None

            ticket = self._row_to_ticket(dict(row))

            # Load history
            cursor.execute("""
                SELECT * FROM ticket_history
                WHERE ticket_id = ?
                ORDER BY timestamp ASC
            """, (ticket_id,))

            ticket.history = []
            for history_row in cursor.fetchall():
                from cmk_addons.plugins.ticket_system.backend.models import TicketHistoryEntry
                history_dict = dict(history_row)
                ticket.history.append(TicketHistoryEntry(
                    timestamp=datetime.fromisoformat(history_dict["timestamp"]),
                    user=history_dict["user"],
                    action=history_dict["action"],
                    old_value=history_dict.get("old_value"),
                    new_value=history_dict.get("new_value"),
                    comment=history_dict.get("comment")
                ))

            return ticket

    def update_ticket(self, ticket: Ticket) -> bool:
        """Update an existing ticket"""
        if ticket.ticket_id is None:
            raise ValueError("Cannot update ticket without ticket_id")

        with self._get_connection() as conn:
            cursor = conn.cursor()

            ticket.updated_at = datetime.now()

            cursor.execute("""
                UPDATE tickets SET
                    title = ?, description = ?, status = ?, priority = ?, category = ?,
                    host_name = ?, service_description = ?, check_plugin = ?,
                    current_state = ?, state_type = ?, attempt = ?,
                    output = ?, long_output = ?, perfdata = ?,
                    contact_name = ?, assigned_to = ?, contact_groups = ?,
                    updated_at = ?, resolved_at = ?, closed_at = ?,
                    auto_close_on_ok = ?, notification_sent = ?,
                    custom_fields = ?, tags = ?
                WHERE ticket_id = ?
            """, (
                ticket.title, ticket.description,
                ticket.status.value, ticket.priority.value, ticket.category.value,
                ticket.host_name, ticket.service_description, ticket.check_plugin,
                ticket.current_state, ticket.state_type, ticket.attempt,
                ticket.output, ticket.long_output, ticket.perfdata,
                ticket.contact_name, ticket.assigned_to, json.dumps(ticket.contact_groups),
                ticket.updated_at, ticket.resolved_at, ticket.closed_at,
                1 if ticket.auto_close_on_ok else 0,
                1 if ticket.notification_sent else 0,
                json.dumps(ticket.custom_fields), json.dumps(ticket.tags),
                ticket.ticket_id
            ))

            # Add new history entries
            for entry in ticket.history:
                # Check if entry already exists
                cursor.execute("""
                    SELECT COUNT(*) FROM ticket_history
                    WHERE ticket_id = ? AND timestamp = ? AND action = ?
                """, (ticket.ticket_id, entry.timestamp, entry.action))

                if cursor.fetchone()[0] == 0:
                    cursor.execute("""
                        INSERT INTO ticket_history (
                            ticket_id, timestamp, user, action, old_value, new_value, comment
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        ticket.ticket_id, entry.timestamp, entry.user, entry.action,
                        entry.old_value, entry.new_value, entry.comment
                    ))

            logger.info(f"Updated ticket #{ticket.ticket_id}")
            return True

    def delete_ticket(self, ticket_id: int) -> bool:
        """Delete a ticket (and its history via CASCADE)"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tickets WHERE ticket_id = ?", (ticket_id,))
            deleted = cursor.rowcount > 0
            if deleted:
                logger.info(f"Deleted ticket #{ticket_id}")
            return deleted

    def find_tickets(
        self,
        host_name: Optional[str] = None,
        service_description: Optional[str] = None,
        status: Optional[TicketStatus] = None,
        priority: Optional[TicketPriority] = None,
        category: Optional[TicketCategory] = None,
        limit: int = 100,
        offset: int = 0,
        order_by: str = "created_at DESC"
    ) -> List[Ticket]:
        """Find tickets matching criteria"""
        query = "SELECT * FROM tickets WHERE 1=1"
        params: List[Any] = []

        if host_name:
            query += " AND host_name = ?"
            params.append(host_name)

        if service_description:
            query += " AND service_description = ?"
            params.append(service_description)

        if status:
            query += " AND status = ?"
            params.append(status.value)

        if priority:
            query += " AND priority = ?"
            params.append(priority.value)

        if category:
            query += " AND category = ?"
            params.append(category.value)

        query += f" ORDER BY {order_by} LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [self._row_to_ticket(dict(row)) for row in cursor.fetchall()]

    def get_open_ticket_for_service(
        self, host_name: str, service_description: Optional[str] = None
    ) -> Optional[Ticket]:
        """Find open ticket for a specific host/service"""
        tickets = self.find_tickets(
            host_name=host_name,
            service_description=service_description,
            status=TicketStatus.OPEN,
            limit=1
        )
        return tickets[0] if tickets else None

    def get_statistics(self) -> Dict[str, Any]:
        """Get ticket statistics"""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            stats = {}

            # Total tickets
            cursor.execute("SELECT COUNT(*) FROM tickets")
            stats["total"] = cursor.fetchone()[0]

            # By status
            cursor.execute("SELECT status, COUNT(*) FROM tickets GROUP BY status")
            stats["by_status"] = {row[0]: row[1] for row in cursor.fetchall()}

            # By priority
            cursor.execute("SELECT priority, COUNT(*) FROM tickets GROUP BY priority")
            stats["by_priority"] = {row[0]: row[1] for row in cursor.fetchall()}

            # By category
            cursor.execute("SELECT category, COUNT(*) FROM tickets GROUP BY category")
            stats["by_category"] = {row[0]: row[1] for row in cursor.fetchall()}

            # Open tickets
            cursor.execute("SELECT COUNT(*) FROM tickets WHERE status = 'open'")
            stats["open"] = cursor.fetchone()[0]

            # Closed today
            cursor.execute("""
                SELECT COUNT(*) FROM tickets
                WHERE DATE(closed_at) = DATE('now')
            """)
            stats["closed_today"] = cursor.fetchone()[0]

            return stats

    def _row_to_ticket(self, row: Dict[str, Any]) -> Ticket:
        """Convert database row to Ticket object"""
        return Ticket(
            ticket_id=row["ticket_id"],
            title=row["title"],
            description=row.get("description", ""),
            status=TicketStatus(row["status"]),
            priority=TicketPriority(row["priority"]),
            category=TicketCategory(row["category"]),
            host_name=row["host_name"],
            service_description=row.get("service_description"),
            check_plugin=row.get("check_plugin"),
            current_state=row["current_state"],
            state_type=row.get("state_type", "HARD"),
            attempt=row.get("attempt", 1),
            output=row.get("output", ""),
            long_output=row.get("long_output"),
            perfdata=row.get("perfdata"),
            contact_name=row.get("contact_name"),
            assigned_to=row.get("assigned_to"),
            contact_groups=json.loads(row.get("contact_groups", "[]")),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            resolved_at=datetime.fromisoformat(row["resolved_at"]) if row.get("resolved_at") else None,
            closed_at=datetime.fromisoformat(row["closed_at"]) if row.get("closed_at") else None,
            auto_close_on_ok=bool(row.get("auto_close_on_ok", 1)),
            notification_sent=bool(row.get("notification_sent", 0)),
            custom_fields=json.loads(row.get("custom_fields", "{}")),
            tags=json.loads(row.get("tags", "[]")),
            history=[],  # Loaded separately if needed
        )
