from PIL import Image
import os
from utils.constants import ALL_BOX, A_BOX


class ImageProcessor:
    """Handles image processing operations like cropping and saving"""

    def __init__(self, device_manager):
        self.device_manager = device_manager
        self.images_dir = device_manager.get_images_dir()
        self.device_serial = device_manager.get_device_serial()

    def capture_and_crop_screenshot(self):
        """Capture screenshot and crop regions"""
        if not self.device_manager.is_connected():
            return False

        try:
            # Capture screenshot
            screen_path = self.device_manager.screenshot("screen.png")
            if not screen_path:
                return False

            # Load and crop images
            img = Image.open(screen_path)

            # Crop regions with device-specific paths
            all_path = os.path.join(self.images_dir, "all.png")
            a_path = os.path.join(self.images_dir, "a.png")

            # Crop ALL_BOX and A_BOX
            img.crop(ALL_BOX).save(all_path)
            img.crop(A_BOX).save(a_path)

            return all_path, a_path

        except Exception as e:
            return False

    def load_image(self, filename):
        """Load image using PIL from device-specific directory"""
        try:
            device_filename = os.path.join(self.images_dir, filename)
            return Image.open(device_filename)
        except Exception as e:
            return None

    def crop_image(self, image, box):
        """Crop image using PIL"""
        try:
            return image.crop(box)
        except Exception as e:
            return None

    def get_image_path(self, filename):
        """Get full path for image file in device directory"""
        return os.path.join(self.images_dir, filename)

    def capture_screenshot(self, filename="screen.png"):
        """Capture screenshot and return path (no cropping)"""
        if not self.device_manager.is_connected():
            return False

        try:
            # Capture screenshot directly
            screen_path = self.device_manager.screenshot(filename)
            if not screen_path:
                return False

            return screen_path

        except Exception as e:
            return False
