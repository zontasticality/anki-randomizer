.PHONY: help setup transform verify update clean

help:
	@echo "Anki Deck Randomizer - Available commands:"
	@echo ""
	@echo "  make setup      - Set up Python virtual environment and install dependencies"
	@echo "  make transform  - Transform the deck (creates Japanese_Core_1000_Randomized.apkg)"
	@echo "  make verify     - Verify the transformed deck without importing to Anki"
	@echo "  make update     - Update templates in existing Anki collection (preserves progress)"
	@echo "  make clean      - Remove temporary files and generated deck"
	@echo ""

setup:
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install genanki beautifulsoup4 lxml
	@echo ""
	@echo "✓ Setup complete!"
	@echo "Run: source .venv/bin/activate"

transform:
	@if [ ! -f Japanese_Core_1000_Vocab__Pitch_Accent.apkg ]; then \
		echo "Error: Japanese_Core_1000_Vocab__Pitch_Accent.apkg not found"; \
		exit 1; \
	fi
	.venv/bin/python transform_deck.py

verify:
	@if [ ! -f Japanese_Core_1000_Randomized.apkg ]; then \
		echo "Error: Run 'make transform' first"; \
		exit 1; \
	fi
	.venv/bin/python verify_transform.py

update:
	@echo "⚠️  Make sure Anki is closed before continuing!"
	@read -p "Press Enter to continue or Ctrl+C to cancel..."
	python update_templates.py

clean:
	rm -rf deck_extracted/ test_deck/
	rm -f Japanese_Core_1000_Randomized.apkg
	@echo "✓ Cleaned temporary files"
