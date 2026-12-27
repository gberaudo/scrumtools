"""Exercise the sprint command with paginated Jira responses."""

import unittest
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

from jisprint import get_single_sprint


class IssuePage(list):
    def __init__(self, keys, total):
        super().__init__(SimpleNamespace(key=key) for key in keys)
        self.total = total


class TestSprintPrefixes(unittest.TestCase):
    def sprint_output(self, pages):
        total = sum(map(len, pages))
        output = StringIO()
        with patch.object(get_single_sprint, "get_jiraobj") as get_jira, patch.object(
            get_single_sprint, "create_summary"
        ) as summary, patch("sys.argv", ["get-single-sprint", "--sprint", "1", "--project", "all"]):
            jira = get_jira.return_value
            jira.search_issues.side_effect = [IssuePage(keys, total) for keys in pages]
            jira.sprint.return_value = SimpleNamespace(
                name="Example", startDate="2024-01-01", endDate="2024-01-10", raw={}
            )
            with redirect_stdout(output):
                get_single_sprint.main()
            self.assertEqual(len(summary.call_args.args[1]), total)
        return output.getvalue()

    def test_warn_once_across_pages(self):
        output = self.sprint_output([["TWO-1", "TWO-2"], ["ONE-1", "THREE-2"]])
        self.assertEqual(output.count("Warning:"), 1)
        self.assertIn("*ONE*, *THREE*, *TWO*", output)

    def test_single_project(self):
        self.assertNotIn("Warning:", self.sprint_output([["ONE-1", "ONE-2"]]))

    def test_empty_sprint(self):
        self.assertNotIn("Warning:", self.sprint_output([[]]))
