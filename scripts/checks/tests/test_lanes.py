"""The side-by-side runner of check.py: nothing is lost, the order stays, one lane never runs two steps at once."""

from __future__ import annotations

import contextlib
import io
import threading
import unittest

from checks.lanes import lane_of, run_lanes


LANES = {"web": ["web"], "server": ["server", "contract"]}


def run(steps, jobs=3):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        failed = run_lanes(steps, jobs, LANES)
    return failed, [line for line in out.getvalue().splitlines() if line.startswith(("PASS", "FAIL"))]


class LanesTest(unittest.TestCase):
    def test_results_print_in_the_order_of_the_list_even_when_a_later_step_ends_first(self):
        later_done = threading.Event()

        def first() -> list[str]:
            self.assertTrue(later_done.wait(10), "the web lane never ran beside the server lane")
            return []

        def second() -> list[str]:
            later_done.set()
            return []

        failed, lines = run([("server slow", first), ("web fast", second)])
        self.assertEqual((failed, lines), (0, ["PASS  server slow", "PASS  web fast"]))

    def test_a_failing_step_is_counted_and_the_steps_after_it_still_run(self):
        failed, lines = run([("server a", lambda: ["broken"]), ("server b", lambda: []), ("web c", lambda: ["x", "y"])])
        self.assertEqual((failed, lines), (2, ["FAIL  server a", "PASS  server b", "FAIL  web c"]))

    def test_a_step_that_raises_is_a_failure_and_does_not_stop_its_lane(self):
        for error in (RuntimeError("no such tool"), SystemExit(2)):
            def broken(error=error) -> list[str]:
                raise error

            for jobs in (1, 3):
                failed, lines = run([("web a", broken), ("web b", lambda: [])], jobs)
                self.assertEqual((failed, lines), (1, ["FAIL  web a", "PASS  web b"]))

    def test_two_steps_of_one_lane_never_run_at_the_same_time(self):
        running, most, lock = 0, 0, threading.Lock()

        def step() -> list[str]:
            nonlocal running, most
            with lock:
                running += 1
                most = max(most, running)
            threading.Event().wait(0.02)
            with lock:
                running -= 1
            return []

        run([(f"server {n}", step) for n in range(4)])
        self.assertEqual(most, 1)
        most = 0
        run([(label, step) for label in ("server a", "web b", "path rules", "web c")], jobs=1)
        self.assertEqual(most, 1)

    def test_lanes_follow_the_first_words_named_in_the_config(self):
        self.assertEqual([lane_of(x, LANES) for x in ("web unit tests", "server unit tests", "contract snapshots",
                                               "hook tests", "plugin unit tests")],
                         ["web", "server", "server", "other", "other"])


if __name__ == "__main__":
    unittest.main()
