from dataclasses import dataclass

@dataclass(frozen=True)
class Dimension:
    name: str
    value_m: float
    evidence_class: str
    confidence: float
    provenance: str

def baseline_dimensions(height_m: float, supplied_cm: dict[str, float] | None = None) -> list[Dimension]:
    ratios = {
        "head_height": .130, "neck_length": .045, "shoulder_width": .235,
        "torso_length": .300, "pelvis_height": .105, "hip_width": .185,
        "upper_arm_length": .186, "forearm_length": .146, "hand_length": .108,
        "thigh_length": .245, "lower_leg_length": .246, "foot_length": .152,
        "chest_circumference": .52, "waist_circumference": .43, "hip_circumference": .55,
    }
    supplied_cm = supplied_cm or {}
    aliases = {
        "shoulder_width_cm":"shoulder_width", "hip_width_cm":"hip_width",
        "hand_length_cm":"hand_length", "foot_length_cm":"foot_length",
        "chest_circumference_cm":"chest_circumference",
        "waist_circumference_cm":"waist_circumference",
        "hip_circumference_cm":"hip_circumference",
    }
    dimensions=[]
    for name, ratio in ratios.items():
        key=next((k for k,v in aliases.items() if v==name and k in supplied_cm),None)
        if key:
            dimensions.append(Dimension(name,supplied_cm[key]/100,"supplied",1.0,f"user-entered measurement: {key}"))
        else:
            dimensions.append(Dimension(name,height_m*ratio,"inferred",.18,"generic proportion prior; replace with subject measurement"))
    if "inseam_cm" in supplied_cm:
        dimensions.append(Dimension("inseam",supplied_cm["inseam_cm"]/100,"supplied",1.0,"user-entered measurement: inseam_cm"))
    return dimensions

def validate_height(height_cm: float) -> float:
    if not 30 <= height_cm <= 250:
        raise ValueError("Stature must be between 30 and 250 cm.")
    return height_cm / 100.0
