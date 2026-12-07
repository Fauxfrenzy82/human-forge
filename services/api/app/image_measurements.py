"""Derive stature-scaled body proportions from MediaPipe pose landmarks.

Model-relative 3D world landmarks are preferred. Normalized 2D image landmarks
are the fallback. Both remain estimates, not scan measurements.
"""
from math import sqrt
from statistics import median

MAX_STATURE_RATIOS = {
    "shoulder_width":.55, "hip_width":.55, "torso_length":.55,
    "thigh_length":.42, "lower_leg_length":.42,
    "upper_arm_length":.32, "forearm_length":.30, "foot_length":.22,
}

def _coords(point, use_world, image_width=1, image_height=1):
    if use_world:
        return (point["world_x_m"], point["world_y_m"], point["world_z_m"])
    # Convert normalized coordinates to pixels before measuring distances;
    # normalized x/y otherwise distort measurements for non-square images.
    return (point["x_normalized"] * image_width, point["y_normalized"] * image_height)

def _mid(a, b):
    return tuple((x+y)/2 for x,y in zip(a,b))

def _distance(a, b):
    return sqrt(sum((x-y)**2 for x,y in zip(a,b)))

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
        image_width = max(1, int(result.get("image_width", 1)))
        image_height = max(1, int(result.get("image_height", 1)))
        use_world = bool(p) and all(
            item.get("world_x_m") is not None
            and item.get("world_y_m") is not None
            and item.get("world_z_m") is not None
            for item in p.values()
        )
        method = "MediaPipe model-relative 3D world landmark distances" if use_world else "MediaPipe normalized 2D image landmark distances"
        point = lambda name: _coords(p[name],use_world,image_width,image_height)
        ankles = _mid(point("left_ankle"),point("right_ankle"))
        shoulders = _mid(point("left_shoulder"),point("right_shoulder"))
        hips = _mid(point("left_hip"),point("right_hip"))
        # Nose-to-ankle omits the crown; 0.92 is an explicit rough head-top prior.
        height_span = _distance(point("nose"),ankles) / .92
        if height_span < .2:
            continue
        vis = lambda names: sum(p[name].get("visibility",0) for name in names) / len(names)
        estimates = {}
        def add(name, distance_fraction, names):
            visibility_score = min(.65, max(0.0, vis(names) * .65))
            # distance_fraction is already normalized by the pose's height span.
            # Multiplying by supplied stature converts that dimensionless ratio
            # to centimetres; applying a second coordinate scale would divide
            # by the height span twice and suppress valid estimates.
            value = distance_fraction * height_cm
            maximum = height_cm * MAX_STATURE_RATIOS.get(name,.4)
            if 1.0 <= value <= maximum and visibility_score >= .35:
                estimates[name] = {
                    "value_cm":round(value,2),
                    "visibility_score":round(visibility_score,3),
                    "provenance":method + "; scaled to supplied stature; camera calibration and cross-view triangulation absent",
                }
        add("shoulder_width",_distance(point("left_shoulder"),point("right_shoulder"))/height_span,
            ["left_shoulder","right_shoulder","nose","left_ankle","right_ankle"])
        add("hip_width",_distance(point("left_hip"),point("right_hip"))/height_span,
            ["left_hip","right_hip","nose","left_ankle","right_ankle"])
        add("torso_length",_distance(shoulders,hips)/height_span,
            ["left_shoulder","right_shoulder","left_hip","right_hip"])
        add("thigh_length",(_distance(point("left_hip"),point("left_knee"))+
                            _distance(point("right_hip"),point("right_knee")))/2/height_span,
            ["left_hip","right_hip","left_knee","right_knee"])
        add("lower_leg_length",(_distance(point("left_knee"),point("left_ankle"))+
                                _distance(point("right_knee"),point("right_ankle")))/2/height_span,
            ["left_knee","right_knee","left_ankle","right_ankle"])
        upper_arm_samples=[]; forearm_samples=[]; arm_names=[]
        for side in ("left","right"):
            names=[f"{side}_shoulder",f"{side}_elbow",f"{side}_wrist"]
            if all(name in p and p[name].get("visibility",0)>=.35 for name in names):
                upper_arm_samples.append(_distance(point(names[0]),point(names[1]))/height_span)
                forearm_samples.append(_distance(point(names[1]),point(names[2]))/height_span)
                arm_names.extend(names)
        if upper_arm_samples:
            names=arm_names+["nose","left_ankle","right_ankle"]
            add("upper_arm_length",sum(upper_arm_samples)/len(upper_arm_samples),names)
            add("forearm_length",sum(forearm_samples)/len(forearm_samples),names)
        foot_samples=[]; foot_names=[]
        for side in ("left","right"):
            names=[f"{side}_heel",f"{side}_foot_index"]
            if all(name in p and p[name].get("visibility",0)>=.35 for name in names):
                foot_samples.append(_distance(point(names[0]),point(names[1]))/height_span)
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
            "provenance":samples[0]["provenance"],
        }
    return combined
