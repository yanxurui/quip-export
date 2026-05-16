#!/usr/bin/env python3
"""
Quip Document Exporter

This script exports Quip documents to local disk, optionally filtering by
documents updated in the past N days.

Usage:
    python quip_exporter.py --all                    # Export all documents
    python quip_exporter.py --days 1                 # Export docs from past 1 day
    python quip_exporter.py --days 7 --output ./backup  # Custom output directory
"""

import os
import sys
import time
import json
import argparse
from datetime import datetime, timedelta
from pathlib import Path
import requests


class QuipClient:
    """Minimal Quip API client for exporting documents."""

    BASE_URL = "https://platform.quip.com/1"
    MAX_THREADS_PER_REQUEST = 50  # Quip API limit for threads/recent endpoint

    def __init__(self, access_token):
        self.access_token = access_token
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {access_token}"
        })

    def _make_request(self, endpoint, params=None):
        """Make a request to the Quip API."""
        url = f"{self.BASE_URL}/{endpoint}"
        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error making request to {endpoint}: {e}")
            return None

    def get_authenticated_user(self):
        """Get information about the authenticated user."""
        return self._make_request("users/current")

    def get_recent_threads(self, max_updated_usec=None, count=None):
        """
        Get recently updated threads.

        Args:
            max_updated_usec: Only return threads updated before this timestamp (microseconds)
            count: Number of threads to return (default: MAX_THREADS_PER_REQUEST)
        """
        if count is None:
            count = self.MAX_THREADS_PER_REQUEST
        params = {"count": min(count, self.MAX_THREADS_PER_REQUEST)}
        if max_updated_usec:
            params["max_updated_usec"] = max_updated_usec

        return self._make_request("threads/recent", params=params)

    def get_thread(self, thread_id):
        """Get full thread/document details including HTML content."""
        return self._make_request(f"threads/{thread_id}")

    def get_folder(self, folder_id):
        """Get folder details."""
        return self._make_request(f"folders/{folder_id}")


def sanitize_filename(filename):
    """Sanitize a string to be used as a filename."""
    # Replace or remove invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    # Remove leading/trailing spaces and dots
    filename = filename.strip('. ')
    # Limit length
    if len(filename) > 200:
        filename = filename[:200]
    return filename or "untitled"


INDEX_FILENAME = ".quip_index.json"


def _load_index(output_dir):
    """Load the thread_id → base_name index used to detect renames/collisions."""
    index_path = output_dir / INDEX_FILENAME
    if not index_path.exists():
        return {}
    try:
        with open(index_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"  ! Could not read index {index_path}: {e}; starting fresh")
        return {}


def _save_index(output_dir, index):
    """Persist the thread_id → base_name index."""
    index_path = output_dir / INDEX_FILENAME
    try:
        with open(index_path, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False, sort_keys=True)
    except OSError as e:
        print(f"  ! Could not write index {index_path}: {e}")


def _pick_base_name(safe_title, thread_id, index):
    """
    Choose a base filename for this thread.

    Defaults to the (sanitized) title. If a different thread already owns
    that name in the index, append a short suffix derived from the thread
    ID to disambiguate without ever putting the full ID in the name.
    """
    candidate = safe_title
    owner = next((tid for tid, name in index.items() if name == candidate), None)
    if owner is None or owner == thread_id:
        return candidate
    suffix = thread_id[:6]
    return f"{safe_title} ({suffix})"


def export_document(client, thread, output_dir, index):
    """
    Export a single document to disk as HTML.

    Files are named ``{title}.html``. The ``index`` dict (mapping
    ``thread_id`` → ``base_name``) is consulted to delete the previous
    file when a document's title changes and to disambiguate name
    collisions between different documents.

    Args:
        client: QuipClient instance
        thread: Thread/document dict from API (structure: {"thread": {...}, "html": "...", ...})
        output_dir: Output directory for HTML files
        index: Mutable dict of thread_id → base_name, updated in place
    """
    thread_id = thread['thread']['id']
    title = thread['thread'].get('title', 'Untitled')

    # Get full thread content if not already included
    if 'html' not in thread:
        print(f"  Fetching full content for: {title}")
        full_thread = client.get_thread(thread_id)
        if not full_thread:
            print(f"  Error: Could not fetch full content for {title}")
            return False
        thread = full_thread

    safe_title = sanitize_filename(title)
    base_name = _pick_base_name(safe_title, thread_id, index)
    html_filename = f"{base_name}.html"
    html_path = output_dir / html_filename

    # If this thread was previously exported under a different name, remove the old file
    previous_base = index.get(thread_id)
    if previous_base and previous_base != base_name:
        stale = output_dir / f"{previous_base}.html"
        if stale.exists():
            try:
                stale.unlink()
                print(f"  - Removed stale: {stale.name}")
            except OSError as e:
                print(f"  ! Could not remove stale file {stale.name}: {e}")

    html_content = thread.get('html', '')

    # Wrap HTML in a complete document
    full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            max-width: 800px;
            margin: 40px auto;
            padding: 20px;
            line-height: 1.6;
        }}
        h1, h2, h3 {{ color: #333; }}
        code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }}
        pre {{ background: #f4f4f4; padding: 12px; border-radius: 4px; overflow-x: auto; }}
    </style>
</head>
<body>
    {html_content}
</body>
</html>"""

    try:
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(full_html)
        index[thread_id] = base_name
        print(f"  ✓ Exported: {html_filename}")
        return True
    except Exception as e:
        print(f"  ✗ Error saving {html_filename}: {e}")
        return False


def export_all_documents(client, output_dir, days=None):
    """
    Export all documents or documents updated in the past N days.

    Args:
        client: QuipClient instance
        output_dir: Output directory path
        days: Number of days to look back (None for all documents)
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load the persistent index used to detect renames and collisions
    index = _load_index(output_dir)

    # Calculate timestamp threshold if filtering by days
    max_updated_usec = None
    if days is not None:
        cutoff_date = datetime.now() - timedelta(days=days)
        # Convert to microseconds since epoch
        min_updated_usec = int(cutoff_date.timestamp() * 1000000)
        print(f"Exporting documents updated since {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        min_updated_usec = None
        print("Exporting all documents")

    print(f"Output directory: {output_dir}\n")

    # Fetch documents in batches
    all_threads = []
    batch_count = 0

    while True:
        batch_count += 1
        print(f"Fetching batch {batch_count}...")

        result = client.get_recent_threads(max_updated_usec=max_updated_usec)

        if not result:
            print("Error fetching threads")
            break

        # API returns a dict: {thread_id: thread_data, ...}
        # Each thread_data has structure: {"thread": {...}, "html": "...", "user_ids": [...], ...}
        threads_dict = result
        if not threads_dict:
            break

        # Convert dict values to list
        threads_list = list(threads_dict.values())

        # Sort by updated_usec (most recent first) to maintain order
        threads_list.sort(key=lambda t: t['thread']['updated_usec'], reverse=True)

        # Filter by date if specified
        filtered_threads = []
        for thread in threads_list:
            thread_updated = thread['thread']['updated_usec']

            if min_updated_usec is None or thread_updated >= min_updated_usec:
                filtered_threads.append(thread)
            elif min_updated_usec is not None:
                # Threads are ordered by updated time, so we can stop here
                break

        all_threads.extend(filtered_threads)

        # If we got fewer than MAX_THREADS_PER_REQUEST threads or we've filtered out older threads, we're done
        if len(threads_dict) < QuipClient.MAX_THREADS_PER_REQUEST or (min_updated_usec and len(filtered_threads) < len(threads_list)):
            break

        # Update max_updated_usec for pagination (use the oldest thread in this batch)
        if threads_list:
            max_updated_usec = threads_list[-1]['thread']['updated_usec']

        # Be nice to the API
        time.sleep(0.5)

    print(f"\nFound {len(all_threads)} document(s) to export\n")

    # Export each document
    success_count = 0
    for i, thread in enumerate(all_threads, 1):
        title = thread['thread'].get('title', 'Untitled')
        print(f"[{i}/{len(all_threads)}] Processing: {title}")
        if export_document(client, thread, output_dir, index):
            success_count += 1

        # Rate limiting
        if i < len(all_threads):
            time.sleep(0.3)

    # Persist the updated index for the next run
    _save_index(output_dir, index)

    print(f"Export complete!")
    print(f"  Successfully exported: {success_count}/{len(all_threads)} documents")
    print(f"  Output directory: {output_dir}")

    # Save metadata
    metadata = {
        "export_date": datetime.now().isoformat(),
        "total_documents": len(all_threads),
        "successful_exports": success_count,
        "filter_days": days,
        "documents": [
            {
                "id": t['thread']['id'],
                "title": t['thread'].get('title', 'Untitled'),
                "updated": datetime.fromtimestamp(t['thread']['updated_usec'] / 1000000).isoformat()
            }
            for t in all_threads
        ]
    }

    metadata_file = output_dir / "export_metadata.json"
    with open(metadata_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2)
    print(f"Metadata saved to: {metadata_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Export Quip documents to local disk",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "--token",
        help="Quip API access token (or set QUIP_ACCESS_TOKEN env variable)"
    )
    parser.add_argument(
        "--days",
        type=int,
        help="Export documents updated in the past N days (e.g., --days 1 for past 24 hours)"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Export all documents (ignores --days)"
    )
    parser.add_argument(
        "--output",
        default="./quip_exports",
        help="Output directory for exported documents (default: ./quip_exports)"
    )

    args = parser.parse_args()

    # Get access token
    access_token = args.token or os.environ.get("QUIP_ACCESS_TOKEN")

    if not access_token:
        print("Error: No access token provided!")
        print("\nYou can provide a token in two ways:")
        print("  1. Use --token argument: python quip_exporter.py --token YOUR_TOKEN")
        print("  2. Set environment variable: export QUIP_ACCESS_TOKEN=YOUR_TOKEN")
        print("\nTo get a token, visit: https://quip.com/dev/token")
        sys.exit(1)

    # Determine days filter
    if args.all:
        days = None
    elif args.days:
        days = args.days
    else:
        # Default to past 1 day if neither --all nor --days specified
        days = 1

    # Create client
    client = QuipClient(access_token)

    # Verify authentication
    print("Verifying authentication...")
    user = client.get_authenticated_user()
    if not user:
        print("Error: Could not authenticate with provided token")
        sys.exit(1)

    print(f"Authenticated as: {user['name']} (ID: {user['id']})\n")

    # Export documents
    export_all_documents(client, args.output, days)


if __name__ == "__main__":
    main()
