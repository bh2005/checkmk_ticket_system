#!/bin/bash
# Build MKP package for CheckMK Ticket System
# Author: Jbelkacemi - https://belkacemi.es/
# GitHub: https://github.com/jbelkacemi/checkmk_ticket_system

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
PACKAGE_NAME="ticket_system"
VERSION="2.1.0"
BUILD_DIR="$PROJECT_DIR/build"
MKP_FILE="$PROJECT_DIR/${PACKAGE_NAME}-${VERSION}.mkp"

echo -e "${BLUE}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  ${GREEN}CheckMK Ticket System - MKP Builder${BLUE}            ║${NC}"
echo -e "${BLUE}║              Version ${VERSION}                        ║${NC}"
echo -e "${BLUE}║  Author: Jbelkacemi                              ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════╝${NC}"
echo ""

# Clean previous build
echo -e "${YELLOW}[1/6]${NC} Cleaning previous build..."
rm -rf "$BUILD_DIR"
rm -f "$MKP_FILE"
echo -e "${GREEN}  ✓ Clean${NC}"

# Create directory structure for nested tars
echo -e "${YELLOW}[2/6]${NC} Creating directory structure..."
mkdir -p "$BUILD_DIR/gui/plugins/wato"
mkdir -p "$BUILD_DIR/gui/plugins/pages"
mkdir -p "$BUILD_DIR/gui/plugins/sidebar"
mkdir -p "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/backend"
mkdir -p "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/hooks"
mkdir -p "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/api"
mkdir -p "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/gui"
mkdir -p "$BUILD_DIR/notifications"
mkdir -p "$BUILD_DIR/package"
echo -e "${GREEN}  ✓ Directories created${NC}"

# Copy files from src/
echo -e "${YELLOW}[3/6]${NC} Copying files..."

SRC_DIR="$PROJECT_DIR/src"

# GUI files (goes into gui.tar)
cp "$SRC_DIR/gui/plugins/wato/ticket_system.py" "$BUILD_DIR/gui/plugins/wato/"
cp "$SRC_DIR/gui/plugins/wato/ticket_system_main_module.py" "$BUILD_DIR/gui/plugins/wato/"
cp "$SRC_DIR/gui/plugins/wato/ticket_system_notification.py" "$BUILD_DIR/gui/plugins/wato/"
cp "$SRC_DIR/gui/plugins/pages/ticket_system_ajax.py" "$BUILD_DIR/gui/plugins/pages/"
cp "$SRC_DIR/gui/plugins/sidebar/ticket_system_snap.py" "$BUILD_DIR/gui/plugins/sidebar/"

# Lib files (goes into lib.tar)
cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/__init__.py" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/"
cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/backend/"*.py "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/backend/"
cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/hooks/"*.py "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/hooks/"
cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/api/"*.py "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/api/"
cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/gui/"*.py "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/gui/"

# Fix database script (if exists)
if [ -f "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/fix_database.py" ]; then
    cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/fix_database.py" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/"
fi

# Diagnose script (if exists)
if [ -f "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/diagnose.sh" ]; then
    cp "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/diagnose.sh" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/"
    chmod +x "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/diagnose.sh"
fi

# Notification files (goes into notifications.tar)
cp "$SRC_DIR/notifications/ticket_system" "$BUILD_DIR/notifications/"
chmod +x "$BUILD_DIR/notifications/ticket_system"

echo -e "${GREEN}  ✓ Files copied${NC}"

# Create package info (Python dict format - required by mkp)
echo -e "${YELLOW}[4/6]${NC} Creating info file..."
cat > "$BUILD_DIR/package/info" << 'EOF'
{'author': 'Jbelkacemi',
 'description': 'Internal ticket system for CheckMK. Automatically creates, tracks, and closes tickets based on monitoring alerts. Features include auto-refresh dashboard (30s AJAX), color-coded priorities, comment system, and full history tracking.',
 'download_url': 'https://github.com/jbelkacemi/checkmk_ticket_system',
 'files': {'gui': ['plugins/wato/ticket_system.py',
                   'plugins/wato/ticket_system_main_module.py',
                   'plugins/wato/ticket_system_notification.py',
                   'plugins/pages/ticket_system_ajax.py',
                   'plugins/sidebar/ticket_system_snap.py'],
           'lib': ['python3/cmk_addons/plugins/ticket_system/__init__.py',
                   'python3/cmk_addons/plugins/ticket_system/fix_database.py',
                   'python3/cmk_addons/plugins/ticket_system/diagnose.sh',
                   'python3/cmk_addons/plugins/ticket_system/backend/__init__.py',
                   'python3/cmk_addons/plugins/ticket_system/backend/config.py',
                   'python3/cmk_addons/plugins/ticket_system/backend/database.py',
                   'python3/cmk_addons/plugins/ticket_system/backend/models.py',
                   'python3/cmk_addons/plugins/ticket_system/backend/ticket_manager.py',
                   'python3/cmk_addons/plugins/ticket_system/hooks/__init__.py',
                   'python3/cmk_addons/plugins/ticket_system/hooks/event_handler.py',
                   'python3/cmk_addons/plugins/ticket_system/api/__init__.py',
                   'python3/cmk_addons/plugins/ticket_system/api/rest_api.py',
                   'python3/cmk_addons/plugins/ticket_system/gui/__init__.py'],
           'notifications': ['ticket_system']},
 'name': 'ticket_system',
 'title': 'Ticket System',
 'version': '2.1.0',
 'version.min_required': '2.3.0p1',
 'version.packaged': '2.4.0p1'}
EOF
echo -e "${GREEN}  ✓ info file created${NC}"

# Create nested tar files
echo -e "${YELLOW}[5/6]${NC} Creating nested tar archives..."

# gui.tar (uncompressed)
cd "$BUILD_DIR/gui"
tar -cf "$BUILD_DIR/package/gui.tar" plugins
echo -e "${GREEN}  ✓ gui.tar created${NC}"

# lib.tar (uncompressed)
cd "$BUILD_DIR/lib"
tar -cf "$BUILD_DIR/package/lib.tar" python3
echo -e "${GREEN}  ✓ lib.tar created${NC}"

# notifications.tar (uncompressed)
cd "$BUILD_DIR/notifications"
tar -cf "$BUILD_DIR/package/notifications.tar" ticket_system
echo -e "${GREEN}  ✓ notifications.tar created${NC}"

# Create MKP (tar.gz containing info and all .tar files)
echo -e "${YELLOW}[6/6]${NC} Building MKP package..."
cd "$BUILD_DIR/package"
tar -czf "$MKP_FILE" info gui.tar lib.tar notifications.tar
cd "$PROJECT_DIR"

# Show file size
FILE_SIZE=$(du -h "$MKP_FILE" | cut -f1)
echo -e "${GREEN}  ✓ MKP created ($FILE_SIZE)${NC}"

# Cleanup
rm -rf "$BUILD_DIR"

echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║       ${BLUE}Build Completed Successfully!${GREEN}              ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${BLUE}Package:${NC} $MKP_FILE"
echo ""
echo -e "${BLUE}Author:${NC} Jbelkacemi"
echo -e "${BLUE}Web:${NC} https://belkacemi.es/"
echo -e "${BLUE}GitHub:${NC} https://github.com/jbelkacemi"
echo ""
echo -e "${BLUE}Installation:${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo -e "${YELLOW}Option 1:${NC} Web Interface"
echo "  Setup > Maintenance > Extension packages > Upload package"
echo ""
echo -e "${YELLOW}Option 2:${NC} Command line (CheckMK 2.3+)"
echo "  su - SITENAME"
echo "  mkp add /tmp/${PACKAGE_NAME}-${VERSION}.mkp"
echo "  mkp enable ${PACKAGE_NAME} ${VERSION}"
echo ""
echo -e "${YELLOW}After install:${NC}"
echo "  1. Create database directory: mkdir -p \$OMD_ROOT/var/check_mk/ticket_system"
echo "  2. Restart: omd restart apache"
echo "  3. Access: Setup > Events > Ticket System"
echo ""
