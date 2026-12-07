"""Convert 2D pose landmarks into explicitly inferred anthropometric estimates.

All lengths are scale-anchored by the user-supplied stature. These are rough
image-space estimates: perspective, pose, camera angle and occlusion remain
sources of error. They are not calibrated 3D measurements.
"""
from math import hypot
from statistics import median

MAX_STATURE_RATIOS = {
    "shoulder_width":.55, "hip_width":.55, "torso_length":.55,
    "thigh_length":.42, "lower_leg_length":.42,
    "upper_arm_length":.32, "forearm_length":.30, "foot_length":.22,
}

def _mid(a, b):
    return ((a["x_normalized"] + b["x_normalized"]) / 2,
            (a["y_normalized"] + b["y_normalized"]) / 2)

def _distance(a, b):
    return hypot(a[0] - b[0], a[1] - b[1])

def _point_map(result):
    return {item["name"]:item for item in result.get("landmarks", [])}

def estimate_body_measurements(pose_results: list[dict], height_cm: float) -> dict:
    per_image = []
    for result in pose_results:
        if result.get("status") != "pose_detected":
            continue
        p = _point_map(result)
        required = [
            "nose","left_shoulder","right_shoulder","left_hip","right_hip",
            "left_knee","right_knee","left_ankle","right_ankle",
        ]
        if any(name not in p or p[name].get("visibility",0) < .35 for name in required):
            continue
        ankles = _mid(p["left_ankle"],p["right_ankle"])
        shoulders = _mid(p["left_shoulder"],p["right_shoulder"])
        hips = _mid(p["left_hip"],p["right_hip"])
        # Nose-to-ankle omits the crown; the factor is a declared rough prior.
        height_span = abs(p["nose"]["y_normalized"] - ankles[1]) / .92
        if height_span < .2:
            continue
        scale = height_cm / height_span
        vis = lambda names: sum(p[name].get("visibility",0) for name in names) / len(names)
        estimates = {}
        def add(name, pixel_fraction, names):
            visibility_score = min(.65, max(0.0, vis(names) * .65))
            value = pixel_fraction * scale
            maximum = height_cm * MAX_STATURE_RATIOS.get(name,.4)
            if 1.0 <= value <= maximum and visibility_score >= .35:
                estimates[name] = {"value_cm":round(value,2),"visibility_score":round(visibility_score,3)}
        add("shoulder_width",abs(p["left_shoulder"]["x_normalized"]-p["right_shoulder"]["x_normalized"])/height_span,
            ["left_shoulder","right_shoulder","nose","left_ankle","right_ankle"])
        add("hip_width",abs(p["left_hip"]["x_normalized"]-p["right_hip"]["x_normalized"])/height_span,
            ["left_hip","right_hip","nose","left_ankle","right_ankle"])
        add("torso_length",_distance(shoulders,hips)/height_span,
            ["left_shoulder","right_shoulder","left_hip","right_hip"])
        add("thigh_length",(_distance((p["left_hip"]["x_normalized"],p["left_hip"]["y_normalized"]),(p["left_knee"]["x_normalized"],p["left_knee"]["y_normalized"]))+
                            _distance((p["right_hip"]["x_normalized"],p["right_hip"]["y_normalized"]),(p["right_knee"]["x_normalized"],p["right_knee"]["y_normalized"])))/2/height_span,
            ["left_hip","right_hip","left_knee","right_knee"])
        add("lower_leg_length",(_distance((p["left_knee"]["x_normalized"],p["left_knee"]["y_normalized"]),(p["left_ankle"]["x_normalized"],p["left_ankle"]["y_normalized"]))+
                                _distance((p["right_knee"]["x_normalized"],p["right_knee"]["y_normalized"]),(p["right_ankle"]["x_normalized"],p["right_ankle"]["y_normalized"])))/2/height_span,
            ["left_knee","right_knee","left_ankle","right_ankle"])
        upper_arm_samples=[]; forearm_samples=[]; arm_names=[]
        for side in ("left","right"):
            names=[f"{side}_shoulder",f"{side}_elbow",f"{side}_wrist"]
            if all(name in p and p[name].get("visibility",0)>=.35 for name in names):
                upper_arm_samples.append(_distance((p[names[0]]["x_normalized"],p[names[0]]["y_normalized"]),(p[names[1]]["x_normalized"],p[names[1]]["y_normalized"]))/height_span)
                forearm_samples.append(_distance((p[names[1]]["x_normalized"],p[names[1]]["y_normalized"]),(p[names[2]]["x_normalized"],p[names[2]]["y_normalized"]))/height_span)
                arm_names.extend(names)
        if upper_arm_samples:
            names=arm_names+["nose","left_ankle","right_ankle"]
            add("upper_arm_length",sum(upper_arm_samples)/len(upper_arm_samples),names)
            add("forearm_length",sum(forearm_samples)/len(forearm_samples),names)
        foot_samples=[]; foot_names=[]
        for side in ("left","right"):
            names=[f"{side}_heel",f"{side}_foot_index"]
            if all(name in p and p[name].get("visibility",0)>=.35 for name in names):
                foot_samples.append(_distance((p[names[0]]["x_normalized"],p[names[0]]["y_normalized"]),(p[names[1]]["x_normalized"],p[names[1]]["y_normalized"]))/height_span)
                foot_names.extend(names)
        if foot_samples:
            add("foot_length",sum(foot_samples)/len(foot_samples),foot_names+["nose","left_ankle","right_ankle"])
        per_image.append(estimates)
    names=set().union(*(set(x) for x in per_image)) if per_image else set()
    combined={}
    for name in names:
        samples=[x[name] for x in per_image if name in x]
        combined[name]={
            "value_cm":round(median(x["value_cm"] for x in samples),2),
            "visibility_score":round(median(x["visibility_score"] for x in samples),3),
            "image_count":len(samples),
            "provenance":"MediaPipe Pose Lite 2D landmark distances scaled by supplied stature; camera/view perspective not calibrated",
        }
    return combined
