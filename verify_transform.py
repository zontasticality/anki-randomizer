#!/usr/bin/env python3
"""Verify the transformation by examining a few notes."""

import sqlite3

FIELD_SEP = '\x1f'
FIELD_NAMES = [
    'Index',
    'Word',
    'Transliteration',
    'Meaning',
    'Part of Speech',
    'Example Sentence',
    'Sentence Transliteration',
    'Sentence Translation',
    'Word Audio',
    'Sentence Audio',
    'Pitch Accent URL',
    'Pitch Accent',
    'Example Sentences',              # NEW
    'Sentence Transliterations',       # NEW
    'Sentence Translations',           # NEW
    'Sentence Audio Files',            # NEW
    'Word Variants',                   # NEW
    'Word Variants Pitch Accent',      # NEW
    'Word Variant Meanings',           # NEW
]

conn = sqlite3.connect('test_deck/collection.anki2')
cursor = conn.cursor()

cursor.execute("SELECT flds FROM notes LIMIT 3")
notes = cursor.fetchall()

for i, (flds,) in enumerate(notes):
    print(f"\n{'='*80}")
    print(f"NOTE {i+1}")
    print('='*80)

    fields = flds.split(FIELD_SEP)

    for j, (name, value) in enumerate(zip(FIELD_NAMES, fields)):
        # Truncate long values
        display_value = value[:200] + '...' if len(value) > 200 else value
        print(f"{j:2d}. {name:30s}: {display_value}")

    print()

conn.close()
