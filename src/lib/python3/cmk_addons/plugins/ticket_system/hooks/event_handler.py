#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Event handler that processes CheckMK state changes and creates/updates tickets"""

import os
import sys
import logging
from typing import Dict, Any, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("cmk.ticket_system.event_handler")

try:
    from cmk_addons.plugins.ticket_system.backend.ticket_manager import TicketManager
except ImportError as e:
    logger.error(f"Failed to import TicketManager: {e}")
    sys.exit(1)


class CheckMKEventHandler:
    """Handler for CheckMK state change events"""

    def __init__(self):
        """Initialize event handler"""
        try:
            self.ticket_manager = TicketManager()
            logger.info("Event handler initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize TicketManager: {e}")
            raise

    def handle_event_from_environment(self) -> Optional[int]:
        """
        Handle event from CheckMK environment variables

        CheckMK provides extensive environment variables during notification/event processing.
        This method reads those variables and creates/updates tickets accordingly.

        Returns:
            ticket_id if a ticket was created/updated, None otherwise
        """
        context = self._extract_context_from_environment()

        if not context:
            logger.warning("No valid context found in environment")
            return None

        return self.handle_event(context)

    def handle_event(self, context: Dict[str, Any]) -> Optional[int]:
        """
        Handle a CheckMK event

        Args:
            context: Event context dictionary containing host/service information

        Returns:
            ticket_id if a ticket was created/updated, None otherwise
        """
        try:
            # Extract key information
            host_name = context.get("HOSTNAME", "")
            service_description = context.get("SERVICEDESC")  # None for host checks
            what = context.get("WHAT", "SERVICE" if service_description else "HOST")

            # Determine state based on check type
            if what == "HOST":
                state = context.get("HOSTSTATE", "UNKNOWN")
                state_type = context.get("HOSTSTATETYPE", "HARD")
                attempt = int(context.get("HOSTATTEMPT", "1"))
                output = context.get("HOSTOUTPUT", "")
                long_output = context.get("LONGHOSTOUTPUT")
                perfdata = context.get("HOSTPERFDATA")
            else:
                state = context.get("SERVICESTATE", "UNKNOWN")
                state_type = context.get("SERVICESTATETYPE", "HARD")
                attempt = int(context.get("SERVICEATTEMPT", "1"))
                output = context.get("SERVICEOUTPUT", "")
                long_output = context.get("LONGSERVICEOUTPUT")
                perfdata = context.get("SERVICEPERFDATA")

            # Additional metadata
            check_plugin = context.get("SERVICECHECKCOMMAND") or context.get("HOSTCHECKCOMMAND")
            contact_name = context.get("CONTACTNAME")
            contact_groups = context.get("CONTACTGROUPNAMES", "").split(",") if context.get("CONTACTGROUPNAMES") else []

            logger.info(
                f"Processing event: {host_name}/{service_description or 'HOST'} "
                f"- State: {state} ({state_type}), Attempt: {attempt}"
            )

            # Process through ticket manager
            ticket = self.ticket_manager.process_check_result(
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

            if ticket:
                logger.info(f"Ticket processed: #{ticket.ticket_id} - {ticket.title}")
                return ticket.ticket_id
            else:
                logger.debug("No ticket action taken")
                return None

        except Exception as e:
            logger.error(f"Error handling event: {e}", exc_info=True)
            return None

    def _extract_context_from_environment(self) -> Dict[str, Any]:
        """
        Extract CheckMK context from environment variables

        CheckMK provides these variables during notifications/events:
        - NOTIFY_* variables for notification context
        - HOST* variables for host information
        - SERVICE* variables for service information
        """
        context = {}

        # Map of environment variable prefixes to check
        env_prefixes = [
            "NOTIFY_",
            "HOST",
            "SERVICE",
            "CONTACT",
            "WHAT",
        ]

        # Extract all relevant environment variables
        for key, value in os.environ.items():
            if any(key.startswith(prefix) for prefix in env_prefixes):
                # Remove NOTIFY_ prefix if present
                clean_key = key.replace("NOTIFY_", "")
                context[clean_key] = value

        # Log extracted context for debugging
        if context:
            logger.debug(f"Extracted context: {list(context.keys())}")

        return context


def main():
    """
    Main entry point when run as a notification script

    Usage:
        1. As notification script in CheckMK:
           Copy to OMD_ROOT/local/share/check_mk/notifications/ticket_system

        2. As event handler:
           Configure in WATO under notification rules
    """
    try:
        handler = CheckMKEventHandler()
        ticket_id = handler.handle_event_from_environment()

        if ticket_id:
            print(f"Ticket #{ticket_id} processed successfully")
            sys.exit(0)
        else:
            print("No ticket action taken")
            sys.exit(0)

    except Exception as e:
        logger.error(f"Fatal error in event handler: {e}", exc_info=True)
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
