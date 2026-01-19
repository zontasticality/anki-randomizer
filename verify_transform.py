#!/usr/bin/env python3
"""Verify the transformation by examining a few notes."""

import sqlite3
import os
import zipfile
import shutil

FIELD_SEP = '\x1f'
FIELD_NAMES = [
    'Index',
    'Word',
    'Transliteration',
    'Meaning',
    'Part of Speech',
    'Word Audio',
    'Pitch Accent URL',
    'Pitch Accent',
    'Example Sentences',              # NEW (||| separated)
    'Sentence Transliterations',      # NEW (||| separated)
    'Sentence Translations',          # NEW (||| separated)
    'Sentence Audio Files',           # NEW (||| separated)
    'Word Variants',                  # NEW (||| separated)
    'Word Variants Pitch Accent',     # NEW (||| separated)
    'Word Variant Meanings',          # NEW (||| separated)
]

def main():
    # Check for transformed deck
    transformed_deck = 'Japanese_Core_1000_Randomized.apkg'
    extract_dir = 'test_deck'
    db_path = os.path.join(extract_dir, 'collection.anki2')

    if not os.path.exists(transformed_deck):
        print(f"Error: Transformed deck not found: {transformed_deck}")
        print("\nPlease run transform_deck.py first:")
        print("  python transform_deck.py")
        return

    # Extract if needed
    if not os.path.exists(db_path):
        print(f"Extracting {transformed_deck}...")

        # Clean up old extraction
        if os.path.exists(extract_dir):
            shutil.rmtree(extract_dir)

        os.makedirs(extract_dir, exist_ok=True)

        with zipfile.ZipFile(transformed_deck, 'r') as zip_ref:
            zip_ref.extractall(extract_dir)

        print(f"✓ Extracted to {extract_dir}/\n")
    else:
        print(f"Using existing extraction at {extract_dir}/\n")

    # Connect and verify
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT flds FROM notes LIMIT 3")
    notes = cursor.fetchall()

    for i, (flds,) in enumerate(notes):
        print(f"{'='*80}")
        print(f"NOTE {i+1}")
        print('='*80)

        fields = flds.split(FIELD_SEP)

        for j, (name, value) in enumerate(zip(FIELD_NAMES, fields)):
            # Truncate long values
            display_value = value[:200] + '...' if len(value) > 200 else value
            print(f"{j:2d}. {name:30s}: {display_value}")

        # Show separator usage for multi-value fields
        if len(fields) > 8:
            print("\n--- Multi-value Field Analysis ---")
            for idx, name in [(8, 'Example Sentences'), (11, 'Sentence Audio Files'),
                              (12, 'Word Variants'), (14, 'Word Variant Meanings')]:
                if idx < len(fields) and fields[idx]:
                    parts = fields[idx].split('|||')
                    print(f"{name}: {len(parts)} items")
                    for pi, part in enumerate(parts[:3]):  # Show first 3
                        print(f"  [{pi}] {part[:80]}")
                    if len(parts) > 3:
                        print(f"  ... ({len(parts) - 3} more)")

        print()

    conn.close()
    print(f"✓ Verification complete! Examined {len(notes)} notes.")

if __name__ == '__main__':
    main()
