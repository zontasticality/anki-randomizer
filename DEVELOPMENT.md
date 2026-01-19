# Development Documentation

## Overview

This project transforms the Japanese Core 1000 Vocab (Pitch Accent) Anki deck to add randomization features for sentences and word variants.

## Architecture

### Field Schema (15 fields)

```
0.  Index
1.  Word
2.  Transliteration
3.  Meaning
4.  Part of Speech
5.  Word Audio
6.  Pitch Accent URL
7.  Pitch Accent
8.  Example Sentences (||| separated)
9.  Sentence Transliterations (||| separated)
10. Sentence Translations (||| separated)
11. Sentence Audio Files (||| separated)
12. Word Variants (||| separated)
13. Word Variants Pitch Accent (||| separated)
14. Word Variant Meanings (||| separated)
```

### Data Format

Uses `|||` as separator for multi-value fields to avoid conflicts with commas in Japanese text.

**Example:**
```
京都にはお寺が多い。|||この道は車が多い。
```

### Conjugation Mappings

Defined in `transform_deck.py`:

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

## Randomization Features

### Front Card
1. **Font:** Random selection from 8 Japanese fonts
2. **Writing Mode:** `horizontal-tb` or `vertical-rl`
3. **Alignment:** `center` or `right`
4. **Sentence:** One random sentence from available examples

### Back Card
1. **Word Variant:** 50% chance to show conjugated form
2. **Pitch Accent:** Matches the selected variant
3. **Meaning:** Transformed based on conjugation (e.g., "go" → "not go")
4. **Sentence:** Same as front (carried via `window._sentenceIdx`)

## Template Files

### `template_front.html`
- Sets random font, writing mode, alignment
- Stores choices in localStorage and window properties
- Selects random sentence

### `template_back.html`
- Restores front card settings from localStorage
- Handles word variant randomization
- Displays selected sentence with audio

### `template_css.css`
- Font loading via @font-face
- CSS variables for writing-mode and alignment
- Pitch accent styling

## Key Implementation Details

### Data Extraction (`transform_deck.py`)

**Parse Pitch Accent Table:**
```python
def parse_pitch_accent_table(html_table):
    # Extracts variants, HTML markup, and meaning templates
    # from the pitch accent table in each note
```

**Split Multi-value Fields:**
```python
def split_sentences(field_content):
    return [s.strip() for s in field_content.split('<br><br>')]

def extract_sound_files(audio_field):
    return re.findall(r'\[sound:(.*?)\]', audio_field)
```

### JavaScript Randomization

**State Persistence:**
- `localStorage`: Persists across card flips
- `window._sentenceIdx`: Sentence index for back card
- CSS variables: Applied to document root

**Safe Audio Display:**
```html
<!-- Separate containers prevent template/JS mixing -->
<div id="word-audio-display">{{Word Audio}}</div>
<div id="sentence-audio-display"></div>
```

```javascript
// JavaScript safely constructs sentence audio
const audioFileName = audioFiles[idx].trim();
sentenceAudioDiv.innerHTML = `[sound:${audioFileName}]`;
```

## Build Process

1. **Extract:** Unzip `.apkg` to access SQLite database
2. **Transform:** Parse notes, split fields, extract variants
3. **Generate:** Create new deck with modified schema
4. **Package:** Bundle with media files into new `.apkg`

## Testing

### Automated Verification
```bash
python verify_transform.py
```

Shows first 3 notes with field breakdown and multi-value analysis.

### Manual Testing in Anki

Import deck and verify:
- [ ] Fonts randomize per card
- [ ] Writing mode varies (horizontal/vertical)
- [ ] Sentences randomize
- [ ] Word variants show ~50% of time
- [ ] Pitch accents display correctly
- [ ] Audio plays correct files
- [ ] No JavaScript leaks (no `.trim()}]` etc.)

## Common Issues

### Font Files Missing
Fonts are declared in CSS but may not be in media. Deck will fall back to system fonts.

Required font files:
- `_chigfont.ttf`
- `Corporate-Logo-Rounded.ttf`
- `_dejima-mincho-r227.ttf`
- `_hgrkk.ttf`
- `JKG-M_3.ttf`
- `_mmrCensus.v4.sh.mif.ttf`
- `_mplus-2c-light.ttf`
- `_n_chifont.ttf`

### Debugging in Anki

Desktop: Tools → Web Browser Console (Ctrl+Shift+I)

Check for:
- `Cannot read property of undefined` → Field parsing issue
- `Failed to load font` → Font file missing
- CSS variable not applied → localStorage issue

## Modifying Conjugation Mappings

Edit `CONJUGATION_MEANINGS` dict in `transform_deck.py`:

```python
CONJUGATION_MEANINGS = {
    '~masu': '_ (polite)',  # Change this
    '~te': '_ and...',      # Or add new mappings
}
```

Then regenerate deck.

## Modifying Randomization Behavior

### Change variant probability (currently 50%):
Edit `template_back.html`:
```javascript
if (Math.random() < 0.5 && variants.length > 1) {  // Change 0.5 to 0.7 for 70%
```

### Add more fonts:
Edit `template_front.html` and `template_css.css`:
```javascript
const F = ["Chigfont", ..., "YourNewFont"];
```

```css
@font-face {
  font-family: "YourNewFont";
  src: url("your-font.ttf") format("truetype");
}
```

## File Structure

```
anki-randomizer/
├── transform_deck.py           # Main transformation script
├── verify_transform.py         # Field verification tool
├── template_front.html         # Front card template
├── template_back.html          # Back card template
├── template_css.css            # Styling and fonts
├── .gitignore                  # Git ignore patterns
├── README.md                   # User documentation
└── DEVELOPMENT.md             # This file
```

## Dependencies

- Python 3.7+
- genanki 0.13.1 - Anki deck generation
- beautifulsoup4 4.14.3 - HTML parsing
- lxml 6.0.2 - HTML parser backend

Install via:
```bash
pip install genanki beautifulsoup4 lxml
```
