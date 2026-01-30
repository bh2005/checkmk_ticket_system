#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# CheckMK Ticket System - Notification Parameter (CheckMK 2.4.0)

from cmk.gui.i18n import _
from cmk.gui.valuespec import Dictionary, Checkbox, DropdownChoice

# Imports correctos para CheckMK 2.4.0
from cmk.gui.wato import (
    notification_parameter_registry,
    NotificationParameter,
)


@notification_parameter_registry.register
class NotificationParameterTicketSystem(NotificationParameter):
    @property
    def ident(self) -> str:
        return "ticket_system"

    @property
    def spec(self):
        return Dictionary(
            title=_("Ticket System"),
            help=_(
                "Automatically create, update, and close tickets based on host and service states. "
                "Tickets are stored in a local SQLite database and can be viewed in the Ticket System dashboard."
            ),
            elements=[
                (
                    "auto_close",
                    Checkbox(
                        title=_("Auto-close tickets on recovery"),
                        label=_("Automatically close tickets when service returns to OK"),
                        default_value=True,
                        help=_(
                            "When enabled, tickets will be automatically resolved and closed "
                            "when the associated service or host returns to an OK/UP state."
                        ),
                    ),
                ),
                (
                    "create_on_warning",
                    Checkbox(
                        title=_("Create tickets for WARNING states"),
                        label=_("Create tickets not only for CRITICAL but also for WARNING states"),
                        default_value=True,
                        help=_(
                            "By default, tickets are created for both CRITICAL and WARNING states. "
                            "Disable this to only create tickets for CRITICAL states."
                        ),
                    ),
                ),
                (
                    "priority_mapping",
                    DropdownChoice(
                        title=_("Priority assignment"),
                        choices=[
                            ("auto", _("Automatic (based on state and service type)")),
                            ("critical_only", _("Critical priority for CRITICAL states only")),
                            ("high_all", _("High priority for all problem states")),
                        ],
                        default_value="auto",
                        help=_(
                            "Choose how ticket priorities are assigned. "
                            "'Automatic' uses intelligent detection based on service names and states."
                        ),
                    ),
                ),
                (
                    "reopen_on_recurrence",
                    Checkbox(
                        title=_("Reopen closed tickets"),
                        label=_("Reopen previously closed tickets if the problem recurs"),
                        default_value=True,
                        help=_(
                            "If a problem occurs again after a ticket was closed, "
                            "reopen the existing ticket instead of creating a new one."
                        ),
                    ),
                ),
            ],
            optional_keys=["priority_mapping", "reopen_on_recurrence"],
        )
