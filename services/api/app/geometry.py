import trimesh
import numpy as np
from .anthropometry import baseline_dimensions

def build_proxy(height_m: float, supplied_cm: dict[str,float] | None = None, image_estimates_cm: dict[str,dict] | None = None) -> trimesh.Scene:
    """Generic parametric proxy in metres; not a scan-derived anatomical reconstruction."""
    dims={d.name:d.value_m for d in baseline_dimensions(height_m,supplied_cm,image_estimates_cm)}
    scene=trimesh.Scene()
    skin=np.array([190,157,135,255],dtype=np.uint8)
    cloth=np.array([112,132,126,255],dtype=np.uint8)
    def ellipsoid(name,center,radii,color=skin):
        mesh=trimesh.creation.icosphere(subdivisions=2,radius=1.0)
        mesh.vertices*=np.asarray(radii,dtype=float)
        mesh.apply_translation(center); mesh.visual.vertex_colors=color
        scene.add_geometry(mesh,node_name=name,geom_name=name)
    head=dims["head_height"]; torso=dims["torso_length"]; sw=dims["shoulder_width"]; hw=dims["hip_width"]
    thigh=dims["thigh_length"]; shin=dims["lower_leg_length"]; foot=dims["foot_length"]
    if supplied_cm and "inseam_cm" in supplied_cm:
        thigh=dims["inseam"]*.52
        shin=dims["inseam"]*.48
    neck_y=height_m-head; shoulder_y=neck_y-dims["neck_length"]
    chest_r=dims["chest_circumference"]/(2*np.pi); waist_r=dims["waist_circumference"]/(2*np.pi); hip_r=dims["hip_circumference"]/(2*np.pi)
    ellipsoid("head_proxy",(0,height_m-head/2,0),(head*.36,head*.50,head*.38))
    ellipsoid("neck_proxy",(0,neck_y-dims["neck_length"]*.5,0),(head*.17,dims["neck_length"]*.55,head*.17))
    ellipsoid("thorax_proxy",(0,shoulder_y-torso*.28,0),(max(sw*.36,chest_r*1.12),torso*.42,max(sw*.22,chest_r*.82)),cloth)
    ellipsoid("abdomen_proxy",(0,shoulder_y-torso*.68,0),(max(sw*.28,waist_r*1.10),torso*.27,max(sw*.20,waist_r*.82)),cloth)
    leg_top=thigh+shin
    pelvis_height=dims["pelvis_height"]
    ellipsoid("pelvis_proxy",(0,leg_top+pelvis_height*.5,0),(max(hw*.42,hip_r*1.12),pelvis_height*.55,max(hw*.34,hip_r*.84)),cloth)
    for side,sign in (("left",-1),("right",1)):
        x=sign*hw*.25
        ellipsoid(f"{side}_thigh_proxy",(x,leg_top-thigh*.5,0),(hw*.23,thigh*.53,hw*.23))
        ellipsoid(f"{side}_shin_proxy",(x,shin*.52,0),(hw*.15,shin*.53,hw*.16))
        ellipsoid(f"{side}_foot_proxy",(x,foot*.30,foot*.30),(foot*.24,foot*.20,foot*.48))
        upper=dims["upper_arm_length"]; fore=dims["forearm_length"]; sx=sign*sw*.43
        ellipsoid(f"{side}_upper_arm_proxy",(sx+sign*upper*.20,shoulder_y-upper*.50,0),(upper*.22,upper*.55,upper*.22))
        ellipsoid(f"{side}_forearm_proxy",(sx+sign*(upper*.40+fore*.18),shoulder_y-upper-fore*.50,0),(fore*.18,fore*.55,fore*.18))
        ellipsoid(f"{side}_hand_proxy",(sx+sign*(upper*.40+fore*.38),shoulder_y-upper-fore,0),(dims["hand_length"]*.22,dims["hand_length"]*.45,dims["hand_length"]*.16))
    return scene

def validate_scene(scene:trimesh.Scene,expected_height_m:float)->dict:
    bounds=scene.bounds
    if bounds is None or not np.isfinite(bounds).all(): raise ValueError("Generated scene has invalid bounds.")
    extent=bounds[1]-bounds[0]
    if extent[1]<=0 or abs(extent[1]-expected_height_m)>max(.025,expected_height_m*.015):
        raise ValueError(f"Proxy vertical extent {extent[1]:.3f}m differs from stature {expected_height_m:.3f}m.")
    meshes=list(scene.geometry.values())
    if not meshes or any(len(m.faces)==0 or not np.isfinite(m.vertices).all() for m in meshes):
        raise ValueError("Generated scene contains invalid mesh geometry.")
    return {"mesh_count":len(meshes),"bounds_m":bounds.tolist(),"height_m":float(extent[1]),"validation":"basic_geometric_integrity"}


def validate_exported_glb(path, expected_height_m: float) -> dict:
    loaded = trimesh.load(path, force="scene")
    return validate_scene(loaded, expected_height_m)
