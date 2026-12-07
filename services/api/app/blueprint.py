from html import escape
from .anthropometry import baseline_dimensions

def build_blueprint_svg(height_cm: float, supplied_cm: dict[str,float] | None = None) -> str:
    """Create a schematic 1:10 orthographic measurement sheet; not a scan-derived technical drawing."""
    dims={d.name:d.value_m*1000 for d in baseline_dimensions(height_cm/100,supplied_cm)}
    H=height_cm*10
    head=dims["head_height"]; neck=dims["neck_length"]; torso=dims["torso_length"]
    shoulder=dims["shoulder_width"]; hip=dims["hip_width"]
    chest=dims["chest_circumference"]/3.15; waist=dims["waist_circumference"]/3.15
    pelvis=dims["hip_circumference"]/3.15
    top=175; bottom=top+H
    front_x, side_x, rear_x = 620, 1485, 2350
    y_head=top+head/2
    y_shoulder=top+head+neck
    y_waist=y_shoulder+torso*.62
    y_hip=y_shoulder+torso+35
    y_knee=bottom-(dims["lower_leg_length"]*.48)
    def body_path(cx, back=False, side=False):
        if side:
            half_head=head*.30; chest_depth=chest*.43; waist_depth=waist*.42; hip_depth=pelvis*.42
            pts=[(cx-half_head,top+head*.08),(cx+half_head,top+head*.08),(cx+half_head,top+head*.78),
              (cx+neck*.18,top+head+neck*.1),(cx+chest_depth,y_shoulder+20),(cx+chest_depth*.83,y_waist),
              (cx+hip_depth,y_hip),(cx+hip_depth*.8,y_knee),(cx+hip_depth*.55,bottom),
              (cx-hip_depth*.55,bottom),(cx-hip_depth*.8,y_knee),(cx-hip_depth,y_hip),
              (cx-waist_depth*.83,y_waist),(cx-chest_depth,y_shoulder+20),(cx-neck*.18,top+head+neck*.1),
              (cx-half_head,top+head*.78)]
        else:
            shoulder_half=shoulder*.50; hip_half=hip*.48; chest_half=max(shoulder*.38,chest*.42)
            waist_half=waist*.45; pelvis_half=max(hip_half,pelvis*.44)
            if back: chest_half*=.96
            pts=[(cx,top),(cx+head*.28,top+head*.12),(cx+head*.31,top+head*.72),
              (cx+neck*.28,top+head+neck),(cx+shoulder_half,y_shoulder+45),
              (cx+chest_half,y_shoulder+torso*.22),(cx+waist_half,y_waist),
              (cx+pelvis_half,y_hip),(cx+hip_half*.78,y_knee),
              (cx+hip_half*.55,bottom),(cx+hip_half*.13,bottom),
              (cx+hip_half*.10,y_knee),(cx-hip_half*.10,y_knee),
              (cx-hip_half*.13,bottom),(cx-hip_half*.55,bottom),
              (cx-hip_half*.78,y_knee),(cx-pelvis_half,y_hip),
              (cx-waist_half,y_waist),(cx-chest_half,y_shoulder+torso*.22),
              (cx-shoulder_half,y_shoulder+45),(cx-neck*.28,top+head+neck),
              (cx-head*.31,top+head*.72),(cx-head*.28,top+head*.12)]
        return "M "+" L ".join(f"{x:.1f},{y:.1f}" for x,y in pts)+" Z"
    def dimline(x1,y1,x2,y2,label):
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="dim"/><text x="{(x1+x2)/2:.1f}" y="{(y1+y2)/2-14:.1f}" class="dimtxt" text-anchor="middle">{escape(label)}</text>'
    shoulder_label=f'Shoulder width: {dims["shoulder_width"]/10:.1f} cm'
    hip_label=f'Hip width: {dims["hip_width"]/10:.1f} cm'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 2970 2100">
<defs><style>
.bg{{fill:#101c2b}} .frame{{fill:none;stroke:#54708a;stroke-width:2}} .body{{fill:#182b3e;stroke:#d2e0e9;stroke-width:5;stroke-linejoin:round}} .axis{{stroke:#45627b;stroke-width:2;stroke-dasharray:12 12}} .dim{{stroke:#a7d7ca;stroke-width:3;fill:none;marker-start:url(#arr);marker-end:url(#arr)}} .dimtxt{{fill:#a7d7ca;font:26px Arial}} .label{{fill:#f1f5f8;font:34px Arial;letter-spacing:4px}} .small{{fill:#b7c7d5;font:22px Arial}} .unknown{{fill:#f3c987;font:20px Arial}}
</style><marker id="arr" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="none" stroke="#a7d7ca" stroke-width="1.5"/></marker></defs>
<rect class="bg" width="2970" height="2100"/><rect class="frame" x="35" y="35" width="2900" height="2030"/>
<text x="90" y="110" class="label">HUMANFORGE / ORTHOGRAPHIC MEASUREMENT SHEET</text>
<text x="90" y="150" class="small">SUBJECT STATURE {height_cm:.1f} cm · SCALE 1:10 · UNITS cm · SI-BASED MODEL</text>
<line x1="990" y1="210" x2="990" y2="1900" class="axis"/><line x1="1850" y1="210" x2="1850" y2="1900" class="axis"/>
<path class="body" d="{body_path(front_x)}"/><path class="body" d="{body_path(side_x,side=True)}"/><path class="body" d="{body_path(rear_x,back=True)}"/>
<text x="{front_x}" y="1980" class="label" text-anchor="middle">FRONT</text><text x="{side_x}" y="1980" class="label" text-anchor="middle">SIDE</text><text x="{rear_x}" y="1980" class="label" text-anchor="middle">REAR</text>
{dimline(260,top,260,bottom,f'HEIGHT {height_cm:.1f} cm')}
{dimline(front_x-shoulder/2,y_shoulder+45,front_x+shoulder/2,y_shoulder+45,shoulder_label)}
{dimline(front_x-hip/2,y_hip,front_x+hip/2,y_hip,hip_label)}
<text x="90" y="2030" class="small">SCHEMATIC PROXY ONLY — silhouettes are proportion priors, not photo-derived body contours.</text>
<text x="1880" y="2030" class="unknown">INFERRED / UNKNOWN REGIONS REQUIRE ADDITIONAL EVIDENCE</text>
</svg>"""
