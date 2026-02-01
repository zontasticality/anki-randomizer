#!/usr/bin/env bash
# Development script for rapid iteration on Anki deck templates
# Requires: AnkiConnect addon (2055492159) installed and Anki running

set -e

DECK_NAME="Japanese Core 6000 Vocab (Randomized)"
DECK_FILE="$(pwd)/Japanese_Core_6000_Randomized.apkg"
ANKI_CONNECT="http://localhost:8765"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

anki_request() {
    curl -s "$ANKI_CONNECT" -X POST -d "$1"
}

check_anki() {
    echo -n "Checking AnkiConnect... "
    result=$(anki_request '{"action": "version", "version": 6}' 2>/dev/null || echo "")
    if [[ "$result" == *'"error": null'* ]]; then
        echo -e "${GREEN}OK${NC}"
        return 0
    else
        echo -e "${RED}FAILED${NC}"
        echo "Make sure Anki is running with AnkiConnect addon installed (code: 2055492159)"
        return 1
    fi
}

build_deck() {
    echo -e "${YELLOW}Building deck...${NC}"
    .venv/bin/python transform_deck.py
}

delete_deck() {
    echo -n "Deleting old deck... "
    result=$(anki_request "{\"action\": \"deleteDecks\", \"version\": 6, \"params\": {\"decks\": [\"$DECK_NAME\"], \"cardsToo\": true}}")
    if [[ "$result" == *'"error": null'* ]]; then
        echo -e "${GREEN}OK${NC}"
    else
        echo -e "${YELLOW}Deck not found (OK)${NC}"
    fi
}

import_deck() {
    echo -n "Importing new deck... "
    result=$(anki_request "{\"action\": \"importPackage\", \"version\": 6, \"params\": {\"path\": \"$DECK_FILE\"}}")
    if [[ "$result" == *'"error": null'* ]]; then
        echo -e "${GREEN}OK${NC}"
    else
        echo -e "${RED}FAILED${NC}"
        echo "$result"
        return 1
    fi
}

browse_deck() {
    echo -n "Opening card browser... "
    result=$(anki_request "{\"action\": \"guiBrowse\", \"version\": 6, \"params\": {\"query\": \"deck:\\\"$DECK_NAME\\\"\"}}")
    if [[ "$result" == *'"error": null'* ]]; then
        echo -e "${GREEN}OK${NC}"
    else
        echo -e "${RED}FAILED${NC}"
        echo "$result"
    fi
}

show_usage() {
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  build    - Build deck only"
    echo "  reload   - Delete, import, and browse (no rebuild)"
    echo "  full     - Build, delete, import, and browse (default)"
    echo "  browse   - Just open the card browser"
    echo "  debug    - Show how to enable remote debugging"
    echo ""
    echo "Prerequisites:"
    echo "  1. Anki running with AnkiConnect addon (2055492159)"
    echo "  2. For JS debugging: QTWEBENGINE_REMOTE_DEBUGGING=8080 anki"
}

show_debug_info() {
    echo "To enable JavaScript debugging in Anki:"
    echo ""
    echo "  QTWEBENGINE_REMOTE_DEBUGGING=8080 anki &"
    echo ""
    echo "Then open http://localhost:8080 in your browser to access DevTools."
    echo "Select the appropriate webview to see console output."
}

case "${1:-full}" in
    build)
        build_deck
        ;;
    reload)
        check_anki || exit 1
        delete_deck
        import_deck
        browse_deck
        ;;
    full)
        check_anki || exit 1
        build_deck
        delete_deck
        import_deck
        browse_deck
        ;;
    browse)
        check_anki || exit 1
        browse_deck
        ;;
    debug)
        show_debug_info
        ;;
    -h|--help|help)
        show_usage
        ;;
    *)
        echo "Unknown command: $1"
        show_usage
        exit 1
        ;;
esac
