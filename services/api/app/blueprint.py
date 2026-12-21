from html import escape
from .anthropometry import baseline_dimensions

def build_blueprint_svg(height_cm:float,supplied_cm:dict[str,float]|None=None)->str:
    """Schematic orthographic proxy sheet. Scale adapts to fit the page; contours are not scan-derived."""
    raw={d.name:d.value_m*1000 for d in baseline_dimensions(height_cm/100,supplied_cm)}
    scale=min(10.0,1450.0/height_cm)
    dims={k:v*scale/10 for k,v in raw.items()}
    H=height_cm*scale; top=250; bottom=top+H
    front_x,side_x,rear_x=620,1485,2350
    head=dims["head_height"]; neck=dims["neck_length"]; torso=dims["torso_length"]
    shoulder=dims["shoulder_width"]; hip=dims["hip_width"]
    chest=dims["chest_circumference"]/3.15; waist=dims["waist_circumference"]/3.15; pelvis=dims["hip_circumference"]/3.15
    y_shoulder=top+head+neck; y_waist=y_shoulder+torso*.62; y_hip=y_shoulder+torso+35*scale/10
    y_knee=bottom-dims["lower_leg_length"]*.48
    def path(cx,side=False,back=False):
        if side:
            hd=head*.30; cd=chest*.43; wd=waist*.42; pd=pelvis*.42
            pts=[(cx-hd,top+head*.08),(cx+hd,top+head*.08),(cx+hd,top+head*.78),(cx+neck*.18,top+head+neck),(cx+cd,y_shoulder+20*scale/10),(cx+cd*.83,y_waist),(cx+pd,y_hip),(cx+pd*.8,y_knee),(cx+pd*.55,bottom),(cx-pd*.55,bottom),(cx-pd*.8,y_knee),(cx-pd,y_hip),(cx-wd*.83,y_waist),(cx-cd,y_shoulder+20*scale/10),(cx-neck*.18,top+head+neck),(cx-hd,top+head*.78)]
        else:
            sh=shoulder*.5; hh=hip*.48; ch=max(shoulder*.38,chest*.42); wh=waist*.45; ph=max(hh,pelvis*.44)
            if back: ch*=.96
            pts=[(cx,top),(cx+head*.28,top+head*.12),(cx+head*.31,top+head*.72),(cx+neck*.28,top+head+neck),(cx+sh,y_shoulder+45*scale/10),(cx+ch,y_shoulder+torso*.22),(cx+wh,y_waist),(cx+ph,y_hip),(cx+hh*.78,y_knee),(cx+hh*.55,bottom),(cx+hh*.13,bottom),(cx+hh*.10,y_knee),(cx-hh*.10,y_knee),(cx-hh*.13,bottom),(cx-hh*.55,bottom),(cx-hh*.78,y_knee),(cx-ph,y_hip),(cx-wh,y_waist),(cx-ch,y_shoulder+torso*.22),(cx-sh,y_shoulder+45*scale/10),(cx-neck*.28,top+head+neck),(cx-head*.31,top+head*.72),(cx-head*.28,top+head*.12)]
        return "M "+" L ".join(f"{x:.1f},{y:.1f}" for x,y in pts)+" Z"
    def line(x1,y1,x2,y2,label):
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="dim"/><text x="{(x1+x2)/2:.1f}" y="{(y1+y2)/2-14:.1f}" class="dimtxt" text-anchor="middle">{escape(label)}</text>'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 2970 2100">
<defs><style>.bg{{fill:#101c2b}}.frame{{fill:none;stroke:#54708a;stroke-width:2}}.body{{fill:#182b3e;stroke:#d2e0e9;stroke-width:5;stroke-linejoin:round}}.axis{{stroke:#45627b;stroke-width:2;stroke-dasharray:12 12}}.dim{{stroke:#a7d7ca;stroke-width:3;fill:none;marker-start:url(#arr);marker-end:url(#arr)}}.dimtxt{{fill:#a7d7ca;font:26px Arial}}.label{{fill:#f1f5f8;font:34px Arial;letter-spacing:4px}}.small{{fill:#b7c7d5;font:22px Arial}}.unknown{{fill:#f3c987;font:20px Arial}}</style><marker id="arr" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="none" stroke="#a7d7ca" stroke-width="1.5"/></marker></defs>
<rect class="bg" width="2970" height="2100"/><rect class="frame" x="35" y="35" width="2900" height="2030"/>
<text x="90" y="110" class="label">HUMANFORGE / ORTHOGRAPHIC MEASUREMENT SHEET</text>
<text x="90" y="150" class="small">SUBJECT STATURE {height_cm:.1f} cm · FIT SCALE {scale/10:.3f} · UNITS cm</text>
<line x1="990" y1="210" x2="990" y2="1900" class="axis"/><line x1="1850" y1="210" x2="1850" y2="1900" class="axis"/>
<path class="body" d="{path(front_x)}"/><path class="body" d="{path(side_x,side=True)}"/><path class="body" d="{path(rear_x,back=True)}"/>
<text x="{front_x}" y="1980" class="label" text-anchor="middle">FRONT</text><text x="{side_x}" y="1980" class="label" text-anchor="middle">SIDE</text><text x="{rear_x}" y="1980" class="label" text-anchor="middle">REAR</text>
{line(260,top,260,bottom,f'HEIGHT {height_cm:.1f} cm')}
{line(front_x-shoulder/2,y_shoulder+45*scale/10,front_x+shoulder/2,y_shoulder+45*scale/10,f'Shoulder width {raw["shoulder_width"]/10:.1f} cm')}
{line(front_x-hip/2,y_hip,front_x+hip/2,y_hip,f'Hip width {raw["hip_width"]/10:.1f} cm')}
<text x="90" y="2030" class="small">SCHEMATIC PROXY ONLY — not photo-derived anatomical contours or a certified technical drawing.</text>
<text x="1880" y="2030" class="unknown">INFERRED / UNKNOWN REGIONS REQUIRE ADDITIONAL EVIDENCE</text></svg>"""
