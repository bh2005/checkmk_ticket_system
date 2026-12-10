# Build MKP package for CheckMK Ticket System (Windows PowerShell)
# Author: Jbelkacemi - https://belkacemi.es/
# GitHub: https://github.com/jbelkacemi/checkmk_ticket_system
# Run: .\scripts\build_mkp.ps1

$ErrorActionPreference = "Stop"

$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
$PROJECT_DIR = Split-Path -Parent $SCRIPT_DIR
$PACKAGE_NAME = "ticket_system"
$VERSION = "2.1.0"
$BUILD_DIR = Join-Path $PROJECT_DIR "build"
$MKP_FILE = Join-Path $PROJECT_DIR "${PACKAGE_NAME}-${VERSION}.mkp"
$SRC_DIR = Join-Path $PROJECT_DIR "src"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  CheckMK Ticket System - MKP Builder" -ForegroundColor Green
Write-Host "  Version $VERSION" -ForegroundColor Cyan
Write-Host "  Author: Jbelkacemi" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Clean previous build
Write-Host "[1/6] Cleaning previous build..." -ForegroundColor Yellow
if (Test-Path $BUILD_DIR) { Remove-Item -Recurse -Force $BUILD_DIR }
if (Test-Path $MKP_FILE) { Remove-Item -Force $MKP_FILE }
Write-Host "  OK - Clean" -ForegroundColor Green

# Create directory structure
Write-Host "[2/6] Creating directory structure..." -ForegroundColor Yellow
$dirs = @(
    "gui/plugins/wato",
    "gui/plugins/pages",
    "gui/plugins/sidebar",
    "lib/python3/cmk_addons/plugins/ticket_system/backend",
    "lib/python3/cmk_addons/plugins/ticket_system/hooks",
    "lib/python3/cmk_addons/plugins/ticket_system/api",
    "lib/python3/cmk_addons/plugins/ticket_system/gui",
    "notifications",
    "package"
)
foreach ($dir in $dirs) {
    New-Item -ItemType Directory -Force -Path (Join-Path $BUILD_DIR $dir) | Out-Null
}
Write-Host "  OK - Directories created" -ForegroundColor Green

# Copy files
Write-Host "[3/6] Copying files..." -ForegroundColor Yellow

# GUI files
Copy-Item "$SRC_DIR/gui/plugins/wato/ticket_system.py" "$BUILD_DIR/gui/plugins/wato/"
Copy-Item "$SRC_DIR/gui/plugins/wato/ticket_system_main_module.py" "$BUILD_DIR/gui/plugins/wato/"
Copy-Item "$SRC_DIR/gui/plugins/wato/ticket_system_notification.py" "$BUILD_DIR/gui/plugins/wato/"
Copy-Item "$SRC_DIR/gui/plugins/pages/ticket_system_ajax.py" "$BUILD_DIR/gui/plugins/pages/"
Copy-Item "$SRC_DIR/gui/plugins/sidebar/ticket_system_snap.py" "$BUILD_DIR/gui/plugins/sidebar/"

# Lib files
Copy-Item "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/__init__.py" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/"
Copy-Item "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/backend/*.py" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/backend/"
Copy-Item "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/hooks/*.py" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/hooks/"
Copy-Item "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/api/*.py" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/api/"
Copy-Item "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/gui/*.py" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/gui/"

# Fix database script
if (Test-Path "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/fix_database.py") {
    Copy-Item "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/fix_database.py" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/"
}

# Diagnose script
if (Test-Path "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/diagnose.sh") {
    Copy-Item "$SRC_DIR/lib/python3/cmk_addons/plugins/ticket_system/diagnose.sh" "$BUILD_DIR/lib/python3/cmk_addons/plugins/ticket_system/"
}

# Notification files
Copy-Item "$SRC_DIR/notifications/ticket_system" "$BUILD_DIR/notifications/"

Write-Host "  OK - Files copied" -ForegroundColor Green

# Create package info
Write-Host "[4/6] Creating package info..." -ForegroundColor Yellow

$infoPython = @'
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
'@

[System.IO.File]::WriteAllText("$BUILD_DIR/package/info", $infoPython, [System.Text.UTF8Encoding]::new($false))
Write-Host "  OK - info file created" -ForegroundColor Green

# Create nested tar files using Python
Write-Host "[5/6] Creating nested tar archives..." -ForegroundColor Yellow

$pythonScript = @"
import tarfile
import os

build_dir = r'$BUILD_DIR'
package_dir = os.path.join(build_dir, 'package')

# Create gui.tar
os.chdir(os.path.join(build_dir, 'gui'))
with tarfile.open(os.path.join(package_dir, 'gui.tar'), 'w') as tar:
    tar.add('plugins')
print('  OK - gui.tar created')

# Create lib.tar
os.chdir(os.path.join(build_dir, 'lib'))
with tarfile.open(os.path.join(package_dir, 'lib.tar'), 'w') as tar:
    tar.add('python3')
print('  OK - lib.tar created')

# Create notifications.tar
os.chdir(os.path.join(build_dir, 'notifications'))
with tarfile.open(os.path.join(package_dir, 'notifications.tar'), 'w') as tar:
    tar.add('ticket_system')
print('  OK - notifications.tar created')
"@

python -c $pythonScript

Write-Host "  OK - Tar archives created" -ForegroundColor Green

# Create MKP (tar.gz)
Write-Host "[6/6] Building MKP package..." -ForegroundColor Yellow

$mkpScript = @"
import tarfile
import os

package_dir = r'$BUILD_DIR\package'
mkp_file = r'$MKP_FILE'

os.chdir(package_dir)
with tarfile.open(mkp_file, 'w:gz') as tar:
    tar.add('info')
    tar.add('gui.tar')
    tar.add('lib.tar')
    tar.add('notifications.tar')

print('Package created successfully')
"@

python -c $mkpScript

if (-not (Test-Path $MKP_FILE)) {
    Write-Host "  ERROR - Failed to create MKP" -ForegroundColor Red
    exit 1
}

Write-Host "  OK - MKP created" -ForegroundColor Green

# Cleanup
Remove-Item -Recurse -Force $BUILD_DIR

# Show file size
$fileSize = (Get-Item $MKP_FILE).Length / 1KB
Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  Build Completed Successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Package: $MKP_FILE" -ForegroundColor Cyan
Write-Host "Size: $([math]::Round($fileSize, 2)) KB" -ForegroundColor Cyan
Write-Host ""
Write-Host "Author: Jbelkacemi" -ForegroundColor White
Write-Host "Web: https://belkacemi.es/" -ForegroundColor White
Write-Host "GitHub: https://github.com/jbelkacemi" -ForegroundColor White
Write-Host ""
Write-Host "Installation:" -ForegroundColor Cyan
Write-Host "----------------------------------------"
Write-Host ""
Write-Host "Option 1: Web Interface" -ForegroundColor Yellow
Write-Host "  Setup > Maintenance > Extension packages > Upload package"
Write-Host ""
Write-Host "Option 2: Command line (CheckMK 2.3+)" -ForegroundColor Yellow
Write-Host "  su - SITENAME"
Write-Host "  mkp add /tmp/ticket_system-${VERSION}.mkp"
Write-Host "  mkp enable ticket_system 2.1.0"
Write-Host ""
Write-Host "After install:" -ForegroundColor Yellow
Write-Host "  1. Create database: mkdir -p `$OMD_ROOT/var/check_mk/ticket_system"
Write-Host "  2. Restart: omd restart apache"
Write-Host "  3. Access: Setup > Events > Ticket System"
Write-Host ""
