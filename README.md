# Quip Document Exporter

> **Salesforce is retiring Quip.** If you still have content in Quip, you can
> use this Python script to bulk-export all of your documents to local HTML
> files before access goes away. See the official
> [Quip retirement notice](https://help.salesforce.com/s/articleView?id=001182777&type=1)
> for timelines.

A Python script to export your Quip documents to local disk, with support for incremental backups.

## Features

- Export **all** Quip documents in your account, or filter by date (e.g., past 1 day)
- Saves documents as standalone HTML files with proper formatting (preserves Chinese / Unicode titles)
- Stable filenames keyed by document title — re-running overwrites instead of creating duplicates
- Detects renames and disambiguates same-title collisions via a hidden `.quip_index.json`
- Includes metadata (document ID, title, last updated timestamp)
- Rate-limited to be respectful to the Quip API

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

## Output Format

Exported documents are saved as HTML files directly in the output
directory:

```
{output}/
├── {title}.html
└── .quip_index.json
```

For example:

```
quip_exports/Travel Plan.html
```

Filenames are keyed by the document title, so re-exporting an existing
document overwrites the previous file instead of creating duplicates.
A hidden `.quip_index.json` maps each Quip document ID to its current
filename so that:

- If a document's title changes, the old file is deleted on the next
  export.
- If two different documents share the same title, the second one is
  saved with a short ID suffix to disambiguate (e.g. `Notes (KFUAAA).html`).

Each export also generates an `export_metadata.json` file with details about all exported documents.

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
