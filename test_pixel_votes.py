"""🖼️ The class gallery and ⭐ votes: kind by design, no counts ever leave the server."""
import unittest

import server
import test_pixel
from test_pixel import drawing


class Votes(unittest.TestCase):
    H = test_pixel.StudioOverHttp
    setUp, tearDown, post, get = H.setUp, H.tearDown, H.post, H.get

    def kid(self, name):
        me = self.post("/join", {"name": name})["id"]
        self.post("/pixel/save", {"id": me, "drawing": drawing(frames=["01" * 128])})      # a blank page isn't a pal yet
        return me

    def vote(self, me, work, on=True):
        return self.post("/pixel/vote", {"id": me, "work": work, "on": on})

    def test_gallery_has_every_pal_and_no_counts(self):
        self.addCleanup(server.pixel_class.pop, "votes", None)
        ana, ben = self.kid("Ana"), self.kid("Ben")
        out = self.get(f"/pixel/gallery?id={ana}")
        self.assertEqual(out["left"], server.VOTE_STARS)
        by = {w["by"]: w for w in out["works"]}
        self.assertTrue(by["Ana"]["mine"])
        self.assertFalse(by["Ben"]["mine"])
        for w in self.get("/pixel/gallery")["works"]:      # the projector
            self.assertNotIn("owner", w)
            self.assertNotIn("mine", w)
            self.assertFalse(any(k in w for k in ("count", "votes", "stars")))

    def test_stars_for_friends_only_and_a_few_each(self):
        self.addCleanup(server.pixel_class.pop, "votes", None)
        kids = [self.kid(n) for n in ("Ana", "Ben", "Cy", "Dee", "Eli")]
        ana = kids[0]
        works = {w["by"]: w["id"] for w in self.get(f"/pixel/gallery?id={ana}")["works"]}
        self.assertIn("error", self.vote(ana, works["Ana"]))                  # not your own
        for n, name in enumerate(("Ben", "Cy", "Dee")):
            self.assertEqual(self.vote(ana, works[name])["left"], server.VOTE_STARS - n - 1)
        self.assertIn("error", self.vote(ana, works["Eli"]))                  # all given
        self.assertEqual(self.vote(ana, works["Ben"], on=False)["left"], 1)   # take one back
        self.assertTrue(self.vote(ana, works["Eli"])["ok"])                   # and move it
        self.assertIn("error", self.vote(ana, "pal:nobody"))

    def test_favourites_need_a_few_stars(self):
        self.addCleanup(server.pixel_class.pop, "votes", None)
        ana, ben, cy = self.kid("Ana"), self.kid("Ben"), self.kid("Cy")
        works = {w["by"]: w["id"] for w in self.get(f"/pixel/gallery?id={ana}")["works"]}
        favs = lambda: {w["by"] for w in self.get("/pixel/gallery")["works"] if w["fav"]}
        self.vote(ana, works["Cy"])
        self.assertEqual(favs(), set())                    # one star isn't a favourite yet
        self.vote(ben, works["Cy"])
        self.assertEqual(favs(), {"Cy"})
        mine = {w["by"]: w for w in self.get(f"/pixel/gallery?id={ana}")["works"]}
        self.assertTrue(mine["Cy"]["starred"])
        self.assertFalse(mine["Ben"]["starred"])


if __name__ == "__main__":
    unittest.main()
