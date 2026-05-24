import sys
import time
import datetime
import cv2
import numpy as np

from filters import (
    apply_grayscale,
    apply_negative,
    apply_heatmap,
    apply_pixelate,
    apply_mirror,
)
from effects import (
    apply_background_blur,
    apply_mask_overlay,
    apply_custom_label,
    apply_ghost_effect,
    apply_motion_blur,
    detect_faces,
)
from ui import (
    FPSCounter,
    draw_hud,
    draw_filter_bar,
    draw_recording_indicator,
    draw_screenshot_flash,
)

WINDOW_TITLE = "Webcam Filters - Real Time"
WEBCAM_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
OUTPUT_VIDEO = "output.mp4"
CUSTOM_LABEL_TEXT = "Student"

FILTER_NONE = "None"
FILTER_GRAY = "Grayscale"
FILTER_NEG  = "Negative"
FILTER_HEAT = "Heatmap"
FILTER_PIX  = "Pixelate"
FILTER_MIR  = "Mirror"

ALL_FILTERS = [FILTER_NONE, FILTER_GRAY, FILTER_NEG, FILTER_HEAT, FILTER_PIX, FILTER_MIR]

EFFECT_NONE   = "None"
EFFECT_BGBLUR = "BG Blur"
EFFECT_MASK   = "Mask"
EFFECT_LABEL  = "Label"
EFFECT_GHOST  = "Ghost"
EFFECT_MBLUR  = "MotionBlur"

ALL_EFFECTS = [EFFECT_NONE, EFFECT_BGBLUR, EFFECT_MASK, EFFECT_LABEL, EFFECT_GHOST, EFFECT_MBLUR]

KEY_MAP_FILTERS = {
    ord('1'): FILTER_NONE,
    ord('2'): FILTER_GRAY,
    ord('3'): FILTER_NEG,
    ord('4'): FILTER_HEAT,
    ord('5'): FILTER_PIX,
    ord('6'): FILTER_MIR,
}

KEY_MAP_EFFECTS = {
    ord('!'): EFFECT_NONE,
    ord('a'): EFFECT_BGBLUR,
    ord('m'): EFFECT_MASK,
    ord('l'): EFFECT_LABEL,
    ord('d'): EFFECT_GHOST,
    ord('b'): EFFECT_MBLUR,
}

# etichette tasto per ogni effetto, stesso ordine di ALL_EFFECTS
EFFECT_KEY_LABELS = ["-", "a", "m", "l", "d", "b"]

ARROW_LEFT  = 81
ARROW_RIGHT = 83


# smista il frame al filtro colore giusto
def apply_current_filter(frame: np.ndarray, active_filter: str) -> np.ndarray:
    if active_filter == FILTER_GRAY:
        return apply_grayscale(frame)
    elif active_filter == FILTER_NEG:
        return apply_negative(frame)
    elif active_filter == FILTER_HEAT:
        return apply_heatmap(frame)
    elif active_filter == FILTER_PIX:
        return apply_pixelate(frame)
    elif active_filter == FILTER_MIR:
        # un secondo flip annulla quello di default fatto sopra nel loop
        return apply_mirror(frame)
    return frame.copy()


# smista il frame all'effetto giusto, calcola il gray una volta sola per non farlo due volte
def apply_current_effect(
    frame: np.ndarray,
    active_effect: str,
    prev_frame: np.ndarray | None,
) -> tuple[np.ndarray, int]:
    face_count = 0
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    if active_effect == EFFECT_BGBLUR:
        face_count = len(detect_faces(frame, gray))
        frame = apply_background_blur(frame)
    elif active_effect == EFFECT_MASK:
        face_count = len(detect_faces(frame, gray))
        frame = apply_mask_overlay(frame)
    elif active_effect == EFFECT_LABEL:
        face_count = len(detect_faces(frame, gray))
        frame = apply_custom_label(frame, CUSTOM_LABEL_TEXT)
    elif active_effect == EFFECT_GHOST:
        frame = apply_ghost_effect(frame, prev_frame)
    elif active_effect == EFFECT_MBLUR:
        frame = apply_motion_blur(frame)
    else:
        face_count = len(detect_faces(frame, gray))

    return frame, face_count


# crea il VideoWriter per salvare su MP4
def create_video_writer(width: int, height: int) -> cv2.VideoWriter:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    return cv2.VideoWriter(OUTPUT_VIDEO, fourcc, 20.0, (width, height))


# salva il frame corrente come JPG con timestamp nel nome
def save_screenshot(frame: np.ndarray) -> str:
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"screenshot_{timestamp}.jpg"
    cv2.imwrite(filename, frame)
    return filename


def main() -> None:
    cap = cv2.VideoCapture(WEBCAM_INDEX)
    if not cap.isOpened():
        print(f"[ERRORE] Impossibile aprire la webcam (indice {WEBCAM_INDEX}).")
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[INFO] Webcam aperta: {actual_w}x{actual_h}")

    active_filter_idx = 0
    active_effect_idx = 0
    fps_counter = FPSCounter(window_size=30)
    prev_frame = None

    is_recording = False
    video_writer = None
    record_tick = 0

    flash_alpha = 0.0
    FLASH_DECAY = 0.08

    KEY_QUIT       = ord('q')
    KEY_SCREENSHOT = ord('s')
    KEY_RECORD     = ord('r')

    print("[INFO] Avvio applicazione. Premi Q per uscire.")
    print("[INFO] Tasti 1-6: filtri | a/g/m/l/d/b: effetti | S: screenshot | R: rec")
    print("[INFO] Frecce <- ->: naviga barra filtri")

    # prima di entrare nel loop faccio girare le cascade su un frame vuoto
    # per caricarle in memoria e non avere il calo di FPS nei primi secondi
    print("[INFO] Warm-up cascade in corso...")
    _dummy = np.zeros((FRAME_HEIGHT, FRAME_WIDTH), dtype=np.uint8)
    from effects import _FACE_CASCADE
    _FACE_CASCADE.detectMultiScale(_dummy, 1.1, 5)
    print("[INFO] Warm-up completato.")

    try:
        while True:
            ret, raw_frame = cap.read()
            if not ret:
                print("[WARN] Frame non ricevuto dalla webcam, riprovo...")
                time.sleep(0.05)
                continue

            # flip di default: OpenCV legge la webcam speculata, questo la raddrizza
            # il filtro Mirror (tasto 6) fa un secondo flip e torna alla versione speculata
            raw_frame = cv2.flip(raw_frame, 1)

            fps = fps_counter.tick()

            key = cv2.waitKey(1) & 0xFF

            if key == KEY_QUIT:
                print("[INFO] Uscita richiesta.")
                break

            elif key == KEY_SCREENSHOT:
                fname = save_screenshot(raw_frame)
                print(f"[INFO] Screenshot salvato: {fname}")
                flash_alpha = 1.0

            elif key == KEY_RECORD:
                if not is_recording:
                    video_writer = create_video_writer(actual_w, actual_h)
                    is_recording = True
                    record_tick = 0
                    print(f"[INFO] Registrazione avviata -> {OUTPUT_VIDEO}")
                else:
                    if video_writer:
                        video_writer.release()
                        video_writer = None
                    is_recording = False
                    print("[INFO] Registrazione fermata.")

            elif key in KEY_MAP_FILTERS:
                active_filter_idx = ALL_FILTERS.index(KEY_MAP_FILTERS[key])

            elif key in KEY_MAP_EFFECTS:
                active_effect_idx = ALL_EFFECTS.index(KEY_MAP_EFFECTS[key])

            elif key == ARROW_LEFT:
                active_filter_idx = (active_filter_idx - 1) % len(ALL_FILTERS)

            elif key == ARROW_RIGHT:
                active_filter_idx = (active_filter_idx + 1) % len(ALL_FILTERS)

            processed = raw_frame.copy()
            processed = apply_current_filter(processed, ALL_FILTERS[active_filter_idx])
            processed, face_count = apply_current_effect(
                processed, ALL_EFFECTS[active_effect_idx], prev_frame
            )

            # salvo il frame elaborato (senza HUD) per il ghost effect e la registrazione
            prev_frame = processed.copy()

            if is_recording and video_writer:
                video_writer.write(processed)
                record_tick += 1

            if flash_alpha > 0:
                processed = draw_screenshot_flash(processed, flash_alpha)
                flash_alpha = max(0.0, flash_alpha - FLASH_DECAY)

            processed = draw_hud(
                processed,
                active_filter=ALL_FILTERS[active_filter_idx],
                active_effect=ALL_EFFECTS[active_effect_idx],
                fps=fps,
                face_count=face_count,
                filter_names=ALL_FILTERS,
                effect_names=ALL_EFFECTS,
                effect_keys=EFFECT_KEY_LABELS,
            )
            processed = draw_filter_bar(processed, ALL_FILTERS, active_filter_idx)
            processed = draw_recording_indicator(processed, is_recording, record_tick)

            cv2.imshow(WINDOW_TITLE, processed)

    finally:
        # rilascio sempre le risorse, anche se il programma crasha
        print("[INFO] Rilascio risorse...")
        cap.release()
        if video_writer:
            video_writer.release()
        cv2.destroyAllWindows()
        print("[INFO] Chiuso.")


if __name__ == "__main__":
    main()
