# JavaScript and CSS Fixes

## Issues Fixed

### 1. ✅ No Font Randomization
**Problem:** Fonts weren't loading because `@font-face` declarations were missing from CSS.

**Solution:** Created `template_css.css` with proper font loading:
```css
@font-face {
  font-family: "Chigfont";
  src: url("_chigfont.ttf") format("truetype");
  font-display: swap;
}
/* ... (8 fonts total) */
```

### 2. ✅ No Writing Mode Randomization
**Problem:** CSS variables `--writing-mode` and `--alignment` weren't being set or used.

**Solution:**
- **CSS:** Added CSS variables to `.card` class:
  ```css
  .card {
    writing-mode: var(--writing-mode, horizontal-tb);
    text-align: var(--alignment, center);
  }
  ```

- **JavaScript (Front):** Set CSS variables on document root:
  ```javascript
  document.documentElement.style.setProperty('--writing-mode', randomWritingMode);
  document.documentElement.style.setProperty('--alignment', randomAlignment);
  ```

- **JavaScript (Back):** Restore from localStorage:
  ```javascript
  let writingMode = localStorage.getItem('_writingMode_');
  document.documentElement.style.setProperty('--writing-mode', writingMode);
  ```

### 3. ✅ JavaScript Leaking (`.trim()}]` showing on card)
**Problem:** Audio display was mixing template variables with JavaScript in a way that caused literal code to render.

**Before (broken):**
```javascript
audioDiv.innerHTML = `{{Word Audio}}[sound:${audioFiles[idx].trim()}]`;
```
This could render as: `[sound:file.mp3].trim()}]`

**After (fixed):**
```javascript
// Separate word audio display (always show)
<div id="word-audio-display">{{Word Audio}}</div>

// Sentence audio display (JavaScript controls)
<div id="sentence-audio-display"></div>

// JavaScript safely constructs sentence audio
const audioFileName = audioFiles[idx].trim();
sentenceAudioDiv.innerHTML = `[sound:${audioFileName}]`;
```

## Key Changes

### Template Files Now Split Into 3 Files

1. **`template_front.html`** - Front side HTML + JavaScript
2. **`template_back.html`** - Back side HTML + JavaScript
3. **`template_css.css`** - Styling with font loading

### Front Template (`template_front.html`)

**Font Randomization:**
```javascript
const F = ["Chigfont", "Corporate Logo Rounded", ...];
const pick = F[Math.floor(Math.random()*F.length)];
window._jpFont = pick;
localStorage.setItem('_jpFont_', pick);
```

**Writing Mode Randomization:**
```javascript
const writingModes = ["horizontal-tb", "vertical-rl"];
const alignments = ["center", "right"];
const randomWritingMode = writingModes[Math.floor(Math.random() * writingModes.length)];
const randomAlignment = alignments[Math.floor(Math.random() * alignments.length)];

document.documentElement.style.setProperty('--writing-mode', randomWritingMode);
document.documentElement.style.setProperty('--alignment', randomAlignment);

localStorage.setItem('_writingMode_', randomWritingMode);
localStorage.setItem('_alignment_', randomAlignment);
```

**Sentence Randomization:**
```javascript
const sentences = sentencesRaw.split('|||').filter(s => s.trim());
const idx = Math.floor(Math.random() * sentences.length);
window._sentenceIdx = idx;
```

### Back Template (`template_back.html`)

**Restore Settings:**
```javascript
// Restore font
let pick = localStorage.getItem('_jpFont_');
if(el && pick) el.style.fontFamily = `'${pick}', sans-serif`;

// Restore writing mode
let writingMode = localStorage.getItem('_writingMode_');
if (writingMode) {
  document.documentElement.style.setProperty('--writing-mode', writingMode);
}
```

**Safe Audio Display:**
```html
<!-- Word audio always shown -->
<div id="word-audio-display">{{Word Audio}}</div>

<!-- Sentence audio injected by JavaScript -->
<div id="sentence-audio-display"></div>
```

```javascript
// Safely construct sentence audio
const sentenceAudioDiv = document.getElementById('sentence-audio-display');
if (sentenceAudioDiv && audioFiles[idx] && audioFiles[idx].trim()) {
  const audioFileName = audioFiles[idx].trim();
  sentenceAudioDiv.innerHTML = `[sound:${audioFileName}]`;
}
```

## Testing Checklist

After importing into Anki:

- [ ] Font changes on each new card
- [ ] Writing mode randomizes (vertical-rl or horizontal-tb)
- [ ] Alignment randomizes (center or right)
- [ ] No JavaScript code visible on cards
- [ ] Audio plays correctly
- [ ] Sentence randomization works
- [ ] Word variants show ~50% of the time
- [ ] Pitch accent displays correctly

## Font Files Required

The deck expects these font files to be in the media:
1. `_chigfont.ttf`
2. `Corporate-Logo-Rounded.ttf`
3. `_dejima-mincho-r227.ttf`
4. `_hgrkk.ttf`
5. `JKG-M_3.ttf`
6. `_mmrCensus.v4.sh.mif.ttf`
7. `_mplus-2c-light.ttf`
8. `_n_chifont.ttf`

**Note:** If these fonts aren't in the original deck's media, the CSS will fall back to system Japanese fonts.

## localStorage vs window Properties

We use both for redundancy:

- **`localStorage`**: Persists across card flips (front → back)
- **`window._jpFont`**: Available during same page session
- **CSS variables**: Applied to entire document, survives DOM changes

This triple-storage approach ensures randomization is consistent between front and back of the same card.

## Debugging in Anki

To debug JavaScript in Anki:

1. **Desktop:** Tools → Web Browser Console (Ctrl+Shift+I)
2. **AnkiMobile:** Not available
3. **AnkiDroid:** Settings → Advanced → Enable debugging

Check console for errors like:
- `Cannot read property of undefined` → Field parsing issue
- `Failed to load font` → Font file missing
- CSS variable not applied → Check localStorage
