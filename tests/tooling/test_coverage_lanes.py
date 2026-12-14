"""Check the `make coverage` lane through a real, disposable Cargo crate.

Coverage must skip the compile-time UI targets, refuse the plain `cargo test`
fallback and override the development flags, because the instrumented build
needs LLVM. The crate and its compile bound come from `lanes.py`, the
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

    def test_coverage_overrides_the_development_flags(self):
        """Produce instrumented coverage despite the development rustflags."""
        # The development rustflags carry a sentinel cfg, through both the Cargo
        # configuration and the Makefile's development flags, and the fixture
        # refuses to compile when it is set, so coverage that inherits either
        # fails instead of passing on the positive assertion alone.
        sentinel = "--cfg=development_flags_leaked"
        self.write(
            ".cargo/config.toml",
            """[build]
rustflags = ["-Zthreads=8", "--cfg=development_flags_leaked"]
[unstable]
build-dir-new-layout = false
""",
        )
        self.write(
            "src/lib.rs",
            "//! Coverage fixture.\n"
            "#![allow(unexpected_cfgs)]\n"
            "#[cfg(development_flags_leaked)]\n"
            'compile_error!("development rustflags leaked into the coverage build");\n'
            "pub fn answer() -> u32 { 42 }\n",
        )
        self.write(
            "src/main.rs",
            "//! Mirror the application coverage boundary.\n"
            "fn main() { std::hint::black_box(lane_probe::answer()); }\n",
        )
        self.probe(
            "ordinary",
            """//! Exercise instrumented library code.
#[test]
fn covered() { assert_eq!(lane_probe::answer(), 42, "Fixture answer must be 42"); }
""",
        )
        self._put_rust_linker_on_path()
        # Instrumenting the fixture compiles it from scratch, so a cold build
        # can outlast the harness's one-minute default while compiler admission
        # queues it behind unrelated work. Keep the run bounded, but wide enough
        # that the assertion tests instrumentation rather than queue latency.
        self.make(
            "coverage",
            "CHECK_COVERAGE_TOOLS=true",
            f"DEV_CODEGEN_FLAGS=-Zthreads=8 {sentinel}",
            command=CommandOptions(timeout=COMPILE_TIMEOUT),
        )
        self.assertRegex(
            (self.repo / "lcov.info").read_text(),
            r"(?m)^FNDA:[1-9]\d*,",
            "The public coverage route must produce instrumented data",
        )

    def test_coverage_denies_compiler_warnings(self):
        """Refuse to measure coverage for code that triggers a rustc warning."""
        self.write(
            "src/lib.rs",
            "//! Coverage fixture with a plain rustc warning.\n"
            "pub fn answer() -> u32 {\n"
            "    let unused_binding = 1;\n"
            "    42\n"
            "}\n",
        )
        self.write(
            "src/main.rs",
            "//! Mirror the application coverage boundary.\n"
            "fn main() { std::hint::black_box(lane_probe::answer()); }\n",
        )
        self.probe(
            "ordinary",
            """//! Exercise instrumented library code.
#[test]
fn covered() { assert_eq!(lane_probe::answer(), 42, "Fixture answer must be 42"); }
""",
        )
        self._put_rust_linker_on_path()
        refused = self.make(
            "coverage",
            "CHECK_COVERAGE_TOOLS=true",
            command=CommandOptions(expected="failure", timeout=COMPILE_TIMEOUT),
        )
        self.assertIn(
            "unused_variables",
            refused.stdout,
            "The refusal must name the denied warning, not an unrelated failure",
        )
        self.assertFalse(
            (self.repo / "lcov.info").exists(),
            "Coverage that denies warnings must not write a report",
        )

    def _put_rust_linker_on_path(self):
        """Expose the toolchain's bundled lld, as the coverage lane's host does."""
        sysroot = self.run_command("rustc", "--print", "sysroot").stdout.strip()
        host = self.run_command("rustc", "-vV").stdout.split("host: ")[1].split()[0]
        linker_dir = f"{sysroot}/lib/rustlib/{host}/bin/gcc-ld"
        self.env["PATH"] = linker_dir + ":" + self.env["PATH"]
