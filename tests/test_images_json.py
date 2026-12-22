"""images.json for the generic/images output datatype.

generic/images requires an images/ folder and an images.json that lists every image in it:
{"images": [{"filename": "images/<file>", "name": ..., "desc": ...}, ...]}.
Run from the repository root: python3 -m unittest discover -s tests
Needs only the Python standard library (no MNE or PySurfer).
"""

import importlib.util
import json
import os
import pathlib
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("create_images", str(REPO / "create-images.py"))
create_images = importlib.util.module_from_spec(spec)
spec.loader.exec_module(create_images)


class ImagesJsonTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)
        os.mkdir("images")
        # what generateMeasureOverlayImage saves on this branch: endpoints_<hemi>_<roi>_<view>.jpg,
        # where <hemi>_<roi> is the surface file convert_to_surface.sh writes for each ROI
        self.files = sorted(
            "endpoints_%s_%s_%s.jpg" % (h, roi, view)
            for h, roi in [("lh", "track_1_LPI_left"), ("lh", "arcuate_endpoints"), ("rh", "arcuate_endpoints")]
            for view in ["lateral", "medial", "rostral", "caudal", "ventral", "dorsal"]
        )
        for f in self.files:
            pathlib.Path("images", f).write_bytes(b"\xff\xd8\xff")

    def tearDown(self):
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def load(self):
        create_images.write_images_json("images")
        with open("images.json") as f:
            return json.load(f)

    def test_lists_every_image_with_its_path_name_and_desc(self):
        images = self.load()["images"]
        self.assertEqual([i["filename"] for i in images], ["images/" + f for f in self.files])
        for image in images:
            self.assertTrue(os.path.isfile(image["filename"]))
            self.assertTrue(image["name"])
            self.assertIn("desc", image)

    def test_names_and_descriptions_are_readable(self):
        by_name = {i["name"]: i for i in self.load()["images"]}
        image = by_name["endpoints_lh_track_1_LPI_left_lateral"]
        self.assertEqual(image["filename"], "images/endpoints_lh_track_1_LPI_left_lateral.jpg")
        self.assertEqual(image["desc"], "track_1_LPI_left, left hemisphere, lateral view")
        self.assertEqual(by_name["endpoints_rh_arcuate_endpoints_dorsal"]["desc"],
                         "arcuate_endpoints, right hemisphere, dorsal view")

    def test_ignores_files_that_are_not_images(self):
        pathlib.Path("images", "notes.txt").write_text("x")
        self.assertNotIn("images/notes.txt", [i["filename"] for i in self.load()["images"]])

    def test_no_images_gives_an_empty_list(self):
        for f in self.files:
            os.remove(os.path.join("images", f))
        self.assertEqual(self.load(), {"images": []})


if __name__ == "__main__":
    unittest.main()
