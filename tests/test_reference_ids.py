import unittest
from engine.reference_ids import validate, unique_pairs


class ReferenceTest(unittest.TestCase):
    def test_person(self):
        key = "per_" + "a" * 32
        self.assertEqual(validate({"person": [key]}, [{"person": key}], ("person",)), 1)
        for value in ("bad", "pty_" + "a"*32, None, 42):
            with self.assertRaises(ValueError):
                validate({"person": [value]}, [], ("person",))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            unique_pairs([("field", 1), ("field", 2)])
