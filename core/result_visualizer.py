import cv2
import os
from utils.constants import CHARACTER_BOX_SCALE


class ResultVisualizer:
    """Handles visualization and saving of results"""

    def __init__(self, image_processor):
        self.image_processor = image_processor
        self.character_box_scale = CHARACTER_BOX_SCALE

    def draw_match_result(self, img, max_loc, max_val, template_name, templates):
        """Draw and save template matching result"""
        # Get the best template
        best_template_img = self._get_best_template(templates, template_name)
        if best_template_img is None:
            return 0, 0, (0, 0, 0, 0)

        template_h, template_w = best_template_img.shape

        # Scale down the bounding box
        scaled_w = int(template_w * self.character_box_scale)
        scaled_h = int(template_h * self.character_box_scale)

        # Calculate position
        center_x = max_loc[0] + template_w // 2
        center_y = max_loc[1] + template_h // 2
        top_left = (center_x - scaled_w // 2, center_y - scaled_h // 2)
        bottom_right = (top_left[0] + scaled_w, top_left[1] + scaled_h)

        # Draw rectangle on image
        cv2.rectangle(img, top_left, bottom_right, (0, 0, 255), 2)

        # Save to device-specific directory
        matched_result_path = self.image_processor.get_image_path('matched_result_exact.jpg')
        cv2.imwrite(matched_result_path, img)

        # Save template used
        self._save_template_used(template_name)

        match_center_x = top_left[0] + template_w // 2
        match_center_y = top_left[1] + template_h // 2
        match_region = (top_left[0], top_left[1], template_w, template_h)

        return match_center_x, match_center_y, match_region

    def _get_best_template(self, templates, template_name):
        """Get the best matching template from templates list"""
        for name, template_img in templates:
            if name == template_name:
                return template_img

        # Fallback to first template if not found
        if templates:
            return templates[0][1]
        else:
            return None

    def _save_template_used(self, template_name):
        """Save the template that was used for matching"""
        try:
            nv_path = self.image_processor.get_image_path('nv.png')
            template_used_path = self.image_processor.get_image_path('template_used.jpg')

            if "Lật ngang" in template_name:
                original_gray = cv2.cvtColor(cv2.imread(nv_path), cv2.COLOR_BGR2GRAY)
                flipped = cv2.flip(original_gray, 1)
                cv2.imwrite(template_used_path, flipped)
            else:
                original_gray = cv2.cvtColor(cv2.imread(nv_path), cv2.COLOR_BGR2GRAY)
                cv2.imwrite(template_used_path, original_gray)
        except Exception as e:
            pass

    def visualize_results(self, img, character_boxes, best_match_idx, match_center_x, match_center_y, char_mask):
        """Visualize character detection results"""
        vis = img.copy()

        for i, box in enumerate(character_boxes):
            color = (0, 255, 0) if i != best_match_idx else (0, 0, 255)

            # Draw bounding box
            cv2.rectangle(vis, box.top_left, box.bottom_right, color, 2)

            # Draw character center
            cv2.circle(vis, (box.center_x, box.center_y), 5, color, -1)

            # Draw connecting line to match center
            cv2.line(vis, (box.center_x, box.center_y), (match_center_x, match_center_y),
                    color, 2, cv2.LINE_AA)

            # Add label
            label = f'Char {i+1}'
            if i == best_match_idx:
                label += ' (MATCH)'
            cv2.putText(vis, label, (box.x, box.y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        # Draw match center
        cv2.circle(vis, (match_center_x, match_center_y), 8, (255, 0, 0), -1)
        cv2.putText(vis, 'MATCH CENTER', (match_center_x + 10, match_center_y - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)

        # Save results to device-specific directory
        result_path = self.image_processor.get_image_path('result_pixel_outline.jpg')
        mask_path = self.image_processor.get_image_path('char_mask_debug.jpg')

        cv2.imwrite(result_path, vis)
        cv2.imwrite(mask_path, char_mask)
