#!/usr/bin/env bash
# run.sh - Script di avvio per il progetto Webcam Filters
# Uso: bash run.sh

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}=== Webcam Filters - Avvio ===${NC}"

# Verifica Python
if ! command -v python3 &>/dev/null; then
    echo -e "${RED}[ERRORE] python3 non trovato. Installa Python 3.9+.${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(sys.version_info.minor)')
if [ "$PYTHON_VERSION" -lt 9 ]; then
    echo -e "${RED}[ERRORE] Richiesto Python 3.9+. Trovato: 3.${PYTHON_VERSION}${NC}"
    exit 1
fi
echo -e "${GREEN}[OK] Python 3.${PYTHON_VERSION} rilevato.${NC}"

# Entra nella cartella dello script
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"
echo -e "${GREEN}[OK] Directory: ${SCRIPT_DIR}${NC}"

# Crea cartella assets se mancante
mkdir -p assets

# Virtual environment
VENV_DIR="venv"
if [ ! -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}[INFO] Creazione virtual environment...${NC}"
    python3 -m venv "$VENV_DIR"
    echo -e "${GREEN}[OK] Virtual environment creato.${NC}"
fi

source "$VENV_DIR/bin/activate"
echo -e "${GREEN}[OK] Virtual environment attivato.${NC}"

# Dipendenze
echo -e "${YELLOW}[INFO] Installazione dipendenze...${NC}"
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
echo -e "${GREEN}[OK] Dipendenze installate.${NC}"

# Webcam
if [ -e "/dev/video0" ]; then
    echo -e "${GREEN}[OK] Webcam rilevata su /dev/video0.${NC}"
else
    echo -e "${YELLOW}[WARN] /dev/video0 non trovato. Verifica la webcam.${NC}"
fi

echo -e "${GREEN}[INFO] Avvio applicazione... (premi Q per uscire)${NC}"
echo ""
python3 main.py

echo ""
echo -e "${GREEN}=== Applicazione terminata. ===${NC}"
