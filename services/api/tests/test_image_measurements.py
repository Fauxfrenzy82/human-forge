import unittest
from app.image_measurements import estimate_body_measurements

class ImageMeasurementTests(unittest.TestCase):
    def test_2d_estimates_are_invariant_to_image_width_at_same_pixel_scale(self):
        pixel_coords = {
            "nose":(500,200),"left_shoulder":(400,500),"right_shoulder":(600,500),
            "left_hip":(430,1100),"right_hip":(570,1100),
            "left_knee":(440,1560),"right_knee":(560,1560),
            "left_ankle":(450,1900),"right_ankle":(550,1900),
            "left_elbow":(320,800),"right_elbow":(680,800),
            "left_wrist":(280,1100),"right_wrist":(720,1100),
            "left_heel":(430,1960),"right_heel":(530,1960),
            "left_foot_index":(480,1980),"right_foot_index":(580,1980),
        }
        results=[]
        for width in (1000,2000):
            landmarks=[{"name":name,"x_normalized":x/width,"y_normalized":y/2000,"visibility":.9}
                       for name,(x,y) in pixel_coords.items()]
            results.append(estimate_body_measurements([{"status":"pose_detected","image_width":width,
                "image_height":2000,"landmarks":landmarks}],180))
        self.assertIn("shoulder_width", results[0])
        self.assertIn("shoulder_width", results[1])
        self.assertAlmostEqual(results[0]["shoulder_width"]["value_cm"], 19.48, places=2)
        self.assertAlmostEqual(results[0]["shoulder_width"]["value_cm"],
                               results[1]["shoulder_width"]["value_cm"],places=2)

    def test_model_relative_world_landmarks_are_preferred(self):
        coords = {
            "nose":(0,.70,0),
            "left_shoulder":(-.20,.50,0),"right_shoulder":(.20,.50,0),
            "left_hip":(-.12,.25,0),"right_hip":(.12,.25,0),
            "left_knee":(-.11,-.15,0),"right_knee":(.11,-.15,0),
            "left_ankle":(-.10,-.50,0),"right_ankle":(.10,-.50,0),
            "left_elbow":(-.35,.30,0),"right_elbow":(.35,.30,0),
            "left_wrist":(-.40,.10,0),"right_wrist":(.40,.10,0),
            "left_heel":(-.12,-.50,.10),"right_heel":(.12,-.50,.10),
            "left_foot_index":(-.12,-.50,-.15),"right_foot_index":(.12,-.50,-.15),
        }
        landmarks = [
            {"name":name,"x_normalized":.5,"y_normalized":.5,"world_x_m":x,"world_y_m":y,"world_z_m":z,"visibility":.9}
            for name,(x,y,z) in coords.items()
        ]
        estimates = estimate_body_measurements([{"status":"pose_detected","landmarks":landmarks}],180)
        self.assertIn("shoulder_width",estimates)
        self.assertIn("3D world landmark",estimates["shoulder_width"]["provenance"])

    def test_pose_landmarks_produce_stature_scaled_inferred_dimensions(self):
        coords = {
            "nose":(.50,.10),
            "left_shoulder":(.40,.25),"right_shoulder":(.60,.25),
            "left_hip":(.43,.55),"right_hip":(.57,.55),
            "left_knee":(.44,.78),"right_knee":(.56,.78),
            "left_ankle":(.45,.95),"right_ankle":(.55,.95),
            "left_elbow":(.32,.40),"right_elbow":(.68,.40),
            "left_wrist":(.28,.55),"right_wrist":(.72,.55),
            "left_heel":(.43,.98),"right_heel":(.53,.98),
            "left_foot_index":(.48,.99),"right_foot_index":(.58,.99),
        }
        landmarks = [
            {"name":name,"x_normalized":x,"y_normalized":y,"visibility":.9}
            for name,(x,y) in coords.items()
        ]
        estimates = estimate_body_measurements([{"status":"pose_detected","landmarks":landmarks}],180)
        self.assertIn("shoulder_width",estimates)
        self.assertGreater(estimates["shoulder_width"]["value_cm"],30)
        self.assertLess(estimates["shoulder_width"]["value_cm"],50)
        self.assertIn("visibility_score",estimates["shoulder_width"])

if __name__ == "__main__":
    unittest.main()
