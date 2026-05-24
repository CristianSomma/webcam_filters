# Webcam Filters — Real-Time Video Processing

Applicazione desktop Python che accede alla webcam in tempo reale e permette di applicare filtri colore, effetti visivi e overlay interattivi controllati da tastiera.

---

## Descrizione

L'app cattura il feed della webcam e permette di applicare in tempo reale filtri colore (scala di grigi, negativo, heatmap, pixelate, specchio, cartoon), effetti basati su face detection (sfondo sfocato, occhiali, maschera, etichetta personalizzata), effetti di movimento (motion detection, motion blur) e di salvare screenshot o registrare video. Tutto è controllato da tastiera senza mai dover toccare il mouse.

---

## Requisiti

| Componente     | Dettaglio                                      |
|----------------|------------------------------------------------|
| Sistema operativo | Linux (Ubuntu 20.04+, Debian, Raspberry Pi OS), macOS |
| Python         | 3.9 o superiore                                |
| Hardware       | Webcam USB o integrata                         |
| RAM            | Minimo 512 MB (1 GB consigliato su Raspberry Pi) |
| Dipendenze     | `opencv-python`, `numpy` (vedi `requirements.txt`) |

> **Nota su Windows:** il progetto è testato principalmente su Linux. Su Windows potrebbe essere necessario installare manualmente le dipendenze senza virtual environment.

---

## Installazione step-by-step

### 1. Clona il repository

```bash
git clone https://github.com/<tuo-username>/webcam-filters.git
cd webcam-filters
```

### 2. Aggiungi gli asset (opzionale ma consigliato per gli effetti viso)

Inserisci nella cartella `assets/` i seguenti file PNG con canale alpha (trasparenza):

```
assets/
├── glasses.png   ← occhiali da sole (PNG con sfondo trasparente)
└── mask.png      ← maschera carnevale (PNG con sfondo trasparente)
```

Se i file non sono presenti, gli effetti corrispondenti vengono saltati senza crash.

### 3. Avvio automatico (consigliato)

```bash
bash run.sh
```

Lo script crea automaticamente un virtual environment, installa le dipendenze e avvia l'app.

### 4. Avvio manuale (alternativa)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

---

## Come avviare

```bash
bash run.sh
```

oppure, se il virtual environment è già attivo:

```bash
python3 main.py
```

---

## Tasti disponibili

### Filtri colore

| Tasto | Azione                        |
|-------|-------------------------------|
| `1`   | Nessun filtro (frame originale) |
| `2`   | Scala di grigi (Grayscale)    |
| `3`   | Negativo (Negative)           |
| `4`   | Heatmap (effetto termico)     |
| `5`   | Pixelate (effetto pixel art)  |
| `6`   | Mirror (specchio orizzontale) |
| `7`   | Cartoon (stile fumetto)       |
| `←`   | Filtro precedente (barra in basso) |
| `→`   | Filtro successivo (barra in basso) |

### Effetti viso e movimento

| Tasto | Azione                              |
|-------|-------------------------------------|
| `a`   | Sfondo sfocato (Background Blur)    |
| `g`   | Occhiali sovrapposti (Glasses)      |
| `m`   | Maschera viso (Mask)                |
| `l`   | Etichetta personalizzata (Label)    |
| `d`   | Rilevamento movimento (Motion Detect) |
| `b`   | Motion blur direzionale             |

### Controlli generali

| Tasto | Azione                                        |
|-------|-----------------------------------------------|
| `S`   | Screenshot (salvato come `screenshot_YYYYMMDD_HHMMSS.jpg`) |
| `R`   | Avvia / ferma registrazione (`output.mp4`)    |
| `Q`   | Esci dall'applicazione (rilascia webcam)      |

---

## HUD (informazioni a schermo)

In alto a sinistra viene visualizzato in ogni momento:
- **Filter:** nome del filtro colore attivo
- **Effect:** nome dell'effetto attivo
- **FPS:** fotogrammi al secondo (in arancio se sotto 20 FPS)
- **Faces:** numero di visi rilevati nel frame corrente

In basso compare la **barra dei filtri** navigabile con le frecce.

---

## Struttura del progetto

```
webcam-filters/
├── main.py          # Loop principale, gestione tasti, orchestrazione
├── filters.py       # Filtri colore (grayscale, negative, heatmap, cartoon...)
├── effects.py       # Effetti face detection e motion (blur sfondo, occhiali...)
├── ui.py            # HUD, barra filtri, indicatore REC, flash screenshot
├── requirements.txt # Dipendenze Python
├── run.sh           # Script di avvio automatico
├── README.md        # Questo file
└── assets/
    ├── glasses.png  # PNG con canale alpha per gli occhiali
    └── mask.png     # PNG con canale alpha per la maschera
```

---

## Note per Raspberry Pi

### Requisiti aggiuntivi

Su Raspberry Pi potrebbe essere necessario installare le dipendenze di sistema per OpenCV:

```bash
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv libatlas-base-dev
sudo apt-get install -y libhdf5-dev libhdf5-serial-dev
sudo apt-get install -y libjasper-dev libqt4-test
```

### Webcam USB

Verifica che la webcam sia rilevata:

```bash
ls /dev/video*
```

Se compare `/dev/video0`, la webcam è pronta.

### Performance

Su Raspberry Pi 4 con risoluzione 640×480 si ottengono circa 15-25 FPS. Per migliorare le prestazioni:
- Evita effetti pesanti come Cartoon e Background Blur in combinazione
- Se si usa Raspberry Pi 3 o versioni precedenti, considera di ridurre la risoluzione nel codice (`FRAME_WIDTH = 320`, `FRAME_HEIGHT = 240` in `main.py`)

### Display

Se si usa Raspberry Pi senza desktop (headless), è necessario configurare un ambiente grafico (es. `startx`) oppure un display remoto (X11 forwarding via SSH):

```bash
ssh -X pi@<indirizzo_ip>
bash run.sh
```

---

## Compatibilità

| Sistema              | Stato        |
|----------------------|--------------|
| Ubuntu 22.04+        | ✅ Testato   |
| Debian 11+           | ✅ Testato   |
| Raspberry Pi OS (64-bit) | ✅ Testato |
| Raspberry Pi OS (32-bit) | ⚠️ Possibili problemi con NumPy |
| macOS (Intel/Apple Silicon) | ✅ Compatibile |
| Windows 10/11        | ⚠️ Usa `python` invece di `python3`; le frecce potrebbero avere codici diversi |
