"""Check the `make coverage` lane through a real, disposable Cargo crate.

Coverage must skip the compile-time UI targets and refuse the plain
`cargo test` fallback, because the instrumented build needs LLVM. The crate and its compile bound come from `lanes.py`, the
fixture this module shares with `test_lanes.py`.
"""

from lanes import COMPILE_TIMEOUT, LaneFixture
from support import CommandOptions


class CoverageLaneTests(LaneFixture):
    """Check coverage target selection and the instrumentation it must refuse."""

    def test_coverage_exclusion_preserves_targets_and_refuses_conflicts(self):
        """Check UI-target exclusion is idempotent and refuses conflicting filters."""
        self.probe("ordinary")
        self.probe("compile_probe")
        self.run_command("bash", "scripts/exclude-ui-targets.sh")
        config = self.repo / ".config/nextest.toml"
        first = config.read_bytes()
        self.run_command("bash", "scripts/exclude-ui-targets.sh")
        self.assertEqual(config.read_bytes(), first, "Exclusion must be idempotent")
        self.run_command(
            "cargo", "nextest", "run", options=CommandOptions(timeout=COMPILE_TIMEOUT)
        )
        self.assertTrue(
            (self.repo / "ordinary.ran").exists(),
            "Coverage selection must retain ordinary tests",
        )
        self.assertFalse(
            (self.repo / "compile_probe.ran").exists(),
            "The shared coverage route must not execute UI tests",
        )
        self.make(
            "test-ui",
            "CHECK_BUILD_TOOLS=true",
            command=CommandOptions(timeout=COMPILE_TIMEOUT),
        )
        self.assertTrue(
            (self.repo / "compile_probe.ran").exists(),
            "The UI profile must override coverage's default filter",
        )
        self.assertTrue(
            (self.repo / "tests/compile_probe.rs").exists(),
            "Exclusion must never remove target sources",
        )
        config.write_text(
            config.read_text().replace("not binary(compile_*)", "test(ordinary)")
        )
        conflicting = config.read_bytes()
        self.run_command(
            "bash",
            "scripts/exclude-ui-targets.sh",
            options=CommandOptions(expected="failure"),
        )
        self.assertEqual(
            config.read_bytes(),
            conflicting,
            "A conflicting filter must be preserved for diagnosis",
        )

    def test_coverage_requires_nextest_to_exclude_compile_targets(self):
        """Refuse coverage that falls back to cargo test, writing no report."""
        result = self.make(
            "coverage",
            "CHECK_COVERAGE_TOOLS=true",
            "TEST_CMD=test",
            command=CommandOptions(expected="failure"),
        )
        self.assertIn(
            "coverage requires cargo-nextest",
            result.stdout,
            "Coverage must refuse a fallback that would instrument UI targets",
        )
        self.assertFalse(
            (self.repo / "lcov.info").exists(),
            "Refused coverage must not write a report",
        )
