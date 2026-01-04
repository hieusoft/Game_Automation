import cv2
import numpy as np
from utils.constants import GAUSSIAN_BLUR_SIZE, TEMPLATE_SCALES, MATCHING_METHODS


class TemplateMatcher:
    """Handles template matching operations"""

    def __init__(self, image_processor):
        self.image_processor = image_processor
        self.blur_size = GAUSSIAN_BLUR_SIZE
        self.scales = TEMPLATE_SCALES
        self.methods = [getattr(cv2, method) for method in MATCHING_METHODS]

    def perform_template_matching(self, source_img, template_img):
        """Perform template matching with multiple scales and orientations"""
        try:
            # Convert to grayscale
            gray_source = cv2.cvtColor(source_img, cv2.COLOR_BGR2GRAY)
            gray_template = cv2.cvtColor(template_img, cv2.COLOR_BGR2GRAY)

            # Apply preprocessing
            gray_template_blurred = cv2.GaussianBlur(gray_template, self.blur_size, 0)
            gray_source_blurred = cv2.GaussianBlur(gray_source, self.blur_size, 0)

            # Create templates with different scales and orientations
            templates = self._create_template_variations(gray_template_blurred)

            # print("Đang so sánh với các hướng và tỷ lệ khác nhau...")

            # Find best match
            best_result = self._find_best_match(gray_source_blurred, templates)

            return best_result

        except Exception as e:
            print(f"Lỗi matching template: {e}")
            return None, 0, "", []

    def _create_template_variations(self, template):
        """Create template variations with different scales and orientations"""
        templates = []

        for scale in self.scales:
            scaled = cv2.resize(template, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
            scaled_flipped = cv2.flip(scaled, 1)

            templates.append((f"Scale {scale:.1f} - Gốc", scaled))
            templates.append((f"Scale {scale:.1f} - Lật ngang", scaled_flipped))

        return templates

    def _find_best_match(self, source, templates):
        """Find the best template match"""
        best_max_val = 0
        best_max_loc = None
        best_template_name = ""
        best_result = None

        for template_name, template_img in templates:
            # Skip if template is larger than source
            if template_img.shape[0] > source.shape[0] or template_img.shape[1] > source.shape[1]:
                continue

            # Try different matching methods
            best_method_val = 0
            best_method_loc = None

            for method in self.methods:
                result = cv2.matchTemplate(source, template_img, method)
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

                # Handle different method types
                if method in [cv2.TM_CCOEFF, cv2.TM_CCOEFF_NORMED]:
                    val = max_val
                    loc = max_loc
                else:
                    val = max(0, max_val)

                if val > best_method_val:
                    best_method_val = val
                    best_method_loc = loc

            # print(f"Template '{template_name}': độ khớp {best_method_val:.4f}")

            # Update best result
            if best_method_val > best_max_val:
                best_max_val = best_method_val
                best_max_loc = best_method_loc
                best_template_name = template_name
                best_result = result

        # print(f"Độ khớp tốt nhất: {best_max_val:.4f}")

        # Handle no valid matches
        if best_max_val == 0:
            # print("Cảnh báo: Không tìm thấy kết quả khớp template hợp lệ, best_max_val bằng 0")
            if templates:
                best_template_name = templates[0][0]
                best_max_loc = (0, 0)
                print(f"Sử dụng template dự phòng: {best_template_name}")

        return best_max_loc, best_max_val, best_template_name, templates
