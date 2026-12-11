"""Bootstrap contract tests. No claims about the future analysis runtime."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_backlog():
    text = (ROOT / "backlog.yaml").read_text(encoding="utf-8")
    return json.loads("\n".join(line for line in text.splitlines() if not line.startswith("#")))


class BacklogTests(unittest.TestCase):
    def test_unique_ids_and_expected_scope(self):
        tasks = load_backlog()["tasks"]
        ids = [t["id"] for t in tasks]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), {*(f"BSA-{n:03}" for n in range(1, 23)),
                                    *(f"BSA-{n:03}" for n in range(101, 108)), "BSA-201"})
        self.assertEqual(sum(t["priority"] == "P0" for t in tasks), 22)

    def test_acceptance_and_dependency_dag(self):
        tasks = {t["id"]: t for t in load_backlog()["tasks"]}
        visiting, visited = set(), set()

        def walk(task_id):
            self.assertNotIn(task_id, visiting, "Dependency cycle")
            if task_id in visited:
                return
            visiting.add(task_id)
            task = tasks[task_id]
            self.assertTrue(task["acceptance"])
            self.assertTrue(task["requirements"])
            self.assertIn(task["status"], {"todo", "in_progress", "blocked", "done"})
            for dep in task["depends_on"]:
                self.assertIn(dep, tasks)
                walk(dep)
            visiting.remove(task_id)
            visited.add(task_id)

        for task_id in tasks:
            walk(task_id)

    def test_completed_tasks_have_evidence(self):
        for task in load_backlog()["tasks"]:
            if task["status"] == "done":
                self.assertTrue(task["evidence"], task["id"])


if __name__ == "__main__":
    unittest.main()
