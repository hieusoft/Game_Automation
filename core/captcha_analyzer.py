from .image_processor import ImageProcessor
from .template_extractor import TemplateExtractor
from .template_matcher import TemplateMatcher
from .character_detector import CharacterDetector
from .result_visualizer import ResultVisualizer
import cv2
import os
import shutil
import threading


def process_captcha_analysis(device_manager):
    """Process captcha analysis for a single device"""
    device_serial = device_manager.get_device_serial()

    try:
        # Initialize components for this device
        image_processor = ImageProcessor(device_manager)

        # Step 1: Capture and crop screenshot
        crop_result = image_processor.capture_and_crop_screenshot()
        if not crop_result:
            return False, -1

        all_path, a_path = crop_result

        # Lưu đường dẫn captcha riêng để xử lý
        captcha_path = image_processor.get_image_path('captcha.png')
        # Copy all.png thành captcha.png để xử lý riêng
        shutil.copy2(all_path, captcha_path)

        # Ở đây bạn có thể thêm logic xử lý captcha riêng biệt
        # Ví dụ: gửi captcha image đến AI service để nhận diện
        # Hoặc áp dụng các thuật toán xử lý captcha đặc biệt

        # Initialize components for captcha processing
        template_extractor = TemplateExtractor(image_processor)
        template_matcher = TemplateMatcher(image_processor)
        character_detector = CharacterDetector(image_processor)
        result_visualizer = ResultVisualizer(image_processor)

        # Step 2: Extract template from a.png
        nv_path = template_extractor.extract_template()
        if not nv_path:
            return False, -1

        # Step 3: Load images for template matching
        img_large = cv2.imread(all_path)
        img_small = cv2.imread(nv_path)

        if img_large is None or img_small is None:
            return False, -1

        # Perform template matching
        max_loc, max_val, template_name, templates = template_matcher.perform_template_matching(img_large, img_small)

        # Draw and save match result
        match_center_x, match_center_y, match_region = result_visualizer.draw_match_result(
            img_large.copy(), max_loc, max_val, template_name, templates
        )

        # Step 4: Detect characters
        character_boxes, char_mask = character_detector.detect_characters(img_large.copy())

        # Step 5: Find best match character
        character_boxes, best_match_idx = character_detector.find_best_match_character(
            character_boxes, match_center_x, match_center_y
        )

        # Step 6: Visualize final results
        result_visualizer.visualize_results(
            img_large, character_boxes, best_match_idx, match_center_x, match_center_y, char_mask
        )

        return True, best_match_idx  # Success with actual character index

    except Exception as e:
        thread_id = threading.current_thread().name
        print(f"[Thread-{thread_id}] [Xử lý captcha] {device_serial}: Thất bại - {str(e)}")
        return False, -1  # Failed
