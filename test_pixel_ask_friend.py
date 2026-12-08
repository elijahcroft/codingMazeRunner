"""🙋 Ask a friend: a stuck student asks, Pixel Pals picks a classmate who finished it, and a win thanks them."""
import time
import unittest
from unittest.mock import patch

import pixel
import server

KEY = pixel.LEVEL_ORDER[3]


class AskFriend(unittest.TestCase):
    def setUp(self):
        for name, value in (("players", {}), ("pixel_online", {}), ("pixel_class", {})):
            saved = getattr(server, name)
            self.addCleanup(setattr, server, name, saved)
            setattr(server, name, value)
        for name in ("pixel_save_soon", "save_state", "pixel_feed_add"):
            p = patch.object(server, name)
            p.start()
            self.addCleanup(p.stop)
        opened = patch.object(server, "pixel_is_open", lambda entry, key: True)
        opened.start()
        self.addCleanup(opened.stop)

    def kid(self, name, done=False, online=True):
        p = {"id": "id-" + name, "name": name}
        server.players[p["id"]] = p
        entry = server.pixel_entry(p)
        entry["solved"] = {k: [True, False, False] for k in pixel.LEVEL_ORDER[:3]}
        if done:
            entry["solved"][KEY] = [True, False, False]
        if online:
            server.pixel_online[p["id"]] = {"seen": time.time()}
        return p

    def go(self, p, code):
        return server.pixel_post("/pixel/run", {"id": p["id"], "level": KEY, "code": code})

    def ask(self, p, **data):
        return server.pixel_post("/pixel/ask", dict(id=p["id"], **data))

    def test_ask_yes_then_a_win_pays_the_helper(self):
        mia, ben = self.kid("Mia"), self.kid("Ben", done=True)
        self.kid("Cy", done=True, online=False)            # not here: never picked
        self.kid("Dan")                                    # hasn't done it
        self.assertFalse(self.go(mia, "jump()")["can_ask"])          # one miss isn't stuck yet
        self.assertTrue(self.go(mia, "jump()")["can_ask"])
        self.assertEqual(self.ask(mia, action="ask", key=KEY), {"ok": True})
        self.assertIn("error", self.ask(mia, action="ask", key=KEY))  # one ask at a time
        news = server.friend_ask_news(ben)["ask"]
        self.assertEqual((news["name"], news["mission"]), ("Mia", pixel.LEVEL_BY_KEY[KEY]["name"]))
        self.assertEqual(self.ask(ben, action="yes", aid=news["aid"]), {"ok": True})
        self.assertIn("Ben is coming", server.friend_ask_news(mia)["ask_news"])
        self.assertEqual(server.friend_ask_news(mia), {})                # told once
        coins = server.pixel_entry(ben)["coins"]
        out = self.go(mia, pixel.LEVEL_BY_KEY[KEY]["reference"])
        self.assertEqual(out["rewards"]["helped_by"], "Ben")
        self.assertEqual(server.pixel_entry(ben)["coins"], coins + pixel.ASK_COINS)
        self.assertEqual(server.pixel_class["helps"][-1]["helper"], "Ben")
        # 🙏 then one thank-you, from the list
        self.assertTrue(out["state"]["hang"]["kind_words"])
        self.assertIn("error", server.pixel_post("/pixel/thanks", {"id": mia["id"], "word": "you rock!!"}))
        word = next(iter(pixel.KIND_WORDS))
        self.assertEqual(server.pixel_post("/pixel/thanks", {"id": mia["id"], "word": word}), {"ok": True, "to": "Ben"})
        self.assertIn("error", server.pixel_post("/pixel/thanks", {"id": mia["id"], "word": word}))       # once
        self.assertEqual(server.pixel_entry(ben)["thanks"], [{"from": "Mia", "word": pixel.KIND_WORDS[word], "mission": pixel.LEVEL_BY_KEY[KEY]["name"]}])

    def test_not_now_passes_it_on_then_tells_the_asker(self):
        mia, ben, cy = self.kid("Mia"), self.kid("Ben", done=True), self.kid("Cy", done=True)
        server.pixel_entry(mia)["misses"][KEY] = 2
        self.ask(mia, action="ask", key=KEY)
        first = ben if "ask" in server.friend_ask_news(ben) else cy
        other = cy if first is ben else ben
        self.ask(first, action="no", aid=server.friend_ask_news(first)["ask"]["aid"])
        self.assertNotIn("ask", server.friend_ask_news(first))
        self.ask(other, action="no", aid=server.friend_ask_news(other)["ask"]["aid"])
        self.assertIn("Nobody can come", server.friend_ask_news(mia)["ask_news"])
        self.assertTrue(server.friend_can_ask(mia, KEY))             # and they can ask again

    def test_a_win_on_your_own_ends_the_ask(self):
        mia, ben = self.kid("Mia"), self.kid("Ben", done=True)
        server.pixel_entry(mia)["misses"][KEY] = 2
        self.ask(mia, action="ask", key=KEY)
        self.assertNotIn("helped_by", self.go(mia, pixel.LEVEL_BY_KEY[KEY]["reference"])["rewards"])
        self.assertEqual(server.friend_ask_news(ben), {})

    def test_the_teacher_can_turn_it_off(self):
        mia = self.kid("Mia")
        self.kid("Ben", done=True)
        server.pixel_entry(mia)["misses"][KEY] = 2
        self.assertTrue(server.friend_can_ask(mia, KEY))
        server.pixel_class["asks_off"] = True
        self.assertFalse(server.friend_can_ask(mia, KEY))
        self.assertIn("error", self.ask(mia, action="ask", key=KEY))


if __name__ == "__main__":
    unittest.main()
