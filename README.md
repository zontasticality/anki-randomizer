# Anki Japanese Deck Randomizer

Transforms the Japanese Core 1000 Vocab deck to add sentence and word variant randomization.

## Quick Start

```bash
# 1. Make sure you have the original deck
ls Japanese_Core_1000_Vocab__Pitch_Accent.apkg

# 2. Set up Python environment (first time only)
python -m venv .venv
source .venv/bin/activate
pip install genanki beautifulsoup4 lxml

# 3. Run transformation
python transform_deck.py

# 4. Import Japanese_Core_1000_Randomized.apkg into Anki
```

## Features

- **Sentence Randomization**: Each card shows one random sentence from available examples
- **Word Variant Randomization**: 50% chance to show conjugated forms with modified meanings
- **Pitch Accent Display**: Shows correct pitch accent for each variant
- **Multiple Fonts**: Randomly selects from 8 Japanese fonts per card

## Editing Templates

Templates are now external files for easy iteration:

```bash
# Edit the HTML/JavaScript/CSS
vim template_front.html  # Front side template
vim template_back.html   # Back side template
vim template_css.css     # Styling and font loading

# Regenerate deck
python transform_deck.py

# Import into Anki to test
```

## File Structure

- `transform_deck.py` - Main transformation script
- `verify_transform.py` - Verify field data without Anki
- `template_front.html` - Front card template
- `template_back.html` - Back card template
- `template_css.css` - Styling and font loading

## Documentation

- `IMPLEMENTATION.md` - Original implementation details
- `REFACTORING.md` - Recent changes and technical details
- `JAVASCRIPT_FIXES.md` - JavaScript and CSS fixes

## Data Format

Uses `|||` separator for multi-value fields to avoid conflicts with commas in Japanese text.

**Example:**
```
日曜日は図書館に行きます。|||私は夏休みにプールに行った。
```

## Troubleshooting

**Error: "unable to open database file"**
- Make sure `Japanese_Core_1000_Vocab__Pitch_Accent.apkg` exists in the current directory
- The script auto-extracts on first run

**Want to force re-extraction?**
```bash
rm -rf deck_extracted
python transform_deck.py
```

**Testing without Anki:**
```bash
python verify_transform.py
```
