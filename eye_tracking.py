"""Threaded webcam and MediaPipe Face Mesh iris tracking."""
from __future__ import annotations
import threading, time, os
from dataclasses import dataclass
from pathlib import Path
import cv2
import numpy as np

@dataclass
class TrackingFrame:
    image: np.ndarray | None = None
    feature: tuple | None = None
    face_detected: bool = False
    message: str = "Stopped"
    timestamp: float = 0.0

class EyeTracker:
    # FaceMesh iris points and horizontal eye corners (refine_landmarks=True).
    LEFT_IRIS, RIGHT_IRIS = range(468, 473), range(473, 478)
    LEFT_CORNERS, RIGHT_CORNERS = (33, 133), (362, 263)

    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._frame = TrackingFrame()
        self.error = None
        self.backend_name = "Not started"

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        if self.running:
            return
        self.error = None
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="EyeSpeak-Webcam", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def get_frame(self):
        with self._lock:
            return self._frame

    def _publish(self, **kwargs):
        with self._lock:
            self._frame = TrackingFrame(timestamp=time.monotonic(), **kwargs)

    @staticmethod
    def _eye_ratio(landmarks, iris_ids, corners):
        iris = np.mean([[landmarks[i].x, landmarks[i].y] for i in iris_ids], axis=0)
        a, b = (landmarks[i] for i in corners)
        width = b.x - a.x
        if abs(width) < 1e-5:
            raise ValueError("Eye landmarks too close")
        return ((iris[0] - a.x) / width, (iris[1] - (a.y+b.y)/2) / abs(width))

    def _run(self):
        cap = None
        try:
            self._publish(message="Loading face tracking…")
            # MediaPipe's first import is comparatively expensive; keep it off Tk's thread.
            import mediapipe as mp
            backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
            cap = cv2.VideoCapture(int(self.camera_index), backend)
            if not cap.isOpened():
                self.error = f"Could not open webcam {self.camera_index}. Check permissions or choose another camera."
                self._publish(message=self.error)
                return
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            model = Path(os.environ.get("EYESPEAK_FACE_LANDMARKER_MODEL", "")) if os.environ.get("EYESPEAK_FACE_LANDMARKER_MODEL") else Path(__file__).parent / "models" / "face_landmarker.task"
            use_landmarker = model.is_file() and hasattr(mp, "tasks")
            if use_landmarker:
                try:
                    vision = mp.tasks.vision
                    options = vision.FaceLandmarkerOptions(
                        base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
                        running_mode=vision.RunningMode.VIDEO, num_faces=1,
                        min_face_detection_confidence=0.55,
                        min_face_presence_confidence=0.55,
                        min_tracking_confidence=0.55)
                    processor = vision.FaceLandmarker.create_from_options(options)
                    self.backend_name = "MediaPipe Face Landmarker"
                except Exception:
                    use_landmarker = False
            if not use_landmarker:
                processor = mp.solutions.face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True,
                    min_detection_confidence=0.55, min_tracking_confidence=0.55)
                self.backend_name = "MediaPipe Face Mesh (fallback)"
            with processor:
                while not self._stop.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        self.error = "Webcam disconnected or stopped returning frames."
                        self._publish(message=self.error)
                        break
                    frame = cv2.flip(frame, 1)
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    if use_landmarker:
                        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                        result = processor.detect_for_video(image, int(time.monotonic() * 1000))
                        faces = result.face_landmarks
                    else:
                        result = processor.process(rgb)
                        faces = result.multi_face_landmarks
                    feature, detected = None, False
                    if faces:
                        lm = faces[0] if use_landmarker else faces[0].landmark
                        try:
                            l = self._eye_ratio(lm, self.LEFT_IRIS, self.LEFT_CORNERS)
                            r = self._eye_ratio(lm, self.RIGHT_IRIS, self.RIGHT_CORNERS)
                            feature, detected = (l[0], l[1], r[0], r[1]), True
                            h, w = frame.shape[:2]
                            for ids in (self.LEFT_IRIS, self.RIGHT_IRIS):
                                for i in ids:
                                    cv2.circle(frame, (int(lm[i].x*w), int(lm[i].y*h)), 2, (80, 235, 190), -1)
                            for i in self.LEFT_CORNERS + self.RIGHT_CORNERS:
                                cv2.circle(frame, (int(lm[i].x*w), int(lm[i].y*h)), 3, (255, 190, 75), -1)
                        except (IndexError, ValueError):
                            pass
                    status = "Face Landmarker" if use_landmarker else "Face Mesh"
                    self._publish(image=frame, feature=feature, face_detected=detected,
                                  message=f"{status}: eyes tracked" if detected else "Looking for face / eyes")
                    time.sleep(0.012)
        except Exception as exc:
            self.error = f"Tracking error: {exc}"
            self._publish(message=self.error)
        finally:
            if cap is not None:
                cap.release()
            if not self.error:
                self._publish(message="Stopped")
