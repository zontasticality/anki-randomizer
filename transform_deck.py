#!/usr/bin/env python3
"""
Transform Anki Japanese Core 1000 deck to add randomization fields.
"""

import sqlite3
import re
import genanki
import shutil
import os
from bs4 import BeautifulSoup
from pathlib import Path

# Field separator in Anki notes
FIELD_SEP = '\x1f'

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
    Transform a single note by adding new fields.

    Current fields (indices):
    0: Index
    1: Word
    2: Transliteration
    3: Meaning
    4: Part of Speech
    5: Example Sentence
    6: Sentence Transliteration
    7: Sentence Translation
    8: Word Audio
    9: Sentence Audio
    10: Pitch Accent URL
    11: Pitch Accent

    New fields to add:
    12: Example Sentences (comma-separated)
    13: Sentence Transliterations (comma-separated)
    14: Sentence Translations (comma-separated)
    15: Sentence Audio Files (comma-separated)
    16: Word Variants (comma-separated)
    17: Word Variants Pitch Accent (comma-separated HTML)
    18: Word Variant Meanings (comma-separated)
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

    # Create new fields (comma-separated)
    new_fields = split_fields[:12] + [
        ','.join(example_sentences),                    # 12: Example Sentences
        ','.join(sentence_transliterations),            # 13: Sentence Transliterations
        ','.join(sentence_translations),                # 14: Sentence Translations
        ','.join(sentence_audio_list),                  # 15: Sentence Audio Files
        ','.join(variants),                             # 16: Word Variants
        '|||'.join(variants_with_accent),               # 17: Word Variants Pitch Accent (using ||| as separator to avoid conflict with HTML)
        ','.join(variant_meanings),                     # 18: Word Variant Meanings
    ]

    return FIELD_SEP.join(new_fields)


def create_model():
    """Create the Anki model with new fields and templates."""

    model_id = 1437620882056  # Different from original to avoid conflicts

    model = genanki.Model(
        model_id,
        'Japanese Vocabulary (Randomized)',
        fields=[
            {'name': 'Index'},
            {'name': 'Word'},
            {'name': 'Transliteration'},
            {'name': 'Meaning'},
            {'name': 'Part of Speech'},
            {'name': 'Example Sentence'},
            {'name': 'Sentence Transliteration'},
            {'name': 'Sentence Translation'},
            {'name': 'Word Audio'},
            {'name': 'Sentence Audio'},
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
                'qfmt': '''<div id="word" lang="ja">
{{Word}}
<div style='font-size: 20px;' id="sentence"></div>
</div>

<script>
(() => {
  const F = ["Chigfont","Corporate Logo Rounded","Dejima Mincho R227","HGRKK","JKG M 3","mmrCensus v4 sh mif","M PLUS 2c Light","N Chifont"];
  const pick = F[Math.floor(Math.random()*F.length)];
  window._jpFont = pick;

  try { localStorage.setItem('_jpFont_', pick); } catch(e){}

  const el = document.getElementById('word');
  if(el) { el.style.fontFamily = `'${pick}', sans-serif`; el.setAttribute('data-jp-font', pick); }
})();

var writingModes = ["horizontal-tb", "vertical-rl"];
var alignments = ["center","right"];
var randomWritingMode;
var randomAlignment;

if(globalThis.onUpdateHook) {
  randomWritingMode = writingModes[Math.floor(Math.random() * writingModes.length)];
  randomAlignment = alignments[Math.floor(Math.random() * alignments.length)];
  document.documentElement.style.setProperty('--writing-mode', randomWritingMode);
  document.documentElement.style.setProperty('--alignment', randomAlignment);
}

// Sentence randomization
(() => {
  const sentences = `{{Example Sentences}}`.split(',');
  if (sentences.length > 0 && sentences[0]) {
    const idx = Math.floor(Math.random() * sentences.length);
    window._sentenceIdx = idx;
    document.getElementById('sentence').textContent = sentences[idx];
  }
})();
</script>''',
                'afmt': '''<div lang="ja" id="furigana">
<div class="shuffle" id="furigana-word">
{{Word}}
</div>

{{#Pitch Accent}}
    <br><div style='font-size: 24px' id="pitch-accent-display"></div>
{{/Pitch Accent}}

<div style='font-size: 25px; padding-bottom:20px' id="meaning-display">{{Meaning}}</div>
<div style='font-size: 25px;' id="sentence-display"></div>
<div style='font-size: 25px; padding-bottom:10px' id="sentence-meaning-display"></div>

<div id="audio-display"></div>

<script>
(() => {
  let pick = null;
  try { pick = localStorage.getItem('_jpFont_'); } catch(e){}

  const el = document.getElementById('furigana');
  if(el) el.style.fontFamily = `'${pick}', sans-serif`;
})();

// Handle word variant randomization
(() => {
  const variants = `{{Word Variants}}`.split(',').filter(v => v.trim());
  const variantAccents = `{{Word Variants Pitch Accent}}`.split('|||').filter(v => v.trim());
  const variantMeanings = `{{Word Variant Meanings}}`.split(',');

  if (variants.length > 0) {
    // 50% chance to show variant
    if (Math.random() < 0.5 && variants.length > 1) {
      // Pick random variant (skip dictionary form at index 0)
      const idx = Math.floor(Math.random() * (variants.length - 1)) + 1;

      document.getElementById('furigana-word').textContent = variants[idx];

      if (variantAccents[idx]) {
        document.getElementById('pitch-accent-display').innerHTML = variantAccents[idx];
      }

      // Transform meaning based on template
      const meaning = `{{Meaning}}`;
      const template = variantMeanings[idx] || '';
      if (template) {
        const transformedMeaning = template.replace('_', meaning);
        document.getElementById('meaning-display').textContent = transformedMeaning;
      }
    } else if (variantAccents.length > 0) {
      // Show dictionary form pitch accent
      document.getElementById('pitch-accent-display').innerHTML = variantAccents[0] || `{{Pitch Accent}}`;
    }
  }
})();

// Display selected sentence (from front)
(() => {
  const idx = window._sentenceIdx || 0;
  const sentences = `{{Example Sentences}}`.split(',');
  const transliterations = `{{Sentence Transliterations}}`.split(',');
  const translations = `{{Sentence Translations}}`.split(',');
  const audioFiles = `{{Sentence Audio Files}}`.split(',');

  if (sentences[idx]) {
    document.getElementById('sentence-display').textContent = sentences[idx];
  }

  if (transliterations[idx]) {
    // Show transliteration in smaller text above translation
    const transDiv = document.createElement('div');
    transDiv.style.fontSize = '20px';
    transDiv.style.color = '#666';
    transDiv.textContent = transliterations[idx];
    document.getElementById('sentence-meaning-display').appendChild(transDiv);
  }

  if (translations[idx]) {
    document.getElementById('sentence-meaning-display').appendChild(document.createTextNode(translations[idx]));
  }

  // Add audio
  const audioDiv = document.getElementById('audio-display');
  if (audioFiles[idx]) {
    audioDiv.innerHTML = `{{Word Audio}}` + `[sound:${audioFiles[idx]}]`;
  } else {
    audioDiv.innerHTML = `{{Word Audio}}`;
  }
})();
</script>
</div>''',
            }
        ],
        css='''.card {
 font-family: aozora mincho;
 font-size: 20px;
 text-align: center;
 color: black;
 background-color: white;
}

span.accent_plain{
    border-top: solid 1px;
    padding-top:1px;
}

span.accent_top{
    color:red;
    border-top: solid red 1px;
    padding-top:1px;
    background-image: url(_accent.png);
    background-repeat: no-repeat;
    background-position: right top;
}

.pitch_accent_table{
	display: inline-table;
	text-align: left;
	border-spacing: 10px;
}'''
    )

    return model


def main():
    print("Starting deck transformation...")

    # Connect to database
    db_path = 'deck_extracted/collection.anki2'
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

    conn.close()


if __name__ == '__main__':
    main()
