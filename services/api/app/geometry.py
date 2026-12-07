import trimesh
import numpy as np
from .anthropometry import baseline_dimensions

def build_proxy(height_m: float) -> trimesh.Scene:
    """Build a generic stature-scaled proxy, not an individual scan reconstruction."""
    dims={d.name:d.value_m for d in baseline_dimensions(height_m)}
    scene=trimesh.Scene()
    skin=np.array([190,157,135,255],dtype=np.uint8)
    cloth=np.array([112,132,126,255],dtype=np.uint8)
    def ellipsoid(name, center, radii, color=skin):
        mesh=trimesh.creation.icosphere(subdivisions=2,radius=1.0)
        mesh.vertices*=np.asarray(radii,dtype=float)
        mesh.apply_translation(center)
        mesh.visual.vertex_colors=color
        scene.add_geometry(mesh,node_name=name,geom_name=name)
    head=dims["head_height"]; torso=dims["torso_length"]
    sw=dims["shoulder_width"]; hw=dims["hip_width"]
    thigh=dims["thigh_length"]; shin=dims["lower_leg_length"]
    foot=dims["foot_length"]; neck_y=height_m-head
    shoulder_y=neck_y-.10
    ellipsoid("head_proxy",(0,height_m-head/2,0),(head*.36,head*.50,head*.38))
    ellipsoid("neck_proxy",(0,neck_y-.025,0),(head*.17,head*.22,head*.17))
    ellipsoid("thorax_proxy",(0,shoulder_y-torso*.28,0),(sw*.48,torso*.42,sw*.29),cloth)
    ellipsoid("abdomen_proxy",(0,shoulder_y-torso*.68,0),(sw*.38,torso*.27,sw*.25),cloth)
    leg_top=thigh+shin
    ellipsoid("pelvis_proxy",(0,leg_top+.055,0),(hw*.52,.11,hw*.43),cloth)
    for side,sgn in (("left",-1),("right",1)):
        x=sgn*hw*.25
        ellipsoid(f"{side}_thigh_proxy",(x,leg_top-thigh*.5,0),(hw*.23,thigh*.53,hw*.23))
        ellipsoid(f"{side}_shin_proxy",(x,shin*.52,0),(hw*.15,shin*.53,hw*.16))
        ellipsoid(f"{side}_foot_proxy",(x,foot*.30,foot*.30),(foot*.24,foot*.20,foot*.48))
        sx=sgn*sw*.43; upper=dims["upper_arm_length"]; fore=dims["forearm_length"]
        ellipsoid(f"{side}_upper_arm_proxy",(sx+sgn*upper*.20,shoulder_y-upper*.50,0),(upper*.22,upper*.55,upper*.22))
        ellipsoid(f"{side}_forearm_proxy",(sx+sgn*(upper*.40+fore*.18),shoulder_y-upper-fore*.50,0),(fore*.18,fore*.55,fore*.18))
        ellipsoid(f"{side}_hand_proxy",(sx+sgn*(upper*.40+fore*.38),shoulder_y-upper-fore,0),(dims["hand_length"]*.22,dims["hand_length"]*.45,dims["hand_length"]*.16))
    return scene
