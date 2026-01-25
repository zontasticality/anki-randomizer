# Anki Japanese Deck Randomizer

Transform the Japanese Core 1000-6000 Vocab decks into a combined 6000-card deck with randomization for sentences, word variants, fonts, and layouts.

## Features

- **Sentence Randomization** - Shows one random sentence per card from available examples
- **Word Variant Randomization** - 50% chance to display conjugated forms with modified meanings
- **Font Randomization** - Randomly selects from 8 Japanese fonts
- **Layout Randomization** - Random horizontal/vertical text and alignment
- **Pitch Accent Display** - Shows correct accent for each variant

## Quick Start

### Using Make (Recommended)

```bash
make setup      # Set up Python environment
make transform  # Generate the deck
make verify     # Verify the transformation
```

### Manual Setup

```bash
# 1. Set up Python environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install genanki beautifulsoup4 lxml

# 2. Run transformation
python transform_deck.py

# 3. Import the generated deck into Anki
# File: Japanese_Core_6000_Randomized.apkg
```

## Requirements

- Python 3.7+
- Original decks (all 6 in repository root):
  - `Japanese_Core_1000_Vocab__Pitch_Accent.apkg`
  - `Japanese_Core_2000_Vocab__Pitch_Accent.apkg`
  - `Japanese_Core_3000_Vocab__Pitch_Accent.apkg`
  - `Japanese_Core_4000_Vocab__Pitch_Accent.apkg`
  - `Japanese_Core_5000_Vocab__Pitch_Accent.apkg`
  - `Japanese_Core_6000_Vocab__Pitch_Accent.apkg`

## Updating Already-Imported Decks

If you've already imported the deck and want to get updates (bug fixes, new features):

```bash
# Close Anki first!
python update_templates.py
```

This updates your card templates while preserving all study progress. See [UPDATE_GUIDE.md](UPDATE_GUIDE.md) for details.

## Customization

Edit these files to customize the deck:

- **`template_front.html`** - Front card HTML/JavaScript
- **`template_back.html`** - Back card HTML/JavaScript
- **`template_css.css`** - Styling and font definitions

After editing, regenerate:
```bash
python transform_deck.py
```

## Verification

Test the transformation without importing to Anki:

```bash
python verify_transform.py
```

## Project Structure

```
├── transform_deck.py          # Main transformation script
├── update_templates.py        # Update templates in existing collection
├── verify_transform.py        # Field verification tool
├── template_front.html        # Front card template
├── template_back.html         # Back card template
├── template_css.css           # Styling
├── README.md                  # This file
├── UPDATE_GUIDE.md           # Deck update documentation
└── DEVELOPMENT.md            # Technical documentation
```

## Development

See [DEVELOPMENT.md](DEVELOPMENT.md) for:
- Field schema details
- Conjugation mapping reference
- JavaScript implementation details
- Testing procedures
- Troubleshooting guide

## License

For personal educational use. The original Japanese Core 1000 deck is subject to its own licensing terms.
