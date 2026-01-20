#!/usr/bin/env python3
"""
Update Anki deck templates without losing progress.

This script updates only the card templates (HTML/CSS/JavaScript) for users
who already have the deck imported and want to get new features without reimporting.
"""

import sqlite3
import json
import os
import sys
from pathlib import Path


MODEL_ID = '1437620882056'
MODEL_NAME = 'Japanese Vocabulary (Randomized)'


def find_anki_collection():
    """Find the Anki collection database."""
    home = Path.home()

    # Common Anki data locations
    locations = [
        home / 'Library' / 'Application Support' / 'Anki2',  # macOS
        home / 'AppData' / 'Roaming' / 'Anki2',  # Windows
        home / '.local' / 'share' / 'Anki2',  # Linux
    ]

    for base_path in locations:
        if base_path.exists():
            # Find profiles
            profiles = [d for d in base_path.iterdir() if d.is_dir() and (d / 'collection.anki2').exists()]

            if len(profiles) == 1:
                return profiles[0] / 'collection.anki2'
            elif len(profiles) > 1:
                print("Multiple Anki profiles found:")
                for i, profile in enumerate(profiles, 1):
                    print(f"  {i}. {profile.name}")

                choice = input("\nEnter profile number: ").strip()
                try:
                    idx = int(choice) - 1
                    if 0 <= idx < len(profiles):
                        return profiles[idx] / 'collection.anki2'
                except ValueError:
                    pass

                print("Invalid choice")
                sys.exit(1)

    return None


def load_template(filename):
    """Load template from external file."""
    template_path = Path(__file__).parent / filename
    if not template_path.exists():
        print(f"Error: Template file not found: {filename}")
        sys.exit(1)

    with open(template_path, 'r', encoding='utf-8') as f:
        return f.read()


def backup_collection(collection_path):
    """Create a backup of the collection."""
    backup_path = collection_path.parent / f"{collection_path.name}.backup"

    if backup_path.exists():
        # Keep multiple backups
        i = 1
        while (backup_path.parent / f"{collection_path.name}.backup.{i}").exists():
            i += 1
        backup_path = backup_path.parent / f"{collection_path.name}.backup.{i}"

    import shutil
    shutil.copy2(collection_path, backup_path)
    print(f"✓ Created backup: {backup_path}")
    return backup_path


def update_templates(collection_path):
    """Update templates in the Anki collection."""
    print(f"Opening collection: {collection_path}")

    # Create backup first
    backup_path = backup_collection(collection_path)

    # Connect to database
    conn = sqlite3.connect(collection_path)
    cursor = conn.cursor()

    try:
        # Get models JSON
        cursor.execute("SELECT models FROM col")
        models_json = cursor.fetchone()

        if not models_json:
            print("Error: No models found in collection")
            return False

        models = json.loads(models_json[0])

        # Find our model
        if MODEL_ID not in models:
            print(f"Error: Model '{MODEL_NAME}' (ID: {MODEL_ID}) not found in collection")
            print(f"\nAvailable models:")
            for model_id, model_data in models.items():
                print(f"  - {model_data['name']} (ID: {model_id})")
            return False

        print(f"✓ Found model: {models[MODEL_ID]['name']}")

        # Load new templates
        print("Loading new templates...")
        front_template = load_template('template_front.html')
        back_template = load_template('template_back.html')
        css = load_template('template_css.css')

        # Update model
        print("Updating templates...")
        models[MODEL_ID]['tmpls'][0]['qfmt'] = front_template
        models[MODEL_ID]['tmpls'][0]['afmt'] = back_template
        models[MODEL_ID]['css'] = css

        # Update modification timestamp
        import time
        models[MODEL_ID]['mod'] = int(time.time())

        # Write back to database
        cursor.execute("UPDATE col SET models = ?", (json.dumps(models),))

        # Update the collection modification time
        cursor.execute("UPDATE col SET mod = ?", (int(time.time() * 1000),))

        conn.commit()
        print("✓ Templates updated successfully!")

        return True

    except Exception as e:
        print(f"Error updating templates: {e}")
        print(f"Your backup is safe at: {backup_path}")
        return False

    finally:
        conn.close()


def main():
    print("=" * 70)
    print("Anki Deck Template Updater")
    print("=" * 70)
    print()
    print("This script will update your card templates while preserving all")
    print("study progress, scheduling data, and review history.")
    print()

    # Check if Anki is running
    print("⚠️  IMPORTANT: Close Anki before running this script!")
    response = input("\nHave you closed Anki? (yes/no): ").strip().lower()

    if response not in ('yes', 'y'):
        print("\nPlease close Anki and run this script again.")
        sys.exit(0)

    print()

    # Find collection
    print("Searching for Anki collection...")
    collection_path = find_anki_collection()

    if not collection_path:
        print("\nError: Could not find Anki collection.")
        print("\nPlease specify the path manually:")
        print("  python update_templates.py /path/to/collection.anki2")
        sys.exit(1)

    if len(sys.argv) > 1:
        collection_path = Path(sys.argv[1])
        if not collection_path.exists():
            print(f"Error: File not found: {collection_path}")
            sys.exit(1)

    print()

    # Update templates
    success = update_templates(collection_path)

    print()
    if success:
        print("=" * 70)
        print("✓ Update complete!")
        print("=" * 70)
        print()
        print("You can now:")
        print("  1. Reopen Anki")
        print("  2. Check that your cards display correctly")
        print("  3. Sync to AnkiWeb if you use multiple devices")
        print()
    else:
        print("=" * 70)
        print("✗ Update failed")
        print("=" * 70)
        print()
        print("Your collection was not modified. The backup remains safe.")
        print()


if __name__ == '__main__':
    main()
