import uiautomator2 as u2
import sys
import io
import os
from utils.constants import DEVICE_SERIAL

def get_base_dir():
    """Get base directory for assets (works for both script and exe)"""
    if getattr(sys, 'frozen', False):
        # Running as bundled executable
        return os.path.dirname(sys.executable)
    else:
        # Running as script
        return os.getcwd()

# Global flag to ensure encoding is set up only once
_encoding_setup_done = False

def setup_console_encoding():
    """Setup UTF-8 encoding for console output (call once)"""
    global _encoding_setup_done
    if not _encoding_setup_done:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        _encoding_setup_done = True


class DeviceManager:
    """Manages uiautomator2 device connection and basic operations"""

    def __init__(self, device_serial=DEVICE_SERIAL):
        self.device_serial = device_serial
        self.device = None
        # Create images directory relative to executable/script location
        base_dir = get_base_dir()
        self.images_dir = os.path.join(base_dir, "images", device_serial)
        self._ensure_images_directory()

    def _setup_encoding(self):
        """Setup UTF-8 encoding for console output"""
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    def _ensure_images_directory(self):
        """Ensure images directory exists for this device"""
        if not os.path.exists(self.images_dir):
            os.makedirs(self.images_dir)

    def connect(self):
        """Connect to the device"""
        try:
            # Ensure console encoding is set up
            setup_console_encoding()

            self.device = u2.connect(self.device_serial)
            print(f"Đã kết nối với thiết bị: {self.device_serial}")
            return True
        except Exception as e:
            print(f"Lỗi kết nối thiết bị {self.device_serial}: {e}")
            return False

    def screenshot(self, filename="screen.png"):
        """Take screenshot and save to file in device-specific directory"""
        if self.device is None:
            print(f"Thiết bị {self.device_serial} chưa được kết nối")
            return False

        try:
            device_filename = os.path.join(self.images_dir, filename)
            self.device.screenshot(device_filename)
            return device_filename
        except Exception as e:
            print(f"Lỗi chụp màn hình cho {self.device_serial}: {e}")
            return False

    def get_device(self):
        """Get the device instance"""
        return self.device

    def is_connected(self):
        """Check if device is connected"""
        return self.device is not None

    def get_device_serial(self):
        """Get device serial"""
        return self.device_serial

    def get_images_dir(self):
        """Get images directory for this device"""
        return self.images_dir


class MultiDeviceManager:
    """Manages multiple devices simultaneously"""

    def __init__(self, devices_file="devices.txt"):
        self.devices_file = devices_file
        self.device_managers = []
        self._load_devices()

    def _load_devices(self):
        """Load device list from file"""
        try:
            if os.path.exists(self.devices_file):
                with open(self.devices_file, 'r', encoding='utf-8') as f:
                    device_serials = [line.strip() for line in f if line.strip()]
                print(f"Đã tải {len(device_serials)} thiết bị từ {self.devices_file}")

                for serial in device_serials:
                    self.device_managers.append(DeviceManager(serial))
            else:
                print(f"File {self.devices_file} không tồn tại, sử dụng thiết bị mặc định")
                self.device_managers.append(DeviceManager())
        except Exception as e:
            print(f"Lỗi đọc file devices: {e}")
            self.device_managers.append(DeviceManager())

    def connect_all(self):
        """Connect to all devices"""
        connected_count = 0
        for device_manager in self.device_managers:
            if device_manager.connect():
                connected_count += 1

        print(f"Đã kết nối thành công {connected_count}/{len(self.device_managers)} thiết bị")
        return connected_count > 0

    def get_device_managers(self):
        """Get list of all device managers"""
        return self.device_managers

    def get_connected_devices(self):
        """Get list of connected device managers"""
        return [dm for dm in self.device_managers if dm.is_connected()]
