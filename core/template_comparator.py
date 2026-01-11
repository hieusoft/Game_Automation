import cv2
import os
import sys
import threading
from .image_processor import ImageProcessor


def process_template_comparison(device_manager, template_filename="ads.png", x1=35, y1=980, x2=90, y2=1030, threshold=0.99):
    """Process template comparison - so sánh vùng ảnh với template trên ảnh màn hình gốc"""
    try:
        device_serial = device_manager.get_device_serial()
        thread_id = threading.current_thread().name

        if template_filename == "ads.png":
            threshold= 0.9
        if template_filename == "tamgiac.png":
                    threshold= 0.7

        image_processor = ImageProcessor(device_manager)

        screen_path = image_processor.capture_screenshot()
        if not screen_path:
            return False, "capture_failed"

        img_source = cv2.imread(screen_path)
        if img_source is None:
            return False, "load_source_failed"

        height, width = img_source.shape[:2]
        if x2 > width or y2 > height or x1 >= x2 or y1 >= y2 or x1 < 0 or y1 < 0:
            print(f"[Thread-{thread_id}] Tọa độ không hợp lệ: ({x1},{y1},{x2},{y2}) với ảnh kích thước {width}x{height}", flush=True)

            debug_path = image_processor.get_image_path('debug_coordinates.png')
            cv2.imwrite(debug_path, img_source)
            print(f"[Thread-{thread_id}] Đã lưu ảnh debug tại: {debug_path}", flush=True)

            return False, "invalid_coordinates"

        region_of_interest = img_source[y1:y2, x1:x2]

        # Tìm đường dẫn template - hỗ trợ cả khi chạy từ source và exe
        if getattr(sys, 'frozen', False):
            # Đang chạy từ exe
            template_dir = os.path.join(sys._MEIPASS, 'template')
        else:
            # Đang chạy từ source code
            template_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'template')

        template_path = os.path.join(template_dir, template_filename)

        if not os.path.exists(template_path):
            print(f"[Thread-{thread_id}] Template không tồn tại: {template_path}")
            return False, "template_not_found"

        img_template = cv2.imread(template_path)
        if img_template is None:
            print(f"[Thread-{thread_id}] Không thể load template: {template_path}")
            return False, "template_load_failed"

        gray_region = cv2.cvtColor(region_of_interest, cv2.COLOR_BGR2GRAY)
        gray_template = cv2.cvtColor(img_template, cv2.COLOR_BGR2GRAY)

        if gray_region.shape[0] < gray_template.shape[0] or gray_region.shape[1] < gray_template.shape[1]:
            print(f"[Thread-{thread_id}] Vùng ảnh quá nhỏ so với template: {gray_region.shape} vs {gray_template.shape}")
            return False, "region_too_small"

        # Perform template matching
        result = cv2.matchTemplate(gray_region, gray_template, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

        # Kiểm tra ngưỡng matching
        if max_val >= threshold:
            # Tính toán vị trí tuyệt đối trên màn hình
            match_x = x1 + max_loc[0] + (gray_template.shape[1] // 2)  # Trung tâm template theo chiều ngang
            match_y = y1 + max_loc[1] + (gray_template.shape[0] // 2)  # Trung tâm template theo chiều dọc

            accuracy_percent = int(max_val * 100)
            template_name = template_filename.replace('.png', '').replace('_', ' ')
            if 'tamgiac' in template_filename.lower():
                print(f"[Thread-{thread_id}] {device_serial}: ✅ Phát hiện tam giác tại ({match_x}, {match_y}) - ({accuracy_percent}% chính xác)", flush=True)
            else:
                print(f"[Thread-{thread_id}] {device_serial}: ✅ {template_name} khớp tại ({match_x}, {match_y}) - ({accuracy_percent}% chính xác)", flush=True)
            return True, (match_x, match_y)
        else:
            if 'tamgiac' in template_filename.lower():
                print(f"[Thread-{thread_id}] {device_serial}: ❌ Tam giác không khớp - Nhiệm vụ không có", flush=True)
            else:
                accuracy_percent = int(max_val * 100)
                template_name = template_filename.replace('.png', '').replace('_', ' ')
                print(f"[Thread-{thread_id}] {device_serial}: ❌ {template_name} không khớp (chỉ {accuracy_percent}%)", flush=True)
            return False, None

    except Exception as e:
        device_serial = device_manager.get_device_serial()
        thread_id = threading.current_thread().name
        print(f"[Thread-{thread_id}] [So sánh template] {device_serial}: Thất bại - {str(e)}", flush=True)
        return False, "error"
