#!/usr/bin/env python3
"""
Main entry point for the multi-device game automation system
"""
import time
import cv2
import threading
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from core import (
    MultiDeviceManager,
    ImageProcessor,
    TemplateExtractor,
    TemplateMatcher,
    CharacterDetector,
    ResultVisualizer,
    process_template_comparison,
    process_captcha_analysis,
    BoxProcessor
)
from core.device_manager import setup_console_encoding


console_lock = threading.Lock()

def show_menu():
    """Display main menu and get user choice"""
    while True:
        print("\n" + "="*60)
        print("           HỆ THỐNG TỰ ĐỘNG HÓA GAME")
        print("="*60)
        print("1. Treo Game - Chế độ treo game")
        print("2. Treo Ruby - Chế độ treo ruby")
        print("3. Treo Cả Hai - Chế độ treo cả game và ruby")
        print("0. Thoát - Thoát chương trình")
        print("="*60)

        try:
            choice = input("Vui lòng chọn chế độ (1-3) hoặc 0 để thoát: ").strip()

            if choice == "1":
                return "game"
            elif choice == "2":
                return "ruby"
            elif choice == "3":
                return "both"
            elif choice == "0":
                print("Tạm biệt!")
                return None
            else:
                print("Lựa chọn không hợp lệ. Vui lòng chọn lại.")

        except KeyboardInterrupt:
            print("\n\nĐã hủy bỏ chương trình.")
            return None
        except Exception as e:
            print(f"Lỗi nhập liệu: {e}")
            continue

def thread_safe_print(*args, **kwargs):
    """Thread-safe print function"""
    with console_lock:
        print(*args, **kwargs)

def process_single_device(device_manager, mode="game"):
    """Process automation for a single device (thread-safe)"""
    device_serial = device_manager.get_device_serial()
    thread_id = threading.current_thread().name

    thread_safe_print(f"\n[Thread-{thread_id}] ============ XỬ LÝ THIẾT BỊ {device_serial} ============")

    try:
        # Initialize components for this device
        image_processor = ImageProcessor(device_manager)
        template_extractor = TemplateExtractor(image_processor)
        template_matcher = TemplateMatcher(image_processor)
        character_detector = CharacterDetector(image_processor)
        result_visualizer = ResultVisualizer(image_processor)

        # Process image analysis
        success, best_match_idx = process_captcha_analysis(device_manager)

        if success:
            char_info = f"Char {best_match_idx + 1}" if best_match_idx >= 0 else "Không xác định"
            thread_safe_print(f"[Thread-{thread_id}] Xử lý thành công - {device_serial} ({char_info})")
            return True, device_serial
        else:
            thread_safe_print(f"[Thread-{thread_id}] Xử lý thất bại - {device_serial}")
            return False, device_serial

        return True, device_serial

    except Exception as e:
        thread_safe_print(f"[Thread-{thread_id}] Lỗi xử lý thiết bị {device_serial}: {e}")
        return False, device_serial





def process_game_mode(device_manager):
    """Process game hanging mode for a single device"""
    device_serial = device_manager.get_device_serial()
    thread_id = threading.current_thread().name

    thread_safe_print(f"[Thread-{thread_id}] Bắt đầu chế độ treo game - {device_serial}")

    try:
        # Kiểm tra tam giác để xác nhận có thể treo game
        success, result = process_template_comparison(device_manager, "tamgiac.png", 35, 740, 90, 800)

        if success and result == "matched":
            thread_safe_print(f"[Thread-{thread_id}] Phát hiện tam giác - bắt đầu treo game")

            # Click vào trung tâm vùng tam giác (35, 740, 90, 800)
            center_x = (35 + 90) // 2  # (35 + 90) / 2 = 62.5 -> 62
            center_y = (740 + 800) // 2  # (740 + 800) / 2 = 770
            device_manager.get_device().click(center_x, center_y)
            thread_safe_print(f"[Thread-{thread_id}] Đã click vào trung tâm tam giác tại ({center_x}, {center_y})")

            # Chờ một chút sau khi click
            time.sleep(0.5)

            # Khởi tạo BoxProcessor để xử lý captcha
            box_processor = BoxProcessor(device_manager)

            # Giả lập box number 1 để sử dụng _handle_captcha
            captcha_handled = box_processor._handle_captcha(box_number=1)

            if captcha_handled:
                thread_safe_print(f"[Thread-{thread_id}] Treo game thành công - {device_serial}")
                return True, device_serial
            else:
                thread_safe_print(f"[Thread-{thread_id}] Lỗi xử lý captcha cho treo game - {device_serial}")
                return False, device_serial
        else:
            thread_safe_print(f"[Thread-{thread_id}] Không phát hiện tam giác - không thể treo game - {device_serial}")
            return False, device_serial

    except Exception as e:
        thread_safe_print(f"[Thread-{thread_id}] Lỗi treo game - {device_serial}: {str(e)}")
        return False, device_serial


def process_ruby_mode(device_manager):
    """Process ruby hanging mode for a single device"""
    device_serial = device_manager.get_device_serial()
    thread_id = threading.current_thread().name

    thread_safe_print(f"[Thread-{thread_id}] Bắt đầu chế độ treo ruby - {device_serial}")

    try:
        success, result = process_template_comparison(device_manager, "ads.png", 35, 980, 90, 1030)

        if success and result == "matched":
            thread_safe_print(f"[Thread-{thread_id}] Có phần thưởng!")
        else:
            thread_safe_print(f"[Thread-{thread_id}] Không có phần thưởng - dừng xử lý")
            return False, device_serial

        # Lặp 3 lần để kiểm tra các box
        box_templates = ['box1.png', 'box2.png', 'box3.png']
        check_regions = [
            (100, 1025, 160, 1085),  # Vùng 1
            (210, 1025, 275, 1080),  # Vùng 2
            (330, 1025, 380, 1085)   # Vùng 3 (điều chỉnh tọa độ)
        ]

        # Mảng lưu các box đã khớp
        matched_boxes = []

        for i in range(3):
            thread_safe_print(f"[Thread-{thread_id}] Lần {i+1}/3: Kiểm tra box")

            # Kiểm tra vùng tương ứng với template box TRƯỚC khi click
            box_template = box_templates[i]
            check_region = check_regions[i]

            success, result = process_template_comparison(
                device_manager,
                box_template,
                check_region[0], check_region[1], check_region[2], check_region[3]
            )

            if success and result == "matched":
                thread_safe_print(f"[Thread-{thread_id}] Box {i+1} có sẵn - bắt đầu mở")

                # Tính tọa độ trung tâm của vùng
                center_x = (check_region[0] + check_region[2]) // 2
                center_y = (check_region[1] + check_region[3]) // 2

                # Thêm vào mảng box đã khớp
                matched_boxes.append({
                    'box_number': i+1,
                    'template': box_template,
                    'region': check_region,
                    'center': (center_x, center_y)
                })

                # Click vào vị trí để mở box
                try:
                    device_manager.get_device().click(63, 1005)
                    thread_safe_print(f"[Thread-{thread_id}] Đã click mở box tại (63, 1005)")
                except Exception as e:
                    thread_safe_print(f"[Thread-{thread_id}] Lỗi click mở box: {str(e)}")
                    continue

                # Chờ một chút để box mở
                time.sleep(0.3)

                # Click vào trung tâm vùng box
                try:
                    device_manager.get_device().click(center_x, center_y)
                    thread_safe_print(f"[Thread-{thread_id}] Đã click vào Box {i+1} tại ({center_x}, {center_y})")
                except Exception as e:
                    thread_safe_print(f"[Thread-{thread_id}] Box {i+1} khớp nhưng lỗi click: {str(e)}") 
            else:
                thread_safe_print(f"[Thread-{thread_id}] Box {i+1} không khớp với {box_template}")

   
        box_processor = BoxProcessor(device_manager)
        box_processor.process_matched_boxes(matched_boxes) 
        success, best_match_idx = process_captcha_analysis(device_manager)

        if success:
            char_info = f"Char {best_match_idx + 1}" if best_match_idx >= 0 else "Không xác định"
            thread_safe_print(f"[Thread-{thread_id}] Treo ruby thành công - {device_serial} ({char_info})")
            return True, device_serial
        else:
            thread_safe_print(f"[Thread-{thread_id}] Lỗi xử lý ảnh cho treo ruby - {device_serial}")
            return False, device_serial

    except Exception as e:
        thread_safe_print(f"[Thread-{thread_id}] Lỗi treo ruby - {device_serial}: {str(e)}")
        return False, device_serial


def process_both_mode(device_manager):
    """Process both game hanging and ruby hanging modes for a single device - chạy liên tục"""
    import time
    device_serial = device_manager.get_device_serial()
    thread_id = threading.current_thread().name

    thread_safe_print(f"[Thread-{thread_id}] Bắt đầu chế độ treo cả hai (game + ruby) - {device_serial}")
    thread_safe_print(f"[Thread-{thread_id}] Chế độ chạy liên tục mỗi 30 giây - {device_serial}")

    cycle_count = 0

    while True:
        cycle_count += 1
        thread_safe_print(f"[Thread-{thread_id}] === CHU KỲ {cycle_count} ===")

        try:
            # ===== PHẦN 1: XỬ LÝ TREO GAME =====
            thread_safe_print(f"[Thread-{thread_id}] === BƯỚC 1: XỬ LÝ TREO GAME ===")

            # Kiểm tra tam giác để xác nhận có thể treo game
            success, result = process_template_comparison(device_manager, "tamgiac.png", 35, 740, 90, 800)

            if success and result == "matched":
                thread_safe_print(f"[Thread-{thread_id}] Phát hiện tam giác - bắt đầu treo game")

                # Click vào trung tâm vùng tam giác (35, 740, 90, 800)
                center_x = (35 + 90) // 2  # (35 + 90) / 2 = 62.5 -> 62
                center_y = (740 + 800) // 2  # (740 + 800) / 2 = 770
                device_manager.get_device().click(center_x, center_y)
                thread_safe_print(f"[Thread-{thread_id}] Đã click vào trung tâm tam giác tại ({center_x}, {center_y})")

                # Chờ một chút sau khi click
                time.sleep(0.5)

                # Khởi tạo BoxProcessor để xử lý captcha
                box_processor = BoxProcessor(device_manager)

                # Giả lập box number 1 để sử dụng _handle_captcha
                captcha_handled = box_processor._handle_captcha(box_number=1)

                if captcha_handled:
                    thread_safe_print(f"[Thread-{thread_id}] Treo game thành công - {device_serial}")
                else:
                    thread_safe_print(f"[Thread-{thread_id}] Lỗi xử lý captcha cho treo game - {device_serial}")
                    # Không return False ở đây, tiếp tục sang ruby mode
            else:
                thread_safe_print(f"[Thread-{thread_id}] Không phát hiện tam giác - bỏ qua treo game - {device_serial}")

            # ===== PHẦN 2: XỬ LÝ TREO RUBY =====
            thread_safe_print(f"[Thread-{thread_id}] === BƯỚC 2: XỬ LÝ TREO RUBY ===")

            # Bước 1: Kiểm tra phần thưởng (ads.png)
            success, result = process_template_comparison(device_manager, "ads.png", 35, 980, 90, 1030)

            if success and result == "matched":
                thread_safe_print(f"[Thread-{thread_id}] Có phần thưởng!")
                box_templates = ['box1.png', 'box2.png', 'box3.png']
                check_regions = [
                    (100, 1025, 160, 1085),  # Vùng 1
                    (210, 1025, 275, 1080),  # Vùng 2
                    (330, 1025, 380, 1085)   # Vùng 3 (điều chỉnh tọa độ)
                ]

                # Mảng lưu các box đã khớp
                matched_boxes = []

                for i in range(3):
                    thread_safe_print(f"[Thread-{thread_id}] Lần {i+1}/3: Mở box và kiểm tra")

                    # Click vào vị trí để mở box
                    try:
                        device_manager.get_device().click(63, 1005)
                        thread_safe_print(f"[Thread-{thread_id}] Đã click mở box tại (63, 1005)")
                    except Exception as e:
                        thread_safe_print(f"[Thread-{thread_id}] Lỗi click mở box: {str(e)}")
                        continue

                    # Chờ một chút để box mở
                    time.sleep(0.3)

                    # Kiểm tra vùng tương ứng với template box
                    box_template = box_templates[i]
                    check_region = check_regions[i]

                    success, result = process_template_comparison(
                        device_manager,
                        box_template,
                        check_region[0], check_region[1], check_region[2], check_region[3]
                    )

                    if success and result == "matched":
                        # Tính tọa độ trung tâm của vùng
                        center_x = (check_region[0] + check_region[2]) // 2
                        center_y = (check_region[1] + check_region[3]) // 2

                        # Thêm vào mảng box đã khớp
                        matched_boxes.append({
                            'box_number': i+1,
                            'template': box_template,
                            'region': check_region,
                            'center': (center_x, center_y)
                        })

                        # Click vào trung tâm vùng
                        try:
                            device_manager.get_device().click(center_x, center_y)
                            thread_safe_print(f"[Thread-{thread_id}] Box {i+1} khớp - đã click tại ({center_x}, {center_y})")
                        except Exception as e:
                            thread_safe_print(f"[Thread-{thread_id}] Box {i+1} khớp nhưng lỗi click: {str(e)}")
                    else:
                        thread_safe_print(f"[Thread-{thread_id}] Box {i+1} không khớp - bỏ qua")

                # Xử lý từng box đã khớp theo quy trình
                box_processor = BoxProcessor(device_manager)
                box_processor.process_matched_boxes(matched_boxes)

                # Sau khi xử lý tất cả các box, tiếp tục với captcha analysis (nếu cần)
                success, best_match_idx = process_captcha_analysis(device_manager)

                if success:
                    char_info = f"Char {best_match_idx + 1}" if best_match_idx >= 0 else "Không xác định"
                    thread_safe_print(f"[Thread-{thread_id}] Chu kỳ {cycle_count} hoàn thành - {device_serial} ({char_info})")
                else:
                    thread_safe_print(f"[Thread-{thread_id}] Lỗi xử lý ảnh trong chu kỳ {cycle_count} - {device_serial}")
            else:
                thread_safe_print(f"[Thread-{thread_id}] Không có phần thưởng - bỏ qua chu kỳ này")
              
            thread_safe_print(f"[Thread-{thread_id}] ============ KẾT THÚC CHU KỲ {cycle_count} ============")
            thread_safe_print(f"[Thread-{thread_id}] Chờ 30 giây trước chu kỳ tiếp theo...")
            time.sleep(30)
            thread_safe_print(f"[Thread-{thread_id}] Bắt đầu chu kỳ {cycle_count + 1}...")

        except Exception as e:
            thread_safe_print(f"[Thread-{thread_id}] Lỗi trong chu kỳ {cycle_count} - {device_serial}: {str(e)}")
            thread_safe_print(f"[Thread-{thread_id}] ============ KẾT THÚC CHU KỲ {cycle_count} ============")
            thread_safe_print(f"[Thread-{thread_id}] Chờ 30 giây trước chu kỳ tiếp theo...")
            time.sleep(30)
            thread_safe_print(f"[Thread-{thread_id}] Bắt đầu chu kỳ {cycle_count + 1}...")


def main():
    """Main function to run the multi-device game automation pipeline with threading"""
    # Setup console encoding once at the beginning
    setup_console_encoding()

    # Show menu and get user choice
    mode = show_menu()
    if mode is None:
        return  # User chose to exit

    mode_names = {
        "game": "TREO GAME",
        "ruby": "TREO RUBY",
        "both": "TREO CẢ HAI"
    }

    print(f"\n=== HỆ THỐNG TỰ ĐỘNG HÓA GAME ĐA THIẾT BỊ - {mode_names[mode]} (MULTI-THREADED) ===", flush=True)

    # Initialize multi-device manager
    multi_device_manager = MultiDeviceManager()

    # Connect to all devices
    print("\n--- KẾT NỐI THIẾT BỊ ---")
    if not multi_device_manager.connect_all():
        print("Không thể kết nối với bất kỳ thiết bị nào. Thoát chương trình.")
        return

    connected_devices = multi_device_manager.get_connected_devices()
    device_serials = [dm.get_device_serial() for dm in connected_devices]
    print(f"Sẽ xử lý {len(connected_devices)} thiết bị song song: {device_serials}")

    # Process devices concurrently using ThreadPoolExecutor
    print(f"\n--- BẮT ĐẦU XỬ LÝ SONG SONG {len(connected_devices)} THIẾT BỊ ({mode_names[mode]}) ---")

    successful_processes = 0
    failed_processes = 0

    # Use ThreadPoolExecutor for concurrent processing
    with ThreadPoolExecutor(max_workers=len(connected_devices), thread_name_prefix="Device") as executor:
        # Submit all tasks based on selected mode
        future_to_device = {}
        for device_manager in connected_devices:
            if mode == "game":
                future_to_device[executor.submit(process_game_mode, device_manager)] = device_manager
            elif mode == "ruby":
                future_to_device[executor.submit(process_ruby_mode, device_manager)] = device_manager
            elif mode == "both":
                future_to_device[executor.submit(process_both_mode, device_manager)] = device_manager

        # Collect results as they complete
        for future in as_completed(future_to_device):
            device_manager = future_to_device[future]
            try:
                success, device_serial = future.result()
                if success:
                    successful_processes += 1
                else:
                    failed_processes += 1
            except Exception as e:
                failed_processes += 1
                device_serial = device_manager.get_device_serial()
                print(f"✗ Lỗi thread cho thiết bị {device_serial}: {e}")

    print(f"\n{'='*70}")
    print(f"TÓM TẮT KẾT QUẢ XỬ LÝ SONG SONG ({mode_names[mode]}):")
    print(f"- Tổng số thiết bị kết nối: {len(connected_devices)}")
    print(f"- Xử lý thành công: {successful_processes}")
    print(f"- Xử lý thất bại: {failed_processes}")
    print(f"- Tỷ lệ thành công: {successful_processes}/{len(connected_devices)} ({successful_processes/len(connected_devices)*100:.1f}%)")
    print(f"- Ảnh được lưu trong thư mục images/[device_id]/")
    print(f"- Mỗi thiết bị được xử lý trong thread riêng biệt")
    print(f"- Chế độ: {mode_names[mode]}")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
