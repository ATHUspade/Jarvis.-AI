"""
camera.py - Face detection module for JARVIS
Uses OpenCV with Haar cascades — fully local, no cloud processing.
"""

import threading
import time

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False


class CameraModule:
    """
    Manages webcam feed and real-time face detection.
    Privacy-first: camera is only active when explicitly enabled by the user.
    No images are stored or transmitted externally.
    """

    def __init__(self, on_face_detected_cb=None, on_face_lost_cb=None):
        self.on_face_detected = on_face_detected_cb
        self.on_face_lost = on_face_lost_cb

        self.enabled = False
        self.face_present = False
        self._cap = None
        self._thread = None
        self._stop_event = threading.Event()

        # Load OpenCV Haar cascade for face detection
        self._face_cascade = None
        if HAS_CV2:
            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            self._face_cascade = cv2.CascadeClassifier(cascade_path)
            if self._face_cascade.empty():
                print("[Camera] Warning: Haar cascade not loaded")
                self._face_cascade = None

        # Debounce: only fire callbacks after face detected N consecutive frames
        self._face_frame_count = 0
        self._no_face_frame_count = 0
        self.DETECTION_THRESHOLD = 8     # Frames before "face detected"
        self.LOST_THRESHOLD = 20          # Frames before "face lost"

        print(f"[Camera] OpenCV available: {HAS_CV2}")

    def start(self):
        """Enable camera and begin face detection loop."""
        if not HAS_CV2 or not self._face_cascade:
            print("[Camera] OpenCV not available")
            return False

        if self.enabled:
            return True

        self._cap = cv2.VideoCapture(0)
        if not self._cap.isOpened():
            print("[Camera] Could not open webcam (index 0)")
            return False

        # Lower resolution for performance
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
        self._cap.set(cv2.CAP_PROP_FPS, 15)

        self.enabled = True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._detect_loop, daemon=True)
        self._thread.start()
        print("[Camera] Started")
        return True

    def stop(self):
        """Disable camera and release all resources."""
        self.enabled = False
        self._stop_event.set()

        if self._cap and self._cap.isOpened():
            self._cap.release()
            self._cap = None

        self.face_present = False
        self._face_frame_count = 0
        self._no_face_frame_count = 0
        print("[Camera] Stopped")

    def _detect_loop(self):
        """Main detection loop — runs in background thread."""
        while not self._stop_event.is_set() and self.enabled:
            if not self._cap or not self._cap.isOpened():
                break

            ret, frame = self._cap.read()
            if not ret:
                time.sleep(0.1)
                continue

            # Convert to grayscale for detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.equalizeHist(gray)

            # Detect faces
            faces = self._face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(60, 60),
                flags=cv2.CASCADE_SCALE_IMAGE,
            )

            face_detected = len(faces) > 0

            if face_detected:
                self._face_frame_count += 1
                self._no_face_frame_count = 0

                # Trigger "face present" after threshold
                if not self.face_present and self._face_frame_count >= self.DETECTION_THRESHOLD:
                    self.face_present = True
                    if self.on_face_detected:
                        self.on_face_detected()
            else:
                self._no_face_frame_count += 1
                self._face_frame_count = 0

                # Trigger "face lost" after threshold
                if self.face_present and self._no_face_frame_count >= self.LOST_THRESHOLD:
                    self.face_present = False
                    if self.on_face_lost:
                        self.on_face_lost()

            # ~15 fps — enough for detection, light on CPU
            time.sleep(0.067)

    def is_available(self) -> bool:
        return HAS_CV2 and self._face_cascade is not None

    def is_face_present(self) -> bool:
        return self.face_present
