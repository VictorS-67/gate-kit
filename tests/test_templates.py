"""The kit's own contributing guide is made from the kit's templates.

A template is a file under ``templates/`` that a repository copies once and
then owns. The places a repository fills are written ``{{name}}``. The kit's
guide holds the same section, with the kit's own values in those places, so
a change to one that misses the other fails here.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "review-before-ready.md"
PLACE = re.compile(r"\{\{([a-z-]+)\}\}")


def section(text: str, heading: str) -> str:
    """The section of a markdown text from its heading up to the next heading of the same level."""
    lines = text.splitlines()
    start = lines.index(heading)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[start:end]).strip() + "\n"


def template_body() -> str:
    """The template without the comment that tells a repository how to use it."""
    text = TEMPLATE.read_text(encoding="utf-8")
    comment, _, body = text.partition("-->\n")
    assert comment.startswith("<!--"), "the template opens with its comment"
    return body.strip() + "\n"


class TheReviewTemplate(unittest.TestCase):
    def test_filled_with_the_kits_values_it_is_the_section_of_the_kits_own_guide(self):
        guide = section((ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8"), "## The review before ready")
        # The kit's own list of what its reviewer checks: the list items of the section.
        checks = "\n".join(line for line in guide.splitlines() if line.startswith("- "))
        self.assertTrue(checks, "the kit's guide lists what its reviewer checks")
        filled = template_body().replace("{{default-branch}}", "main").replace("{{what-the-reviewer-checks}}", checks)
        self.assertEqual(filled, guide)

    def test_it_holds_the_kits_default_branch_nowhere_outside_a_place(self):
        # The test above fills `main` in, so a `main` written into the template would pass it
        # and reach every copy, whatever branch the copy fills in.
        self.assertIsNone(re.search(r"\bmain\b", template_body()))

    def test_the_readme_names_the_template_and_each_place_a_repository_fills(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("`templates/review-before-ready.md`", readme)
        places = set(PLACE.findall(template_body()))
        self.assertEqual(places, {"default-branch", "what-the-reviewer-checks"})
        for place in places:
            self.assertIn("`{{" + place + "}}`", readme)

    def test_the_comment_says_where_the_template_comes_from_and_is_not_part_of_the_copy(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        first = text.splitlines()[0]
        self.assertTrue(first.startswith("<!--") and first.endswith("-->"), first)
        self.assertIn("gate-kit", first)
        self.assertNotIn("{{", first)


if __name__ == "__main__":
    unittest.main()
