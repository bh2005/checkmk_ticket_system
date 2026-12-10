#!/bin/bash
# Manual Install Script for CheckMK Ticket System
# Author: Jbelkacemi - https://belkacemi.es/
# GitHub: https://github.com/jbelkacemi/checkmk_ticket_system
#
# Usage: Run as site user (su - SITENAME)
#        ./scripts/install.sh

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
SRC_DIR="$PROJECT_DIR/src"

echo -e "${BLUE}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  ${GREEN}CheckMK Ticket System - Installer${BLUE}              ║${NC}"
echo -e "${BLUE}║              Version 2.1.0                       ║${NC}"
echo -e "${BLUE}║  Author: Jbelkacemi                              ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════╝${NC}"
echo ""

# Check if running as site user
if [ -z "$OMD_ROOT" ]; then
    echo -e "${RED}Error: OMD_ROOT not set. Please run as CheckMK site user:${NC}"
    echo "  su - SITENAME"
    echo "  $0"
    exit 1
fi

echo -e "${BLUE}Site:${NC} $OMD_SITE"
echo -e "${BLUE}Root:${NC} $OMD_ROOT"
echo ""

echo "Installing..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 1. Backend (lib files)
echo -e "${YELLOW}[1/5]${NC} Installing Python backend..."
TARGET_BACKEND="$OMD_ROOT/local/lib/python3/cmk_addons/plugins/ticket_system"

if [ -d "$TARGET_BACKEND" ]; then
    echo -e "${YELLOW}  → Backing up existing installation...${NC}"
    mv "$TARGET_BACKEND" "${TARGET_BACKEND}.backup.$(date +%Y%m%d_%H%M%S)"
fi

mkdir -p "$TARGET_BACKEND/backend"
mkdir -p "$TARGET_BACKEND/hooks"
mkdir -p "$TARGET_BACKEND/api"
mkdir -p "$TARGET_BACKEND/gui"

cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/__init__.py" "$TARGET_BACKEND/"
cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/backend/"*.py "$TARGET_BACKEND/backend/"
cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/hooks/"*.py "$TARGET_BACKEND/hooks/"
cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/api/"*.py "$TARGET_BACKEND/api/"
cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/gui/"*.py "$TARGET_BACKEND/gui/"

if [ -f "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/fix_database.py" ]; then
    cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/fix_database.py" "$TARGET_BACKEND/"
fi

echo -e "${GREEN}  ✓ Backend installed${NC}"

# 2. GUI plugins
echo -e "${YELLOW}[2/5]${NC} Installing GUI plugins..."
mkdir -p "$OMD_ROOT/local/lib/check_mk/gui/plugins/wato"
mkdir -p "$OMD_ROOT/local/lib/check_mk/gui/plugins/pages"
mkdir -p "$OMD_ROOT/local/lib/check_mk/gui/plugins/sidebar"

cp "$SRC_DIR/gui/plugins/wato/ticket_system.py" "$OMD_ROOT/local/lib/check_mk/gui/plugins/wato/"
cp "$SRC_DIR/gui/plugins/wato/ticket_system_main_module.py" "$OMD_ROOT/local/lib/check_mk/gui/plugins/wato/"
cp "$SRC_DIR/gui/plugins/wato/ticket_system_notification.py" "$OMD_ROOT/local/lib/check_mk/gui/plugins/wato/"
cp "$SRC_DIR/gui/plugins/pages/ticket_system_ajax.py" "$OMD_ROOT/local/lib/check_mk/gui/plugins/pages/"
cp "$SRC_DIR/gui/plugins/sidebar/ticket_system_snap.py" "$OMD_ROOT/local/lib/check_mk/gui/plugins/sidebar/"

echo -e "${GREEN}  ✓ GUI plugins installed${NC}"

# 3. Notification script
echo -e "${YELLOW}[3/5]${NC} Installing notification script..."
mkdir -p "$OMD_ROOT/local/share/check_mk/notifications"
cp "$SRC_DIR/notifications/ticket_system" "$OMD_ROOT/local/share/check_mk/notifications/"
chmod +x "$OMD_ROOT/local/share/check_mk/notifications/ticket_system"
echo -e "${GREEN}  ✓ Notification script installed${NC}"

# 4. Database directory
echo -e "${YELLOW}[4/5]${NC} Setting up database directory..."
mkdir -p "$OMD_ROOT/var/check_mk/ticket_system"
chmod 755 "$OMD_ROOT/var/check_mk/ticket_system"
echo -e "${GREEN}  ✓ Database directory ready${NC}"

# 5. Clear cache & restart
echo -e "${YELLOW}[5/5]${NC} Clearing cache and restarting..."
find "$OMD_ROOT/local/lib/check_mk/gui/plugins/" -name "*.pyc" -delete 2>/dev/null || true
find "$OMD_ROOT/local/lib/check_mk/gui/plugins/" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
find "$OMD_ROOT/local/lib/python3/cmk_addons/" -name "*.pyc" -delete 2>/dev/null || true
find "$OMD_ROOT/local/lib/python3/cmk_addons/" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true

if omd restart apache >/dev/null 2>&1; then
    echo -e "${GREEN}  ✓ Apache restarted${NC}"
else
    echo -e "${YELLOW}  ! Could not restart Apache (try: omd restart apache)${NC}"
fi

echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║       ${BLUE}Installation Complete!${GREEN}                     ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${BLUE}Next Steps:${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${YELLOW}1.${NC} Configure notification rule:"
echo "   Setup > Notifications > Add rule > Method: Ticket System"
echo ""
echo -e "${YELLOW}2.${NC} Access Ticket System from menu:"
echo -e "   ${BLUE}Setup > Events > Ticket System${NC}"
echo ""
echo -e "${YELLOW}3.${NC} Or via direct URL:"
echo -e "   ${BLUE}http://your-server/$OMD_SITE/check_mk/wato.py?mode=ticket_system${NC}"
echo ""
