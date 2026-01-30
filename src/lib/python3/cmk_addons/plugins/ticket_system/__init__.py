#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (C) 2024 - CheckMK Ticket System Plugin
# License: GNU General Public License v2

"""
CheckMK Ticket System Plugin

A complete ticket management system integrated with CheckMK that automatically
creates and manages tickets based on host and service states.

Features:
- Automatic ticket creation on problems (CRITICAL, WARNING, DOWN, UNREACHABLE)
- Automatic ticket closure when services return to OK/UP
- Web interface for ticket management
- REST API for external integrations
- SQLite database (no external dependencies)
- Priority management
- Ticket history and audit trail
- Exportable as MKP package

Author: CheckMK Community
Version: 1.0.0
"""

__version__ = "1.0.0"
__author__ = "CheckMK Community"
__license__ = "GPL-2.0"

from cmk_addons.plugins.ticket_system.backend.ticket_manager import TicketManager
from cmk_addons.plugins.ticket_system.backend.models import (
    Ticket,
    TicketStatus,
    TicketPriority,
    TicketCategory,
)

__all__ = [
    "TicketManager",
    "Ticket",
    "TicketStatus",
    "TicketPriority",
    "TicketCategory",
]
