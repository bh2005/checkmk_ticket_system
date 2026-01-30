#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ticket Manager - Core business logic for ticket management"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

from cmk_addons.plugins.ticket_system.backend.database import TicketDatabase
from cmk_addons.plugins.ticket_system.backend.models import (
    Ticket,
    TicketStatus,
    TicketPriority,
    TicketCategory,
    ServiceState,
    HostState,
)

logger = logging.getLogger("cmk.ticket_system.manager")


class TicketManager:
    """Main ticket management class"""

    # States that should create tickets
    PROBLEM_STATES = {
        "CRITICAL", "WARNING", "UNKNOWN",  # Service states
        "DOWN", "UNREACHABLE",  # Host states
    }

    # States that should close tickets
    OK_STATES = {
        "OK",  # Service OK
        "UP",  # Host UP
    }

    def __init__(self, db_path: Optional[Path] = None):
        """Initialize ticket manager"""
        self.db = TicketDatabase(db_path)
        logger.info("TicketManager initialized")

    def process_check_result(
        self,
        host_name: str,
        service_description: Optional[str],
        state: str,
        state_type: str,
        attempt: int,
        output: str,
        long_output: Optional[str] = None,
        perfdata: Optional[str] = None,
        check_plugin: Optional[str] = None,
        contact_name: Optional[str] = None,
        contact_groups: Optional[List[str]] = None,
        **kwargs
    ) -> Optional[Ticket]:
        """
        Process a check result and create/update/close tickets accordingly

        This is the main entry point called by the event handler hook.

        Args:
            host_name: Name of the host
            service_description: Service description (None for host checks)
            state: Current state (OK, WARNING, CRITICAL, etc.)
            state_type: HARD or SOFT
            attempt: Check attempt number
            output: Check output/plugin output
            long_output: Long output from check plugin
            perfdata: Performance data
            check_plugin: Name of the check plugin
            contact_name: Contact who should be notified
            contact_groups: List of contact groups

        Returns:
            Ticket object if created/modified, None otherwise
        """
        logger.debug(
            f"Processing check result: {host_name}/{service_description or 'HOST'} "
            f"- State: {state} ({state_type})"
        )

        # Only process HARD states to avoid creating tickets for temporary issues
        if state_type != "HARD":
            logger.debug("Ignoring SOFT state")
            return None

        # Check if this is a problem state
        if state in self.PROBLEM_STATES:
            return self._handle_problem(
                host_name=host_name,
                service_description=service_description,
                state=state,
                state_type=state_type,
                attempt=attempt,
                output=output,
                long_output=long_output,
                perfdata=perfdata,
                check_plugin=check_plugin,
                contact_name=contact_name,
                contact_groups=contact_groups or [],
                **kwargs
            )

        # Check if this is an OK state
        elif state in self.OK_STATES:
            return self._handle_recovery(
                host_name=host_name,
                service_description=service_description,
                state=state,
                output=output
            )

        return None

    def _handle_problem(
        self,
        host_name: str,
        service_description: Optional[str],
        state: str,
        state_type: str,
        attempt: int,
        output: str,
        long_output: Optional[str],
        perfdata: Optional[str],
        check_plugin: Optional[str],
        contact_name: Optional[str],
        contact_groups: List[str],
        **kwargs
    ) -> Optional[Ticket]:
        """Handle a problem state - create or update ticket"""

        # Check if there's already an open ticket for this host/service
        existing_ticket = self.db.get_open_ticket_for_service(
            host_name=host_name,
            service_description=service_description
        )

        if existing_ticket:
            # Update existing ticket
            logger.info(
                f"Updating existing ticket #{existing_ticket.ticket_id} "
                f"for {host_name}/{service_description or 'HOST'}"
            )

            # Update state if it changed
            if existing_ticket.current_state != state:
                existing_ticket.add_history_entry(
                    user="system",
                    action="state_changed",
                    old_value=existing_ticket.current_state,
                    new_value=state,
                    comment=f"State changed from {existing_ticket.current_state} to {state}"
                )
                existing_ticket.current_state = state

            # Update output
            existing_ticket.output = output
            existing_ticket.long_output = long_output
            existing_ticket.perfdata = perfdata
            existing_ticket.attempt = attempt

            # Recalculate priority
            old_priority = existing_ticket.priority
            existing_ticket.priority = existing_ticket._calculate_priority()
            if old_priority != existing_ticket.priority:
                existing_ticket.add_history_entry(
                    user="system",
                    action="priority_changed",
                    old_value=str(old_priority),
                    new_value=str(existing_ticket.priority),
                    comment=f"Priority auto-adjusted based on state"
                )

            self.db.update_ticket(existing_ticket)
            return existing_ticket

        else:
            # Create new ticket
            ticket = self._create_ticket(
                host_name=host_name,
                service_description=service_description,
                state=state,
                state_type=state_type,
                attempt=attempt,
                output=output,
                long_output=long_output,
                perfdata=perfdata,
                check_plugin=check_plugin,
                contact_name=contact_name,
                contact_groups=contact_groups
            )

            ticket_id = self.db.create_ticket(ticket)
            ticket.ticket_id = ticket_id

            logger.info(
                f"Created new ticket #{ticket_id} for {host_name}/{service_description or 'HOST'} "
                f"- Priority: {ticket.priority.value}"
            )

            return ticket

    def _handle_recovery(
        self,
        host_name: str,
        service_description: Optional[str],
        state: str,
        output: str
    ) -> Optional[Ticket]:
        """Handle a recovery state - close ticket if exists"""

        # Find open ticket for this host/service
        existing_ticket = self.db.get_open_ticket_for_service(
            host_name=host_name,
            service_description=service_description
        )

        if existing_ticket and existing_ticket.auto_close_on_ok:
            logger.info(
                f"Auto-closing ticket #{existing_ticket.ticket_id} "
                f"for {host_name}/{service_description or 'HOST'} "
                f"- Service returned to {state}"
            )

            existing_ticket.resolve(
                user="system",
                comment=f"Service returned to {state}: {output}"
            )

            # Automatically close resolved tickets
            existing_ticket.close(
                user="system",
                comment="Auto-closed after recovery"
            )

            self.db.update_ticket(existing_ticket)
            return existing_ticket

        return None

    def _create_ticket(
        self,
        host_name: str,
        service_description: Optional[str],
        state: str,
        state_type: str,
        attempt: int,
        output: str,
        long_output: Optional[str],
        perfdata: Optional[str],
        check_plugin: Optional[str],
        contact_name: Optional[str],
        contact_groups: List[str]
    ) -> Ticket:
        """Create a new ticket from check result"""

        # Generate title
        if service_description:
            title = f"{host_name}/{service_description} is {state}"
        else:
            title = f"Host {host_name} is {state}"

        # Generate description from output
        description = output
        if long_output:
            description += f"\n\n{long_output}"

        # Create ticket
        ticket = Ticket(
            title=title,
            description=description,
            status=TicketStatus.OPEN,
            current_state=state,
            state_type=state_type,
            attempt=attempt,
            host_name=host_name,
            service_description=service_description,
            check_plugin=check_plugin,
            output=output,
            long_output=long_output,
            perfdata=perfdata,
            contact_name=contact_name,
            contact_groups=contact_groups,
            auto_close_on_ok=True,
        )

        # Add creation history entry
        ticket.add_history_entry(
            user="system",
            action="ticket_created",
            new_value=state,
            comment=f"Ticket created automatically from {state} state"
        )

        return ticket

    def reopen_ticket(self, ticket_id: int, reason: str = "Problem recurred") -> Optional[Ticket]:
        """Reopen a closed/resolved ticket"""
        ticket = self.db.get_ticket(ticket_id)
        if ticket and ticket.status in [TicketStatus.CLOSED, TicketStatus.RESOLVED]:
            ticket.reopen(user="system", comment=reason)
            self.db.update_ticket(ticket)
            logger.info(f"Reopened ticket #{ticket_id}")
            return ticket
        return None

    def assign_ticket(
        self, ticket_id: int, assigned_to: str, user: str = "admin"
    ) -> Optional[Ticket]:
        """Assign a ticket to a user"""
        ticket = self.db.get_ticket(ticket_id)
        if ticket:
            old_assigned = ticket.assigned_to
            ticket.assigned_to = assigned_to
            ticket.add_history_entry(
                user=user,
                action="ticket_assigned",
                old_value=old_assigned,
                new_value=assigned_to,
                comment=f"Ticket assigned to {assigned_to}"
            )
            self.db.update_ticket(ticket)
            logger.info(f"Assigned ticket #{ticket_id} to {assigned_to}")
            return ticket
        return None

    def change_priority(
        self, ticket_id: int, priority: TicketPriority, user: str = "admin"
    ) -> Optional[Ticket]:
        """Change ticket priority"""
        ticket = self.db.get_ticket(ticket_id)
        if ticket:
            old_priority = ticket.priority
            ticket.priority = priority
            ticket.add_history_entry(
                user=user,
                action="priority_changed",
                old_value=str(old_priority),
                new_value=str(priority),
                comment=f"Priority changed from {old_priority.value} to {priority.value}"
            )
            self.db.update_ticket(ticket)
            logger.info(f"Changed priority of ticket #{ticket_id} to {priority.value}")
            return ticket
        return None

    def add_comment(
        self, ticket_id: int, comment: str, user: str = "admin"
    ) -> Optional[Ticket]:
        """Add a comment to a ticket"""
        ticket = self.db.get_ticket(ticket_id)
        if ticket:
            ticket.add_history_entry(
                user=user,
                action="comment_added",
                comment=comment
            )
            self.db.update_ticket(ticket)
            logger.info(f"Added comment to ticket #{ticket_id}")
            return ticket
        return None

    def close_ticket_manually(
        self, ticket_id: int, user: str = "admin", comment: Optional[str] = None
    ) -> Optional[Ticket]:
        """Manually close a ticket"""
        ticket = self.db.get_ticket(ticket_id)
        if ticket and ticket.status != TicketStatus.CLOSED:
            # First resolve if not already resolved
            if ticket.status != TicketStatus.RESOLVED:
                ticket.resolve(user=user, comment=comment or "Manually resolved")

            ticket.close(user=user, comment=comment or "Manually closed")
            self.db.update_ticket(ticket)
            logger.info(f"Manually closed ticket #{ticket_id}")
            return ticket
        return None

    def get_ticket(self, ticket_id: int) -> Optional[Ticket]:
        """Get a ticket by ID"""
        return self.db.get_ticket(ticket_id)

    def find_tickets(self, **kwargs) -> List[Ticket]:
        """Find tickets with filters"""
        return self.db.find_tickets(**kwargs)

    def get_statistics(self) -> Dict[str, Any]:
        """Get ticket statistics"""
        return self.db.get_statistics()

    def get_open_tickets(self, limit: int = 100) -> List[Ticket]:
        """Get all open tickets"""
        return self.db.find_tickets(status=TicketStatus.OPEN, limit=limit)

    def get_tickets_for_host(self, host_name: str, limit: int = 100) -> List[Ticket]:
        """Get all tickets for a specific host"""
        return self.db.find_tickets(host_name=host_name, limit=limit)

    def get_critical_tickets(self, limit: int = 100) -> List[Ticket]:
        """Get all critical/urgent priority tickets"""
        critical = self.db.find_tickets(priority=TicketPriority.CRITICAL, limit=limit)
        urgent = self.db.find_tickets(priority=TicketPriority.URGENT, limit=limit)
        return critical + urgent
