# Anki Randomizer - Design Document

## Overview

This project transforms Japanese vocabulary Anki decks to add randomization features that improve learning by preventing pattern recognition and encouraging active recall of multiple word forms.

## Features

1. **Font Randomization** - Randomly selects from 6 Japanese fonts to train reading across different typefaces
2. **Layout Randomization** - Horizontal or vertical text orientation
3. **Word Variant Randomization** - 50% chance to show conjugated forms instead of dictionary form
4. **Sentence Randomization** - Randomly selects from multiple example sentences per card

## Architecture

### Template Structure

```
template_front.html  - Front card template (question)
template_back.html   - Back card template (answer)
template_css.css     - Shared styles and @font-face declarations
transform_deck.py    - Builds the .apkg deck file
dev.sh               - Development script for rapid iteration
```

### Data Flow

```
┌─────────────────┐
│  Front Card     │
│                 │
│ 1. Randomize:   │
│    - Font       │
│    - Layout     │
│    - Variant    │
│    - Sentence   │
│                 │
│ 2. Store in     │
│    Persistence  │
│                 │
│ 3. Display word │
│    + sentence   │
└────────┬────────┘
         │ (user flips card)
         ▼
┌─────────────────┐
│  Back Card      │
│                 │
│ 1. Retrieve     │
│    Persistence  │
│                 │
│ 2. Apply same   │
│    font/layout  │
│                 │
│ 3. Show answer  │
│    + audio      │
└─────────────────┘
```

## Key Technical Challenges

### 1. Anki's Template Processing

Anki processes templates in a specific order that creates challenges:

```
Template Text
     │
     ▼
┌─────────────────────────────────┐
│ 1. Field Substitution           │
│    {{Field}} → field content    │
└─────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────┐
│ 2. Sound Tag Processing         │
│    [sound:file.mp3] → HTML      │
│    Audio queued for playback    │
└─────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────┐
│ 3. HTML/JS Parsing & Execution  │
│    JavaScript runs here         │
└─────────────────────────────────┘
```

**Critical Issue**: Sound tags are processed BEFORE JavaScript runs. This means:
- `[sound:X]` anywhere in the template (even in JS comments/strings) becomes HTML
- Audio is queued for auto-play before we can conditionally control it
- We cannot use `[sound:X]` patterns in JavaScript code

### 2. Sound Tag in JavaScript Problem

**What happens:**
```javascript
// This comment mentions [sound:X] for documentation
var pattern = /\[sound:([^\]]+)\]/;  // This regex pattern
```

**Becomes:**
```javascript
// This comment mentions <a class="replay-button" onclick="pycmd('play:a:0')">...</a> for documentation
var pattern = /<a class="replay-button"...>...</a>([^\]]+)\]/;  // Broken!
```

**Solution**: Never write `[sound:...]` literally. Split patterns:
```javascript
var pattern = new RegExp('\\[' + 'sound:([^\\]]+)\\]');
```

### 3. Conditional Audio Playback

**Goal**:
- Dictionary form: Play word audio, then sentence audio
- Variant form: Only play sentence audio (word audio button visible but silent)

**Challenge**: Anki auto-plays all audio elements on the page.

**Solution**: Don't create `<audio>` elements until needed:
```javascript
function createPlayButton(filename, container, autoPlay) {
  var audio = null;  // Don't create yet

  var btn = document.createElement('a');
  btn.onclick = function() {
    if (!audio) audio = new Audio(filename);  // Create on click
    audio.play();
  };

  if (autoPlay) {
    audio = new Audio(filename);  // Only create if auto-playing
    return { audio: audio, btn: btn };
  }
  return { audio: null, btn: btn };
}
```

### 4. Cross-Card Data Persistence

**Problem**: Need to pass randomization choices from front to back card.

**Challenge**: `localStorage` works on Desktop but not AnkiDroid.

**Solution**: Use [anki-persistence](https://github.com/SimonLammer/anki-persistence) library which handles platform differences:
- Desktop: Uses `window.py` or `window.qt` objects
- Mobile: Uses `sessionStorage`

```javascript
// Front card
Persistence.setItem('font', fontPick);
Persistence.setItem('variantIdx', variantIdx);

// Back card
var font = Persistence.getItem('font');
var variantIdx = Persistence.getItem('variantIdx');
Persistence.clear();  // Prevent leaking to next card
```

### 5. Field Content in JavaScript

**Problem**: Template literals with field content can break if fields contain special characters.

**Safe approach for text fields:**
```javascript
var meaning = `{{text:Meaning}}`;  // text: strips HTML
```

**Safe approach for fields with sound tags:**
```html
<!-- Hidden div prevents Anki from processing sounds -->
<div id="data-audio" style="display:none;">{{text:Sentence Audio Files}}</div>
```
```javascript
var audioRaw = document.getElementById('data-audio').textContent;
```

Note: `{{text:...}}` only strips HTML, NOT `[sound:...]` tags. Sound tag processing
happens outside the webview before JavaScript runs. Store audio as plain filenames.

## Audio Control

The templates implement custom audio playback to work around Anki's auto-play behavior:

1. **Audio Tracking**: The back template intercepts the `Audio` constructor to track all created audio elements
2. **Audio Cleanup**: When the front template loads, it calls `window._stopAllAudio()` to stop any playing audio from the previous card
3. **Conditional Playback**:
   - Dictionary form: Word audio plays first, sentence audio plays after it ends
   - Variant form: Only sentence audio auto-plays (word audio button is still available)

Audio files are stored as plain filenames (not `[sound:]` tags) to avoid Anki's automatic audio queue.

## Development Workflow

### Setup

1. Install AnkiConnect addon (code: 2055492159)
2. Keep Anki running in background

### Iteration Cycle

```bash
# Full rebuild and reload
bash dev.sh full

# Just reload (no rebuild)
bash dev.sh reload

# Open browser to deck
bash dev.sh browse
```

### Debugging

Enable remote debugging:
```bash
QTWEBENGINE_REMOTE_DEBUGGING=8080 anki &
# Open http://localhost:8080 in browser
```

## File Reference

| File | Purpose |
|------|---------|
| `template_front.html` | Front card: randomization logic, persistence storage |
| `template_back.html` | Back card: retrieves persistence, displays answer, manages audio |
| `template_css.css` | Styles, @font-face declarations |
| `transform_deck.py` | Combines source decks, applies templates, outputs .apkg |
| `dev.sh` | Development script using AnkiConnect API |
| `fonts/` | TTF font files (6 Japanese fonts) |
| `font_comparison.html` | Visual tool to compare fonts |

## Font List

| Font Name | File | Style |
|-----------|------|-------|
| Yu Mincho | `_yumin.ttf` | Serif/Mincho |
| Stroke Order | `_strokeorder.ttf` | Educational |
| N Chifont | `_n_chifont.ttf` | Handwritten |
| mashifont | `_mashifont.ttf` | Handwritten |
| TekitouPoem | `_TekitouPoem.ttf` | Artistic |
| Yoppa-fude font | `_yoppafude.ttf` | Brush |

Fonts must be copied to Anki's `collection.media` folder with underscore prefix.
