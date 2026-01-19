# Refactoring Summary

## Changes Made

### 1. **Templates Now in External Files** ✅

Templates are now stored in separate files for easy iteration:

- `template_front.html` - Front side template with JavaScript
- `template_back.html` - Back side template with JavaScript

To edit templates, simply modify these files and re-run `transform_deck.py`. No need to edit the Python script directly.

### 2. **Changed Separator from `,` to `|||`** ✅

**Problem:** Japanese sentences can contain commas (both full-width `、` and potentially ASCII `,`), which would break JavaScript's `.split(',')`.

**Solution:** Changed all multi-value field separators to `|||`:

```javascript
// OLD (fragile)
const sentences = `{{Example Sentences}}`.split(',');

// NEW (robust)
const sentences = `{{Example Sentences}}`.split('|||');
```

### 3. **Removed Duplicate Fields** ✅

**Old Schema (19 fields):**
```
0.  Index
1.  Word
2.  Transliteration
3.  Meaning
4.  Part of Speech
5.  Example Sentence ❌ (duplicate, removed)
6.  Sentence Transliteration ❌ (duplicate, removed)
7.  Sentence Translation ❌ (duplicate, removed)
8.  Word Audio
9.  Sentence Audio ❌ (duplicate, removed)
10. Pitch Accent URL
11. Pitch Accent
12. Example Sentences (new, ||| separated)
13. Sentence Transliterations (new, ||| separated)
14. Sentence Translations (new, ||| separated)
15. Sentence Audio Files (new, ||| separated)
16. Word Variants (new, ||| separated)
17. Word Variants Pitch Accent (new, ||| separated)
18. Word Variant Meanings (new, ||| separated)
```

**New Schema (15 fields):**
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

### 4. **Improved JavaScript Robustness** ✅

**Changes made:**
- Added null/empty checks before splitting
- Added `.trim()` to handle whitespace
- Added `.filter()` to remove empty strings
- Better error handling for missing data

Example:
```javascript
// OLD
const sentences = `{{Example Sentences}}`.split(',');
const idx = Math.floor(Math.random() * sentences.length);
document.getElementById('sentence').textContent = sentences[idx];

// NEW
const sentencesRaw = `{{Example Sentences}}`;
if (!sentencesRaw || sentencesRaw.trim() === '') return;

const sentences = sentencesRaw.split('|||').filter(s => s.trim());
if (sentences.length === 0) return;

const idx = Math.floor(Math.random() * sentences.length);
const sentenceEl = document.getElementById('sentence');
if (sentenceEl) {
  sentenceEl.textContent = sentences[idx];
}
```

## File Structure

```
anki-randomizer/
├── Japanese_Core_1000_Vocab__Pitch_Accent.apkg  # Original deck
├── Japanese_Core_1000_Randomized.apkg            # Output deck
├── transform_deck.py                             # Main script
├── verify_transform.py                           # Verification script
├── template_front.html                           # Front template (EDIT THIS)
├── template_back.html                            # Back template (EDIT THIS)
├── IMPLEMENTATION.md                             # Original implementation notes
├── REFACTORING.md                                # This file
└── .venv/                                        # Python virtual environment
```

## How to Iterate on Templates

1. **Edit templates:**
   ```bash
   # Edit the HTML/JavaScript
   vim template_front.html
   vim template_back.html
   ```

2. **Regenerate deck:**
   ```bash
   # Activate virtual environment
   source .venv/bin/activate

   # Run transformation (auto-extracts deck if needed)
   python transform_deck.py
   ```

   **Note:** The script will automatically:
   - Extract `Japanese_Core_1000_Vocab__Pitch_Accent.apkg` on first run
   - Reuse the extraction on subsequent runs for speed
   - Clean up and re-extract if you delete `deck_extracted/`

3. **Import into Anki to test visually**

## Data Format Examples

### Example Sentences Field:
```
日曜日は図書館に行きます。|||私は夏休みにプールに行った。
```

### Word Variants Field:
```
いく|||いきます|||いって|||いった|||いかない|||いかなかった|||いけば|||いかせる|||いかれる|||いけ|||いける|||いこう
```

### Word Variant Meanings Field:
```
|||_ (polite)|||_ and...|||_ (past)|||not _|||not _ (past)|||if _|||make/let someone _|||be _-ed|||_ ! (command)|||can _|||let's _
```
(Note: First entry is empty because dictionary form has no meaning modification)

## JavaScript Issues Fixed

### Issue 1: Comma Conflicts ✅
**Before:** Sentences with commas would break on split
**After:** Using `|||` separator eliminates this issue

### Issue 2: Empty Field Handling ✅
**Before:** Could crash if fields were empty
**After:** Proper null/empty checks

### Issue 3: Whitespace ✅
**Before:** Trailing/leading whitespace in data
**After:** Added `.trim()` calls

## Testing Checklist

When testing the deck in Anki:

- [ ] Sentences randomize on each card view
- [ ] Only one sentence shows at a time
- [ ] Word variants show ~50% of the time
- [ ] Pitch accent displays correctly for variants
- [ ] Meanings transform correctly (e.g., "go" → "not go" for ~nai form)
- [ ] Audio plays for the correct sentence
- [ ] No JavaScript errors in console (F12 in Anki)
- [ ] Cards with no variants (nouns) still display correctly

## Deck Size Comparison

- **Old deck:** 87MB (with duplicate fields)
- **New deck:** Should be similar or slightly smaller (removed 4 duplicate fields)

## Known Issues & Future Improvements

### Current Limitations:
1. Random state doesn't persist across sessions (intentional for spaced repetition)
2. Font randomization happens every card flip
3. No statistics tracking which variants/sentences are shown

### Potential Future Enhancements:
1. Add furigana support for complex kanji in sentences
2. Allow configuration of randomization percentage (currently 50% for variants)
3. Add variant difficulty levels (skip causative/passive for beginners)
4. Track which sentences/variants have been shown for better distribution
5. Add keyboard shortcuts for manual variant switching
