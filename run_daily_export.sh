#!/bin/bash
#
# Daily Quip Document Export Script
#
# This script exports Quip documents updated in the past 24 hours.
# To use:
#   1. chmod +x run_daily_export.sh
#   2. Set QUIP_ACCESS_TOKEN below or as an environment variable
#   3. Run manually or schedule with cron/launchd
#

# Navigate to script directory
cd "$(dirname "$0")"

# Set your Quip access token here (or leave empty to use environment variable)
# Get token from: https://quip.com/dev/token
QUIP_ACCESS_TOKEN="${QUIP_ACCESS_TOKEN:-}"

# Export documents from the past 1 day
if [ -z "$QUIP_ACCESS_TOKEN" ]; then
    echo "Error: QUIP_ACCESS_TOKEN not set!"
    echo "Set it in this script or as an environment variable."
    exit 1
fi

# Run the export
echo "Starting Quip export at $(date)"
python3 quip_exporter.py --days 1
echo "Export completed at $(date)"
