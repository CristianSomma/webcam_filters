import os
import cv2
import numpy as np

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")

# carica i modelli XML che OpenCV usa per rilevare le facce
_FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

# dizionario per non ricaricare i PNG da disco ad ogni frame
_asset_cache: dict[str, np.ndarray | None] = {}


# carica un asset PNG dalla cartella assets/, con cache per non rileggere ogni frame
def _load_asset(filename: str) -> np.ndarray | None:
    if filename not in _asset_cache:
        path = os.path.join(ASSETS_DIR, filename)
        if os.path.exists(path):
            # IMREAD_UNCHANGED serve per leggere anche il canale alpha se c'è
            _asset_cache[filename] = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        else:
            print(f"[WARN] Asset non trovato: {path}")
            _asset_cache[filename] = None
    return _asset_cache[filename]


# rileva i visi nel frame, accetta gray già calcolato per evitare conversioni doppie
def detect_faces(
    frame: np.ndarray,
    gray: np.ndarray | None = None,
) -> list[tuple[int, int, int, int]]:
    if gray is None:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = _FACE_CASCADE.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(60, 60),
    )
    return list(faces) if len(faces) > 0 else []


# sfoca tutto lo sfondo tenendo nitida solo la zona del viso
def apply_background_blur(frame: np.ndarray, blur_strength: int = 31) -> np.ndarray:
    output = frame.copy()
    if blur_strength % 2 == 0:
        blur_strength += 1

    blurred = cv2.GaussianBlur(output, (blur_strength, blur_strength), 0)

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = detect_faces(frame, gray)
    if not faces:
        return blurred

    # maschera nera, poi disegno un rettangolo bianco sulla zona del viso
    mask = np.zeros(frame.shape[:2], dtype=np.uint8)
    for x, y, w, h in faces:
        cv2.rectangle(mask, (x, y), (x + w, y + h), 255, thickness=-1)

    # bitwise_and con la maschera isola solo i pixel dove mask=255
    face_region = cv2.bitwise_and(output, output, mask=mask)
    inverted_mask = cv2.bitwise_not(mask)
    background = cv2.bitwise_and(blurred, blurred, mask=inverted_mask)

    return cv2.add(face_region, background)


# incolla un PNG sul frame con alpha blending, gestisce sia PNG a 4 che a 3 canali
def _overlay_png(
    frame: np.ndarray,
    asset_img: np.ndarray,
    x: int,
    y: int,
    w: int,
    h: int,
) -> np.ndarray:
    output = frame.copy()
    asset_resized = cv2.resize(asset_img, (w, h))

    if asset_resized.ndim == 3 and asset_resized.shape[2] == 4:
        # PNG con canale alpha esplicito
        asset_bgr = asset_resized[:, :, :3]
        alpha_channel = asset_resized[:, :, 3]
    else:
        # PNG a 3 canali senza alpha: tratto lo sfondo bianco come trasparente
        asset_bgr = asset_resized[:, :, :3]
        white_mask = np.all(asset_bgr > 240, axis=2)
        alpha_channel = np.where(white_mask, 0, 255).astype(np.uint8)

    # alpha normalizzato 0-1, replicato su 3 canali per il blending
    alpha = alpha_channel.astype(float) / 255.0
    alpha_3d = np.stack([alpha, alpha, alpha], axis=2)

    # clamp alle dimensioni del frame nel caso il PNG esca dai bordi
    y1, y2 = max(0, y), min(output.shape[0], y + h)
    x1, x2 = max(0, x), min(output.shape[1], x + w)
    ay1 = y1 - y
    ay2 = ay1 + (y2 - y1)
    ax1 = x1 - x
    ax2 = ax1 + (x2 - x1)

    if ay2 <= ay1 or ax2 <= ax1:
        return output

    roi = output[y1:y2, x1:x2].astype(float)
    asset_roi = asset_bgr[ay1:ay2, ax1:ax2].astype(float)
    alpha_roi = alpha_3d[ay1:ay2, ax1:ax2]

    # formula standard di alpha blending: risultato = asset*a + frame*(1-a)
    blended = asset_roi * alpha_roi + roi * (1.0 - alpha_roi)
    output[y1:y2, x1:x2] = blended.astype(np.uint8)
    return output


# sovrappone la maschera Spiderman su tutto il viso rilevato
def apply_mask_overlay(frame: np.ndarray) -> np.ndarray:
    output = frame.copy()
    asset = _load_asset("mask.png")
    if asset is None:
        return output

    # il PNG è 400x480, quindi aspect ratio 0.833
    PNG_ASPECT = 400 / 480

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = detect_faces(frame, gray)

    for fx, fy, fw, fh in faces:
        m_w = fw
        m_h = int(m_w / PNG_ASPECT)
        output = _overlay_png(output, asset, fx, fy, m_w, m_h)

    return output


# scrive un'etichetta di testo sopra ogni viso, centrata orizzontalmente
def apply_custom_label(frame: np.ndarray, label: str = "Student") -> np.ndarray:
    output = frame.copy()
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = detect_faces(frame, gray)

    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.7
    thickness = 2
    color_bg = (0, 0, 0)
    color_text = (0, 255, 255)

    for fx, fy, fw, fh in faces:
        (text_w, text_h), baseline = cv2.getTextSize(label, font, font_scale, thickness)
        text_x = fx + (fw - text_w) // 2
        text_y = fy - 10
        # rettangolo nero di sfondo per rendere leggibile il testo su qualsiasi colore
        cv2.rectangle(
            output,
            (text_x - 4, text_y - text_h - 4),
            (text_x + text_w + 4, text_y + baseline),
            color_bg,
            thickness=-1,
        )
        cv2.putText(output, label, (text_x, text_y), font, font_scale, color_text, thickness)

    return output


# mescola il frame corrente con quello precedente, chi si muove lascia una scia
def apply_ghost_effect(
    frame: np.ndarray, prev_frame: np.ndarray | None, alpha: float = 0.35
) -> np.ndarray:
    output = frame.copy()
    if prev_frame is None or prev_frame.shape != frame.shape:
        return output
    # addWeighted: frame_corrente*(1-alpha) + frame_precedente*alpha
    cv2.addWeighted(frame, 1.0 - alpha, prev_frame, alpha, 0, output)
    return output


# blur direzionale orizzontale: kernel 1D che media i pixel sulla riga, non sulla colonna
def apply_motion_blur(frame: np.ndarray, intensity: int = 13) -> np.ndarray:
    output = frame.copy()
    if intensity % 2 == 0:
        intensity += 1
    # kernel (1 x intensity): ogni pixel diventa la media dei suoi vicini orizzontali
    kernel = np.zeros((1, intensity), dtype=np.float32)
    kernel[0, :] = 1.0 / intensity
    return cv2.filter2D(output, ddepth=-1, kernel=kernel)
