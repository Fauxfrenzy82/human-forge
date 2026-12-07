from dataclasses import dataclass

@dataclass(frozen=True)
class Dimension:
    name: str
    value_m: float
    evidence_class: str
    confidence: float
    provenance: str

def baseline_dimensions(height_m: float) -> list[Dimension]:
    # Conservative geometric starting ratios only; never present as measured anatomy.
    ratios = {
        "head_height": .130, "neck_length": .045, "shoulder_width": .235,
        "torso_length": .300, "pelvis_height": .105, "hip_width": .185,
        "upper_arm_length": .186, "forearm_length": .146, "hand_length": .108,
        "thigh_length": .245, "lower_leg_length": .246, "foot_length": .152,
    }
    return [Dimension(k, height_m*v, "inferred", .18, "generic proportion prior; replace with subject measurement") for k,v in ratios.items()]

def validate_height(height_cm: float) -> float:
    if not 30 <= height_cm <= 250:
        raise ValueError("Stature must be between 30 and 250 cm.")
    return height_cm / 100.0
