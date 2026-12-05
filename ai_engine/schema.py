"""Strict output schema for FLEXO AI Expert analysis."""

FLEXO_EXPERT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "overall_summary": {"type": "string"},
        "overall_risk": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
        "overall_confidence": {"type": "number"},
        "objects": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "object_name": {"type": "string"},
                    "category": {"type": "string", "enum": [
                        "foliage", "flower", "fruit", "skin", "hair_or_beard",
                        "fabric", "metal_or_gold", "jewelry_or_pearl", "water",
                        "sky_or_background", "decorative_background", "text_or_logo",
                        "other", "uncertain"
                    ]},
                    "visual_characteristics": {"type": "string"},
                    "dominant_visual_color": {"type": "string"},
                    "recommended_inks": {
                        "type": "array",
                        "items": {"type": "string", "enum": ["C", "M", "Y", "K"]}
                    },
                    "inks_to_review_or_avoid": {
                        "type": "array",
                        "items": {"type": "string", "enum": ["C", "M", "Y", "K"]}
                    },
                    "color_rationale": {"type": "string"},
                    "confidence": {"type": "number"},
                    "risk_level": {"type": "string", "enum": ["low", "medium", "high"]},
                    "view_id": {"type": "string", "enum": [
                        "overview", "tile_top_left", "tile_top_right",
                        "tile_bottom_left", "tile_bottom_right"
                    ]},
                    "bbox": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "x": {"type": "number"},
                            "y": {"type": "number"},
                            "width": {"type": "number"},
                            "height": {"type": "number"}
                        },
                        "required": ["x", "y", "width", "height"]
                    },
                    "recommended_pixel_checks": {
                        "type": "array",
                        "items": {"type": "string"}
                    }
                },
                "required": [
                    "object_name", "category", "visual_characteristics",
                    "dominant_visual_color", "recommended_inks",
                    "inks_to_review_or_avoid", "color_rationale", "confidence",
                    "risk_level", "view_id", "bbox", "recommended_pixel_checks"
                ]
            }
        },
        "white_regions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "region_type": {"type": "string", "enum": [
                        "internal_highlight", "white_object_detail",
                        "external_background", "uncertain"
                    ]},
                    "description": {"type": "string"},
                    "recommended_inks": {
                        "type": "array",
                        "items": {"type": "string", "enum": ["C", "M", "Y", "K"]}
                    },
                    "view_id": {"type": "string", "enum": [
                        "overview", "tile_top_left", "tile_top_right",
                        "tile_bottom_left", "tile_bottom_right"
                    ]},
                    "bbox": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "x": {"type": "number"},
                            "y": {"type": "number"},
                            "width": {"type": "number"},
                            "height": {"type": "number"}
                        },
                        "required": ["x", "y", "width", "height"]
                    },
                    "confidence": {"type": "number"},
                    "pixel_validation_needed": {"type": "boolean"},
                    "notes": {"type": "string"}
                },
                "required": [
                    "region_type", "description", "recommended_inks", "view_id",
                    "bbox", "confidence", "pixel_validation_needed", "notes"
                ]
            }
        },
        "print_defects": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "defect_type": {"type": "string", "enum": [
                        "possible_missing_ink", "possible_unwanted_ink",
                        "possible_dark_color_build", "possible_sparse_dots",
                        "possible_white_hole", "possible_edge_halo",
                        "possible_registration_or_overlap", "other"
                    ]},
                    "severity": {"type": "string", "enum": ["info", "warning", "high"]},
                    "description": {"type": "string"},
                    "view_id": {"type": "string", "enum": [
                        "overview", "tile_top_left", "tile_top_right",
                        "tile_bottom_left", "tile_bottom_right"
                    ]},
                    "bbox": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "x": {"type": "number"},
                            "y": {"type": "number"},
                            "width": {"type": "number"},
                            "height": {"type": "number"}
                        },
                        "required": ["x", "y", "width", "height"]
                    },
                    "evidence_type": {"type": "string", "enum": [
                        "visual_estimate", "pixel_metrics", "both", "uncertain"
                    ]},
                    "recommended_check": {"type": "string"}
                },
                "required": [
                    "defect_type", "severity", "description", "view_id", "bbox",
                    "evidence_type", "recommended_check"
                ]
            }
        },
        "global_recommendations": {
            "type": "array",
            "items": {"type": "string"}
        },
        "pixel_validation_checks": {
            "type": "array",
            "items": {"type": "string"}
        },
        "limitations_and_uncertainties": {"type": "string"}
    },
    "required": [
        "overall_summary", "overall_risk", "overall_confidence", "objects",
        "white_regions", "print_defects", "global_recommendations",
        "pixel_validation_checks", "limitations_and_uncertainties"
    ]
}
