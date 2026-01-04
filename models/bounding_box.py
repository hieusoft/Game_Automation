class BoundingBox:
    """Represents a bounding box with x, y, width, height coordinates"""

    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center_x(self):
        """Get center X coordinate"""
        return self.x + self.width // 2

    @property
    def center_y(self):
        """Get center Y coordinate"""
        return self.y + self.height // 2

    @property
    def area(self):
        """Get area of bounding box"""
        return self.width * self.height

    @property
    def top_left(self):
        """Get top-left corner as tuple"""
        return (self.x, self.y)

    @property
    def bottom_right(self):
        """Get bottom-right corner as tuple"""
        return (self.x + self.width, self.y + self.height)

    def distance_to_point(self, point_x, point_y):
        """Calculate distance from center of box to a point"""
        dx = self.center_x - point_x
        dy = self.center_y - point_y
        return (dx ** 2 + dy ** 2) ** 0.5

    def __repr__(self):
        return f"BoundingBox(x={self.x}, y={self.y}, w={self.width}, h={self.height})"

    def __str__(self):
        return f"({self.x},{self.y}) {self.width}x{self.height} = {self.area} pixels"
