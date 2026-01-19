# Anki Deck Randomizer - Implementation Summary

## Overview

This project transforms the "Japanese Core 1000 Vocab (Pitch Accent)" Anki deck to add randomization features for sentences and word variants. The transformed deck randomly displays:

1. **One of multiple example sentences** on each card review
2. **Word conjugations/variants** (50% chance) with corresponding pitch accents and modified meanings

## What Was Implemented

### New Fields Added

The transformation adds 7 new fields to each note:

| Field # | Field Name | Description |
|---------|-----------|-------------|
| 12 | Example Sentences | Comma-separated list of Japanese sentences |
| 13 | Sentence Transliterations | Comma-separated list of romanized sentences |
| 14 | Sentence Translations | Comma-separated list of English translations |
| 15 | Sentence Audio Files | Comma-separated list of audio file names (without [sound:] tags) |
| 16 | Word Variants | Comma-separated list of conjugated forms (plain text) |
| 17 | Word Variants Pitch Accent | HTML pitch accent markup for each variant (separated by `|||`) |
| 18 | Word Variant Meanings | Templates for transforming base meaning (e.g., "_ (polite)", "not _") |

### Card Template Features

#### Front Side
- Random font selection from 8 Japanese fonts
- Random writing mode (horizontal-tb or vertical-rl)
- Random sentence selection from available sentences
- Displays base word form

#### Back Side
- **Sentence Randomization**: Shows the same sentence picked on the front
- **Word Variant Randomization**:
  - 50% chance to show a random conjugated form instead of dictionary form
  - Automatically displays corresponding pitch accent
  - Transforms meaning based on conjugation type
- Shows sentence transliteration and translation for selected sentence
- Plays appropriate audio file for selected sentence

### Conjugation Mappings

Comprehensive mappings for all conjugation types:

**Verbs:**
- `~masu` → "_ (polite)"
- `~te` → "_ and..."
- `~ta` → "_ (past)"
- `~nai` → "not _"
- `~nakatta` → "not _ (past)"
- `~ba` → "if _"
- `causative` → "make/let someone _"
- `passive` → "be _-ed"
- `imperative` → "_ ! (command)"
- `potential` → "can _"
- `volitional` → "let's _"

**i-Adjectives:**
- `~idesu` → "_ (polite)"
- `~kute` → "_ and..."
- `~katta` → "_ (past)"
- `~kunai` → "not _"
- `~kunakatta` → "not _ (past)"
- `~kereba` → "if _"
- `~ku` → "_ (adverb)"

**Nouns/Pronouns:**
- No variants (variant fields left empty)

## Files

- `transform_deck.py` - Main transformation script
- `verify_transform.py` - Verification script to check transformed notes
- `Japanese_Core_1000_Randomized.apkg` - Output deck (87MB)

## Usage

### Running the Transformation

```bash
# Activate virtual environment
source .venv/bin/activate

# Run transformation
python transform_deck.py
```

### Re-running the Transformation

If you need to modify the transformation:

1. Edit `transform_deck.py`
2. Delete the old output: `rm Japanese_Core_1000_Randomized.apkg`
3. Re-run: `python transform_deck.py`

### Verifying the Output

```bash
source .venv/bin/activate
python verify_transform.py
```

This will display the first 3 notes with all fields, including the new randomization fields.

## Technical Details

### Data Extraction Process

1. **Sentence Splitting**: Original fields used `<br><br>` as separator
2. **Audio Extraction**: Regex pattern `\[sound:(.*?)\]` extracts filenames
3. **Pitch Accent Parsing**: BeautifulSoup extracts conjugations from HTML tables
4. **Variant Text Extraction**: Recursively extracts text from nested `<span class="char">` elements

### JavaScript Randomization

The card template uses client-side JavaScript to:
- Store selected sentence index in `window._sentenceIdx` for consistency between front/back
- Store selected font in `localStorage` for consistency
- Generate random numbers for variant selection (50% chance, then random variant)
- Transform meanings by replacing `_` placeholder with base meaning

### Field Separator

Anki uses ASCII character 31 (Unit Separator, `\x1f`) to separate fields within a note.

### Media Files

All 3001 media files (including audio and the `_accent.png` image) are copied to the new deck package.

## Testing Strategy

### Iteration Testing

You can test changes without full Anki import:

1. **Quick Verification**: Run `verify_transform.py` to check field data
2. **Extract and Inspect**:
   ```bash
   mkdir test && unzip -q Japanese_Core_1000_Randomized.apkg -d test
   sqlite3 test/collection.anki2 "SELECT flds FROM notes WHERE [condition]"
   ```
3. **Template Testing**: Import a small subset into Anki for visual testing

### What to Verify

- [ ] Sentences are split correctly
- [ ] Audio files match sentences
- [ ] Word variants extracted for verbs/adjectives
- [ ] No variants for nouns/pronouns
- [ ] Meaning transformations work correctly
- [ ] Pitch accent HTML preserved
- [ ] All media files included

## Potential Improvements

Future enhancements could include:

1. **Statistics Tracking**: Log which variants/sentences are shown
2. **User Preferences**: Let users configure randomization percentages
3. **More Fonts**: Add additional Japanese font options
4. **Furigana Support**: Add reading hints for complex kanji
5. **Custom Variant Selection**: Allow users to exclude certain conjugations
6. **Audio Auto-play**: Automatically play audio on card flip

## Dependencies

- Python 3.7+
- genanki 0.13.1 - Anki deck generation
- beautifulsoup4 4.14.3 - HTML parsing
- lxml 6.0.2 - HTML parser backend

## Resources

### Documentation Sources

- [genanki on GitHub](https://github.com/kerrickstaley/genanki)
- [Anki Manual](https://docs.ankiweb.net/)
- [Anki .apkg Format](https://github.com/SergioFacchini/anki-cards-web-browser/blob/master/documentation/Processing%20Anki's%20.apkg%20files.md)

### Key Libraries Used

- [ankisync2](https://github.com/patarapolw/ankisync2) - Referenced for .apkg format
- [anki-export](https://pypi.org/project/anki-export/) - Considered but genanki chosen for better control

## License

This transformation script is provided as-is for personal use with the Japanese Core 1000 deck.
