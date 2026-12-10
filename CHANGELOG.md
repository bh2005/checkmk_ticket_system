# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Sidebar snap-in "Ticket System" with ticket statistics (open/closed, last 24 hours, open tickets by priority), auto-refresh every 30 seconds and links to the dashboard

### Fixed
- Database path in `install.sh`, `fix_database.py` and the MKP build hints: `$OMD_ROOT/var/check_mk/ticket_system/` (where the backend stores `tickets.db`) instead of `$OMD_ROOT/var/ticket_system/`; `fix_database.py` without an argument now finds the database

## [2.1.0] - 2026-01-30

### Added
- Auto-refresh table every 30 seconds via AJAX (no page reload)
- Pause/Resume refresh button with visual indicator
- Menu integration: Setup > Events > Ticket System
- MKP package support for easy installation
- Database auto-migration system
- Schema versioning

### Fixed
- UNIQUE constraint bug that prevented closing tickets with same host/service
- HTML rendering issues in AJAX responses
- Sidebar visibility when viewing tickets

### Changed
- Improved table rendering using CheckMK's native `table_element`
- Better error handling and logging

## [2.0.0] - 2026-01-15

### Added
- Portable installation (no hardcoded paths)
- Clean package structure
- Universal installer script
- Multi-site compatibility
- Host/Service clickable links to CheckMK views
- Comment system for tickets
- Enhanced filtering (by status, priority, host)
- Color-coded priorities and statuses
- Full history tracking

### Changed
- Complete rewrite of the plugin architecture
- Migrated to `cmk_addons.plugins` namespace
- Improved database schema

## [1.0.0] - 2026-01-01

### Added
- Initial release
- Basic ticket creation from alerts
- Web dashboard for ticket management
- SQLite database storage
- Status management (open, closed)
- Priority levels (urgent, critical, high, medium, low)

---

## Version History Summary

| Version | Date | Highlights |
|---------|------|------------|
| 2.1.0 | 2026-01-30 | AJAX auto-refresh, menu integration, MKP support |
| 2.0.0 | 2026-01-15 | Complete rewrite, multi-site support, comments |
| 1.0.0 | 2026-01-01 | Initial release |
