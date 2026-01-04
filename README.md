# Quip Document Exporter

A Python script to export your Quip documents to local disk, with support for incremental backups.

## Features

- Export all Quip documents or filter by date (e.g., past 1 day)
- Saves documents as HTML files with proper formatting
- Includes metadata (document ID, title, last updated timestamp)
- Rate-limited to be respectful to the API
- Creates export metadata for tracking

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get Your Quip Access Token

1. Visit https://quip.com/dev/token
2. Generate a personal access token
3. Save it securely

### 3. Set Up Authentication

You can provide your token in two ways:

**Option A: Environment Variable (Recommended)**
```bash
export QUIP_ACCESS_TOKEN="your_token_here"
```

**Option B: Command Line Argument**
```bash
python quip_exporter.py --token "your_token_here"
```

## Usage

### Export Documents Updated in Past 1 Day (Default)
```bash
python quip_exporter.py
```

### Export Documents Updated in Past 7 Days
```bash
python quip_exporter.py --days 7
```

### Export All Documents
```bash
python quip_exporter.py --all
```

### Specify Custom Output Directory
```bash
python quip_exporter.py --days 1 --output ~/Documents/quip_backups
```

## Running Daily Automatically

### Option 1: Using cron (macOS/Linux)

1. Make the script executable:
```bash
chmod +x quip_exporter.py
```

2. Edit your crontab:
```bash
crontab -e
```

3. Add this line to run daily at 2 AM:
```
0 2 * * * cd /Users/yxr/Documents/programming/scripts/quip-sync && /usr/bin/python3 quip_exporter.py --days 1 >> /tmp/quip_export.log 2>&1
```

### Option 2: Using launchd (macOS - Recommended)

Create a Launch Agent file at `~/Library/LaunchAgents/com.user.quip-exporter.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.user.quip-exporter</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/Users/yxr/Documents/programming/scripts/quip-sync/quip_exporter.py</string>
        <string>--days</string>
        <string>1</string>
    </array>
    <key>EnvironmentVariables</key>
    <dict>
        <key>QUIP_ACCESS_TOKEN</key>
        <string>YOUR_TOKEN_HERE</string>
    </dict>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>2</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>/tmp/quip-exporter.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/quip-exporter.error.log</string>
</dict>
</plist>
```

Then load it:
```bash
launchctl load ~/Library/LaunchAgents/com.user.quip-exporter.plist
```

### Option 3: Simple Shell Script

Create `run_daily_export.sh`:

```bash
#!/bin/bash
cd /Users/yxr/Documents/programming/scripts/quip-sync
export QUIP_ACCESS_TOKEN="your_token_here"
python3 quip_exporter.py --days 1
```

Make it executable and run it via cron or launchd.

## Output Format

Exported documents are saved as:
```
{timestamp}_{document_id}_{title}.html
```

For example:
```
20260103_ABC123XYZ_Project_Roadmap_2025.html
```

Each export also generates an `export_metadata.json` file with details about all exported documents.

## Security Note

Keep your access token secure! Never commit it to version control. Use environment variables or secure credential storage.

## Troubleshooting

### "No access token provided"
Make sure you've set the `QUIP_ACCESS_TOKEN` environment variable or provided `--token` argument.

### "Could not authenticate"
Your token may be invalid or expired. Generate a new one at https://quip.com/dev/token

### Rate limiting
The script includes built-in rate limiting. If you have thousands of documents, exports may take a while.

## API Limits

- The Quip API returns up to 100 threads per request
- The script handles pagination automatically
- Built-in delays prevent hitting rate limits
