#!/usr/bin/env python3
"""
Transform Anki Japanese Core 1000-6000 decks to add randomization fields.
Combines all 6 decks into a single 6000-card deck.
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

# Input deck files (each contains 1000 cards)
INPUT_DECKS = [
    'Japanese_Core_1000_Vocab__Pitch_Accent.apkg',
    'Japanese_Core_2000_Vocab__Pitch_Accent.apkg',
    'Japanese_Core_3000_Vocab__Pitch_Accent.apkg',
    'Japanese_Core_4000_Vocab__Pitch_Accent.apkg',
    'Japanese_Core_5000_Vocab__Pitch_Accent.apkg',
    'Japanese_Core_6000_Vocab__Pitch_Accent.apkg',
]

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


def add_kanji_to_variants(word, transliteration, variants):
    """
    Replace hiragana stems in variants with kanji from the base word.

    Handles both verbs and i-adjectives:
    - Verbs: 行く (いく) → 行きます, 行って
    - i-Adjectives: 多い (おおい) → 多くて, 多かった (removes final い)
    """
    if not word or not transliteration or not variants:
        return variants

    word = word.strip()
    transliteration = transliteration.strip()

    if word == transliteration:
        return variants

    is_i_adjective = word.endswith('い') and transliteration.endswith('い') and len(transliteration) > 1

    result = []

    for variant in variants:
        if is_i_adjective:
            stem_transliteration = transliteration[:-1]
            stem_word = word[:-1]

            if variant.startswith(stem_transliteration):
                variant_with_kanji = stem_word + variant[len(stem_transliteration):]
                result.append(variant_with_kanji)
            elif variant == transliteration:
                result.append(word)
            else:
                result.append(variant)
        else:
            common_prefix_len = 0
            for i in range(min(len(transliteration), len(variant))):
                if transliteration[i] == variant[i]:
                    common_prefix_len = i + 1
                else:
                    break

            if common_prefix_len > 0:
                kanji_prefix = word[:common_prefix_len]
                variant_with_kanji = kanji_prefix + variant[common_prefix_len:]
                result.append(variant_with_kanji)
            else:
                result.append(variant)

    return result


def parse_pitch_accent_table(html_table, word='', transliteration=''):
    """Parse the pitch accent HTML table to extract word variants."""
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
            variant_text = extract_text_from_spans(cells[1])
            variant_html = str(cells[1])
            meaning_template = CONJUGATION_MEANINGS.get(conjugation_type, '')

            if conjugation_type == 'dictionary form' and len(rows) == 1:
                continue

            variants.append(variant_text)
            variants_with_accent.append(variant_html)
            variant_meanings.append(meaning_template)

    variants = add_kanji_to_variants(word, transliteration, variants)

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
    """Transform a note: extract data, split multi-value fields, remove duplicates."""
    split_fields = fields.split(FIELD_SEP)
    while len(split_fields) < 12:
        split_fields.append('')

    # Extract multi-value data
    example_sentences = split_sentences(split_fields[5])
    sentence_transliterations = split_sentences(split_fields[6])
    sentence_translations = split_sentences(split_fields[7])
    sentence_audio_list = extract_sound_files(split_fields[9])

    # Remove word audio from sentence audio list
    if sentence_audio_list and split_fields[8]:
        word_audio_files = extract_sound_files(split_fields[8])
        sentence_audio_list = [f for f in sentence_audio_list if f not in word_audio_files]

    # Extract word variants from pitch accent table
    variants, variants_with_accent, variant_meanings = parse_pitch_accent_table(
        split_fields[11],
        word=split_fields[1],
        transliteration=split_fields[2]
    )

    # Store audio as plain filenames (NOT [sound:] tags) for new Audio() playback
    # This avoids Anki's auto-play queue which plays ALL [sound:] tags
    word_audio_files = extract_sound_files(split_fields[8])
    word_audio_filename = word_audio_files[0] if word_audio_files else ''

    # Build new field list (removes old fields 5-7, 9)
    new_fields = split_fields[:5] + [
        word_audio_filename,  # Word Audio as plain filename for new Audio()
        split_fields[10],  # Pitch Accent URL
        split_fields[11],  # Pitch Accent
        DATA_SEP.join(example_sentences),
        DATA_SEP.join(sentence_transliterations),
        DATA_SEP.join(sentence_translations),
        DATA_SEP.join(sentence_audio_list),  # Plain filenames for new Audio()
        DATA_SEP.join(variants),
        DATA_SEP.join(variants_with_accent),
        DATA_SEP.join(variant_meanings),
    ]

    return FIELD_SEP.join(new_fields)


def load_template(filename):
    """Load template from external file."""
    template_path = Path(__file__).parent / filename
    with open(template_path, 'r', encoding='utf-8') as f:
        return f.read()


def create_model():
    """Create the Anki model with new fields and templates."""

    model_id = 1437620882056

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


def extract_deck(deck_path, extract_dir):
    """Extract a deck to a directory."""
    if os.path.exists(extract_dir):
        shutil.rmtree(extract_dir)
    os.makedirs(extract_dir, exist_ok=True)

    with zipfile.ZipFile(deck_path, 'r') as zip_ref:
        zip_ref.extractall(extract_dir)

    return os.path.join(extract_dir, 'collection.anki2')


def main():
    print("Starting deck transformation...")
    print(f"Processing {len(INPUT_DECKS)} decks to create 6000-card combined deck\n")

    # Check all input decks exist
    missing = [d for d in INPUT_DECKS if not os.path.exists(d)]
    if missing:
        print("Error: Missing input deck files:")
        for m in missing:
            print(f"  - {m}")
        return

    # Create new model
    model = create_model()

    # Create new deck
    deck_id = 2137620882055
    deck = genanki.Deck(deck_id, 'Japanese Core 6000 Vocab (Randomized)')

    all_media_files = []
    total_notes = 0
    seen_guids = set()

    for deck_idx, input_deck in enumerate(INPUT_DECKS):
        deck_num = (deck_idx + 1) * 1000
        print(f"Processing {input_deck}...")

        extract_dir = f'deck_extracted_{deck_num}'
        db_path = extract_deck(input_deck, extract_dir)

        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Get all notes
        cursor.execute("SELECT id, guid, mid, mod, usn, tags, flds, sfld, csum, flags, data FROM notes")
        notes = cursor.fetchall()

        print(f"  Found {len(notes)} notes")

        # Transform notes
        for i, note_data in enumerate(notes):
            note_id, guid, mid, mod, usn, tags, flds, sfld, csum, flags, data = note_data

            # Skip duplicates (in case decks overlap)
            if guid in seen_guids:
                continue
            seen_guids.add(guid)

            # Transform fields
            new_flds = transform_note(flds)

            # Split into list for genanki
            field_list = new_flds.split(FIELD_SEP)

            # Create genanki note with proper due number
            note = genanki.Note(
                model=model,
                fields=field_list,
                guid=guid,
                due=total_notes + 1,
            )

            deck.add_note(note)
            total_notes += 1

        # Collect media files
        for f in os.listdir(extract_dir):
            filepath = os.path.join(extract_dir, f)
            if os.path.isfile(filepath) and (f.isdigit() or f.endswith('.png')):
                all_media_files.append(filepath)

        conn.close()
        print(f"  ✓ Processed, total notes so far: {total_notes}")

    print(f"\nTotal unique notes: {total_notes}")
    print(f"Total media files: {len(all_media_files)}")

    # Create package and write
    output_file = 'Japanese_Core_6000_Randomized.apkg'
    print(f"Writing deck to {output_file}...")

    package = genanki.Package(deck)
    package.media_files = all_media_files
    package.write_to_file(output_file)

    # Cleanup extracted directories
    print("Cleaning up temporary files...")
    for deck_idx in range(len(INPUT_DECKS)):
        deck_num = (deck_idx + 1) * 1000
        extract_dir = f'deck_extracted_{deck_num}'
        if os.path.exists(extract_dir):
            shutil.rmtree(extract_dir)

    print(f"\n✓ Deck transformation complete! Output: {output_file}")
    print(f"\nDeck contains {total_notes} cards with:")
    print(f"  • Randomized sentence selection (changes daily)")
    print(f"  • 50% chance of conjugated word variants")
    print(f"  • Random font and layout on front side")
    print(f"  • Proper kanji in verb/adjective conjugations")


if __name__ == '__main__':
    main()
