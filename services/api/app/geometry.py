import trimesh
import numpy as np
from .anthropometry import baseline_dimensions


def build_proxy(
    height_m: float,
    supplied_cm: dict[str, float] | None = None,
    fitted_chain: dict[str, float] | None = None,
) -> trimesh.Scene:
    """Build an evidence-labelled stature proxy with an optimized vertical chain.

    This remains a proxy mesh, not a scan-quality anatomical reconstruction.
    """
    dims = {d.name: d.value_m for d in baseline_dimensions(height_m, supplied_cm)}
    if fitted_chain:
        for name in ("head_height", "neck_length", "torso_length", "thigh_length", "lower_leg_length"):
            if name in fitted_chain:
                dims[name] = float(fitted_chain[name])
        foot_vertical = float(fitted_chain.get("foot_vertical", height_m * .034))
    else:
        foot_vertical = height_m * .034

    scene = trimesh.Scene()
    skin = np.array([190, 157, 135, 255], dtype=np.uint8)
    cloth = np.array([112, 132, 126, 255], dtype=np.uint8)

    def ellipsoid(name, center, radii, color=skin):
        mesh = trimesh.creation.icosphere(subdivisions=2, radius=1.0)
        mesh.vertices *= np.asarray(radii, dtype=float)
        mesh.apply_translation(center)
        mesh.visual.vertex_colors = color
        scene.add_geometry(mesh, node_name=name, geom_name=name)

    head = dims["head_height"]
    neck = dims["neck_length"]
    torso = dims["torso_length"]
    sw = dims["shoulder_width"]
    hw = dims["hip_width"]
    thigh = dims["thigh_length"]
    shin = dims["lower_leg_length"]
    foot = dims["foot_length"]

    pelvis_top = foot_vertical + shin + thigh
    shoulder_y = pelvis_top + torso
    head_bottom = height_m - head
    chest_r = dims["chest_circumference"] / (2 * np.pi)
    waist_r = dims["waist_circumference"] / (2 * np.pi)
    hip_r = dims["hip_circumference"] / (2 * np.pi)

    ellipsoid("head_proxy", (0, height_m - head / 2, 0), (head * .36, head * .50, head * .38))
    ellipsoid("neck_proxy", (0, head_bottom - neck / 2, 0), (head * .17, neck * .50, head * .17))
    ellipsoid(
        "thorax_proxy",
        (0, pelvis_top + torso * .69, 0),
        (max(sw * .36, chest_r * 1.12), torso * .34, max(sw * .22, chest_r * .82)),
        cloth,
    )
    ellipsoid(
        "abdomen_proxy",
        (0, pelvis_top + torso * .31, 0),
        (max(sw * .28, waist_r * 1.10), torso * .25, max(sw * .20, waist_r * .82)),
        cloth,
    )
    ellipsoid("pelvis_proxy", (0, pelvis_top + .055, 0), (max(hw * .42, hip_r * 1.12), .11, max(hw * .34, hip_r * .84)), cloth)

    for side, sign in (("left", -1), ("right", 1)):
        x = sign * hw * .25
        ellipsoid(f"{side}_thigh_proxy", (x, foot_vertical + shin + thigh * .5, 0), (hw * .23, thigh * .53, hw * .23))
        ellipsoid(f"{side}_shin_proxy", (x, foot_vertical + shin * .5, 0), (hw * .15, shin * .53, hw * .16))
        ellipsoid(f"{side}_foot_proxy", (x, foot_vertical * .5, foot * .30), (foot * .24, foot_vertical * .50, foot * .48))

        sx = sign * sw * .43
        upper = dims["upper_arm_length"]
        fore = dims["forearm_length"]
        ellipsoid(f"{side}_upper_arm_proxy", (sx + sign * upper * .20, shoulder_y - upper * .50, 0), (upper * .22, upper * .55, upper * .22))
        ellipsoid(f"{side}_forearm_proxy", (sx + sign * (upper * .40 + fore * .18), shoulder_y - upper - fore * .50, 0), (fore * .18, fore * .55, fore * .18))
        ellipsoid(f"{side}_hand_proxy", (sx + sign * (upper * .40 + fore * .38), shoulder_y - upper - fore, 0), (dims["hand_length"] * .22, dims["hand_length"] * .45, dims["hand_length"] * .16))

    return scene
