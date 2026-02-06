# Proposed Refactors

These changes were tested but caused issues with Anki's persistent webview (const/let redeclaration errors). They need to be implemented carefully using `window._` prefixes and one-time setup guards.

## Key Issue Discovered

Anki reuses the same webview across cards. Top-level `const`/`let` declarations cause:
```
Uncaught SyntaxError: Identifier 'X' has already been declared
```

**Solution**: Use `window._functionName` with setup guards, or wrap in IIFEs.

## Proposed Changes

### 1. Remove Debug Logging (~30 console.log statements)
- Location: `template_back.html`
- Risk: Low
- Note: Just remove, no structural changes needed

### 2. ES6 Style Conversion
- Convert `var` to `const`/`let`
- Convert `function()` to arrow functions
- **Critical**: Must use `window._` for top-level helpers or wrap in IIFE

### 3. Move Inline Styles to CSS
- `template_back.html` lines 5, 8-10, 232 have inline styles
- Move to `template_css.css`

### 4. Move Replay Button CSS
- Currently in `template_back.html` `<style>` block
- Should be in `template_css.css`

### 5. Simplify extractSoundFile
- Now only handles plain filenames (no `[sound:]` parsing needed)
- Can become: `const getFilename = str => str?.trim() || null`

### 6. Remove Unused Field: Sentence Transliterations
- Extracted but never displayed
- Remove from `transform_deck.py` field list

### 7. Update DESIGN.md
- Remove outdated "Current Debug Session" section
- Add documentation for audio stopping mechanism

### 8. Fix Persistence Check Inconsistency
- Front template doesn't check `isAvailable()` before `setItem()`
- Should be consistent with back template
