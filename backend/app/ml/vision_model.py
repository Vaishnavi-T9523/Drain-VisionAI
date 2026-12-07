import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
import cv2
import numpy as np


SAMPLE_REFERENCES: Dict[str, Dict[str, Any]] = {
    "sample_clear_drain.png": {
        "label": "Clear Urban Storm Grate (Sample Reference)",
        "expected_condition": "Clear / Unobstructed",
    },
    "sample_partial_debris.png": {
        "label": "Partially Blocked Leaf & Litter Grate (Sample Reference)",
        "expected_condition": "Partial Surface Blockage",
    },
    "sample_severe_clog.png": {
        "label": "Severely Clogged Silt & Plastic Grate (Sample Reference)",
        "expected_condition": "Severe Blockage Indicators",
    },
    "sample_flooded_inlet.png": {
        "label": "Flooded Curb Inlet with Ponding (Sample Reference)",
        "expected_condition": "Standing Water / Potential Overflow",
    },
}


def analyze_drainage_image(image_path: Path, is_sample: bool = False) -> Dict[str, Any]:
    """
    OpenCV-based prototype computer vision pipeline for drainage inspection photos.
    Computes genuine visual features (edge clutter, texture variance, HSV debris/water
    ratios, central grate openness) and produces an honest prototype assessment.
    Does NOT fabricate calibrated ML classification confidence scores when no
    domain-trained deep learning classifier is present.
    """
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError("Unable to decode image file with OpenCV.")

    # Standardize analysis resolution while preserving aspect ratio
    h, w = img.shape[:2]
    target_w = 640
    target_h = max(240, int(h * (target_w / max(w, 1))))
    resized = cv2.resize(img, (target_w, target_h), interpolation=cv2.INTER_AREA)

    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    smoothed_bgr = cv2.GaussianBlur(resized, (5, 5), 0)
    hsv = cv2.cvtColor(smoothed_bgr, cv2.COLOR_BGR2HSV)

    # 1. Edge density via Canny (high unaligned clutter can indicate leaves/litter)
    edges = cv2.Canny(gray, 70, 170)
    edge_density = float(np.mean(edges > 0))

    # 2. Texture complexity via Laplacian variance
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # 3. HSV heuristic segmentation
    h_ch, s_ch, v_ch = cv2.split(hsv)

    # Organic debris (leaves, mud, brown/olive/ochre matter): H 8-45, distinct saturation
    organic_mask = (h_ch >= 8) & (h_ch <= 45) & (s_ch >= 68) & (v_ch >= 30) & (v_ch <= 215)
    organic_ratio = float(np.mean(organic_mask))

    # Bright synthetic/plastic litter: high saturation artificial hues
    plastic_mask = (s_ch >= 115) & (v_ch >= 110) & ((h_ch <= 15) | (h_ch >= 85))
    plastic_ratio = float(np.mean(plastic_mask))

    # Wet / murky standing water: smooth low-variance region with olive/dark tint
    blur = cv2.GaussianBlur(gray, (11, 11), 0)
    local_smoothness = np.abs(gray.astype(np.float32) - blur.astype(np.float32)) < 4.5
    water_mask = local_smoothness & (s_ch >= 22) & (s_ch < 85) & (v_ch >= 35) & (v_ch <= 125)
    standing_water_ratio = float(np.mean(water_mask))

    # Dark open grate slots (clear void spaces)
    dark_void_mask = (v_ch < 45) & (s_ch < 65)
    open_void_ratio = float(np.mean(dark_void_mask))

    # Central ROI occlusion check
    cy1, cy2 = int(target_h * 0.22), int(target_h * 0.78)
    cx1, cx2 = int(target_w * 0.22), int(target_w * 0.78)
    center_debris_ratio = float(np.mean((organic_mask | plastic_mask)[cy1:cy2, cx1:cx2]))
    center_water_ratio = float(np.mean(water_mask[cy1:cy2, cx1:cx2]))

    # Compute heuristic blockage severity score (0-100) from OpenCV measurements
    debris_score = min(64.0, (organic_ratio * 175.0) + (plastic_ratio * 200.0))
    water_ponding_score = min(52.0, max(0.0, (standing_water_ratio - 0.14) * 108.0))
    clutter_score = min(18.0, max(0.0, (edge_density - 0.08) * 90.0))
    void_relief = min(22.0, open_void_ratio * 65.0)

    severity_score = float(
        np.clip(round(debris_score + water_ponding_score + clutter_score - void_relief + 8.0, 1), 0.0, 100.0)
    )

    indicators: List[str] = []
    if organic_ratio >= 0.14 or center_debris_ratio >= 0.18:
        indicators.append("Organic leaf/sediment accumulation detected in HSV color channels")
    if plastic_ratio >= 0.04:
        indicators.append("High-saturation synthetic litter/plastic fragments detected")
    if standing_water_ratio >= 0.36 or center_water_ratio >= 0.42:
        indicators.append("Smooth low-texture standing water / ponding region detected")
    if edge_density >= 0.14 and open_void_ratio < 0.18:
        indicators.append("Dense surface clutter with reduced open grate void ratio")
    if not indicators:
        indicators.append("Open grate slots and low surface debris clutter observed")

    if severity_score >= 68.0:
        visual_condition = "Severe Blockage / Ponding Indicators"
        recommended_action = (
            "Dispatch field team for manual grate clearing and verify upstream water-level sensors."
        )
    elif severity_score >= 38.0:
        visual_condition = "Moderate Surface Debris / Partial Blockage"
        recommended_action = (
            "Schedule preventive cleaning on next route and inspect curb inlet flow path."
        )
    else:
        visual_condition = "Low Visible Blockage / Clear Flow Path"
        recommended_action = (
            "No immediate visual obstruction flagged; continue scheduled monitoring."
        )

    filename = image_path.name
    sample_meta = SAMPLE_REFERENCES.get(filename)

    if is_sample and sample_meta:
        confidence_note = (
            f"Sample Demonstration Mode ({sample_meta['label']}): OpenCV feature metrics were "
            "computed live on this bundled sample image. Confidence % is omitted because this "
            "prototype uses rule-based OpenCV heuristics rather than a calibrated neural classifier."
        )
        summary = (
            f"Prototype CV inspection of sample '{filename}' indicates '{visual_condition}' "
            f"(heuristic severity index {severity_score:.1f}/100). Measured organic debris ratio "
            f"{organic_ratio * 100:.1f}%, synthetic litter {plastic_ratio * 100:.1f}%, "
            f"and standing-water texture {standing_water_ratio * 100:.1f}%."
        )
    else:
        confidence_note = (
            "Honest Prototype Disclosure: Confidence score is intentionally omitted because "
            "this open-source prototype runs heuristic OpenCV edge, texture, and HSV color "
            "analysis rather than a trained supervised drainage-blockage neural network. "
            "Treat results as visual screening indicators requiring operator verification."
        )
        summary = (
            f"OpenCV heuristic screening classified the uploaded scene as '{visual_condition}' "
            f"(severity index {severity_score:.1f}/100). Detected {organic_ratio * 100:.1f}% "
            f"organic-hue surface cover, {plastic_ratio * 100:.1f}% high-saturation litter cues, "
            f"and {standing_water_ratio * 100:.1f}% smooth ponding surface."
        )

    cv_metrics = {
        "image_resolution": f"{w}x{h}",
        "edge_density_pct": round(edge_density * 100, 2),
        "laplacian_texture_var": round(lap_var, 1),
        "organic_debris_area_pct": round(organic_ratio * 100, 2),
        "synthetic_litter_area_pct": round(plastic_ratio * 100, 2),
        "standing_water_area_pct": round(standing_water_ratio * 100, 2),
        "open_grate_void_pct": round(open_void_ratio * 100, 2),
        "central_roi_debris_pct": round(center_debris_ratio * 100, 2),
    }

    return {
        "visual_condition": visual_condition,
        "blockage_indicators": indicators,
        "blockage_severity_score": severity_score,
        "cv_metrics": cv_metrics,
        "confidence_supported": False,
        "confidence_note": confidence_note,
        "summary": summary,
        "recommended_action": recommended_action,
    }
