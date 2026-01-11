import uiautomator2 as u2
import time
d = u2.connect("emulator-5554")

d.click(63, 1005)
time.sleep(2)
img = d.screenshot()

# Crop theo tọa độ (left, top, right, bottom)
crop_box =335, 1030, 375, 1080
cropped = img.crop(crop_box)

# Lưu ảnh
img.save("screens.png")
cropped.save("cropped.png")
