import uiautomator2 as u2
from PIL import Image
import cv2
import numpy as np
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

d = u2.connect("emulator-5554")

def capture_and_crop_screenshot():
    """Capture screenshot and crop regions"""
    d.screenshot("screen.png")
    img = Image.open("screen.png")

    all_box = (68, 590, 600, 820)
    a_box = (320, 865, 600, 980)

    img.crop(all_box).save("all.png")
    img.crop(a_box).save("a.png")

def extract_template_from_image():
    """Extract template with improved accuracy - select best contour instead of last one"""
    img = cv2.imread('a.png')

    scale_factor = 15
    img_large = cv2.resize(img, (img.shape[1] * scale_factor, img.shape[0] * scale_factor),
                        interpolation=cv2.INTER_NEAREST)

    gray_large = cv2.cvtColor(img_large, cv2.COLOR_BGR2GRAY)
    _, black_mask = cv2.threshold(gray_large, 40, 255, cv2.THRESH_BINARY_INV)

    kernel = np.ones((2, 2), np.uint8)
    black_mask = cv2.morphologyEx(black_mask, cv2.MORPH_CLOSE, kernel, iterations=1)
    black_mask = cv2.morphologyEx(black_mask, cv2.MORPH_OPEN, kernel, iterations=1)

    contours, _ = cv2.findContours(black_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    valid_contours = []
    min_area = 2000

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area >= min_area:
            x, y, w, h = cv2.boundingRect(cnt)
            aspect_ratio = float(w) / h if h > 0 else 0
            compactness = area / (w * h) if w * h > 0 else 0
            score = area * (1.0 if 0.3 < aspect_ratio < 3.0 else 0.5) * compactness
            valid_contours.append((cnt, area, x, y, w, h, score))

    print(f"Tìm thấy {len(valid_contours)} contours hợp lệ")

    if not valid_contours:
        print("Không tìm thấy contours hợp lệ để trích xuất template")
        return

    valid_contours.sort(key=lambda x: x[6], reverse=True)  # Sort by score descending

    best_contour, best_area, x, y, w, h, best_score = valid_contours[0]

    print(f"Chọn contour tốt nhất: diện tích={best_area:.0f}, kích thước={w}x{h}, điểm={best_score:.2f}")
    print(f"Loại bỏ {len(valid_contours)-1} contours khác có điểm thấp hơn")

    for i, (cnt, area, cx, cy, cw, ch, score) in enumerate(valid_contours[:3]):  # Top 3
        print(f"  Contour {i+1}: diện tích={area:.0f}, vị trí=({cx},{cy}), kích thước={cw}x{ch}, điểm={score:.2f}")

    margin_y = max(1, int(h * 0.02))  # 2% của chiều cao
    margin_x = max(1, int(w * 0.02))  # 2% của chiều rộng

    y_start = y + margin_y
    y_end = y + h - margin_y
    x_start = x + margin_x
    x_end = x + w - margin_x
    if y_end <= y_start or x_end <= x_start:
        print("Cảnh báo: Lề cắt không hợp lệ, sử dụng bounding box gốc")
        y_start, y_end = y, y + h
        x_start, x_end = x, x + w

    nv = img_large[y_start:y_end, x_start:x_end]

    if nv.size == 0:
        print("Lỗi: Template rỗng sau khi cắt, sử dụng bounding box gốc")
        nv = img_large[y:y+h, x:x+w]

    print(f"Vùng template đã cắt: ({x_start},{y_start}) đến ({x_end},{y_end}) -> kích thước {nv.shape}")

    original_h, original_w = nv.shape[:2]
    small_h, small_w = original_h // scale_factor, original_w // scale_factor

    min_template_size = 15
    if small_h < min_template_size or small_w < min_template_size:
        print(f"Template quá nhỏ ({small_h}x{small_w}), giữ kích thước tối thiểu")
        small_h = max(small_h, min_template_size)
        small_w = max(small_w, min_template_size)

    nv_small = cv2.resize(nv, (small_w, small_h), interpolation=cv2.INTER_AREA)
    print(f"Kích thước template cuối cùng: {nv_small.shape}")

    cv2.imwrite('nv.png', nv_small, [cv2.IMWRITE_PNG_COMPRESSION, 0])  # No compression for PNG



capture_and_crop_screenshot()
extract_template_from_image()
def perform_template_matching(source_img, template_img):
    """Perform template matching using n8.py logic - simple and accurate"""
    gray_source = cv2.cvtColor(source_img, cv2.COLOR_BGR2GRAY)
    gray_template = cv2.cvtColor(template_img, cv2.COLOR_BGR2GRAY)

    gray_template_blurred = cv2.GaussianBlur(gray_template, (3, 3), 0)
    gray_source_blurred = cv2.GaussianBlur(gray_source, (3, 3), 0)

    scales = [0.8, 0.9, 1.0, 1.1, 1.2]
    templates = []

    for scale in scales:
        scaled_small = cv2.resize(gray_template_blurred, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        scaled_small_flipped = cv2.flip(scaled_small, 1)

        templates.append((f"Scale {scale:.1f} - Gốc", scaled_small))
        templates.append((f"Scale {scale:.1f} - Lật ngang", scaled_small_flipped))

    best_result = None
    best_template_name = ""
    best_max_val = 0
    best_max_loc = None

    print("Đang so sánh với các hướng và tỷ lệ khác nhau...")

    for template_name, template_img in templates:
        if template_img.shape[0] > gray_source_blurred.shape[0] or template_img.shape[1] > gray_source_blurred.shape[1]:
            continue

        methods = [cv2.TM_CCOEFF_NORMED, cv2.TM_CCORR_NORMED]
        best_method_val = 0
        best_method_loc = None

        for method in methods:
            result = cv2.matchTemplate(gray_source_blurred, template_img, method)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

            if method in [cv2.TM_CCOEFF, cv2.TM_CCOEFF_NORMED]:
                val = max_val
                loc = max_loc
            else:
                val = max(0, max_val)  # Ensure non-negative

            if val > best_method_val:
                best_method_val = val
                best_method_loc = loc

        print(f"Template '{template_name}': độ khớp {best_method_val:.4f}")

        if best_method_val > best_max_val:
            best_max_val = best_method_val
            best_max_loc = best_method_loc
            best_template_name = template_name
            best_result = result

    print(f"Độ khớp tốt nhất: {best_max_val:.4f}")

    if best_max_val == 0:
        print("Cảnh báo: Không tìm thấy kết quả khớp template hợp lệ, best_max_val bằng 0")
        if templates:
            best_template_name = templates[0][0]
            best_max_loc = (0, 0)  # Default position
            print(f"Sử dụng template dự phòng: {best_template_name}")
    return best_max_loc, best_max_val, best_template_name, templates

def draw_match_result(img, max_loc, max_val, template_name, templates):
    """Draw and save template matching result using n8.py logic"""
    best_template_img = None
    for name, template_img in templates:
        if name == template_name:
            best_template_img = template_img
            break

    if best_template_img is None:
        if templates:
            print(f"Cảnh báo: Không tìm thấy template '{template_name}', sử dụng template đầu tiên")
            best_template_img = templates[0][1]
        else:
            print("Lỗi: Không có templates nào")
            return 0, 0, (0, 0, 0, 0)

    template_h, template_w = best_template_img.shape

    scaled_w = int(template_w * 0.7)
    scaled_h = int(template_h * 0.7)

    center_x = max_loc[0] + template_w // 2
    center_y = max_loc[1] + template_h // 2
    top_left = (center_x - scaled_w // 2, center_y - scaled_h // 2)

    bottom_right = (top_left[0] + scaled_w, top_left[1] + scaled_h)

    cv2.rectangle(img, top_left, bottom_right, (0, 0, 255), 2)

    cv2.imwrite('matched_result_exact.jpg', img)

    print(f"Hướng tốt nhất: {template_name}")
    print(f"Kích thước khung: {template_w}x{template_h}")
    print(f"Vị trí bắt đầu: {top_left}")
    print(f"Độ khớp (0-1): {max_val:.4f}")

    if "Lật ngang" in template_name:
        original_gray = cv2.cvtColor(cv2.imread('nv.png'), cv2.COLOR_BGR2GRAY)
        flipped = cv2.flip(original_gray, 1)
        cv2.imwrite('template_used.jpg', flipped)
        print("Đã lưu template lật ngang: template_used.jpg")
    else:
        original_gray = cv2.cvtColor(cv2.imread('nv.png'), cv2.COLOR_BGR2GRAY)
        cv2.imwrite('template_used.jpg', original_gray)
        print("Đã lưu template gốc: template_used.jpg")

    cv2.rectangle(img, top_left, bottom_right, (0, 0, 255), 2)
    cv2.imwrite('matched_result_exact.jpg', img)

    print(f"Hướng tốt nhất: {template_name}")
    print(f"Kích thước khớp: {template_w}x{template_h}")
    print(f"Vị trí góc trên trái: {top_left}")
    print(f"Điểm khớp (0-1): {max_val:.4f}")

    gray_small = cv2.cvtColor(cv2.imread('a.png'), cv2.COLOR_BGR2GRAY)
    template_to_save = cv2.flip(gray_small, 1) if "Lật ngang" in template_name else gray_small
    cv2.imwrite('template_used.jpg', template_to_save)
    print("Đã lưu template: template_used.jpg")

    match_center_x = top_left[0] + template_w // 2
    match_center_y = top_left[1] + template_h // 2
    match_region = (top_left[0], top_left[1], template_w, template_h)

    print(f"Tâm khớp: ({match_center_x}, {match_center_y})")
    print(f"Vùng khớp: {match_region}")

    return match_center_x, match_center_y, match_region

img_large = cv2.imread('all.png')
img_small = cv2.imread('nv.png')

max_loc, max_val, template_name, templates = perform_template_matching(img_large, img_small)
match_center_x, match_center_y, match_region = draw_match_result(img_large.copy(), max_loc, max_val, template_name, templates)

def detect_characters(img):
    """Detect character regions based on draw.py approach - simple threshold + contour filtering"""
    THRESHOLD_VALUE = 100       # Ngưỡng để tách vật thể tối màu (như draw.py)
    MIN_AREA_THRESHOLD = 500   # Diện tích tối thiểu để giữ lại (như draw.py)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    _, char_mask = cv2.threshold(gray, THRESHOLD_VALUE, 255, cv2.THRESH_BINARY_INV)

    contours, _ = cv2.findContours(char_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    print(f"Tìm thấy tổng cộng: {len(contours)} contours.")

    count_kept = 0
    large_contours = []

    for cnt in contours:
        area = cv2.contourArea(cnt)

        if area < MIN_AREA_THRESHOLD:
            continue

        count_kept += 1
        large_contours.append((cnt, area))

    print(f'Đã giữ lại {count_kept} vật thể lớn hơn {MIN_AREA_THRESHOLD} pixels.')

    cv2.imwrite('char_mask_debug.jpg', char_mask)

    return process_contours_to_characters(large_contours, char_mask, gray)

def process_contours_to_characters(large_contours, char_mask, gray):
    """Process contours to extract 4 character bounding boxes"""
    character_boxes = []

    if len(large_contours) == 4:
        print("Hoàn hảo - tìm thấy 4 ký tự!")
        character_boxes = []
        for cnt, _ in large_contours:
            hull = cv2.convexHull(cnt)
            x, y, w, h = cv2.boundingRect(hull)
            character_boxes.append((x, y, w, h))

        print("Bounding boxes ký tự:")
        for i, (x, y, w, h) in enumerate(character_boxes):
            print(f"  Ký tự {i+1}: ({x},{y}) {w}x{h} = {w*h} pixels")

    elif len(large_contours) == 3:
        print("Tìm thấy 3 contours - chia contour lớn nhất...")
        largest_idx = max(range(len(large_contours)), key=lambda i: large_contours[i][1])
        largest_cnt, _ = large_contours[largest_idx]

        hull = cv2.convexHull(largest_cnt)
        x, y, w, h = cv2.boundingRect(hull)
        mid_x = x + w // 2
        left_box = (x, y, w//2, h)
        right_box = (mid_x, y, w//2, h)

        remaining_boxes = []
        for i, (cnt, _) in enumerate(large_contours):
            if i != largest_idx:
                hull = cv2.convexHull(cnt)
                remaining_boxes.append(cv2.boundingRect(hull))
        character_boxes = [left_box, right_box] + remaining_boxes
        print(f"Đã chia ký tự lớn nhất, tổng cộng {len(character_boxes)} ký tự")

    elif len(large_contours) == 2:
        print("Tìm thấy 2 contours - phân tích tỷ lệ diện tích để chia thông minh...")

        area1 = large_contours[0][1]
        area2 = large_contours[1][1]

        area_ratio = max(area1, area2) / min(area1, area2)

        if area_ratio <= 2.0:
            print(f"Diện tích gần nhau (tỷ lệ {area_ratio:.1f}), chia cả 2 contours thành 2 phần")
            for cnt, _ in large_contours:
                hull = cv2.convexHull(cnt)
                x, y, w, h = cv2.boundingRect(hull)
                mid_x = x + w // 2
                character_boxes.extend([(x, y, w//2, h), (mid_x, y, w//2, h)])
        else:
            print(f"Có 1 contour lớn hơn gấp {area_ratio:.1f} lần contour kia")

            if area1 > area2:
                large_contour, small_contour = large_contours[0][0], large_contours[1][0]
            else:
                large_contour, small_contour = large_contours[1][0], large_contours[0][0]

            hull_small = cv2.convexHull(small_contour)
            x_small, y_small, w_small, h_small = cv2.boundingRect(hull_small)
            character_boxes.append((x_small, y_small, w_small, h_small))
            print(f"Giữ contour nhỏ làm ký tự đơn: {w_small}x{h_small}")

            hull_large = cv2.convexHull(large_contour)
            x_large, y_large, w_large, h_large = cv2.boundingRect(hull_large)
            third_w = w_large // 3
            for i in range(3):
                char_x = x_large + i * third_w
                char_w = third_w if i < 2 else (x_large + w_large - char_x)  # Đảm bảo phần cuối không bị thiếu
                character_boxes.append((char_x, y_large, char_w, h_large))
            print(f"Chia contour lớn thành 3 ký tự: {w_large}x{h_large} -> 3 phần")

    elif len(large_contours) == 1:
        print("Tìm thấy 1 contour - chia thành 4 phần bằng nhau...")
        cnt, _ = large_contours[0]
        hull = cv2.convexHull(cnt)

        contour_mask = np.zeros_like(char_mask)
        cv2.drawContours(contour_mask, [hull], -1, 255, -1)

        contours_pixels = np.where(contour_mask > 0)
        if len(contours_pixels[0]) > 0 and len(contours_pixels[1]) > 0:
            y_min, y_max = np.min(contours_pixels[0]), np.max(contours_pixels[0])
            x_min, x_max = np.min(contours_pixels[1]), np.max(contours_pixels[1])

            x, y, w, h = x_min, y_min, x_max - x_min, y_max - y_min
            total_area = w * h
            print(f"Bounding box chặt: ({x},{y}) {w}x{h} = {total_area} pixels")

            quarter_w = w // 4
            for i in range(4):
                char_x = x + i * quarter_w
                char_w = quarter_w if i < 3 else (x + w - char_x)  # Đảm bảo phần cuối không bị thiếu
                character_boxes.append((char_x, y, char_w, h))

                char_area = char_w * h
                print(f"Ký tự {i+1}: ({char_x},{y}) {char_w}x{h} = {char_area} pixels ({char_area/total_area*100:.1f}%)")

            print(f"Chia thành 4 ký tự bằng nhau - tổng diện tích: {total_area} pixels")
        else:
            x, y, w, h = cv2.boundingRect(hull)
            total_area = w * h
            print(f"Bounding box dự phòng: ({x},{y}) {w}x{h} = {total_area} pixels")

            quarter_w = w // 4
            for i in range(4):
                char_x = x + i * quarter_w
                char_w = quarter_w if i < 3 else (x + w - char_x)
                character_boxes.append((char_x, y, char_w, h))

                char_area = char_w * h
                print(f"Ký tự {i+1}: ({char_x},{y}) {char_w}x{h} = {char_area} pixels ({char_area/total_area*100:.1f}%)")

            print(f"Chia thành 4 ký tự bằng nhau (dự phòng) - tổng diện tích: {total_area} pixels")

    else:
        print(f"Tìm thấy {len(large_contours)} contours - sử dụng tất cả")
        character_boxes = []
        for cnt, _ in large_contours:
            hull = cv2.convexHull(cnt)
            character_boxes.append(cv2.boundingRect(hull))

    if len(character_boxes) > 1:
        widths = [box[2] for box in character_boxes]
        max_width = max(widths)
        min_width = min(widths)
        width_range = max_width - min_width

        avg_width = sum(widths) / len(widths)
        threshold = avg_width * 0.3  # 30% threshold

        if width_range > threshold:
            print(f"Chiều rộng thay đổi nhiều ({width_range:.1f}px > {threshold:.1f}px), chuẩn hóa...")

            median_width = sorted(widths)[len(widths)//2]

            normalized_boxes = []
            for x, y, w, h in character_boxes:
                width_diff_ratio = abs(w - median_width) / median_width

                if width_diff_ratio > 0.2:  # 20% difference
                    center_x = x + w // 2

                    new_w = int(median_width * 0.9 + w * 0.1)  # Blend giữa median và original
                    new_w = max(min_width, min(new_w, max_width))  # Giữ trong range hợp lý

                    new_x = center_x - new_w // 2

                    new_x = max(0, new_x)
                    if new_x + new_w > char_mask.shape[1]:
                        new_x = char_mask.shape[1] - new_w

                    normalized_boxes.append((new_x, y, new_w, h))
                    print(f"Đã điều chỉnh: ({x},{y},{w},{h}) -> ({new_x},{y},{new_w},{h})")
                else:
                    normalized_boxes.append((x, y, w, h))

            character_boxes = normalized_boxes
            print("Hoàn thành điều chỉnh chiều rộng - các ký tự giờ đều hơn")
        else:
            print(f"Chiều rộng ổn định ({width_range:.1f}px <= {threshold:.1f}px), giữ nguyên")

    print(f"Kết quả cuối cùng: {len(character_boxes)} bounding boxes ký tự với chiều rộng đã chuẩn hóa")
    return character_boxes, char_mask

def find_best_match_character(character_boxes, match_center_x, match_center_y):
    """Find character closest to match center"""
    print(f"\n=== PHÂN TÍCH KHỚP ===")
    print(f"Tâm khớp: ({match_center_x}, {match_center_y})")

    character_boxes_with_indices = [(i, box) for i, box in enumerate(character_boxes)]
    character_boxes_with_indices.sort(key=lambda x: x[1][0])
    sorted_boxes = [box for _, box in character_boxes_with_indices]

    best_match_idx = -1
    min_distance = float('inf')

    for i, (x, y, w, h) in enumerate(sorted_boxes):
        char_center_x = x + w // 2
        char_center_y = y + h // 2
        distance = ((char_center_x - match_center_x) ** 2 + (char_center_y - match_center_y) ** 2) ** 0.5

        print(f"Ký tự {i + 1}: tâm=({char_center_x}, {char_center_y}) -> khoảng cách={distance:.1f}px")

        if distance < min_distance:
            min_distance = distance
            best_match_idx = i

    print(f"KẾT LUẬN: Ký tự {best_match_idx + 1} gần tâm khớp nhất (khoảng cách={min_distance:.1f}px)")
    return sorted_boxes, best_match_idx

def visualize_results(img, character_boxes, best_match_idx, match_center_x, match_center_y, char_mask):
    """Visualize character detection results"""
    vis = img.copy()

    for i, (x, y, w, h) in enumerate(character_boxes):
        char_center_x = x + w // 2
        char_center_y = y + h // 2

        color = (0, 255, 0) if i != best_match_idx else (0, 0, 255)

        cv2.rectangle(vis, (x, y), (x + w, y + h), color, 2)

        cv2.circle(vis, (char_center_x, char_center_y), 5, color, -1)

        cv2.line(vis, (char_center_x, char_center_y), (match_center_x, match_center_y),
                color, 2, cv2.LINE_AA)

        label = f'Char {i+1}'
        if i == best_match_idx:
            label += ' (MATCH)'
        cv2.putText(vis, label, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    cv2.circle(vis, (match_center_x, match_center_y), 8, (255, 0, 0), -1)
    cv2.putText(vis, 'MATCH CENTER', (match_center_x + 10, match_center_y - 10),
               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)

    cv2.imwrite('result_pixel_outline.jpg', vis)
    cv2.imwrite('char_mask_debug.jpg', char_mask)

    print(f"Tổng cộng {len(character_boxes)} ký tự sau xử lý")
    print("Đã lưu kết quả vào result_pixel_outline.jpg")

character_boxes, char_mask = detect_characters(img_large.copy())

character_boxes, best_match_idx = find_best_match_character(character_boxes, match_center_x, match_center_y)
visualize_results(img_large, character_boxes, best_match_idx, match_center_x, match_center_y, char_mask)
