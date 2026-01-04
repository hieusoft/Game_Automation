# Helper functions for the game automation project

def ensure_directory_exists(directory_path):
    """Ensure a directory exists, create if it doesn't"""
    import os
    if not os.path.exists(directory_path):
        os.makedirs(directory_path)

def get_file_extension(filename):
    """Get file extension from filename"""
    return filename.split('.')[-1].lower() if '.' in filename else ''

def is_image_file(filename):
    """Check if file is an image"""
    image_extensions = {'jpg', 'jpeg', 'png', 'bmp', 'tiff', 'gif'}
    return get_file_extension(filename) in image_extensions

def clamp(value, min_val, max_val):
    """Clamp value between min and max"""
    return max(min_val, min(value, max_val))

def calculate_distance(x1, y1, x2, y2):
    """Calculate Euclidean distance between two points"""
    return ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5
