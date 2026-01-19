#!/usr/bin/env python3
"""
Transform Anki Japanese Core 1000 deck to add randomization fields.
"""

import sqlite3
import re
import genanki
import shutil
import os
import zipfile
from bs4 import BeautifulSoup
from pathlib import Path

# Field separator in Anki notes
FIELD_SEP = '\x1f'

# Data separator for multiple values (use ||| to avoid conflicts with commas in sentences)
DATA_SEP = '|||'

# Comprehensive conjugation meaning mappings
CONJUGATION_MEANINGS = {
    # Verb conjugations
    'dictionary form': '',  # Base form, no modification
    '~masu': '_ (polite)',
    '~te': '_ and...',
    '~ta': '_ (past)',
    '~nai': 'not _',
    '~nakatta': 'not _ (past)',
    '~ba': 'if _',
    'causative': 'make/let someone _',
    'passive': 'be _-ed',
    'imperative': '_ ! (command)',
    'potential': 'can _',
    'volitional': "let's _",

    # i-Adjective conjugations
    '~i+N': '',  # Base form with noun
    '~idesu': '_ (polite)',
    '~kute': '_ and...',
    '~katta': '_ (past)',
    '~kunai': 'not _',
    '~kunakatta': 'not _ (past)',
    '~kereba': 'if _',
    '~i': '',  # Plain form
    '~ku': '_ (adverb)',
}


def extract_text_from_spans(soup_element):
    """Extract plain text from nested span elements containing pitch accent markup."""
    if soup_element is None:
        return ''
    chars = soup_element.find_all('span', class_='char')
    return ''.join([char.get_text() for char in chars])


def parse_pitch_accent_table(html_table):
    """
    Parse the pitch accent HTML table to extract word variants.

    Returns:
        variants: List of variant forms (plain text)
        variants_with_accent: List of variant forms with pitch accent HTML
        variant_meanings: List of meaning templates for each variant
    """
    if not html_table or '<table' not in html_table:
        return [], [], []

    soup = BeautifulSoup(html_table, 'html.parser')
    table = soup.find('table', class_='pitch_accent_table')

    if not table:
        return [], [], []

    variants = []
    variants_with_accent = []
    variant_meanings = []

    rows = table.find_all('tr')
    for row in rows:
        cells = row.find_all('td')
        if len(cells) >= 2:
            conjugation_type = cells[0].get_text().strip()

            # Extract plain text variant
            variant_text = extract_text_from_spans(cells[1])

            # Get the HTML for pitch accent (the entire second cell content)
            variant_html = str(cells[1])

            # Get the meaning template
            meaning_template = CONJUGATION_MEANINGS.get(conjugation_type, '')

            # Skip dictionary form if it's the only entry (nouns, pronouns, etc.)
            if conjugation_type == 'dictionary form' and len(rows) == 1:
                continue

            variants.append(variant_text)
            variants_with_accent.append(variant_html)
            variant_meanings.append(meaning_template)

    return variants, variants_with_accent, variant_meanings


def split_sentences(field_content):
    """Split sentence field by <br><br> separator."""
    if not field_content:
        return []
    return [s.strip() for s in field_content.split('<br><br>') if s.strip()]


def extract_sound_files(audio_field):
    """Extract individual sound file names from [sound:...] tags."""
    if not audio_field:
        return []
    pattern = r'\[sound:(.*?)\]'
    return re.findall(pattern, audio_field)


def transform_note(fields):
    """
    Transform a single note by adding new fields and removing old ones.

    Current fields (indices):
    0: Index
    1: Word
    2: Transliteration
    3: Meaning
    4: Part of Speech
    5: Example Sentence (OLD - will be removed)
    6: Sentence Transliteration (OLD - will be removed)
    7: Sentence Translation (OLD - will be removed)
    8: Word Audio
    9: Sentence Audio (OLD - will be removed)
    10: Pitch Accent URL
    11: Pitch Accent

    New fields to add:
    12: Example Sentences (||| separated)
    13: Sentence Transliterations (||| separated)
    14: Sentence Translations (||| separated)
    15: Sentence Audio Files (||| separated)
    16: Word Variants (||| separated)
    17: Word Variants Pitch Accent (||| separated HTML)
    18: Word Variant Meanings (||| separated)
    """
    # Split existing fields
    split_fields = fields.split(FIELD_SEP)

    # Ensure we have all expected fields
    while len(split_fields) < 12:
        split_fields.append('')

    # Extract data for new fields
    example_sentences = split_sentences(split_fields[5])
    sentence_transliterations = split_sentences(split_fields[6])
    sentence_translations = split_sentences(split_fields[7])
    sentence_audio_list = extract_sound_files(split_fields[9])

    # Skip word audio (first audio file)
    if sentence_audio_list and split_fields[8]:
        word_audio_files = extract_sound_files(split_fields[8])
        # Remove word audio files from sentence audio list
        sentence_audio_list = [f for f in sentence_audio_list if f not in word_audio_files]

    # Parse pitch accent table for variants
    variants, variants_with_accent, variant_meanings = parse_pitch_accent_table(split_fields[11])

    # Create new field list - REMOVE old duplicate fields (5-7, 9)
    new_fields = split_fields[:5] + [  # Keep Index, Word, Transliteration, Meaning, Part of Speech
        split_fields[8],                # Word Audio
        split_fields[10],               # Pitch Accent URL
        split_fields[11],               # Pitch Accent
        DATA_SEP.join(example_sentences),                    # Example Sentences (new)
        DATA_SEP.join(sentence_transliterations),            # Sentence Transliterations (new)
        DATA_SEP.join(sentence_translations),                # Sentence Translations (new)
        DATA_SEP.join(sentence_audio_list),                  # Sentence Audio Files (new)
        DATA_SEP.join(variants),                             # Word Variants (new)
        DATA_SEP.join(variants_with_accent),                 # Word Variants Pitch Accent (new)
        DATA_SEP.join(variant_meanings),                     # Word Variant Meanings (new)
    ]

    return FIELD_SEP.join(new_fields)


def load_template(filename):
    """Load template from external file."""
    template_path = Path(__file__).parent / filename
    with open(template_path, 'r', encoding='utf-8') as f:
        return f.read()


def create_model():
    """Create the Anki model with new fields and templates."""

    model_id = 1437620882056  # Different from original to avoid conflicts

    # Load templates and CSS from external files
    front_template = load_template('template_front.html')
    back_template = load_template('template_back.html')
    css = load_template('template_css.css')

    model = genanki.Model(
        model_id,
        'Japanese Vocabulary (Randomized)',
        fields=[
            {'name': 'Index'},
            {'name': 'Word'},
            {'name': 'Transliteration'},
            {'name': 'Meaning'},
            {'name': 'Part of Speech'},
            {'name': 'Word Audio'},
            {'name': 'Pitch Accent URL'},
            {'name': 'Pitch Accent'},
            {'name': 'Example Sentences'},
            {'name': 'Sentence Transliterations'},
            {'name': 'Sentence Translations'},
            {'name': 'Sentence Audio Files'},
            {'name': 'Word Variants'},
            {'name': 'Word Variants Pitch Accent'},
            {'name': 'Word Variant Meanings'},
        ],
        templates=[
            {
                'name': 'Word -> Meaning (Randomized)',
                'qfmt': front_template,
                'afmt': back_template,
            }
        ],
        css=css
    )

    return model


def main():
    print("Starting deck transformation...")

    # Extract the deck if not already extracted
    input_deck = 'Japanese_Core_1000_Vocab__Pitch_Accent.apkg'
    extract_dir = 'deck_extracted'
    db_path = os.path.join(extract_dir, 'collection.anki2')

    if not os.path.exists(input_deck):
        print(f"Error: Input deck not found: {input_deck}")
        print("Make sure you have the original deck file in the current directory.")
        return

    if not os.path.exists(db_path):
        print(f"Extracting {input_deck}...")

        # Clean up old extraction
        if os.path.exists(extract_dir):
            shutil.rmtree(extract_dir)

        os.makedirs(extract_dir, exist_ok=True)

        with zipfile.ZipFile(input_deck, 'r') as zip_ref:
            zip_ref.extractall(extract_dir)

        print(f"✓ Extracted to {extract_dir}/")
    else:
        print(f"Using existing extraction at {extract_dir}/")

    # Connect to database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Get model info
    cursor.execute("SELECT models, decks FROM col")
    col_data = cursor.fetchone()

    # Get all notes
    cursor.execute("SELECT id, guid, mid, mod, usn, tags, flds, sfld, csum, flags, data FROM notes")
    notes = cursor.fetchall()

    print(f"Found {len(notes)} notes to transform")

    # Create new model
    model = create_model()

    # Create new deck
    deck_id = 2137620882055
    deck = genanki.Deck(deck_id, 'Japanese Core 1000 Vocab (Randomized)')

    # Transform notes
    for i, note_data in enumerate(notes):
        note_id, guid, mid, mod, usn, tags, flds, sfld, csum, flags, data = note_data

        # Transform fields
        new_flds = transform_note(flds)

        # Split into list for genanki
        field_list = new_flds.split(FIELD_SEP)

        # Create genanki note
        note = genanki.Note(
            model=model,
            fields=field_list,
            guid=guid,
        )

        deck.add_note(note)

        if (i + 1) % 100 == 0:
            print(f"Processed {i + 1}/{len(notes)} notes")

    # Copy media files
    print("Copying media files...")
    media_dir = 'deck_extracted'
    media_files = []

    # Get all numbered media files
    for f in os.listdir(media_dir):
        if f.isdigit() or f == '_accent.png':
            media_files.append(os.path.join(media_dir, f))

    print(f"Found {len(media_files)} media files")

    # Create package and write
    output_file = 'Japanese_Core_1000_Randomized.apkg'
    print(f"Writing deck to {output_file}...")

    package = genanki.Package(deck)
    package.media_files = media_files
    package.write_to_file(output_file)

    print(f"✓ Deck transformation complete! Output: {output_file}")
    print(f"\nChanges made:")
    print(f"  • Changed separator from ',' to '|||' to avoid comma conflicts")
    print(f"  • Removed duplicate fields: Example Sentence, Sentence Transliteration, Sentence Translation, Sentence Audio")
    print(f"  • Templates loaded from: template_front.html, template_back.html, template_css.css")

    conn.close()


if __name__ == '__main__':
    main()
