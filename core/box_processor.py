import time
import threading
import random
from .template_comparator import process_template_comparison
from .captcha_analyzer import process_captcha_analysis


class RandomClick:
    """Class để thực hiện click ngẫu nhiên xung quanh một tọa độ"""

    def __init__(self, device_manager):
        self.device_manager = device_manager
        self.device_serial = device_manager.get_device_serial()
        self.thread_id = threading.current_thread().name

    def click_random(self, x, y, offset=5):
        """
        Click ngẫu nhiên xung quanh tọa độ (x, y) với độ lệch ±offset pixel

        Args:
            x (int): Tọa độ x gốc
            y (int): Tọa độ y gốc
            offset (int): Độ lệch tối đa (default: 5px)
        """
        # Random tọa độ trong khoảng [x-offset, x+offset] và [y-offset, y+offset]
        random_x = x + random.randint(-offset, offset)
        random_y = y + random.randint(-offset, offset)

        # Đảm bảo tọa độ không âm
        random_x = max(0, random_x)
        random_y = max(0, random_y)

        try:
            self.device_manager.get_device().click(random_x, random_y)
            print(f"[Thread-{self.thread_id}] Random click tại ({random_x}, {random_y}) [gốc: ({x}, {y})]", flush=True)
            return True
        except Exception as e:
            print(f"[Thread-{self.thread_id}] Lỗi random click tại ({random_x}, {random_y}): {str(e)}", flush=True)
            return False


class BoxProcessor:
    """Class xử lý logic các box đã khớp"""

    def __init__(self, device_manager):
        self.device_manager = device_manager
        self.random_click = RandomClick(device_manager)

    def process_matched_boxes(self, matched_boxes):
        """Xử lý tất cả box đã khớp theo quy trình"""
        device_serial = self.device_manager.get_device_serial()
        thread_id = threading.current_thread().name

        if not matched_boxes:
            print(f"[Thread-{thread_id}] Không có box nào để xử lý")
            return

        print(f"[Thread-{thread_id}] === XỬ LÝ {len(matched_boxes)} BOX ĐÃ KHỚP ===", flush=True)
        self.random_click.click_random(550, 920, offset=3)
        for i, box in enumerate(matched_boxes):
            print(f"[Thread-{thread_id}] --- XỬ LÝ BOX {box['box_number']}/{len(matched_boxes)} ---", flush=True)
            self.random_click.click_random(63, 1005, offset=2)
            time.sleep(1)# Click vào box
            center_x, center_y = box['center']
            self.random_click.click_random(center_x, center_y, offset=3)
            print(f"[Thread-{thread_id}] Đã click vào Box {box['box_number']} tại ({center_x}, {center_y})", flush=True)

            # Chờ popup xuất hiện
            time.sleep(2)

            # Xử lý theo 3 trường hợp ưu tiên
            self._process_box_logic(box, i, len(matched_boxes))
        self.random_click.click_random(550, 920, offset=3)
        print(f"[Thread-{thread_id}] === HOÀN THÀNH XỬ LÝ TẤT CẢ BOX ===")

    def _process_box_logic(self, box, current_index, total_boxes):
        """Xử lý logic cho một box cụ thể"""
        thread_id = threading.current_thread().name
        box_number = box['box_number']

        # 1. Kiểm tra CAPTCHA (ưu tiên cao nhất)
        if self._handle_captcha(box_number):
            return
        
        # 2. Kiểm tra quảng cáo (chỉ cho box 1 và box 3, box 2 bỏ qua)
        if box_number != 2 and self._handle_advertisement(box_number):
            return

        # 3. Nhận thưởng thông thường
        self._handle_normal_reward(box_number)

        time.sleep(3)  # Chờ giữa các box

    def _handle_captcha(self, box_number):
        """Xử lý trường hợp có captcha"""
        thread_id = threading.current_thread().name

        # Kiểm tra có captcha notification không
        captcha_success, captcha_result = process_template_comparison(
            self.device_manager,
            "captcha.png",  # Template cho captcha notification
            100, 380, 850, 580  # Vùng kiểm tra captcha
        )

        if captcha_success and captcha_result == "matched":

            # Gọi function xử lý captcha đầy đủ
            from .captcha_analyzer import process_captcha_analysis
            captcha_process_success, best_match_idx = process_captcha_analysis(self.device_manager)
            if best_match_idx == 0:
                self.random_click.click_random(150, 1200, offset=5)
            elif best_match_idx == 1  :  
                self.random_click.click_random(350, 1200, offset=5)
            elif best_match_idx == 2  :  
                self.random_click.click_random(500, 1200, offset=5)
            elif best_match_idx == 3  :  
                self.random_click.click_random(750, 1200, offset=5)
            if captcha_process_success:
                print(f"[Thread-{thread_id}] Box {box_number}: Đã xử lý captcha thành công", flush=True)
                return True
            else:
                print(f"[Thread-{thread_id}] Box {box_number}: Xử lý captcha thất bại", flush=True)
                return False
        time.sleep(3)
        return False

    def _handle_advertisement(self, box_number):
        """Xử lý trường hợp có quảng cáo"""
        thread_id = threading.current_thread().name

        # Tạo tên template tương ứng với box number
        template_name = f"box{box_number}_notification.png"

        ad_success, ad_result = process_template_comparison(
            self.device_manager,
            template_name,  # Truyền string thay vì tuple
            250, 700, 650, 850  # Sửa tọa độ
        )

        if ad_success and ad_result == "matched":
            print(f"[Thread-{thread_id}] Box {box_number}: Phát hiện quảng cáo - tắt quảng cáo...", flush=True)
            # Click nút tắt quảng cáo
            self.random_click.click_random(550, 920, offset=3)
            return True

        return False

    def _handle_normal_reward(self, box_number):
        """Xử lý trường hợp nhận thưởng thông thường"""
        thread_id = threading.current_thread().name

        print(f"[Thread-{thread_id}] Box {box_number}: Trường hợp thông thường - nhận thưởng luôn", flush=True)
        # Click nút nhận thưởng 400, 950
        self.random_click.click_random(400, 950, offset=3)
