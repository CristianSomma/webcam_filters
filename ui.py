import time
import cv2
import numpy as np

HUD_FONT = cv2.FONT_HERSHEY_SIMPLEX
HUD_FONT_SCALE = 0.6
HUD_THICKNESS = 2
HUD_COLOR = (0, 255, 120)
HUD_SHADOW_COLOR = (0, 0, 0)
HUD_PADDING = 10

BAR_HEIGHT = 36
BAR_BG_COLOR = (20, 20, 20)
BAR_ACTIVE_COLOR = (0, 200, 80)
BAR_INACTIVE_COLOR = (140, 140, 140)
BAR_TEXT_ACTIVE = (0, 0, 0)
BAR_TEXT_INACTIVE = (220, 220, 220)

REC_RADIUS = 8
REC_COLOR = (0, 0, 220)
REC_TEXT_COLOR = (0, 0, 220)


# calcola gli FPS con media mobile su N frame per evitare valori troppo ballerini
class FPSCounter:
    def __init__(self, window_size: int = 30):
        self._timestamps: list[float] = []
        self._window = window_size

    def tick(self) -> float:
        now = time.time()
        self._timestamps.append(now)
        if len(self._timestamps) > self._window:
            self._timestamps.pop(0)
        if len(self._timestamps) < 2:
            return 0.0
        elapsed = self._timestamps[-1] - self._timestamps[0]
        if elapsed <= 0:
            return 0.0
        return (len(self._timestamps) - 1) / elapsed


# scrive testo con ombra nera sotto per leggerlo su qualsiasi sfondo
def _draw_text_with_shadow(
    frame: np.ndarray,
    text: str,
    pos: tuple[int, int],
    font_scale: float = HUD_FONT_SCALE,
    color: tuple = HUD_COLOR,
    thickness: int = HUD_THICKNESS,
) -> None:
    x, y = pos
    cv2.putText(
        frame, text, (x + 1, y + 1),
        HUD_FONT, font_scale, HUD_SHADOW_COLOR, thickness + 1, cv2.LINE_AA
    )
    cv2.putText(
        frame, text, (x, y),
        HUD_FONT, font_scale, color, thickness, cv2.LINE_AA
    )


# disegna l'HUD in alto a sinistra con lista filtri, effetti, FPS e visi rilevati
def draw_hud(
    frame: np.ndarray,
    active_filter: str,
    active_effect: str,
    fps: float,
    face_count: int,
    filter_names: list[str] | None = None,
    effect_names: list[str] | None = None,
    effect_keys: list[str] | None = None,
) -> np.ndarray:
    y_offset = HUD_PADDING + 18
    _draw_text_with_shadow(frame, "Filters:", (HUD_PADDING, y_offset), font_scale=0.5)
    y_offset += 22

    if filter_names:
        for i, name in enumerate(filter_names):
            is_active = name == active_filter
            label = f"[{i + 1}] {name}"
            color = (0, 230, 80) if is_active else (170, 170, 170)
            scale = 0.48 if is_active else 0.45
            thick = 2 if is_active else 1
            _draw_text_with_shadow(frame, label, (HUD_PADDING + 6, y_offset),
                                   font_scale=scale, color=color, thickness=thick)
            y_offset += 18
    else:
        _draw_text_with_shadow(frame, active_filter, (HUD_PADDING + 6, y_offset), font_scale=0.48)
        y_offset += 18

    y_offset += 4

    _draw_text_with_shadow(frame, "Effects:", (HUD_PADDING, y_offset), font_scale=0.5)
    y_offset += 22

    if effect_names and effect_keys:
        for name, key in zip(effect_names, effect_keys):
            is_active = name == active_effect
            label = f"[{key}] {name}"
            color = (80, 200, 255) if is_active else (170, 170, 170)
            scale = 0.48 if is_active else 0.45
            thick = 2 if is_active else 1
            _draw_text_with_shadow(frame, label, (HUD_PADDING + 6, y_offset),
                                   font_scale=scale, color=color, thickness=thick)
            y_offset += 18
    else:
        _draw_text_with_shadow(frame, active_effect, (HUD_PADDING + 6, y_offset), font_scale=0.48)
        y_offset += 18

    y_offset += 8

    fps_text = f"FPS: {fps:.1f}"
    # diventa arancione sotto i 20 FPS per segnalare il calo
    fps_color = (0, 255, 120) if fps >= 20 else (0, 140, 255)
    _draw_text_with_shadow(frame, fps_text, (HUD_PADDING, y_offset), color=fps_color)
    y_offset += 22

    _draw_text_with_shadow(frame, f"Faces: {face_count}", (HUD_PADDING, y_offset))
    return frame


# barra in basso con le tab dei filtri, quella attiva evidenziata in verde
def draw_filter_bar(
    frame: np.ndarray,
    filter_names: list[str],
    active_index: int,
) -> np.ndarray:
    h, w = frame.shape[:2]
    bar_y = h - BAR_HEIGHT

    # rettangolo semitrasparente come sfondo della barra
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, bar_y), (w, h), BAR_BG_COLOR, -1)
    cv2.addWeighted(overlay, 0.35, frame, 0.65, 0, frame)

    if not filter_names:
        return frame

    tab_w = w // len(filter_names)
    name_scale = 0.38
    key_scale = 0.32
    font_thickness = 1

    for i, name in enumerate(filter_names):
        tab_x = i * tab_w
        is_active = i == active_index
        key_label = str(i + 1)

        if is_active:
            cv2.rectangle(frame, (tab_x + 2, bar_y + 2), (tab_x + tab_w - 2, h - 2),
                          BAR_ACTIVE_COLOR, -1)

        text_color = BAR_TEXT_ACTIVE if is_active else BAR_TEXT_INACTIVE
        key_color = (0, 80, 0) if is_active else (100, 100, 100)

        (kw, kh), _ = cv2.getTextSize(key_label, HUD_FONT, key_scale, font_thickness)
        cv2.putText(frame, key_label,
                    (tab_x + (tab_w - kw) // 2, bar_y + kh + 3),
                    HUD_FONT, key_scale, key_color, font_thickness, cv2.LINE_AA)

        (tw, th), _ = cv2.getTextSize(name, HUD_FONT, name_scale, font_thickness)
        cv2.putText(frame, name,
                    (tab_x + (tab_w - tw) // 2, bar_y + BAR_HEIGHT - 6),
                    HUD_FONT, name_scale, text_color, font_thickness, cv2.LINE_AA)

    return frame


# pallino rosso REC nell'angolo in alto a destra, lampeggia ogni 30 frame
def draw_recording_indicator(frame: np.ndarray, is_recording: bool, tick: int) -> np.ndarray:
    if not is_recording:
        return frame
    h, w = frame.shape[:2]
    if (tick // 30) % 2 == 0:
        cx, cy = w - 20, 20
        cv2.circle(frame, (cx, cy), REC_RADIUS, REC_COLOR, -1)
        cv2.putText(frame, "REC", (cx - 45, cy + 5),
                    HUD_FONT, 0.55, REC_TEXT_COLOR, 2, cv2.LINE_AA)
    return frame


# flash bianco che svanisce dopo uno screenshot
def draw_screenshot_flash(frame: np.ndarray, flash_alpha: float) -> np.ndarray:
    if flash_alpha <= 0.0:
        return frame
    white = np.full_like(frame, 255)
    cv2.addWeighted(white, flash_alpha, frame, 1.0 - flash_alpha, 0, frame)
    return frame
