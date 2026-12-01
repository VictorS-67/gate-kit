"""The commit-message check holds a repository's rules and the kit's own.

``commit-messages/check.py`` runs as a ``commit-msg`` hook and in CI. A
repository's rules are read from a settings file, as the check reads them;
the messages are then tested alone, with no repository. The tests of the
hook and of a range of commits run the check in a repository made for them,
with the git binary.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

CHECK = Path(__file__).resolve().parent.parent / "commit-messages" / "check.py"
_spec = importlib.util.spec_from_file_location("check", CHECK)
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

# The rules of a repository whose subjects are `type(scope): subject`.
TYPED = """\
[commit-messages]
subject-pattern = '(?:feat|fix|refactor|test|docs|chore|release)(?:\\([^()]+\\))?: \\S.*'
subject-form = "`type(scope): subject` with a type from feat, fix, refactor, test, docs, chore, release"
"""

# The rules of a repository whose subjects are a sentence in lower case.
SENTENCE = """\
[commit-messages]
subject-pattern = '[a-z].*[^.]'
subject-form = "a short sentence in lower case, with no prefix and no period"
"""


def rules_of(settings: str):
    """The rules the check reads from a settings file with this text."""
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "gate-kit.toml"
        path.write_text(settings, encoding="utf-8")
        return check.read_rules(path)


class TheSubjectFollowsTheRepositorysPattern(unittest.TestCase):
    def test_accepts_a_subject_the_pattern_matches(self):
        for settings, subject in (
            (TYPED, "docs(changelog): record that every warning names the user's line"),
            (TYPED, "fix(gallery, tutorials): a scope may name two areas"),
            (TYPED, "release: 0.10.0"),
            (SENTENCE, "fixed the port probe in the demo-kit launchers"),
        ):
            with self.subTest(subject=subject):
                self.assertEqual(check.message_problems(subject, rules_of(settings)), [])

    def test_rejects_a_subject_the_pattern_does_not_match_and_names_the_form(self):
        for settings, subject, form in (
            (TYPED, "Update LICENSE", "not `type(scope): subject` with a type from feat"),
            (TYPED, "feature(bvh): an unknown type", "not `type(scope): subject`"),
            (TYPED, "fix(bvh) a missing colon", "not `type(scope): subject`"),
            (TYPED, "fix(): an empty scope", "not `type(scope): subject`"),
            (TYPED, "fix(bvh):  ", "not `type(scope): subject`"),
            (SENTENCE, "Fixed the port probe", "not a short sentence in lower case"),
            # The whole subject is matched, not its start alone.
            (SENTENCE, "fixed the port probe.", "not a short sentence in lower case"),
        ):
            with self.subTest(subject=subject):
                problems = check.message_problems(subject, rules_of(settings))
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(form, problems[0])


class TheSubjectHasALimitWhereTheRepositorySetsOne(unittest.TestCase):
    LIMITED = TYPED + "subject-max-length = 72\n"

    def test_a_subject_over_the_limit_is_a_problem(self):
        problems = check.message_problems("chore(ci): " + "x" * 62, rules_of(self.LIMITED))
        self.assertEqual(problems, ["the subject is 73 characters, the limit is 72"])

    def test_a_subject_at_the_limit_passes(self):
        self.assertEqual(
            check.message_problems("chore(ci): " + "x" * 61, rules_of(self.LIMITED)), []
        )

    def test_a_long_subject_passes_where_no_limit_is_set(self):
        self.assertEqual(check.message_problems("chore(ci): " + "x" * 200, rules_of(TYPED)), [])


# A one-paragraph body, with no scope in the subject.
UNSCOPED_WITH_BODY = """\
test: hold the warning guard to one spelling of warnings.warn

The guard checked every call to an attribute named warn, so it missed `from warnings import warn` and an alias such as `emit = warnings.warn`, and wrongly checked `logger.warn`. It now allows warnings.warn only as a direct call on the module name.
"""

# A body wrapped at 72 columns.
WRAPPED_BODY = """\
fix(bvhplot): frame(coords=clip) frames only the pose it draws

frame() draws the first row of an (F, N, 3) array, but normalize_input
handed every row to the Scene, so the still's viewport sized its cube
and placed its floor from the whole clip: on the walk, 78 units across
for a pose that spans 26.3.
"""

# A one-word lead-in that closes a body is prose, not a trailer.
CLOSING_LEAD_IN = """\
fix(bvhplot): keep the viewport's camera in the vedo viewer

The viewer now places the viewport's camera exactly, and its reset key returns to it.

Visible: the viewer opens on the motion instead of on the floor plane, 1.7 to 1.9 times closer than in v0.9.0 on the bundled clips.
"""

LISTS_AND_CODE = """\
docs(contributing): give the commands to set up the hooks

Two hooks run on each commit:

- ruff and ruff format, on the staged files;
* the message check.
  A nested line is indented.
+ A third marker.
1. A numbered item.
2. Another.

The command:

    pre-commit install
    pre-commit run --all-files
"""


class EveryMessageFollowsTheKitsOwnRules(unittest.TestCase):
    """The rules no repository sets: they hold under any subject pattern."""

    def test_accepts(self):
        for message in (
            "docs(changelog): record that every warning names the user's line\n",
            "chore(ci): a subject\r\n\r\nA body written with CRLF line endings.\r\n",
            UNSCOPED_WITH_BODY,
            CLOSING_LEAD_IN,
            LISTS_AND_CODE,
        ):
            with self.subTest(message=message):
                self.assertEqual(check.message_problems(message, rules_of(TYPED)), [])

    def test_rejects(self):
        for message, expected in (
            ("fixup! fix(bvh): keep the offsets", ["squashed before review"]),
            ("squash! fix(bvh): keep the offsets", ["squashed before review"]),
            ("amend! fix(bvh): keep the offsets", ["squashed before review"]),
            ("fix(bvh): keep the offsets\nBecause.", ["line 2 is not blank"]),
            (WRAPPED_BODY, ["hard-wrapped (line 4 continues line 3)"]),
            (
                "fix(bvh): keep the offsets\n\n- an item\nwrapped without indent",
                ["hard-wrapped (line 4 continues line 3)"],
            ),
            (
                "fix(bvh): keep the offsets\n\nBecause.\n\nCo-Authored-By: Someone <a@b.c>\n",
                ["`Co-Authored-By:` is a git trailer"],
            ),
            (
                "fix(bvh): keep the offsets\n\nSigned-off-by: Someone <a@b.c>\nChange-Id: I0123",
                ["`Signed-off-by:` is a git trailer", "`Change-Id:` is a git trailer"],
            ),
            (
                "fix(bvh): keep the offsets\n\nCo-Authored-By:Someone <a@b.c>",
                ["`Co-Authored-By:` is a git trailer"],
            ),
            (
                "fix(bvh): keep the offsets\n\nBecause.\n\nCo-Authored-By: Someone <a@b.c>\n  \n\t\n",
                ["`Co-Authored-By:` is a git trailer"],
            ),
            ("", ["the message is empty"]),
            ("\n\n", ["the message is empty"]),
        ):
            with self.subTest(message=message):
                problems = check.message_problems(message, rules_of(TYPED))
                self.assertEqual(len(problems), len(expected), problems)
                for problem, fragment in zip(problems, expected):
                    self.assertIn(fragment, problem)

    def test_a_hard_wrapped_body_is_reported_once(self):
        message = "fix(bvh): keep the offsets\n\none\ntwo\n\nthree\nfour\n"
        self.assertEqual(len(check.message_problems(message, rules_of(TYPED))), 1)

    def test_they_hold_under_another_subject_pattern(self):
        message = "fixed the port probe\n\nthe probe read the port\nbefore the server bound it"
        problems = check.message_problems(message, rules_of(SENTENCE))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("hard-wrapped (line 4 continues line 3)", problems[0])


class InARepository(unittest.TestCase):
    """Runs the check in a repository made for the test.

    The repository holds a settings file with ``SETTINGS``. git reads neither
    the user's nor the system's configuration, so only the settings a test
    passes to ``configure`` apply.
    """

    SETTINGS = TYPED

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        environment = mock.patch.dict(
            os.environ,
            {
                "GIT_CONFIG_GLOBAL": str(self.root / "no-global-config"),
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_AUTHOR_NAME": "A Test",
                "GIT_AUTHOR_EMAIL": "test@example.com",
                "GIT_COMMITTER_NAME": "A Test",
                "GIT_COMMITTER_EMAIL": "test@example.com",
            },
        )
        environment.start()
        self.addCleanup(environment.stop)
        self.git("init", "--quiet", "--initial-branch=main")
        (self.root / ".github").mkdir()
        (self.root / ".github" / "gate-kit.toml").write_text(self.SETTINGS, encoding="utf-8")
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def git(self, *arguments: str) -> str:
        result = subprocess.run(
            ["git", *arguments], cwd=self.root, capture_output=True, text=True, check=True
        )
        return result.stdout.strip()

    def configure(self, **settings: str) -> None:
        os.environ["GIT_CONFIG_COUNT"] = str(len(settings))
        for index, (key, value) in enumerate(settings.items()):
            os.environ[f"GIT_CONFIG_KEY_{index}"] = key.replace("_", ".")
            os.environ[f"GIT_CONFIG_VALUE_{index}"] = value

    def message_file(self, text: str) -> str:
        path = self.root / "COMMIT_EDITMSG"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def run_check(self, *arguments: str) -> tuple[int, str, str]:
        """The check's exit status, and what it printed to stdout and to stderr."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = check.main(list(arguments))
        return status, out.getvalue(), err.getvalue()


class TheHookReadsTheMessageFile(InARepository):
    def test_the_file_is_read_as_git_commits_it(self):
        message_file = self.message_file(
            "fix(bvh): keep the offsets\n"
            "\n"
            "# Please enter the commit message for your changes. Lines starting\n"
            "# with '#' will be ignored, and an empty message aborts the commit.\n"
            "# ------------------------ >8 ------------------------\n"
            "diff --git a/pybvh/bvh.py b/pybvh/bvh.py\n"
            "+a line of the diff that would read as a wrapped body\n"
        )
        self.assertEqual(self.run_check(message_file), (0, "", ""))

    def test_comments_of_the_configured_comment_char_are_dropped(self):
        self.configure(core_commentChar=";")
        message_file = self.message_file(
            "fix(bvh): keep the offsets\n"
            "\n"
            "Because.\n"
            "; Please enter the commit message for your changes.\n"
            "; ------------------------ >8 ------------------------\n"
            "+a line of the diff\n"
        )
        self.assertEqual(self.run_check(message_file), (0, "", ""))

    def test_comment_lines_that_git_commits_are_kept(self):
        for cleanup in ("verbatim", "whitespace", "scissors"):
            with self.subTest(cleanup=cleanup):
                self.configure(commit_cleanup=cleanup)
                message_file = self.message_file(
                    "fix(bvh): keep the offsets\n\nBecause.\n# a line this mode commits\n"
                )
                status, out, _ = self.run_check(message_file)
                self.assertEqual(status, 1)
                self.assertIn("hard-wrapped (line 4 continues line 3)", out)

    def test_each_problem_is_reported_and_the_commit_is_refused(self):
        # Two problems: a subject that is not of the form, and a wrapped body.
        message_file = self.message_file("Update the offsets\n\na body wrapped\nover two lines\n")
        status, out, _ = self.run_check(message_file)
        self.assertEqual(status, 1)
        self.assertTrue(out.startswith("Update the offsets\n"), out)
        self.assertIn("the subject is not `type(scope): subject`", out)
        self.assertIn("hard-wrapped (line 4 continues line 3)", out)
        self.assertIn(f"git commit -e -F {message_file}", out)

    def test_the_rules_are_those_of_the_repository_it_runs_in(self):
        (self.root / ".github" / "gate-kit.toml").write_text(SENTENCE, encoding="utf-8")
        (self.root / "src").mkdir()
        os.chdir(self.root / "src")
        self.assertEqual(self.run_check(self.message_file("fixed the port probe\n"))[0], 0)
        status, out, _ = self.run_check(self.message_file("Fixed the port probe\n"))
        self.assertEqual(status, 1)
        self.assertIn("not a short sentence in lower case", out)

    def test_the_message_of_a_merge_in_progress_passes(self):
        self.git("commit", "--quiet", "--allow-empty", "-m", "chore: a first commit")
        (self.root / ".git" / "MERGE_HEAD").write_text(
            self.git("rev-parse", "HEAD") + "\n", encoding="utf-8"
        )
        message_file = self.message_file("Merge branch 'side' into main\n")
        self.assertEqual(self.run_check(message_file), (0, "", ""))


class CIReadsARangeOfCommits(InARepository):
    def commit(self, message: str) -> None:
        self.git("commit", "--quiet", "--allow-empty", "-m", message)

    def commit_the_base(self, message: str = "chore: a first commit") -> str:
        self.commit(message)
        return self.git("rev-parse", "HEAD")

    def test_a_range_whose_commits_follow_the_rules_passes(self):
        base = self.commit_the_base()
        self.commit("fix(bvh): keep the offsets\n\nBecause.")
        self.assertEqual(self.run_check("--range", f"{base}..HEAD"), (0, "", ""))

    def test_each_failing_commit_is_reported_under_its_hash_and_subject(self):
        base = self.commit_the_base()
        self.commit("fix(bvh): keep the offsets")
        self.commit("Update the offsets")
        failing = self.git("rev-parse", "--short", "HEAD")
        status, out, _ = self.run_check("--range", f"{base}..HEAD")
        self.assertEqual(status, 1)
        self.assertTrue(
            out.startswith(
                f"{failing} Update the offsets\n    the subject is not `type(scope): subject`"
            ),
            out,
        )
        self.assertIn("1 of 2 commits", out)

    def test_a_commit_before_the_range_is_not_read(self):
        base = self.commit_the_base("Update LICENSE")
        self.commit("fix(bvh): keep the offsets")
        self.assertEqual(self.run_check("--range", f"{base}..HEAD"), (0, "", ""))

    def test_a_merge_commit_is_skipped(self):
        base = self.commit_the_base()
        self.git("checkout", "--quiet", "-b", "side")
        self.commit("fix(bvh): a commit on the side branch")
        self.git("checkout", "--quiet", "main")
        self.commit("fix(bvh): a commit on main")
        self.git("merge", "--quiet", "--no-ff", "-m", "Merge branch 'side'", "side")
        self.assertEqual(self.run_check("--range", f"{base}..HEAD"), (0, "", ""))

    def test_a_range_that_git_cannot_read_is_not_a_pass(self):
        self.commit_the_base()
        status, out, err = self.run_check("--range", "origin/no-such-branch..HEAD")
        self.assertEqual((status, out), (2, ""))
        self.assertIn("git log origin/no-such-branch..HEAD failed", err)


class SettingsThatCannotGiveTheRules(InARepository):
    """Nothing is checked, and the status is 2: neither a pass nor a broken rule."""

    def assert_not_checked(self, settings: str, said: str) -> None:
        (self.root / ".github" / "gate-kit.toml").write_text(settings, encoding="utf-8")
        status, out, err = self.run_check(self.message_file("fix(bvh): keep the offsets\n"))
        self.assertEqual((status, out), (2, ""), err)
        self.assertIn(said, err)

    def test_no_settings_file(self):
        (self.root / ".github" / "gate-kit.toml").unlink()
        for arguments in (
            (self.message_file("fix(bvh): keep the offsets\n"),),
            ("--range", "HEAD"),
        ):
            with self.subTest(arguments=arguments):
                status, out, err = self.run_check(*arguments)
                self.assertEqual((status, out), (2, ""), err)
                self.assertIn("gate-kit.toml does not exist", err)

    def test_a_file_that_is_not_toml(self):
        self.assert_not_checked("[commit-messages\n", "is not valid TOML")

    def test_no_table_for_this_check(self):
        self.assert_not_checked("[pull-request]\nlabels = []\n", "has no [commit-messages] table")

    def test_a_key_the_check_does_not_know(self):
        # A misspelt key would otherwise leave its rule off, in silence.
        self.assert_not_checked(TYPED + "subject-max-lenght = 72\n", "subject-max-lenght")

    def test_a_missing_pattern_or_form(self):
        pattern, form = TYPED.splitlines()[1:]
        self.assert_not_checked(f"[commit-messages]\n{pattern}\n", "subject-form")
        self.assert_not_checked(f"[commit-messages]\n{form}\n", "subject-pattern")

    def test_a_pattern_that_is_not_a_regular_expression(self):
        self.assert_not_checked(
            "[commit-messages]\nsubject-pattern = '(feat'\nsubject-form = \"a form\"\n",
            "subject-pattern is not a regular expression",
        )

    def test_a_limit_that_is_not_a_whole_number_of_characters(self):
        for limit in ('"72"', "0", "-5", "true", "72.5"):
            with self.subTest(limit=limit):
                self.assert_not_checked(
                    TYPED + f"subject-max-length = {limit}\n", "subject-max-length"
                )


class APythonWithoutTheStandardTomlReader(unittest.TestCase):
    def test_the_settings_are_read_with_tomli(self):
        # Python 3.10 and older have no tomllib. tomli is the same reader, as a package: here
        # the reader this Python has stands in for it.
        reader = check.tomllib
        with mock.patch.dict(sys.modules, {"tomllib": None, "tomli": reader}):
            spec = importlib.util.spec_from_file_location("check_without_tomllib", CHECK)
            older = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(older)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "gate-kit.toml"
            path.write_text(SENTENCE, encoding="utf-8")
            rules = older.read_rules(path)
        self.assertEqual(older.message_problems("fixed the port probe", rules), [])
        self.assertEqual(len(older.message_problems("Fixed the port probe", rules)), 1)


if __name__ == "__main__":
    unittest.main()
