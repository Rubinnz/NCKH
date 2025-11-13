import cv2
import numpy as np
from PIL import Image

class ImageProcessor:
    def __init__(self, image_path: str):
        self.image_path = image_path
        self.image = cv2.imread(image_path)
        if self.image is None:
            raise ValueError(f"Không thể đọc ảnh: {image_path}")
        self.gray = None
        self.thresh = None
        self.processed_cv = None

    def to_gray(self):
        self.gray = cv2.cvtColor(self.image, cv2.COLOR_BGR2GRAY)

    def apply_threshold(self):
        self.thresh = cv2.adaptiveThreshold(
            self.gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 35, 11
        )

    def find_contours(self):
        contours, _ = cv2.findContours(self.thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        self.contours = contours

    def find_largest_contour(self):
        if not self.contours:
            raise ValueError("Không tìm thấy contour nào.")
        self.largest = max(self.contours, key=cv2.contourArea)

    def crop_to_largest_contour(self):
        x, y, w, h = cv2.boundingRect(self.largest)
        pad = max(5, int(min(w, h) * 0.02))
        x0, y0 = max(0, x - pad), max(0, y - pad)
        x1, y1 = min(self.image.shape[1], x + w + pad), min(self.image.shape[0], y + h + pad)
        self.processed_cv = self.image[y0:y1, x0:x1].copy()

    def process_image(self):
        self.to_gray()
        self.apply_threshold()
        self.find_contours()
        self.find_largest_contour()
        self.crop_to_largest_contour()

    def get_processed_image_cv(self):
        if self.processed_cv is None:
            raise RuntimeError("Chưa process. Hãy gọi process_image() trước.")
        return self.processed_cv

    def get_processed_image_pil(self) -> Image.Image:
        """Trả về ảnh đã crop dạng PIL Image (RGB)."""
        cv_img = self.get_processed_image_cv()
        rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        return Image.fromarray(rgb)
