# Deck Update Guide

This guide explains how to update your Anki deck while preserving your study progress.

## Understanding Deck Updates

### How Anki Identifies Cards

Anki uses **GUIDs (Globally Unique Identifiers)** to track notes across imports and updates. When you reimport a deck:

- **Same GUID + Same Model Structure** → Card is updated, progress preserved
- **Same GUID + Different Model Structure** → Import fails or creates duplicates
- **Different GUID** → New card created (duplicate)

### Current Deck Limitations

The randomized deck uses a **different model ID** (1437620882056) than the original deck. This means:

- ✅ First-time import works perfectly
- ⚠️ Reimporting creates duplicates (not recommended)
- ✅ Template-only updates preserve all progress (use script below)

## Update Methods

### Method 1: Template-Only Update (Recommended for Existing Users)

If you already have this deck imported and just want updated templates (HTML/CSS/JavaScript), use the provided update script.

**What gets updated:**
- Front/back card templates
- CSS styling
- JavaScript randomization logic

**What stays the same:**
- All your review progress
- Due dates and intervals
- Your notes and field content

**How to use:**

1. Close Anki completely
2. Run the update script:
   ```bash
   python update_templates.py
   ```
3. Reopen Anki and sync

The script will automatically find your Anki profile and update the templates.

### Method 2: Full Reimport (For New Users Only)

If you haven't imported this deck yet:

1. Delete the old deck from Anki (if any)
2. Import the new `.apkg` file
3. All progress will be from the original deck (via preserved GUIDs)

⚠️ **Warning:** Do not use this method if you've already been studying the randomized version!

### Method 3: Manual Template Update

For advanced users who want to manually update templates:

1. Close Anki
2. Open Anki
3. Go to: Tools → Manage Note Types
4. Select "Japanese Vocabulary (Randomized)"
5. Click "Cards..."
6. Copy the new template code from:
   - `template_front.html` → Front Template
   - `template_back.html` → Back Template
7. Click "Close" then "Save"
8. Copy the new CSS from `template_css.css` → Styling section

## For Deck Maintainers

### Providing Updates to Users

**Current limitations:**
- The model ID difference prevents seamless deck updates
- Users must choose between template updates or full reimport

**Recommended approach for users:**

1. **First-time users:** Import the deck normally
2. **Existing users:** Use the template update script when templates change
3. **Major updates:** Consider providing migration instructions

### Future Improvements

To enable true seamless updates, the deck would need to:

1. Use the original model ID from the source deck
2. Maintain the same field structure (add new fields at end only)
3. Keep the same field order
4. Document the GUID preservation strategy

See `DEVELOPMENT.md` for technical details on the current implementation.

## Troubleshooting

### "Some updates were ignored because the note type has changed"

This means the field structure or model has changed. Options:

1. Use the template update script instead
2. Delete the old deck and reimport (loses progress)
3. Wait for a compatible update from the deck maintainer

### Duplicates After Import

If you see duplicate cards:

1. Delete the newly imported deck
2. Use the template update script instead
3. Or: Use Tools → Find Duplicates to merge them (tedious)

### Script Errors

If the update script fails:

1. Make sure Anki is completely closed
2. Check that you have Python 3.7+ installed
3. Verify the script has the correct profile name
4. Try the manual template update method instead

## Technical Details

### GUID Preservation

The transformation script preserves original GUIDs:

```python
note = genanki.Note(
    model=model,
    fields=field_list,
    guid=guid,  # From original deck
    due=i + 1,
)
```

This ensures cards with the same GUID maintain their scheduling data across compatible updates.

### Model ID Strategy

Current model ID: `1437620882056`

This differs from the original deck to avoid conflicts, but prevents seamless updates. Consider this trade-off when distributing decks.

### Update Safety

All update methods are safe when used correctly:

- **Template updates:** Cannot corrupt scheduling data
- **Full reimport:** Anki validates compatibility before importing
- **Direct SQLite:** Only use provided scripts (manual edits risk corruption)

## Additional Resources

- [Anki Manual - Importing](https://docs.ankiweb.net/importing/packaged-decks.html)
- [Note Type Changes FAQ](https://faqs.ankiweb.net/some-updates-were-ignored-because-the-note-type-has-changed.html)
- [CrowdAnki](https://github.com/Stvad/CrowdAnki) - For version-controlled deck updates
