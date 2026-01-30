#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Data models for the CheckMK Ticket System"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List


class TicketStatus(str, Enum):
    """Ticket status enumeration"""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    ON_HOLD = "on_hold"


class TicketPriority(str, Enum):
    """Ticket priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    URGENT = "urgent"


class TicketCategory(str, Enum):
    """Ticket categories based on problem types"""
    DISK_SPACE = "disk_space"
    CPU_USAGE = "cpu_usage"
    MEMORY_USAGE = "memory_usage"
    NETWORK = "network"
    SERVICE_DOWN = "service_down"
    HOST_DOWN = "host_down"
    PERFORMANCE = "performance"
    SECURITY = "security"
    OTHER = "other"


class ServiceState(str, Enum):
    """CheckMK service states"""
    OK = "OK"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    UNKNOWN = "UNKNOWN"


class HostState(str, Enum):
    """CheckMK host states"""
    UP = "UP"
    DOWN = "DOWN"
    UNREACHABLE = "UNREACHABLE"


@dataclass
class TicketHistoryEntry:
    """Single entry in ticket history"""
    timestamp: datetime
    user: str
    action: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    comment: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "user": self.user,
            "action": self.action,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "comment": self.comment,
        }


@dataclass
class Ticket:
    """Main ticket data model"""
    # Core fields
    ticket_id: Optional[int] = None
    title: str = ""
    description: str = ""
    status: TicketStatus = TicketStatus.OPEN
    priority: TicketPriority = TicketPriority.MEDIUM
    category: TicketCategory = TicketCategory.OTHER

    # CheckMK integration fields
    host_name: str = ""
    service_description: Optional[str] = None
    check_plugin: Optional[str] = None
    current_state: str = ""
    state_type: str = "HARD"  # HARD or SOFT
    attempt: int = 1

    # Additional info
    output: str = ""
    long_output: Optional[str] = None
    perfdata: Optional[str] = None

    # Contact and assignment
    contact_name: Optional[str] = None
    assigned_to: Optional[str] = None
    contact_groups: List[str] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None

    # History and metadata
    history: List[TicketHistoryEntry] = field(default_factory=list)
    custom_fields: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)

    # Auto-close settings
    auto_close_on_ok: bool = True
    notification_sent: bool = False

    def __post_init__(self):
        """Post-initialization processing"""
        # Auto-detect category from service description
        if not self.category or self.category == TicketCategory.OTHER:
            self.category = self._detect_category()

        # Auto-set priority based on state
        if self.priority == TicketPriority.MEDIUM:
            self.priority = self._calculate_priority()

    def _detect_category(self) -> TicketCategory:
        """Auto-detect ticket category from service description"""
        if not self.service_description:
            return TicketCategory.HOST_DOWN if self.host_name else TicketCategory.OTHER

        service_lower = self.service_description.lower()

        # Disk space checks
        if any(keyword in service_lower for keyword in ["disk", "filesystem", "mount", "df"]):
            return TicketCategory.DISK_SPACE

        # CPU checks
        if any(keyword in service_lower for keyword in ["cpu", "processor", "load"]):
            return TicketCategory.CPU_USAGE

        # Memory checks
        if any(keyword in service_lower for keyword in ["memory", "mem", "ram", "swap"]):
            return TicketCategory.MEMORY_USAGE

        # Network checks
        if any(keyword in service_lower for keyword in ["network", "interface", "eth", "bandwidth", "ping"]):
            return TicketCategory.NETWORK

        # Performance checks
        if any(keyword in service_lower for keyword in ["performance", "response", "latency"]):
            return TicketCategory.PERFORMANCE

        # Service down
        if any(keyword in service_lower for keyword in ["service", "process", "daemon"]):
            return TicketCategory.SERVICE_DOWN

        return TicketCategory.OTHER

    def _calculate_priority(self) -> TicketPriority:
        """Calculate priority based on state and service type"""
        # CRITICAL host/service = CRITICAL or URGENT priority
        if self.current_state in ["CRITICAL", "DOWN"]:
            # Production-critical services get URGENT
            if self.service_description and any(
                keyword in self.service_description.lower()
                for keyword in ["prod", "production", "critical", "database", "db"]
            ):
                return TicketPriority.URGENT
            return TicketPriority.CRITICAL

        # WARNING state = HIGH or MEDIUM priority
        if self.current_state == "WARNING":
            return TicketPriority.HIGH

        # UNREACHABLE = HIGH priority
        if self.current_state == "UNREACHABLE":
            return TicketPriority.HIGH

        # Default
        return TicketPriority.MEDIUM

    def add_history_entry(
        self,
        user: str,
        action: str,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
        comment: Optional[str] = None
    ) -> None:
        """Add an entry to ticket history"""
        entry = TicketHistoryEntry(
            timestamp=datetime.now(),
            user=user,
            action=action,
            old_value=old_value,
            new_value=new_value,
            comment=comment
        )
        self.history.append(entry)
        self.updated_at = datetime.now()

    def close(self, user: str = "system", comment: Optional[str] = None) -> None:
        """Close the ticket"""
        self.status = TicketStatus.CLOSED
        self.closed_at = datetime.now()
        self.add_history_entry(
            user=user,
            action="ticket_closed",
            old_value=str(TicketStatus.OPEN),
            new_value=str(TicketStatus.CLOSED),
            comment=comment or "Ticket closed automatically"
        )

    def resolve(self, user: str = "system", comment: Optional[str] = None) -> None:
        """Mark ticket as resolved"""
        self.status = TicketStatus.RESOLVED
        self.resolved_at = datetime.now()
        self.add_history_entry(
            user=user,
            action="ticket_resolved",
            old_value=str(self.status),
            new_value=str(TicketStatus.RESOLVED),
            comment=comment or "Issue resolved - service returned to OK"
        )

    def reopen(self, user: str = "system", comment: Optional[str] = None) -> None:
        """Reopen a closed/resolved ticket"""
        old_status = self.status
        self.status = TicketStatus.OPEN
        self.resolved_at = None
        self.closed_at = None
        self.add_history_entry(
            user=user,
            action="ticket_reopened",
            old_value=str(old_status),
            new_value=str(TicketStatus.OPEN),
            comment=comment or "Ticket reopened - problem recurred"
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert ticket to dictionary for serialization"""
        return {
            "ticket_id": self.ticket_id,
            "title": self.title,
            "description": self.description,
            "status": self.status.value if isinstance(self.status, TicketStatus) else self.status,
            "priority": self.priority.value if isinstance(self.priority, TicketPriority) else self.priority,
            "category": self.category.value if isinstance(self.category, TicketCategory) else self.category,
            "host_name": self.host_name,
            "service_description": self.service_description,
            "check_plugin": self.check_plugin,
            "current_state": self.current_state,
            "state_type": self.state_type,
            "attempt": self.attempt,
            "output": self.output,
            "long_output": self.long_output,
            "perfdata": self.perfdata,
            "contact_name": self.contact_name,
            "assigned_to": self.assigned_to,
            "contact_groups": self.contact_groups,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
            "history": [entry.to_dict() for entry in self.history],
            "custom_fields": self.custom_fields,
            "tags": self.tags,
            "auto_close_on_ok": self.auto_close_on_ok,
            "notification_sent": self.notification_sent,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Ticket":
        """Create ticket from dictionary"""
        # Convert string enums back to enums
        if "status" in data and isinstance(data["status"], str):
            data["status"] = TicketStatus(data["status"])
        if "priority" in data and isinstance(data["priority"], str):
            data["priority"] = TicketPriority(data["priority"])
        if "category" in data and isinstance(data["category"], str):
            data["category"] = TicketCategory(data["category"])

        # Convert ISO datetime strings back to datetime objects
        for date_field in ["created_at", "updated_at", "resolved_at", "closed_at"]:
            if date_field in data and data[date_field] and isinstance(data[date_field], str):
                data[date_field] = datetime.fromisoformat(data[date_field])

        # Reconstruct history
        if "history" in data and isinstance(data["history"], list):
            history_entries = []
            for entry_dict in data["history"]:
                if "timestamp" in entry_dict and isinstance(entry_dict["timestamp"], str):
                    entry_dict["timestamp"] = datetime.fromisoformat(entry_dict["timestamp"])
                history_entries.append(TicketHistoryEntry(**entry_dict))
            data["history"] = history_entries

        return cls(**data)
