# CheckMK Ticket System

[![CheckMK](https://img.shields.io/badge/CheckMK-2.3.0+-green.svg)](https://checkmk.com/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-2.1.0-orange.svg)](https://github.com/jbelkacemi/checkmk_ticket_system/releases)

An internal ticket system plugin for CheckMK that automatically creates, tracks, and manages tickets based on monitoring alerts.

![Ticket System Dashboard](docs/images/dashboard.png)

## Features

- **Automatic Ticket Creation**: Automatically creates tickets when alerts are triggered
- **Auto-Refresh Dashboard**: Table refreshes every 30 seconds via AJAX (no page reload)
- **Color-Coded Priorities**: Visual priority indicators (Urgent, Critical, High, Medium, Low)
- **Color-Coded Statuses**: Visual status indicators (Open, In Progress, Resolved, Closed, On Hold)
- **Clickable Links**: Direct links to hosts and services in CheckMK
- **Comment System**: Add comments and notes to tickets
- **Full History Tracking**: Complete audit trail of all ticket changes
- **Menu Integration**: Accessible from Setup > Events > Ticket System
- **Multi-Site Compatible**: Works with CheckMK distributed monitoring
- **SQLite Database**: Lightweight, no external database required

## Requirements

- CheckMK 2.3.0p1 or higher
- Python 3.x (included with CheckMK)

## Installation

### Option 1: MKP Package (Recommended)

1. Download the latest `.mkp` file from [Releases](https://github.com/jbelkacemi/checkmk_ticket_system/releases)

2. Upload via Web Interface:
   ```
   Setup > Maintenance > Extension packages > Upload package
   ```

3. Or install via command line:
   ```bash
   su - SITENAME
   mkp add /path/to/ticket_system-2.1.0.mkp
   mkp enable ticket_system 2.1.0
   ```

4. Restart Apache:
   ```bash
   omd restart apache
   ```

### Option 2: Manual Installation

1. Clone this repository:
   ```bash
   git clone https://github.com/jbelkacemi/checkmk_ticket_system.git
   cd checkmk_ticket_system
   ```

2. Run the install script:
   ```bash
   su - SITENAME
   ./scripts/install.sh
   ```

## Building the MKP Package

To build the MKP package yourself:

```bash
# Linux/macOS
./scripts/build_mkp.sh

# Windows (PowerShell)
.\scripts\build_mkp.ps1
```

The package will be created as `ticket_system-2.1.0.mkp` in the project root.

## Configuration

### 1. Access the Ticket System

Navigate to: **Setup > Events > Ticket System**

Or via direct URL:
```
https://your-server/SITENAME/check_mk/wato.py?mode=ticket_system
```

### 2. Configure Notification Rule

To automatically create tickets from alerts:

1. Go to **Setup > Notifications > Add rule**
2. Select notification method: **Ticket System**
3. Configure conditions (hosts, services, states, etc.)
4. Save and activate changes

## Usage

### Dashboard

The main dashboard shows all tickets with:
- **Filters**: Filter by status, priority, or host
- **Auto-refresh**: Table updates every 30 seconds
- **Pause/Resume**: Control auto-refresh with the button
- **Statistics**: Total tickets, open tickets, closed today

### Ticket Actions

| Icon | Action |
|------|--------|
| `eye` | View ticket details |
| `check` | Close ticket |
| `refresh` | Reopen ticket |
| `comment` | Add comment |

### Priority Levels

| Priority | Color | Description |
|----------|-------|-------------|
| Urgent | Red | Immediate attention required |
| Critical | Dark Red | Critical issue |
| High | Orange | High priority |
| Medium | Blue | Normal priority |
| Low | Gray | Low priority |

### Status Values

| Status | Color | Description |
|--------|-------|-------------|
| Open | Red | New ticket |
| In Progress | Orange | Being worked on |
| Resolved | Green | Issue resolved |
| Closed | Gray | Ticket closed |
| On Hold | Amber | Waiting for input |

## File Structure

```
checkmk_ticket_system/
├── src/
│   ├── lib/python3/cmk_addons/plugins/ticket_system/
│   │   ├── __init__.py
│   │   ├── backend/
│   │   │   ├── __init__.py
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── models.py
│   │   │   └── ticket_manager.py
│   │   ├── hooks/
│   │   │   ├── __init__.py
│   │   │   └── event_handler.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── rest_api.py
│   │   └── gui/
│   │       └── __init__.py
│   ├── gui/plugins/
│   │   ├── wato/
│   │   │   ├── ticket_system.py          # Main dashboard
│   │   │   ├── ticket_system_main_module.py  # Menu registration
│   │   │   └── ticket_system_notification.py # Notification params
│   │   ├── pages/
│   │   │   └── ticket_system_ajax.py     # AJAX auto-refresh
│   │   └── sidebar/
│   │       └── ticket_system_snap.py     # Sidebar snap-in
│   └── notifications/
│       └── ticket_system                 # Notification script
├── scripts/
│   ├── build_mkp.sh                      # Build script (Linux)
│   ├── build_mkp.ps1                     # Build script (Windows)
│   └── install.sh                        # Manual install script
├── docs/
│   └── images/
├── README.md
├── CHANGELOG.md
└── LICENSE
```

## Database

The plugin uses SQLite for data storage:
- **Location**: `$OMD_ROOT/var/check_mk/ticket_system/tickets.db`
- **Auto-created**: Database is created on first use
- **Auto-migration**: Schema upgrades are automatic

### Database Schema

```sql
CREATE TABLE tickets (
    ticket_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'open',
    priority TEXT DEFAULT 'medium',
    category TEXT DEFAULT 'incident',
    host_name TEXT NOT NULL,
    service_description TEXT,
    current_state TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP,
    created_by TEXT,
    assigned_to TEXT
);
```

## Troubleshooting

### Plugin not visible in menu

1. Clear the Python cache:
   ```bash
   find $OMD_ROOT/local/lib/check_mk/gui/plugins/ -name "*.pyc" -delete
   find $OMD_ROOT/local/lib/check_mk/gui/plugins/ -name "__pycache__" -exec rm -rf {} +
   ```

2. Restart Apache:
   ```bash
   omd restart apache
   ```

### Tickets not being created

1. Check notification rule is active
2. Verify the notification script is executable:
   ```bash
   ls -la $OMD_ROOT/local/share/check_mk/notifications/ticket_system
   ```

3. Check logs:
   ```bash
   tail -f $OMD_ROOT/var/log/notify.log
   ```

### Database errors

Run the diagnostic script:
```bash
$OMD_ROOT/local/lib/python3/cmk_addons/plugins/ticket_system/diagnose.sh
```

Or fix database manually:
```bash
python3 $OMD_ROOT/local/lib/python3/cmk_addons/plugins/ticket_system/fix_database.py
```

## API (Optional)

The plugin includes an optional REST API:

```python
from cmk_addons.plugins.ticket_system.api.rest_api import TicketAPI

api = TicketAPI()
tickets = api.get_tickets(status='open')
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

**Jbelkacemi**
- Website: [https://belkacemi.es/](https://belkacemi.es/)
- GitHub: [@jbelkacemi](https://github.com/jbelkacemi)

## Acknowledgments

- [CheckMK](https://checkmk.com/) - The monitoring solution
- The CheckMK community for their documentation and examples

---

Made with love for the CheckMK community
