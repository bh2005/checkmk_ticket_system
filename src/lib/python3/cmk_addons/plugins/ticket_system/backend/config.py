#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Configuration module for CheckMK Ticket System"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List
import json
import logging

logger = logging.getLogger("cmk.ticket_system.config")


@dataclass
class TicketSystemConfig:
    """Configuration for ticket system"""

    # Database settings
    db_path: Optional[Path] = None

    # Auto-close settings
    auto_close_on_ok: bool = True
    auto_close_delay_seconds: int = 0  # Delay before auto-closing (0 = immediate)

    # Ticket creation settings
    create_on_warning: bool = True  # Create tickets for WARNING states
    create_on_unknown: bool = False  # Create tickets for UNKNOWN states
    require_hard_state: bool = True  # Only create tickets for HARD states

    # Priority settings
    priority_mapping: str = "auto"  # auto, critical_only, high_all

    # Duplicate prevention
    prevent_duplicates: bool = True
    reopen_on_recurrence: bool = True  # Reopen closed tickets if problem recurs

    # Notification integration
    send_notifications: bool = False  # Send notifications via CheckMK
    notification_contacts: List[str] = field(default_factory=list)

    # API settings
    api_enabled: bool = False
    api_port: int = 5000
    api_host: str = "127.0.0.1"

    # Retention settings
    auto_delete_closed_after_days: int = 90  # Delete closed tickets after N days (0 = never)

    # Logging
    log_level: str = "INFO"

    @classmethod
    def load_from_file(cls, config_path: Path) -> "TicketSystemConfig":
        """Load configuration from JSON file"""
        if not config_path.exists():
            logger.warning(f"Config file not found: {config_path}, using defaults")
            return cls()

        try:
            with open(config_path, "r") as f:
                data = json.load(f)

            # Convert db_path to Path if it's a string
            if "db_path" in data and data["db_path"]:
                data["db_path"] = Path(data["db_path"])

            return cls(**data)

        except Exception as e:
            logger.error(f"Error loading config from {config_path}: {e}")
            return cls()

    def save_to_file(self, config_path: Path) -> None:
        """Save configuration to JSON file"""
        try:
            config_path.parent.mkdir(parents=True, exist_ok=True)

            data = {
                "db_path": str(self.db_path) if self.db_path else None,
                "auto_close_on_ok": self.auto_close_on_ok,
                "auto_close_delay_seconds": self.auto_close_delay_seconds,
                "create_on_warning": self.create_on_warning,
                "create_on_unknown": self.create_on_unknown,
                "require_hard_state": self.require_hard_state,
                "priority_mapping": self.priority_mapping,
                "prevent_duplicates": self.prevent_duplicates,
                "reopen_on_recurrence": self.reopen_on_recurrence,
                "send_notifications": self.send_notifications,
                "notification_contacts": self.notification_contacts,
                "api_enabled": self.api_enabled,
                "api_port": self.api_port,
                "api_host": self.api_host,
                "auto_delete_closed_after_days": self.auto_delete_closed_after_days,
                "log_level": self.log_level,
            }

            with open(config_path, "w") as f:
                json.dump(data, f, indent=2)

            logger.info(f"Configuration saved to {config_path}")

        except Exception as e:
            logger.error(f"Error saving config to {config_path}: {e}")


def get_default_config_path() -> Path:
    """Get the default configuration file path"""
    try:
        import cmk.utils.paths as paths
        return Path(paths.var_dir) / "ticket_system" / "config.json"
    except ImportError:
        return Path("/tmp/ticket_system_config.json")


def load_config(config_path: Optional[Path] = None) -> TicketSystemConfig:
    """Load configuration from file or use defaults"""
    if config_path is None:
        config_path = get_default_config_path()

    return TicketSystemConfig.load_from_file(config_path)
