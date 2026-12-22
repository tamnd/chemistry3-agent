#!/usr/bin/env bash
# Unload the hourly release of Chemistry 3.0 and remove its plist. The state folder, status.tsv and the logs stay.
set -euo pipefail
label=com.chemistry3.hourly-release
launchctl bootout "gui/$(id -u)/$label" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/$label.plist"
echo "uninstall: $label removed"
