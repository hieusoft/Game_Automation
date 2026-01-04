import cv2
import numpy as np
import os
from utils.constants import (
    SCALE_FACTOR, TEMPLATE_MIN_SIZE, CONTOUR_MIN_AREA,
    MORPHOLOGY_KERNEL_SIZE, ASPECT_RATIO_MIN, ASPECT_RATIO_MAX,
    ASPECT_RATIO_SCORE_FACTOR
)


class TemplateExtractor:
    """Extracts template from image using contour detection"""

    def __init__(self, image_processor):
        self.image_processor = image_processor
        self.scale_factor = SCALE_FACTOR
        self.min_template_size = TEMPLATE_MIN_SIZE
        self.min_area = CONTOUR_MIN_AREA

    def extract_template(self, image_path="a.png"):
        """Extract template with improved accuracy"""
        try:
            # Use device-specific path if image_path is relative
            if not os.path.isabs(image_path):
                image_path = self.image_processor.get_image_path(image_path)

            img = cv2.imread(image_path)
            if img is None:
                print(f"Không thể tải ảnh: {image_path}")
                return False

            # Scale up image for better processing
            img_large = cv2.resize(
                img,
                (img.shape[1] * self.scale_factor, img.shape[0] * self.scale_factor),
                interpolation=cv2.INTER_NEAREST
            )

            # Convert to grayscale and create mask
            gray_large = cv2.cvtColor(img_large, cv2.COLOR_BGR2GRAY)
            _, black_mask = cv2.threshold(gray_large, 40, 255, cv2.THRESH_BINARY_INV)

            # Clean up mask with morphology operations
            kernel = np.ones(MORPHOLOGY_KERNEL_SIZE, np.uint8)
            black_mask = cv2.morphologyEx(black_mask, cv2.MORPH_CLOSE, kernel, iterations=1)
            black_mask = cv2.morphologyEx(black_mask, cv2.MORPH_OPEN, kernel, iterations=1)

            # Find contours
            contours, _ = cv2.findContours(black_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

            # Process contours to find best template
            valid_contours = self._process_contours(contours)

            if not valid_contours:
                print("Không tìm thấy contours hợp lệ để trích xuất template")
                return False

            # Select and extract best template
            success = self._extract_best_template(img_large, valid_contours)
            return success

        except Exception as e:
            print(f"Lỗi trích xuất template: {e}")
            return False

    def _process_contours(self, contours):
        """Process contours and return valid ones with scores"""
        valid_contours = []

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area >= self.min_area:
                x, y, w, h = cv2.boundingRect(cnt)

                # Calculate quality metrics
                aspect_ratio = float(w) / h if h > 0 else 0
                compactness = area / (w * h) if w * h > 0 else 0

                # Score based on area and aspect ratio
                score = area * (1.0 if ASPECT_RATIO_MIN < aspect_ratio < ASPECT_RATIO_MAX else ASPECT_RATIO_SCORE_FACTOR) * compactness

                valid_contours.append((cnt, area, x, y, w, h, score))

        # print(f"Tìm thấy {len(valid_contours)} contours hợp lệ")
        return valid_contours

    def _extract_best_template(self, img_large, valid_contours):
        """Extract the best template from valid contours"""
        # Sort by score and select best
        valid_contours.sort(key=lambda x: x[6], reverse=True)
        best_contour, best_area, x, y, w, h, best_score = valid_contours[0]

        # print(f"Chọn contour tốt nhất: diện tích={best_area:.0f}, kích thước={w}x{h}, điểm={best_score:.2f}")
        # print(f"Loại bỏ {len(valid_contours)-1} contours khác có điểm thấp hơn")

        # Debug: Show top 3 contours
        # for i, (cnt, area, cx, cy, cw, ch, score) in enumerate(valid_contours[:3]):
        #     print(f"  Contour {i+1}: diện tích={area:.0f}, vị trí=({cx},{cy}), kích thước={cw}x{ch}, điểm={score:.2f}")

        # Calculate crop margins
        margin_y = max(1, int(h * 0.02))  # 2% of height
        margin_x = max(1, int(w * 0.02))  # 2% of width

        y_start = y + margin_y
        y_end = y + h - margin_y
        x_start = x + margin_x
        x_end = x + w - margin_x

        # Validate crop region
        if y_end <= y_start or x_end <= x_start:
            print("Cảnh báo: Lề cắt không hợp lệ, sử dụng bounding box gốc")
            y_start, y_end = y, y + h
            x_start, x_end = x, x + w

        # Extract template
        template = img_large[y_start:y_end, x_start:x_end]

        if template.size == 0:
            print("Lỗi: Template rỗng sau khi cắt, sử dụng bounding box gốc")
            template = img_large[y:y+h, x:x+w]

        # print(f"Vùng template đã cắt: ({x_start},{y_start}) đến ({x_end},{y_end}) -> kích thước {template.shape}")

        # Resize back to original scale
        success = self._resize_and_save_template(template)
        return success

    def _resize_and_save_template(self, template):
        """Resize template and save to file"""
        original_h, original_w = template.shape[:2]
        small_h, small_w = original_h // self.scale_factor, original_w // self.scale_factor

        # Ensure minimum size
        if small_h < self.min_template_size or small_w < self.min_template_size:
            # print(f"Template quá nhỏ ({small_h}x{small_w}), giữ kích thước tối thiểu")
            small_h = max(small_h, self.min_template_size)
            small_w = max(small_w, self.min_template_size)

        # Resize and save
        template_small = cv2.resize(template, (small_w, small_h), interpolation=cv2.INTER_AREA)
        # print(f"Kích thước template cuối cùng: {template_small.shape}")

        # Save to device-specific directory
        nv_path = self.image_processor.get_image_path('nv.png')
        cv2.imwrite(nv_path, template_small, [cv2.IMWRITE_PNG_COMPRESSION, 0])


        return nv_path
