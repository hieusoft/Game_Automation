import uiautomator2 as u2
import time
d = u2.connect("emulator-5556")


img = d.screenshot()

# Crop theo tọa độ (left, top, right, bottom)
crop_box = 35, 740, 90,800
cropped = img.crop(crop_box)

# Lưu ảnh
img.save("screens.png")
cropped.save("cropped.png")
