#!/bin/bash
# Diagnostic script for CheckMK Ticket System
# Author: Jbelkacemi - https://belkacemi.es/
# Run as site user: su - SITENAME && ./diagnose.sh

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  ${GREEN}CheckMK Ticket System - Diagnostics${BLUE}            ║${NC}"
echo -e "${BLUE}║              Version 2.1.0                       ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════╝${NC}"
echo ""

# Check if running as site user
if [ -z "$OMD_ROOT" ]; then
    echo -e "${RED}Error: OMD_ROOT not set. Run as CheckMK site user:${NC}"
    echo "  su - SITENAME"
    echo "  ./diagnose.sh"
    exit 1
fi

echo -e "${BLUE}Site:${NC} $OMD_SITE"
echo -e "${BLUE}Root:${NC} $OMD_ROOT"
echo ""

ERRORS=0

# 1. Check installed files
echo -e "${YELLOW}[1/8]${NC} Checking installed files..."

# Backend
BACKEND_DIR="$OMD_ROOT/local/lib/python3/cmk_addons/plugins/ticket_system"
if [ -d "$BACKEND_DIR" ]; then
    echo -e "${GREEN}  ✓ Backend directory exists${NC}"

    # Check key files
    for file in "__init__.py" "backend/ticket_manager.py" "backend/database.py" "backend/models.py"; do
        if [ -f "$BACKEND_DIR/$file" ]; then
            echo -e "${GREEN}    ✓ $file${NC}"
        else
            echo -e "${RED}    ✗ Missing: $file${NC}"
            ((ERRORS++))
        fi
    done
else
    echo -e "${RED}  ✗ Backend directory not found: $BACKEND_DIR${NC}"
    ((ERRORS++))
fi

# GUI files
GUI_DIR="$OMD_ROOT/local/lib/check_mk/gui/plugins/plugins"
for file in "wato/ticket_system.py" "wato/ticket_system_main_module.py" "pages/ticket_system_ajax.py"; do
    if [ -f "$GUI_DIR/$file" ]; then
        echo -e "${GREEN}  ✓ GUI: $file${NC}"
    else
        echo -e "${RED}  ✗ Missing GUI: $file${NC}"
        ((ERRORS++))
    fi
done

# Notification script
NOTIFY_SCRIPT="$OMD_ROOT/local/share/check_mk/notifications/ticket_system"
if [ -f "$NOTIFY_SCRIPT" ]; then
    if [ -x "$NOTIFY_SCRIPT" ]; then
        echo -e "${GREEN}  ✓ Notification script (executable)${NC}"
    else
        echo -e "${YELLOW}  ! Notification script exists but not executable${NC}"
        echo -e "${YELLOW}    Fix: chmod +x $NOTIFY_SCRIPT${NC}"
    fi
else
    echo -e "${YELLOW}  ! Notification script not found (optional)${NC}"
fi
echo ""

# 2. Check Python syntax
echo -e "${YELLOW}[2/8]${NC} Checking Python syntax..."
SYNTAX_OK=true
for pyfile in "$GUI_DIR/wato/ticket_system.py" "$GUI_DIR/wato/ticket_system_main_module.py" "$GUI_DIR/pages/ticket_system_ajax.py"; do
    if [ -f "$pyfile" ]; then
        if python3 -m py_compile "$pyfile" 2>/dev/null; then
            echo -e "${GREEN}  ✓ $(basename $pyfile)${NC}"
        else
            echo -e "${RED}  ✗ Syntax error in $(basename $pyfile)${NC}"
            python3 -m py_compile "$pyfile"
            SYNTAX_OK=false
            ((ERRORS++))
        fi
    fi
done

if [ "$SYNTAX_OK" = true ]; then
    echo -e "${GREEN}  ✓ All syntax OK${NC}"
fi
echo ""

# 3. Check backend modules import
echo -e "${YELLOW}[3/8]${NC} Checking backend module imports..."
python3 << 'PYEOF'
import sys
import os

omd_root = os.environ.get('OMD_ROOT', '')
sys.path.insert(0, os.path.join(omd_root, 'local/lib/python3'))

errors = []

try:
    from cmk_addons.plugins.ticket_system.backend.ticket_manager import TicketManager
    print('  \033[0;32m✓ TicketManager\033[0m')
except Exception as e:
    print(f'  \033[0;31m✗ TicketManager: {e}\033[0m')
    errors.append(str(e))

try:
    from cmk_addons.plugins.ticket_system.backend.models import TicketStatus, TicketPriority
    print('  \033[0;32m✓ Models (TicketStatus, TicketPriority)\033[0m')
except Exception as e:
    print(f'  \033[0;31m✗ Models: {e}\033[0m')
    errors.append(str(e))

try:
    from cmk_addons.plugins.ticket_system.backend.database import TicketDatabase
    print('  \033[0;32m✓ Database\033[0m')
except Exception as e:
    print(f'  \033[0;31m✗ Database: {e}\033[0m')
    errors.append(str(e))

if errors:
    sys.exit(1)
PYEOF

if [ $? -ne 0 ]; then
    ((ERRORS++))
fi
echo ""

# 4. Check database directory and file
echo -e "${YELLOW}[4/8]${NC} Checking database..."
DB_DIR="$OMD_ROOT/var/check_mk/ticket_system"
DB_FILE="$DB_DIR/tickets.db"

if [ -d "$DB_DIR" ]; then
    echo -e "${GREEN}  ✓ Database directory exists${NC}"

    if [ -f "$DB_FILE" ]; then
        echo -e "${GREEN}  ✓ Database file exists${NC}"

        # Check for UNIQUE constraint bug
        HAS_BUG=$(sqlite3 "$DB_FILE" "SELECT sql FROM sqlite_master WHERE type='table' AND name='tickets'" 2>/dev/null | grep -c "UNIQUE(host_name, service_description, status)" || echo "0")
        if [ "$HAS_BUG" -gt 0 ]; then
            echo -e "${RED}  ✗ UNIQUE constraint bug detected!${NC}"
            echo -e "${YELLOW}    This prevents closing multiple tickets for same host/service${NC}"
            echo -e "${YELLOW}    Fix: python3 $BACKEND_DIR/fix_database.py${NC}"
            ((ERRORS++))
        else
            echo -e "${GREEN}  ✓ Database schema OK (no UNIQUE constraint bug)${NC}"
        fi

        # Check schema version
        SCHEMA_VER=$(sqlite3 "$DB_FILE" "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1" 2>/dev/null || echo "unknown")
        echo -e "${BLUE}  Schema version: $SCHEMA_VER${NC}"

        # Count tickets
        TICKET_COUNT=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM tickets" 2>/dev/null || echo "0")
        OPEN_COUNT=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM tickets WHERE status='open'" 2>/dev/null || echo "0")
        echo -e "${BLUE}  Total tickets: $TICKET_COUNT (Open: $OPEN_COUNT)${NC}"
    else
        echo -e "${YELLOW}  ! Database file not found (will be created on first use)${NC}"
    fi
else
    echo -e "${RED}  ✗ Database directory not found: $DB_DIR${NC}"
    echo -e "${YELLOW}    Fix: mkdir -p $DB_DIR && chmod 755 $DB_DIR${NC}"
    ((ERRORS++))
fi
echo ""

# 5. Check file permissions
echo -e "${YELLOW}[5/8]${NC} Checking file permissions..."
PERM_OK=true

# Check GUI file permissions
for file in "$GUI_DIR/wato/ticket_system.py" "$GUI_DIR/pages/ticket_system_ajax.py"; do
    if [ -f "$file" ]; then
        if [ -r "$file" ]; then
            echo -e "${GREEN}  ✓ Readable: $(basename $file)${NC}"
        else
            echo -e "${RED}  ✗ Not readable: $file${NC}"
            PERM_OK=false
            ((ERRORS++))
        fi
    fi
done

# Check database directory permissions
if [ -d "$DB_DIR" ]; then
    if [ -w "$DB_DIR" ]; then
        echo -e "${GREEN}  ✓ Database directory writable${NC}"
    else
        echo -e "${RED}  ✗ Database directory not writable${NC}"
        PERM_OK=false
        ((ERRORS++))
    fi
fi
echo ""

# 6. Check web.log for recent errors
echo -e "${YELLOW}[6/8]${NC} Checking web.log for ticket-related errors..."
WEB_LOG="$OMD_ROOT/var/log/web.log"
if [ -f "$WEB_LOG" ]; then
    RECENT_ERRORS=$(tail -100 "$WEB_LOG" 2>/dev/null | grep -i "ticket" | grep -i "error\|exception\|traceback" | tail -5)
    if [ -n "$RECENT_ERRORS" ]; then
        echo -e "${YELLOW}  Recent errors found:${NC}"
        echo "$RECENT_ERRORS" | while read line; do
            echo -e "${RED}    $line${NC}"
        done
    else
        echo -e "${GREEN}  ✓ No recent ticket-related errors${NC}"
    fi
else
    echo -e "${YELLOW}  ! web.log not found${NC}"
fi
echo ""

# 7. Clear Python cache
echo -e "${YELLOW}[7/8]${NC} Clearing Python cache..."
find "$OMD_ROOT/local/lib/check_mk/gui/plugins/" -name "*.pyc" -delete 2>/dev/null
find "$OMD_ROOT/local/lib/check_mk/gui/plugins/" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null
find "$OMD_ROOT/local/lib/python3/cmk_addons/" -name "*.pyc" -delete 2>/dev/null
find "$OMD_ROOT/local/lib/python3/cmk_addons/" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null
echo -e "${GREEN}  ✓ Cache cleared${NC}"
echo ""

# 8. Restart Apache
echo -e "${YELLOW}[8/8]${NC} Restarting Apache..."
if omd restart apache >/dev/null 2>&1; then
    echo -e "${GREEN}  ✓ Apache restarted${NC}"
else
    echo -e "${YELLOW}  ! Could not restart Apache (try manually: omd restart apache)${NC}"
fi
echo ""

# Summary
echo -e "${BLUE}╔══════════════════════════════════════════════════╗${NC}"
if [ $ERRORS -eq 0 ]; then
    echo -e "${BLUE}║  ${GREEN}Diagnostics Complete - No errors found!${BLUE}         ║${NC}"
else
    echo -e "${BLUE}║  ${RED}Diagnostics Complete - $ERRORS error(s) found${BLUE}          ║${NC}"
fi
echo -e "${BLUE}╚══════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${BLUE}Access Ticket System:${NC}"
echo "  Menu: Setup > Events > Ticket System"
echo "  URL:  http://your-server/$OMD_SITE/check_mk/wato.py?mode=ticket_system"
echo ""

if [ $ERRORS -gt 0 ]; then
    echo -e "${YELLOW}Troubleshooting:${NC}"
    echo "  1. Check full web.log: tail -100 $OMD_ROOT/var/log/web.log"
    echo "  2. Reinstall plugin if files are missing"
    echo "  3. Run fix_database.py if database errors"
    echo ""
    exit 1
fi

exit 0
