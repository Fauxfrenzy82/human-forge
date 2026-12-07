from dataclasses import dataclass

@dataclass(frozen=True)
class Dimension:
    name: str
    value_m: float
    evidence_class: str
    confidence: float | None
    provenance: str

RATIOS = {
    "head_height": .130, "neck_length": .045, "shoulder_width": .235,
    "torso_length": .300, "pelvis_height": .105, "hip_width": .185,
    "upper_arm_length": .186, "forearm_length": .146, "hand_length": .108,
    "thigh_length": .245, "lower_leg_length": .246, "foot_length": .152,
    "chest_circumference": .52, "waist_circumference": .43, "hip_circumference": .55,
}
ALIASES = {
    "shoulder_width_cm":"shoulder_width", "hip_width_cm":"hip_width",
    "hand_length_cm":"hand_length", "foot_length_cm":"foot_length",
    "chest_circumference_cm":"chest_circumference",
    "waist_circumference_cm":"waist_circumference",
    "hip_circumference_cm":"hip_circumference",
    "inseam_cm":"inseam",
}

def baseline_dimensions(height_m: float, supplied_cm: dict[str, float] | None = None, image_estimates_cm: dict[str, dict] | None = None) -> list[Dimension]:
    supplied_cm = supplied_cm or {}
    image_estimates_cm = image_estimates_cm or {}
    dimensions = []
    vertical_keys = ("head_height", "neck_length", "torso_length", "pelvis_height", "thigh_length", "lower_leg_length")
    candidates = {}
    for name in vertical_keys:
        estimate = image_estimates_cm.get(name)
        candidates[name] = estimate["value_cm"] / 100.0 if estimate else height_m * RATIOS[name]
    if "inseam_cm" in supplied_cm:
        inseam_m = supplied_cm["inseam_cm"] / 100.0
        if inseam_m >= height_m:
            raise ValueError("Inseam must be shorter than stature.")
        candidates["thigh_length"] = inseam_m * .52
        candidates["lower_leg_length"] = inseam_m * .48
        remaining = height_m - inseam_m
        upper_keys = ("head_height", "neck_length", "torso_length", "pelvis_height")
        factor = remaining / sum(candidates[name] for name in upper_keys)
        for name in upper_keys:
            candidates[name] *= factor
    else:
        factor = height_m / sum(candidates.values())
        for name in vertical_keys:
            candidates[name] *= factor
    for name in vertical_keys:
        estimate = image_estimates_cm.get(name)
        if estimate:
            provenance = f"image-derived 2D estimate; visibility score {estimate.get('visibility_score')}; {estimate.get('provenance','camera calibration absent')}"
        else:
            provenance = f"generic stature ratio prior ({RATIOS[name]:.3f}); normalized to supplied stature"
        dimensions.append(Dimension(name, candidates[name], "inferred", None, provenance))
    for name, ratio in RATIOS.items():
        if name in vertical_keys:
            continue
        key = next((key for key, target in ALIASES.items() if target == name and key in supplied_cm), None)
        if key:
            dimensions.append(Dimension(name, supplied_cm[key] / 100.0, "supplied", None, f"user-entered measurement: {key}"))
        elif name in image_estimates_cm:
            estimate = image_estimates_cm[name]
            dimensions.append(Dimension(name, estimate["value_cm"] / 100.0, "inferred", None,
                f"image-derived 2D estimate; visibility score {estimate.get('visibility_score')}; {estimate.get('provenance','camera calibration absent')}"))
        else:
            dimensions.append(Dimension(name, height_m * ratio, "inferred", None, f"generic stature ratio prior ({ratio:.3f}); not calibrated to this subject"))
    if "inseam_cm" in supplied_cm:
        dimensions.append(Dimension("inseam", supplied_cm["inseam_cm"] / 100.0, "supplied", None, "user-entered measurement: inseam_cm"))
    return dimensions

def validate_height(height_cm: float) -> float:
    if not 30 <= height_cm <= 250:
        raise ValueError("Stature must be between 30 and 250 cm.")
    return height_cm / 100.0

def validate_measurement_consistency(height_cm: float, supplied_cm: dict[str, float]) -> list[str]:
    warnings = []
    for key, value in supplied_cm.items():
        if value >= height_cm:
            warnings.append(f"{key} is greater than or equal to stature; verify measurement and units.")
    if supplied_cm.get("shoulder_width_cm", 0) > height_cm * .5:
        warnings.append("Shoulder width is unusually large relative to stature; verify the input.")
    if supplied_cm.get("inseam_cm", 0) > height_cm * .75:
        warnings.append("Inseam is unusually large relative to stature; verify the input.")
    return warnings
