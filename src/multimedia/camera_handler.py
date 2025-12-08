import threading
import cv2
import numpy as np
import sys
from typing import Callable
from ..utils import config

class CameraHandler:
    def __init__(self, on_density: Callable[[float], None]):
        self.on_density = on_density
        self._running = False
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._cap = None

    def start(self) -> None:
        try:
            if sys.platform.startswith("win"):
                cap = cv2.VideoCapture(config.media.camera_index, cv2.CAP_DSHOW)
            else:
                cap = cv2.VideoCapture(config.media.camera_index)
            if not cap or not cap.isOpened():
                return
            self._cap = cap
            self._running = True
            self._thread.start()
        except Exception:
            self._cap = None

    def stop(self) -> None:
        self._running = False
        try:
            if self._cap is not None:
                self._cap.release()
        except Exception:
            pass

    def _loop(self) -> None:
        cap = self._cap or cv2.VideoCapture(config.media.camera_index)
        bg = None
        while self._running:
            ret, frame = cap.read()
            if not ret:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.GaussianBlur(gray, (7, 7), 0)
            if bg is None:
                bg = gray
                continue
            diff = cv2.absdiff(bg, gray)
            _, th = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
            th = cv2.dilate(th, None, iterations=2)
            cnts, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            moving_area = sum(cv2.contourArea(c) for c in cnts)
            total_area = frame.shape[0] * frame.shape[1]
            density = float(moving_area) / float(total_area)
            self.on_density(density)
        try:
            cap.release()
        except Exception:
            pass
