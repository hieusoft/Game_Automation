import cv2
import numpy as np
from models.bounding_box import BoundingBox
from utils.constants import THRESHOLD_VALUE, MIN_AREA_THRESHOLD, WIDTH_NORMALIZE_THRESHOLD_RATIO, WIDTH_DIFF_RATIO_THRESHOLD, WIDTH_ADJUST_BLEND_RATIO


class CharacterDetector:
    """Detects and processes character regions in images"""

    def __init__(self, image_processor):
        self.image_processor = image_processor
        self.threshold_value = THRESHOLD_VALUE
        self.min_area_threshold = MIN_AREA_THRESHOLD

    def detect_characters(self, img):
        """Detect character regions and return bounding boxes"""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # Create binary mask
            _, char_mask = cv2.threshold(gray, self.threshold_value, 255, cv2.THRESH_BINARY_INV)

            # Find contours
            contours, _ = cv2.findContours(char_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            # Filter contours by area
            large_contours = []
            for cnt in contours:
                area = cv2.contourArea(cnt)
                if area < self.min_area_threshold:
                    continue
                large_contours.append((cnt, area))

            # Save debug mask to device-specific directory
            char_mask_path = self.image_processor.get_image_path('char_mask_debug.jpg')
            cv2.imwrite(char_mask_path, char_mask)

            # Process contours to get character bounding boxes
            character_boxes, char_mask = self._process_contours_to_characters(large_contours, char_mask, gray)

            return character_boxes, char_mask

        except Exception as e:
            return [], None

    def _process_contours_to_characters(self, large_contours, char_mask, gray):
        """Process contours to extract character bounding boxes"""
        character_boxes = []

        num_contours = len(large_contours)

        if num_contours == 4:
            character_boxes = self._process_four_contours(large_contours)

        elif num_contours == 3:
            character_boxes = self._process_three_contours(large_contours)

        elif num_contours == 2:
            character_boxes = self._process_two_contours(large_contours)

        elif num_contours == 1:
            character_boxes = self._process_one_contour(large_contours[0], char_mask)

        else:
            character_boxes = self._process_multiple_contours(large_contours)

        # Normalize widths if needed
        character_boxes = self._normalize_widths(character_boxes, char_mask)

        return character_boxes, char_mask

    def _process_four_contours(self, large_contours):
        """Process 4 contours - use convex hull bounding boxes"""
        character_boxes = []
        for cnt, _ in large_contours:
            hull = cv2.convexHull(cnt)
            x, y, w, h = cv2.boundingRect(hull)
            character_boxes.append(BoundingBox(x, y, w, h))

        return character_boxes

    def _process_three_contours(self, large_contours):
        """Process 3 contours - split the largest one"""
        largest_idx = max(range(len(large_contours)), key=lambda i: large_contours[i][1])
        largest_cnt, _ = large_contours[largest_idx]

        # Create convex hull for largest contour
        hull = cv2.convexHull(largest_cnt)
        x, y, w, h = cv2.boundingRect(hull)
        mid_x = x + w // 2

        # Split largest into two parts
        left_box = BoundingBox(x, y, w//2, h)
        right_box = BoundingBox(mid_x, y, w//2, h)

        # Process remaining contours
        remaining_boxes = []
        for i, (cnt, _) in enumerate(large_contours):
            if i != largest_idx:
                hull = cv2.convexHull(cnt)
                remaining_boxes.append(BoundingBox(*cv2.boundingRect(hull)))

        character_boxes = [left_box, right_box] + remaining_boxes

        return character_boxes

    def _process_two_contours(self, large_contours):
        """Process 2 contours - analyze area ratios for intelligent splitting"""
        area1 = large_contours[0][1]
        area2 = large_contours[1][1]
        area_ratio = max(area1, area2) / min(area1, area2)

        if area_ratio <= 2.0:
            character_boxes = []
            for cnt, _ in large_contours:
                hull = cv2.convexHull(cnt)
                x, y, w, h = cv2.boundingRect(hull)
                mid_x = x + w // 2
                character_boxes.extend([
                    BoundingBox(x, y, w//2, h),
                    BoundingBox(mid_x, y, w//2, h)
                ])
        else:
            character_boxes = self._split_large_and_small_contours(large_contours, area1, area2)

        return character_boxes

    def _split_large_and_small_contours(self, large_contours, area1, area2):
        """Split large and small contours appropriately"""
        if area1 > area2:
            large_contour, small_contour = large_contours[0][0], large_contours[1][0]
        else:
            large_contour, small_contour = large_contours[1][0], large_contours[0][0]

        # Keep small contour as single character
        hull_small = cv2.convexHull(small_contour)
        x_small, y_small, w_small, h_small = cv2.boundingRect(hull_small)
        character_boxes = [BoundingBox(x_small, y_small, w_small, h_small)]

        # Split large contour into 3 parts
        hull_large = cv2.convexHull(large_contour)
        x_large, y_large, w_large, h_large = cv2.boundingRect(hull_large)
        third_w = w_large // 3

        for i in range(3):
            char_x = x_large + i * third_w
            char_w = third_w if i < 2 else (x_large + w_large - char_x)
            character_boxes.append(BoundingBox(char_x, y_large, char_w, h_large))

        return character_boxes

    def _process_one_contour(self, contour_data, char_mask):
        """Process 1 contour - split into 4 equal parts"""
        cnt, _ = contour_data
        hull = cv2.convexHull(cnt)

        # Create tight bounding box
        contour_mask = np.zeros_like(char_mask)
        cv2.drawContours(contour_mask, [hull], -1, 255, -1)

        contours_pixels = np.where(contour_mask > 0)
        if len(contours_pixels[0]) > 0 and len(contours_pixels[1]) > 0:
            y_min, y_max = np.min(contours_pixels[0]), np.max(contours_pixels[0])
            x_min, x_max = np.min(contours_pixels[1]), np.max(contours_pixels[1])
            x, y, w, h = x_min, y_min, x_max - x_min, y_max - y_min
        else:
            x, y, w, h = cv2.boundingRect(hull)

        # Split into 4 equal parts
        quarter_w = w // 4
        character_boxes = []

        for i in range(4):
            char_x = x + i * quarter_w
            char_w = quarter_w if i < 3 else (x + w - char_x)
            character_boxes.append(BoundingBox(char_x, y, char_w, h))

        return character_boxes

    def _process_multiple_contours(self, large_contours):
        """Process multiple contours - use all as bounding boxes"""
        character_boxes = []
        for cnt, _ in large_contours:
            hull = cv2.convexHull(cnt)
            character_boxes.append(BoundingBox(*cv2.boundingRect(hull)))
        return character_boxes

    def _normalize_widths(self, character_boxes, char_mask):
        """Normalize character widths if needed"""
        if len(character_boxes) <= 1:
            return character_boxes

        widths = [box.width for box in character_boxes]
        max_width = max(widths)
        min_width = min(widths)
        width_range = max_width - min_width

        avg_width = sum(widths) / len(widths)
        threshold = avg_width * WIDTH_NORMALIZE_THRESHOLD_RATIO

        if width_range > threshold:
            median_width = sorted(widths)[len(widths)//2]
            normalized_boxes = []

            for box in character_boxes:
                width_diff_ratio = abs(box.width - median_width) / median_width

                if width_diff_ratio > WIDTH_DIFF_RATIO_THRESHOLD:
                    center_x = box.x + box.width // 2

                    new_w = int(median_width * (1 - WIDTH_ADJUST_BLEND_RATIO) + box.width * WIDTH_ADJUST_BLEND_RATIO)
                    new_w = max(min_width, min(new_w, max_width))

                    new_x = center_x - new_w // 2
                    new_x = max(0, new_x)
                    if new_x + new_w > char_mask.shape[1]:
                        new_x = char_mask.shape[1] - new_w

                    normalized_boxes.append(BoundingBox(new_x, box.y, new_w, box.height))
                else:
                    normalized_boxes.append(box)

            character_boxes = normalized_boxes

        return character_boxes

    def find_best_match_character(self, character_boxes, match_center_x, match_center_y):
        """Find character closest to match center"""
        # Sort characters by x-coordinate
        character_boxes_with_indices = [(i, box) for i, box in enumerate(character_boxes)]
        character_boxes_with_indices.sort(key=lambda x: x[1].x)
        sorted_boxes = [box for _, box in character_boxes_with_indices]

        best_match_idx = -1
        min_distance = float('inf')

        for i, box in enumerate(sorted_boxes):
            distance = box.distance_to_point(match_center_x, match_center_y)

            if distance < min_distance:
                min_distance = distance
                best_match_idx = i

        return sorted_boxes, best_match_idx
