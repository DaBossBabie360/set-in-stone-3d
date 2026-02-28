from __future__ import annotations

import sys
import threading
from dataclasses import dataclass
from importlib import import_module
from typing import Any


@dataclass
class EyeState:
    eyes_closed: bool
    ear: float
    confidence: float


class BlinkDetector:
    """Haar-cascade blink detector with threaded (non-blocking) camera capture."""

    def __init__(
        self,
        camera_index: int = 0,
        closed_threshold: float = 0.35,
        smooth_window: int = 2,
    ) -> None:
        self.closed_threshold = closed_threshold
        self.smooth_window = max(1, smooth_window)
        self._values: list[float] = []
        self._missing_frames = 0

        self._cv2 = self._load_cv2()
        cv2 = self._cv2

        self._cap = self._open_capture(camera_index)
        if not self._cap.isOpened():
            raise RuntimeError("Could not open webcam")

        # Lower resolution for faster processing
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

        self._face = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self._eye = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_eye.xml"
        )
        if self._face.empty() or self._eye.empty():
            raise RuntimeError("Could not load OpenCV Haar cascades")

        self._last_state = EyeState(eyes_closed=False, ear=0.9, confidence=0.0)

        # ── threaded capture ─────────────────────────────────────────
        self._frame = None
        self._frame_lock = threading.Lock()
        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    # ── helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _load_cv2() -> Any:
        try:
            return import_module("cv2")
        except Exception as exc:
            raise RuntimeError(f"OpenCV import failed: {exc}") from exc

    def _open_capture(self, camera_index: int):
        cv2 = self._cv2
        if sys.platform == "darwin":
            cap = cv2.VideoCapture(camera_index, cv2.CAP_AVFOUNDATION)
            if cap.isOpened():
                return cap
            cap.release()
        return cv2.VideoCapture(camera_index)

    def _capture_loop(self) -> None:
        """Background thread: grab frames as fast as the camera delivers them."""
        while self._running:
            ok, frame = self._cap.read()
            if ok and frame is not None:
                with self._frame_lock:
                    self._frame = frame

    def _smooth(self, value: float) -> float:
        self._values.append(value)
        if len(self._values) > self.smooth_window:
            self._values.pop(0)
        return float(sum(self._values) / len(self._values))

    @staticmethod
    def _largest_face(faces):
        if len(faces) == 0:
            return None
        return max(faces, key=lambda f: f[2] * f[3])

    # ── main read (non-blocking) ─────────────────────────────────────

    def read(self) -> EyeState:
        cv2 = self._cv2

        # Grab the latest frame from the background thread
        with self._frame_lock:
            frame = self._frame
        if frame is None:
            self._missing_frames += 1
            return self._fallback_state()

        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.equalizeHist(gray)  # improve contrast under variable lighting

            faces = self._face.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=4, minSize=(60, 60)
            )
            face = self._largest_face(faces)
            if face is None:
                self._missing_frames += 1
                return self._fallback_state()

            x, y, w, h = face
            # Search upper 65 % of face for eyes (forehead → nose bridge)
            eye_roi = gray[y : y + int(h * 0.65), x : x + w]

            eyes = self._eye.detectMultiScale(
                eye_roi, scaleFactor=1.05, minNeighbors=3, minSize=(15, 15)
            )

            eye_count = min(2, len(eyes))
            eye_area_total = 0.0
            if len(eyes) > 0:
                sorted_eyes = sorted(eyes, key=lambda e: e[2] * e[3], reverse=True)
                for _, _, ew, eh in sorted_eyes[:2]:
                    eye_area_total += float(ew * eh)

            face_area = float(max(1, w * h))
            area_ratio = eye_area_total / face_area
            area_term = max(0.0, min(1.0, area_ratio / 0.04))
            count_term = eye_count / 2.0
            openness_raw = 0.75 * count_term + 0.25 * area_term
            openness = self._smooth(openness_raw)
            eyes_closed = openness < self.closed_threshold
            confidence = min(
                1.0,
                abs(openness - self.closed_threshold) / 0.25 + 0.15 * eye_count,
            )

            self._missing_frames = 0
            self._last_state = EyeState(
                eyes_closed=eyes_closed, ear=openness, confidence=confidence
            )
            return self._last_state
        except Exception:
            self._missing_frames += 1
            return self._fallback_state()

    def _fallback_state(self) -> EyeState:
        if self._missing_frames <= 6:
            return self._last_state
        return EyeState(eyes_closed=False, ear=self._last_state.ear, confidence=0.0)

    def release(self) -> None:
        self._running = False
        if self._thread.is_alive():
            self._thread.join(timeout=1.0)
        if self._cap is not None:
            self._cap.release()
