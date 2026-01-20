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


def add_kanji_to_variants(word, transliteration, variants):
    """
    Replace hiragana stems in variants with kanji from the base word.

    Handles both verbs and i-adjectives:
    - Verbs: 行く (いく) → 行きます, 行って
    - i-Adjectives: 多い (おおい) → 多くて, 多かった (removes final い)

    Args:
        word: The base word with kanji (e.g., "行く" or "多い")
        transliteration: The full hiragana reading (e.g., "いく" or "おおい")
        variants: List of variant forms in hiragana (e.g., ["いく", "いきます", ...])

    Returns:
        List of variants with kanji stems where applicable
    """
    if not word or not transliteration or not variants:
        return variants

    # Remove any extra whitespace
    word = word.strip()
    transliteration = transliteration.strip()

    # If the word is all kana (no kanji), return variants as-is
    if word == transliteration:
        return variants

    # Check if this is an i-adjective (ends with い in both word and transliteration)
    is_i_adjective = word.endswith('い') and transliteration.endswith('い') and len(transliteration) > 1

    result = []

    for variant in variants:
        if is_i_adjective:
            # For i-adjectives, the stem excludes the final い
            stem_transliteration = transliteration[:-1]  # Remove final い
            stem_word = word[:-1]  # Remove final い

            # Check if variant starts with the stem (without い)
            if variant.startswith(stem_transliteration):
                # Replace stem with kanji stem, append the conjugation ending
                variant_with_kanji = stem_word + variant[len(stem_transliteration):]
                result.append(variant_with_kanji)
            elif variant == transliteration:
                # Dictionary form - keep the full word with い
                result.append(word)
            else:
                # Doesn't match expected pattern, keep as-is
                result.append(variant)
        else:
            # For verbs and other words, find the longest common prefix
            common_prefix_len = 0
            for i in range(min(len(transliteration), len(variant))):
                if transliteration[i] == variant[i]:
                    common_prefix_len = i + 1
                else:
                    break

            if common_prefix_len > 0:
                # Extract the kanji part from the word that corresponds to the common prefix
                kanji_prefix = word[:common_prefix_len]

                # Replace the hiragana prefix with the kanji prefix
                variant_with_kanji = kanji_prefix + variant[common_prefix_len:]
                result.append(variant_with_kanji)
            else:
                # No common prefix, keep as-is
                result.append(variant)

    return result


def parse_pitch_accent_table(html_table, word='', transliteration=''):
    """
    Parse the pitch accent HTML table to extract word variants.

    Args:
        html_table: HTML table containing pitch accent and conjugations
        word: Base word with kanji (used to add kanji to variants)
        transliteration: Hiragana reading of base word

    Returns:
        variants: List of variant forms (with kanji where applicable)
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

    # Add kanji to variants where applicable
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
    # Pass word and transliteration to add kanji to variants
    variants, variants_with_accent, variant_meanings = parse_pitch_accent_table(
        split_fields[11],
        word=split_fields[1],
        transliteration=split_fields[2]
    )

    # Build new field list (removes old fields 5-7, 9)
    new_fields = split_fields[:5] + [
        split_fields[8],   # Word Audio
        split_fields[10],  # Pitch Accent URL
        split_fields[11],  # Pitch Accent
        DATA_SEP.join(example_sentences),
        DATA_SEP.join(sentence_transliterations),
        DATA_SEP.join(sentence_translations),
        DATA_SEP.join(sentence_audio_list),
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

        # Create genanki note with proper due number (1-indexed for new cards)
        note = genanki.Note(
            model=model,
            fields=field_list,
            guid=guid,
            due=i + 1,  # Set due to card order (1, 2, 3, ...)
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
