# Game Automation System (Multi-Device)

Hệ thống tự động hóa game đa thiết bị sử dụng computer vision để phát hiện và xử lý ký tự trong game.

## Tính năng mới

- **Đa thiết bị**: Hỗ trợ điều khiển nhiều emulator cùng lúc
- **Xử lý song song**: Mỗi thiết bị chạy trong thread riêng biệt
- **Tổ chức file**: Ảnh được lưu riêng theo từng thiết bị
- **File cấu hình**: Danh sách thiết bị trong `devices.txt`

## Cấu trúc Project

```
game-automation/
├── main.py                 # File chạy chính
├── devices.txt             # Danh sách thiết bị (mỗi dòng 1 device ID)
├── images/                 # Thư mục chứa ảnh của các thiết bị
│   ├── emulator-5554/      # Ảnh của thiết bị emulator-5554
│   ├── emulator-5556/      # Ảnh của thiết bị emulator-5556
│   └── ...
├── core/                   # Các class chính
│   ├── __init__.py
│   ├── device_manager.py   # Quản lý thiết bị uiautomator2
│   ├── image_processor.py  # Xử lý ảnh và screenshot
│   ├── template_extractor.py # Trích xuất template từ ảnh
│   ├── template_matcher.py # Khớp template
│   ├── character_detector.py # Phát hiện ký tự
│   └── result_visualizer.py # Hiển thị kết quả
├── models/                 # Các model dữ liệu
│   ├── __init__.py
│   └── bounding_box.py     # Class BoundingBox
├── utils/                  # Tiện ích
│   ├── __init__.py
│   ├── constants.py        # Các hằng số
│   └── helpers.py          # Các hàm helper
└── README.md              # Tài liệu
```

## Cấu hình thiết bị

Tạo file `devices.txt` với mỗi dòng là ID của một thiết bị:

```
emulator-5554
emulator-5556
emulator-5558
emulator-5560
```

## Cách chạy

```bash
python main.py
```

Chương trình sẽ tự động:
1. Đọc danh sách thiết bị từ `devices.txt`
2. Kết nối với tất cả các thiết bị
3. **Xử lý song song**: Tạo thread riêng cho mỗi thiết bị
4. Lưu kết quả vào thư mục `images/[device_id]/`
5. Hiển thị tiến trình real-time với ID thread

## Các file output (cho mỗi thiết bị)

Mỗi thiết bị sẽ có thư mục riêng trong `images/[device_id]/`:
- `result_pixel_outline.jpg`: Kết quả cuối cùng với bounding box của các ký tự
- `matched_result_exact.jpg`: Kết quả khớp template
- `char_mask_debug.jpg`: Debug mask của ký tự
- `template_used.jpg`: Template được sử dụng
- `nv.png`: Template đã trích xuất
- `all.png`: Vùng ảnh từ màn hình
- `a.png`: Vùng ảnh template
- `screen.png`: Ảnh màn hình gốc

## Yêu cầu

- Python 3.x
- OpenCV
- Pillow (PIL)
- uiautomator2

## Cài đặt dependencies

```bash
pip install uiautomator2 opencv-python pillow
```
