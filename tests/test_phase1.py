"""Phase 1 tests. All temporary files stay inside the project folder."""

import importlib
import json
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock


PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEMP_ROOT = PROJECT_ROOT / ".test-tmp"
sys.path.insert(0, str(PROJECT_ROOT))


class ProjectTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEMP_ROOT.mkdir(exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_ROOT, ignore_errors=True)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=TEMP_ROOT)
        self.allowed = Path(self.temp.name) / "allowed"
        self.allowed.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def file_tools(self):
        from becky.tools import files

        self.allowed_patch = mock.patch.object(files, "ALLOWED_FOLDERS", [self.allowed])
        self.allowed_patch.start()
        self.addCleanup(self.allowed_patch.stop)
        return files


class TestPathAllowList(ProjectTestCase):
    def test_paths_inside_fixture_are_allowed(self):
        files = self.file_tools()
        sample = self.allowed / "note.txt"
        sample.write_text("local test data", encoding="utf-8")
        self.assertTrue(files._is_path_allowed(sample))
        self.assertEqual(files._safe_path(str(sample)), sample.resolve())

    def test_relative_project_path_resolves_from_working_directory(self):
        from becky.tools import files

        with mock.patch.object(files, "ALLOWED_FOLDERS", [PROJECT_ROOT]):
            self.assertEqual(files._safe_path("README.md"), PROJECT_ROOT / "README.md")

    def test_parent_traversal_is_denied(self):
        files = self.file_tools()
        outside_fixture = PROJECT_ROOT / "README.md"
        traversal = self.allowed / ".." / ".." / "README.md"
        self.assertEqual(files._safe_path(str(traversal)), None)
        self.assertFalse(files._is_path_allowed(outside_fixture))

    def test_symlink_escape_is_denied(self):
        files = self.file_tools()
        link = self.allowed / "outside.txt"
        link.symlink_to(PROJECT_ROOT / "README.md")
        self.assertIsNone(files._safe_path(str(link)))
        self.assertIn("Access denied", files.read_file(str(link)))

    def test_list_and_search_do_not_inspect_symlink_targets(self):
        files = self.file_tools()
        link = self.allowed / "outside.txt"
        link.symlink_to(PROJECT_ROOT / "README.md")
        self.assertIn("target not inspected", files.list_directory(str(self.allowed)))
        self.assertNotIn("outside.txt", files.search_files("*.txt", str(self.allowed)))

    def test_nonexistent_path_is_denied(self):
        files = self.file_tools()
        self.assertIsNone(files._safe_path(str(self.allowed / "missing.txt")))

    def test_read_content_is_marked_as_data(self):
        files = self.file_tools()
        sample = self.allowed / "note.txt"
        sample.write_text("Hello from Becky", encoding="utf-8")
        result = files.read_file(str(sample))
        self.assertIn("<data>", result)
        self.assertIn("</data>", result)
        self.assertIn("Hello from Becky", result)

    def test_read_limit_is_measured_in_bytes(self):
        files = self.file_tools()
        sample = self.allowed / "large.txt"
        sample.write_text("abcdefghij", encoding="utf-8")
        with mock.patch.object(files, "MAX_FILE_READ_BYTES", 5):
            result = files.read_file(str(sample))
        self.assertIn("TRUNCATED", result)
        self.assertIn("abcde", result)
        self.assertNotIn("fghij", result)


class TestApprovalGate(ProjectTestCase):
    def test_yes_approves(self):
        from becky import approvals

        with mock.patch("builtins.input", return_value="yes"), mock.patch.object(approvals, "log_event"):
            self.assertTrue(approvals.request_approval("test action"))

    def test_default_and_eof_deny(self):
        from becky import approvals

        with mock.patch("builtins.input", return_value=""), mock.patch.object(approvals, "log_event"):
            self.assertFalse(approvals.request_approval("test action"))
        with mock.patch("builtins.input", side_effect=EOFError), mock.patch.object(approvals, "log_event"):
            self.assertFalse(approvals.request_approval("test action"))


class TestModelRouter(ProjectTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        sys.modules.setdefault("ollama", types.ModuleType("ollama"))
        cls.agent = importlib.import_module("becky.agent")

    def test_short_file_request_uses_fast_model(self):
        with mock.patch.object(self.agent, "log_event"):
            model = self.agent._choose_model("find my PDFs")
        from becky.config import MODEL_FAST

        self.assertEqual(model, MODEL_FAST)

    def test_complex_request_uses_smart_model(self):
        message = (
            "Analyze the project structure, compare it with best practices, "
            "and suggest maintainability and testing improvements."
        )
        with mock.patch.object(self.agent, "log_event"):
            model = self.agent._choose_model(message)
        from becky.config import MODEL_SMART

        self.assertEqual(model, MODEL_SMART)

    def test_tool_round_trip_includes_tool_name_and_result(self):
        tool_call = types.SimpleNamespace(
            function=types.SimpleNamespace(
                name="read_file",
                arguments={"path": "/fixture/note.txt"},
            )
        )
        first = types.SimpleNamespace(
            role="assistant", content="", tool_calls=[tool_call]
        )
        second = types.SimpleNamespace(
            role="assistant", content="I found the note.", tool_calls=None
        )
        with (
            mock.patch.object(self.agent, "log_event"),
            mock.patch.object(self.agent.ollama, "chat", side_effect=[
                types.SimpleNamespace(message=first),
                types.SimpleNamespace(message=second),
            ], create=True) as chat,
            mock.patch.dict(self.agent.TOOL_HANDLERS, {"read_file": lambda _args: "<data>hello</data>"}),
        ):
            reply = self.agent.BeckyAgent().chat("read my note")

        self.assertEqual(reply, "I found the note.")
        sent_messages = chat.call_args_list[1].kwargs["messages"]
        tool_result = sent_messages[-2]
        self.assertEqual(tool_result["role"], "tool")
        self.assertEqual(tool_result["tool_name"], "read_file")
        self.assertEqual(tool_result["content"], "<data>hello</data>")


class TestAuditLog(ProjectTestCase):
    def test_log_writes_jsonl_record_to_fixture(self):
        from becky import audit_log

        log_path = self.allowed / "audit.jsonl"
        with mock.patch.object(audit_log, "AUDIT_LOG_FILE", log_path):
            audit_log.log_event("test_event", {"key": "value"})

        entry = json.loads(log_path.read_text(encoding="utf-8"))
        self.assertEqual(entry["event"], "test_event")
        self.assertEqual(entry["details"]["key"], "value")
        self.assertIn("timestamp", entry)


if __name__ == "__main__":
    unittest.main(verbosity=2)
