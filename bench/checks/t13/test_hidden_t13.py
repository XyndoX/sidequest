import unittest

import drift


class HiddenT13(unittest.TestCase):
    def test_removed_listed_after_new_and_changed(self):
        live = {"modules/a": "h1", "modules/b": "h2new", "helpers/c.md": "h3"}
        lock = {"modules/a": "h1", "modules/b": "h2", "modules/gone": "x", "helpers/old.md": "y"}
        self.assertEqual(drift.classify(live, lock), [
            ("NEW    ", "helpers/c.md"),
            ("CHANGED", "modules/b"),
            ("REMOVED", "helpers/old.md"),
            ("REMOVED", "modules/gone"),
        ])

    def test_state_labels_have_equal_width(self):
        out = drift.classify({"a/x": "1"}, {"b/y": "2"})
        self.assertEqual({len(s) for s, _ in out}, {7})

    def test_no_removed_when_lock_subset_of_live(self):
        self.assertEqual(drift.classify({"a/x": "1"}, {"a/x": "1"}), [])

    def test_empty_live_everything_removed(self):
        self.assertEqual(drift.classify({}, {"a/x": "1"}), [("REMOVED", "a/x")])

    def test_mark_all_drops_removed_entries(self):
        live = {"modules/a": "h1"}
        lock = {"modules/a": "old", "modules/gone": "x"}
        self.assertEqual(drift.mark(lock, live, ["all"]), {"modules/a": "h1"})

    def test_mark_by_name_keeps_unrelated_entries(self):
        live = {"modules/a": "h1", "modules/b": "h2"}
        lock = {"modules/a": "old", "modules/gone": "x"}
        self.assertEqual(drift.mark(lock, live, ["a"]), {"modules/a": "h1", "modules/gone": "x"})

    def test_mark_does_not_mutate_input(self):
        lock = {"modules/gone": "x"}
        drift.mark(lock, {}, ["all"])
        self.assertEqual(lock, {"modules/gone": "x"})
