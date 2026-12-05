import json
import unittest
from unittest.mock import patch
import numpy as np

from ai_engine.vision_analyzer import build_ai_views, build_pixel_context, _validate_report


class FlexoAIUnitTests(unittest.TestCase):
    def test_builds_overview_and_four_crops(self):
        image = np.zeros((600, 900, 3), dtype=np.uint8)
        views = build_ai_views(image)
        self.assertEqual(len(views), 5)
        self.assertEqual(views[0]["view_id"], "overview")
        self.assertEqual(views[-1]["view_id"], "tile_bottom_right")
        self.assertTrue(views[0]["data_url"].startswith("data:image/jpeg;base64,"))

    def test_pixel_context_reports_four_channels(self):
        original = np.zeros((20, 30, 4), dtype=np.uint8)
        result = {
            "original": original,
            "white_fill": {c: np.zeros((20, 30), bool) for c in "CMYK"},
            "white_review": np.zeros((20, 30), bool),
            "sparse_review": {c: np.zeros((20, 30), bool) for c in "CMYK"},
            "black_mask": np.zeros((20, 30), bool),
            "green_leaf_mask": np.zeros((20, 30), bool),
        }
        context = build_pixel_context(result)
        self.assertEqual(set(context["channels"].keys()), set("CMYK"))
        self.assertEqual(context["dimensions_px"], [30, 20])

    def test_validate_clamps_confidence_and_boxes(self):
        report = {
            "overall_summary": "test", "overall_risk": "low", "overall_confidence": 1.2,
            "objects": [{
                "object_name": "lá", "category": "foliage",
                "visual_characteristics": "x", "dominant_visual_color": "x",
                "recommended_inks": ["C", "Y", "K"], "inks_to_review_or_avoid": ["M"],
                "color_rationale": "x", "confidence": 1.4, "risk_level": "low",
                "view_id": "overview", "bbox": {"x": -1, "y": 0.5, "width": 2, "height": 0.5},
                "recommended_pixel_checks": []
            }],
            "white_regions": [], "print_defects": [], "global_recommendations": [],
            "pixel_validation_checks": [], "limitations_and_uncertainties": "test"
        }
        checked = _validate_report(report)
        self.assertEqual(checked["overall_confidence"], 1.0)
        self.assertEqual(checked["objects"][0]["bbox"]["x"], 0.0)
        self.assertEqual(checked["objects"][0]["bbox"]["width"], 1.0)

    def test_missing_required_fields_rejected(self):
        with self.assertRaises(ValueError):
            _validate_report({"overall_risk": "low"})


if __name__ == "__main__":
    unittest.main()
