import cv2
import numpy as np


# converte in grigio e poi torna a BGR per mantenere 3 canali nel pipeline
def apply_grayscale(frame: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


# inverte tutti i valori dei pixel (255 - valore)
def apply_negative(frame: np.ndarray) -> np.ndarray:
    return cv2.bitwise_not(frame.copy())


# scala di grigi + colormap JET: pixel scuri → blu, pixel chiari → rosso
def apply_heatmap(frame: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return cv2.applyColorMap(gray, cv2.COLORMAP_JET)


# rimpicciolisce il frame e lo riingrandisce con INTER_NEAREST che non interpola,
# ottenendo i classici blocchetti dell'effetto pixel art
def apply_pixelate(frame: np.ndarray, pixel_size: int = 12) -> np.ndarray:
    output = frame.copy()
    h, w = output.shape[:2]
    small_w = max(1, w // pixel_size)
    small_h = max(1, h // pixel_size)
    small = cv2.resize(output, (small_w, small_h), interpolation=cv2.INTER_LINEAR)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)


# flip orizzontale — usato per togliere il flip di default fatto in main.py
def apply_mirror(frame: np.ndarray) -> np.ndarray:
    return cv2.flip(frame.copy(), 1)
