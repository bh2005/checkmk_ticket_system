#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REST API for CheckMK Ticket System - Flask-based API for external integrations"""

import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

try:
    from flask import Flask, request, jsonify, Response
except ImportError:
    Flask = None  # Flask might not be available

from cmk_addons.plugins.ticket_system.backend.ticket_manager import TicketManager
from cmk_addons.plugins.ticket_system.backend.models import (
    Ticket,
    TicketStatus,
    TicketPriority,
    TicketCategory,
)

logger = logging.getLogger("cmk.ticket_system.api")


class TicketSystemAPI:
    """REST API for ticket system"""

    def __init__(self, ticket_manager: Optional[TicketManager] = None):
        """Initialize API"""
        self.ticket_manager = ticket_manager or TicketManager()

    def get_tickets(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        host_name: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        GET /api/tickets - List tickets with optional filters

        Query Parameters:
            status: Filter by status (open, closed, etc.)
            priority: Filter by priority (low, medium, high, critical, urgent)
            host_name: Filter by host name
            limit: Maximum number of results (default: 100)
            offset: Offset for pagination (default: 0)

        Returns:
            JSON response with tickets list and metadata
        """
        try:
            # Build filter kwargs
            filter_kwargs = {"limit": limit, "offset": offset}

            if status:
                filter_kwargs["status"] = TicketStatus(status)
            if priority:
                filter_kwargs["priority"] = TicketPriority(priority)
            if host_name:
                filter_kwargs["host_name"] = host_name

            # Get tickets
            tickets = self.ticket_manager.find_tickets(**filter_kwargs)

            # Convert to dict
            tickets_data = [ticket.to_dict() for ticket in tickets]

            return {
                "success": True,
                "count": len(tickets_data),
                "limit": limit,
                "offset": offset,
                "tickets": tickets_data
            }

        except Exception as e:
            logger.error(f"Error in get_tickets: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def get_ticket(self, ticket_id: int) -> Dict[str, Any]:
        """
        GET /api/tickets/<ticket_id> - Get a specific ticket

        Parameters:
            ticket_id: Ticket ID

        Returns:
            JSON response with ticket details
        """
        try:
            ticket = self.ticket_manager.get_ticket(ticket_id)

            if not ticket:
                return {
                    "success": False,
                    "error": f"Ticket #{ticket_id} not found"
                }

            return {
                "success": True,
                "ticket": ticket.to_dict()
            }

        except Exception as e:
            logger.error(f"Error in get_ticket: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def create_ticket(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        POST /api/tickets - Create a new ticket

        Request Body (JSON):
            {
                "host_name": "server01",
                "service_description": "CPU utilization",
                "state": "CRITICAL",
                "output": "CPU usage at 95%",
                ...
            }

        Returns:
            JSON response with created ticket
        """
        try:
            # Process check result (will create ticket)
            ticket = self.ticket_manager.process_check_result(
                host_name=data.get("host_name", ""),
                service_description=data.get("service_description"),
                state=data.get("state", "UNKNOWN"),
                state_type=data.get("state_type", "HARD"),
                attempt=data.get("attempt", 1),
                output=data.get("output", ""),
                long_output=data.get("long_output"),
                perfdata=data.get("perfdata"),
                check_plugin=data.get("check_plugin"),
                contact_name=data.get("contact_name"),
                contact_groups=data.get("contact_groups", [])
            )

            if ticket:
                return {
                    "success": True,
                    "ticket": ticket.to_dict(),
                    "ticket_id": ticket.ticket_id
                }
            else:
                return {
                    "success": False,
                    "error": "No ticket was created (state might be OK or duplicate)"
                }

        except Exception as e:
            logger.error(f"Error in create_ticket: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def update_ticket(self, ticket_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        PATCH /api/tickets/<ticket_id> - Update a ticket

        Request Body (JSON):
            {
                "status": "in_progress",
                "assigned_to": "admin",
                "priority": "high",
                ...
            }

        Returns:
            JSON response with updated ticket
        """
        try:
            ticket = self.ticket_manager.get_ticket(ticket_id)

            if not ticket:
                return {
                    "success": False,
                    "error": f"Ticket #{ticket_id} not found"
                }

            # Update fields
            if "status" in data:
                ticket.status = TicketStatus(data["status"])

            if "priority" in data:
                ticket.priority = TicketPriority(data["priority"])

            if "assigned_to" in data:
                ticket.assigned_to = data["assigned_to"]

            if "comment" in data:
                ticket.add_history_entry(
                    user=data.get("user", "api"),
                    action="comment_added",
                    comment=data["comment"]
                )

            # Save
            self.ticket_manager.db.update_ticket(ticket)

            return {
                "success": True,
                "ticket": ticket.to_dict()
            }

        except Exception as e:
            logger.error(f"Error in update_ticket: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def close_ticket(self, ticket_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        POST /api/tickets/<ticket_id>/close - Close a ticket

        Request Body (JSON):
            {
                "user": "admin",
                "comment": "Issue resolved"
            }

        Returns:
            JSON response with closed ticket
        """
        try:
            user = data.get("user", "api")
            comment = data.get("comment")

            ticket = self.ticket_manager.close_ticket_manually(
                ticket_id=ticket_id,
                user=user,
                comment=comment
            )

            if ticket:
                return {
                    "success": True,
                    "ticket": ticket.to_dict()
                }
            else:
                return {
                    "success": False,
                    "error": f"Ticket #{ticket_id} not found or already closed"
                }

        except Exception as e:
            logger.error(f"Error in close_ticket: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def get_statistics(self) -> Dict[str, Any]:
        """
        GET /api/statistics - Get ticket statistics

        Returns:
            JSON response with statistics
        """
        try:
            stats = self.ticket_manager.get_statistics()
            return {
                "success": True,
                "statistics": stats
            }

        except Exception as e:
            logger.error(f"Error in get_statistics: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }


def create_flask_app() -> Optional[Flask]:
    """
    Create Flask app for REST API

    This is optional and only used if Flask is available and you want
    to run a standalone API server.

    Example usage:
        app = create_flask_app()
        app.run(host='0.0.0.0', port=5000)
    """
    if Flask is None:
        logger.warning("Flask not available, cannot create REST API app")
        return None

    app = Flask(__name__)
    api = TicketSystemAPI()

    @app.route("/api/tickets", methods=["GET"])
    def list_tickets():
        """List tickets"""
        result = api.get_tickets(
            status=request.args.get("status"),
            priority=request.args.get("priority"),
            host_name=request.args.get("host_name"),
            limit=request.args.get("limit", 100, type=int),
            offset=request.args.get("offset", 0, type=int)
        )
        return jsonify(result)

    @app.route("/api/tickets/<int:ticket_id>", methods=["GET"])
    def get_ticket(ticket_id):
        """Get specific ticket"""
        result = api.get_ticket(ticket_id)
        return jsonify(result)

    @app.route("/api/tickets", methods=["POST"])
    def create_ticket():
        """Create new ticket"""
        data = request.get_json()
        result = api.create_ticket(data)
        return jsonify(result), 201 if result.get("success") else 400

    @app.route("/api/tickets/<int:ticket_id>", methods=["PATCH"])
    def update_ticket(ticket_id):
        """Update ticket"""
        data = request.get_json()
        result = api.update_ticket(ticket_id, data)
        return jsonify(result)

    @app.route("/api/tickets/<int:ticket_id>/close", methods=["POST"])
    def close_ticket(ticket_id):
        """Close ticket"""
        data = request.get_json() or {}
        result = api.close_ticket(ticket_id, data)
        return jsonify(result)

    @app.route("/api/statistics", methods=["GET"])
    def get_statistics():
        """Get statistics"""
        result = api.get_statistics()
        return jsonify(result)

    return app


# Example standalone server
if __name__ == "__main__":
    app = create_flask_app()
    if app:
        print("Starting Ticket System API server on http://0.0.0.0:5000")
        app.run(host="0.0.0.0", port=5000, debug=True)
    else:
        print("Flask not available. Install with: pip install flask")
