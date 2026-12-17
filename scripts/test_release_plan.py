import unittest

from release_plan import plan_release


class ReleasePlanTests(unittest.TestCase):
    def plan(self, *, head="new", tags=None, releases=None, requested=None,
             previous="old", ancestor=True):
        return plan_release(
            head,
            set(tags if tags is not None else ["v1.22.1-aoksys.4"]),
            set(releases if releases is not None else ["v1.22.1-aoksys.4"]),
            "v1.22.1-aoksys.3",
            requested,
            lambda tag: previous,
            lambda old, new: ancestor,
        )

    def test_next_release_skips_existing_unpublished_tag(self):
        self.assertEqual(self.plan(tags=["v1.22.1-aoksys.4", "v1.22.1-aoksys.6"]),
                         "v1.22.1-aoksys.7")

    def test_no_changes_skip_release(self):
        self.assertIsNone(self.plan(head="same", previous="same"))

    def test_first_release_uses_next_existing_tag(self):
        self.assertEqual(self.plan(tags=["v1.22.1-aoksys.2"], releases=[]),
                         "v1.22.1-aoksys.3")

    def test_rejects_rewritten_history_and_missing_release_tag(self):
        with self.assertRaises(ValueError):
            self.plan(ancestor=False)
        with self.assertRaises(ValueError):
            self.plan(tags=[])

    def test_manual_tag_validation_and_collisions(self):
        self.assertEqual(self.plan(requested="v1.22.1-aoksys.5"), "v1.22.1-aoksys.5")
        for tag in ("v1.22.1-aoksys.4", "v1.22.1-aoksys.0", "not-a-tag"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                self.plan(requested=tag)


if __name__ == "__main__":
    unittest.main()
