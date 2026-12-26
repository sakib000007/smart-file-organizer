import tempfile
import unittest
from pathlib import Path
from organizer import organize_plan, rename_plan, duplicates, move_exclusive, main


class OrganizerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, name, data=b"sample"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_categories_and_collision(self):
        self.put("a/meeting.WAV")
        self.put("b/meeting.WAV", b"different")
        self.put("report.pdf")
        self.put("Organized/Recordings/meeting.WAV")
        plan = organize_plan(self.root, self.root / "Organized")
        self.assertEqual(len(plan), 3)
        self.assertEqual(len({m.destination for m in plan}), 3)
        self.assertTrue(any(m.destination.name == "meeting (1).WAV" for m in plan))
        for move in plan:
            move_exclusive(move)
        self.assertEqual(len(organize_plan(self.root, self.root / "Organized")), 0)

    def test_preview_does_not_change_files(self):
        source = self.put("note.txt")
        self.assertEqual(main(["organize", str(self.root)]), 0)
        self.assertTrue(source.exists())
        self.assertFalse((self.root / "Organized").exists())

    def test_duplicates_compare_content(self):
        self.put("one.txt", b"abc")
        self.put("two.txt", b"abc")
        self.put("three.txt", b"xyz")
        groups = duplicates(self.root)
        self.assertEqual(len(groups), 1)
        self.assertEqual({p.name for p in groups[0]}, {"one.txt", "two.txt"})

    def test_rename_and_invalid_prefix(self):
        self.put("a.mp4")
        self.put("b.pdf")
        plan = rename_plan(self.root, "Session")
        self.assertEqual([m.destination.name for m in plan], ["Session_001.mp4", "Session_002.pdf"])
        for move in plan:
            move_exclusive(move)
        self.assertTrue((self.root / "Session_001.mp4").exists())
        with self.assertRaises(ValueError):
            rename_plan(self.root, "../bad")

    def test_never_overwrites(self):
        source = self.put("a.txt", b"source")
        plan = organize_plan(self.root, self.root / "Organized")
        target = plan[0].destination
        target.parent.mkdir(parents=True)
        target.write_bytes(b"existing")
        with self.assertRaises(OSError):
            move_exclusive(plan[0])
        self.assertEqual(source.read_bytes(), b"source")
        self.assertEqual(target.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
