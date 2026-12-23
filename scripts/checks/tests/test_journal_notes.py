"""Every way a journal says that something was not verified is seen, and prose is left alone."""

import unittest

from checks.journal_notes import not_verified_items

SEEN = {
    "- Not verified: a phone (OP-4); a Mac.\n": ["a phone (OP-4)", "a Mac."],
    "- Not verified (OP-6): a phone; a Mac\n": ["a phone OP-6", "a Mac OP-6"],
    "- **Not verified:** a phone\n": ["** a phone"],
    "- Verified: the build. Not verified: a phone; a Mac\n": ["a phone", "a Mac"],
    "Verified: the build; not verified: a phone\n": ["a phone"],
    "- Not verified: a phone (OP-4). Not tested: a Mac\n": ["a phone (OP-4).", "a Mac"],
    "  - Not verified: a phone\n": ["a phone"],
    "2. Not tested: a phone\n": ["a phone"],
    "- Not verified on a phone.\n": ["on a phone."],
    '- 27" screen checked. Not verified: a phone\n': ["a phone"],
    "- Verified: a, b, not verified: a phone\n": ["a phone"],
    "- The build is green (not verified: a phone)\n": ["a phone)"],
    "- Not yet verified: a phone\n": ["a phone"],
    "- Untested: a phone\n": ["a phone"],
    "- Verified: b. Unverified: a phone\n": ["a phone"],
    "- [ ] Not verified: a phone\n": ["a phone"],
    "- iPhone: not verified.\n": ["iPhone: not verified."],
    "- a phone (not verified), a Mac works\n": ["a phone (not verified), a Mac works"],
    "- iPhone: not verified. Not verified: a Mac (OP-4)\n": ["iPhone: not verified.", "a Mac (OP-4)"],
    "- The layout (not verified) since no device\n  was here, OP-4.\n- Next\n": ["The layout (not verified) since no device was here, OP-4."],
    "| Device | Result |\n|---|---|\n| iPhone (OP-4) | not verified |\n": ["| iPhone (OP-4) | not verified |"],
    "3) not verified on a phone\n": ["on a phone"],
    "Not verified: a phone\n- Something else\n": ["a phone"],
    "- Not run: the e2e suite\n- Next line\n": ["the e2e suite"],
    "- Not verified:\n  - a phone (OP-4)\n  - a Mac\n- Verified: b\n": ["a phone (OP-4)", "a Mac"],
    "Not verified:\n\n1. a phone\n2. a Mac,\n   the old one\n\nMore text.\n": ["a phone", "a Mac, the old one"],
    "Not verified:\n- a phone\n": ["a phone"],
    "- Not verified: a phone,\n  the old one; a Mac\n": ["a phone, the old one", "a Mac"],
    "## Not verified\n\n- a phone\n- a Mac\n\nAnd a tablet.\n\n## Next\n- go\n": ["a phone", "a Mac", "And a tablet."],
}
PROSE = (
    "| Device | Not verified |\n|---|---|\n",
    "The layout was not verified by e2e because: no stack.\n",
    "Lines that were not run: they are listed below.\n",
    '- One-line "Verified: x. Not verified: y" passes unseen.\n',
    "- The text `Verified: x. Not verified: y` is an example.\n",
    "- Not verified: a phone (OP-4)\n- Something else\n",
)


class NotVerifiedTest(unittest.TestCase):
    def test_every_way_to_write_it_is_seen_item_by_item(self) -> None:
        for text, items in SEEN.items():
            self.assertEqual(not_verified_items(text), items, text)

    def test_prose_an_example_and_the_next_bullet_are_not_items(self) -> None:
        self.assertEqual([not_verified_items(text) for text in PROSE], [[], [], [], [], [], ["a phone (OP-4)"]])


if __name__ == "__main__":
    unittest.main()
