# 1.1.2 Implement immutable resource-policy validation

This ExecPlan (execution plan) is a living document. The sections `Constraints`,
`Tolerances`, `Risks`, `Progress`, `Surprises & discoveries`, `Decision log`,
`Outcomes & retrospective`, `Conformance basis`, and `Verification plan` must
be kept up to date as work proceeds.

Status: DRAFT (expert review applied; awaiting owner approval. The Wireframe
entry gate `EP-G0` is not met at the inspected revisions, so approval alone
does not unblock implementation)

Branch: `1-1-2-immutable-resource-policy-validation`

Roadmap item: `1.1.2` in `docs/roadmap.md`.

## Purpose / big picture

Magitek is a Rust library that will act as a bounded client for stable Agent
Client Protocol (ACP) v1. "Bounded" means that every byte, frame, in-flight
request, callback, and waiting producer the library retains is charged against
a declared limit. Those limits arrive as one _resource policy_: 41 positive
integers in six groups (`connection`, `frame`, `buffers`, `reserve`,
`deadlines_ms`, and `global`), plus a schema version, whose shape
`docs/contracts/resource-policy.schema.json` proposes.

Today the crate is an empty stub. A host application has no way to hand Magitek
a policy, and nothing checks that a policy is coherent. A JSON Schema can check
that each number is a positive integer, but it cannot check relations between
numbers. A policy can pass the schema and still be impossible to honour: for
example, an ingress buffer smaller than one maximum frame, or a protected
control reserve that consumes the whole egress budget.

After this work a host can build a plain `ResourcePolicyDraft` from its own
configuration and convert it with `ResourcePolicy::try_from(draft)`. A coherent
draft yields an immutable `ResourcePolicy` whose limits can be read but never
changed. An incoherent draft yields a `PolicyError` that names every violated
rule and field, with no limit silently clamped, defaulted, or disabled. A
validated policy then converts into a Wireframe reservation profile whose
limits equal the policy's.

A small caller example of the intended behaviour, using the values in
`docs/contracts/resource-policy.example.json`:

```rust
let draft: ResourcePolicyDraft = host_configuration.into();
let policy = ResourcePolicy::try_from(draft)?;
assert_eq!(policy.frame().max_inbound_bytes().get(), 1_048_576);
```

Changing `buffers.ingress.bytes` in that draft from `4194304` to `1048577` must
fail, because one maximum inbound frame of 1,048,576 bytes plus the two
delimiter bytes no longer fits.

This plan closes roadmap task 1.1.2. It does not start any runtime: no
reservation is acquired, no frame is read, and no connection exists. No
existing behaviour changes, because none exists.

## Constraints

- Implementation begins only after the owner approves this plan and answers
  the owner decisions in `Decision log`. No standing instruction authorizes
  earlier execution. An unanswered decision means its stated default.
- Entry gate `EP-G0` is a hard constraint. `docs/roadmap.md` blocks task 1.1.2
  on Wireframe roadmap task 21.8.1, and
  `docs/adrs/adr-0001-reuse-wireframe-for-budgeting-and-stream-parsing.md`
  (migration step 2) requires the Wireframe dependency to be added and
  qualified for policy validation before the task starts. No milestone starts
  until `EP-G0` passes, unless the owner selects option B of `OD-1`.
- Do not implement a private replacement for a Wireframe mechanism. ADR 0001
  forbids a silent fallback; a replacement needs a superseding architectural
  decision record (ADR).
- Wireframe types are confined to `src/admission/`. They must not appear in
  `src/policy/`, in any public signature, or in any public type's fields.
  Design §3.3 and §4.1 keep them inside the transport and admission modules.
- The Wireframe dependency is an exact Git revision. Replacing it with an
  exact `=` release requirement is reserved to roadmap task 1.2.6, which
  records the caret-rule exception (ADR 0001).
- The core crate must not gain a configuration loader, storage engine,
  authentication client, or container runtime (roadmap task 1.1.1). The host
  owns configuration loading (design §2.2).
- ACP-specific rules stay in Magitek (roadmap task 1.1.2 success criterion).
- No limit may be clamped, defaulted, widened, or treated as unlimited.
  Violations fail construction. `saturating_*` and `wrapping_*` arithmetic is
  banned in the policy and admission modules.
- Policy validation is pure and synchronous. It must not allocate in
  proportion to a policy value, perform input or output, read the environment,
  read a clock, or call Wireframe.
- Repository rules in `AGENTS.md` apply: no file longer than 400 lines; every
  module, including test modules and compile-test fixtures, begins with a `//!`
  comment; public items carry Rustdoc with examples; no `unsafe`; no
  `.expect()` or `.unwrap()` in production code; no numeric `as` cast; lints
  are not silenced; every assertion carries a message; comments and
  documentation use en-GB-oxendict spelling; dependencies use caret
  requirements, except the Wireframe pin.
- `docs/polonius.md` applies to any borrow-sensitive accessor. Accessors on
  the validated policy return references or `Copy` values; do not add defensive
  clones.
- Do not introduce `assume`, `admit`, `external_body`, or any trusted proof
  body to make a proof pass. An unproved statement stays in this plan as
  unproved.
- Authorized new development dependencies: `rstest`, `rstest-bdd`,
  `rstest-bdd-macros`, `proptest`, `insta`, `googletest`, `pretty_assertions`,
  `trybuild`, `serde_json`, and `jsonschema` (with default features disabled,
  so that no HTTP stack is pulled in). Authorized new runtime dependencies:
  `thiserror`, and `wireframe` at the revision `EP-G0` records. An optional
  `serde` runtime dependency behind a non-default `serde` feature is authorized
  only if the owner accepts `OD-3`. Authorized tooling, only if the owner
  accepts `OD-6`: pinned Verus, Kani, and `rust-prover-tools`. Anything else
  triggers the dependency tolerance.
- No source-compatibility machinery, and no `#[non_exhaustive]` attribute.
  The crate is unreleased (`0.1.0`, `publish = false`), so interfaces change
  atomically with their callers. The draft types in particular must stay
  exhaustive: a struct literal is their only construction path, and a new field
  must break every host at compile time.
- Completed plans in `docs/execplans/` are historical and must not be edited.
- The roadmap checkbox for 1.1.2 changes only in `EP-M6`, after every
  acceptance item has evidence.
- Red (failing) states are observed and recorded, but never committed. Every
  commit passes the gates that apply to it.

## Tolerances (exception triggers)

The comparison base is `origin/main` at
`22f7140a2667d53acc5afd97bdf0bf4c2d8897c3`. Budgets measure net lines
(additions minus deletions) of committed work; commit before counting. This
ExecPlan file is excluded from every count. These generated files are also
excluded: `Cargo.lock`, `typos.toml`, `tests/snapshots/*.snap`,
`tests/ui/*.stderr`, and `proptest-regressions/**`.

Classification is whole-file. Rust, Python, Gherkin feature files, and Verus
sources are code. Manifests, the `Makefile`, tool pin files, workflow files,
`.gitignore`, and lint configuration are configuration. Markdown outside
`docs/execplans/`, including `tools/verus/README.md`, is documentation.

Count with these commands, run from the repository root. Each `net` call prints
a net line total; the last command prints the file count:

```sh
EX=':!docs/execplans :!Cargo.lock :!typos.toml :!tests/snapshots
  :!tests/ui/*.stderr :!proptest-regressions'
net() { git diff --numstat origin/main...HEAD -- "$@" $EX \
  | awk '{ n += $1 - $2 } END { print n + 0 }'; }
net '*.rs' '*.py' '*.feature'
net 'Cargo.toml' 'Makefile' 'clippy.toml' '.gitignore' '.github' '.config' \
  'tools' ':!tools/**/*.md' 'typos.local.toml'
net '*.md'
git diff --name-only origin/main...HEAD -- . $EX | wc -l
```

- Files: more than 75 changed files (after the exclusions above) stops the
  work.
- Code: more than 4,800 net lines stops the work.
- Configuration: more than 300 net lines stops the work.
- Documentation: more than 1,000 net lines stops the work.
- Interface: any public item beyond those in `Interfaces and dependencies`
  stops the work.
- Dependencies: any dependency or tool beyond those authorized in
  `Constraints` stops the work.
- Architecture: stop if the delivered Wireframe interface cannot express a
  Magitek limit exactly, needs a Wireframe type outside `src/admission/`, or
  needs Magitek to reimplement a mechanism that ADR 0001 assigns to Wireframe.
  Stop also if Wireframe refuses a profile that Magitek's validation accepted.
- Iterations: three failed attempts at the same gate or proof obligation
  stops the work.
- Time: a milestone that exceeds eight working hours stops the work.
- Proof resources: a Kani harness may use at most 8 GiB and 20 minutes, and a
  Verus run at most 10 minutes. The Kani cap is enforced by the command in
  `Concrete steps`, not by attention. On breach, apply the measured-intractable
  protocol in `Verification plan`; do not raise the cap.
- Ambiguity: stop when two readings of a design rule give different verdicts
  for some policy and this plan does not record the chosen reading.

Budget basis: the tree holds 4 lines of Rust source and one 14-line stub test,
so the estimate is built bottom-up. Because `missing_docs` is denied and
`AGENTS.md` requires an example on public functions, the 41 documented draft
fields, 41 accessors, and 41-variant field identifier dominate: roughly 2,200
lines of production Rust in about 17 files, 1,600 lines of tests, 350 lines of
proofs, and 250 lines of tooling tests give 4,400; the limit adds about ten per
cent. The file estimate is 62. The only comparable history is
`docs/execplans/import-rust-template-repo-baseline.md`, whose budgets (3,500
code, 3,500 configuration, 15,000 documentation, 100 files) were never raised.
The second existing plan is documentation-only and states no budget. There is
therefore no evidence of repeated underestimation, and no history for a product
feature of this kind. The first draft of this plan estimated 900 production
lines; review corrected it before approval.

## Risks

- Risk: Wireframe task 21.8.1 stays undelivered for a long period.
  Severity: high. Likelihood: high. Mitigation: `EP-G0` is explicit and cheap
  to re-check; the plan stays `BLOCKED` and builds no replacement.
- Risk: the delivered Wireframe interface differs from Request for Comments
  (RFC) 0007, which is "proposed" and names no Rust type, integer width, or
  error type. Severity: high. Likelihood: medium. Mitigation: `EP-M1` inspects
  the delivered interface before any dependent code is written and has a
  go/no-go rule.
- Risk: Magitek's validation and Wireframe's validation disagree about a
  policy. Severity: high. Likelihood: medium. Mitigation: the agreement test in
  `EP-M5`; a disagreement stops the work (architecture tolerance).
- Risk: `cargo kani` compiles the whole crate, including Wireframe, with
  Kani's bundled toolchain, which differs from `nightly-2026-11-12`. Severity:
  medium. Likelihood: medium. Mitigation: a compile probe is the first step of
  `EP-M4`; on failure apply the measured-intractable protocol.
- Risk: a Kani harness that multiplies two symbolic 64-bit values exhausts
  memory on a host shared with other agents. Severity: medium. Likelihood:
  medium. Mitigation: equivalence harnesses assume the structural range, run
  one at a time, under a memory and time cap.
- Risk: `proptest`, `rstest-bdd`, or `googletest` macro expansions trip a
  denied Clippy lint (`shadow_*`, `expect_used`, `integer_division`). Severity:
  medium. Likelihood: medium. Mitigation: a lint probe is the first step of
  `EP-M2`; a lint that cannot be satisfied without suppression stops the work.
- Risk: `trybuild` expectation files pin compiler diagnostics, and the
  toolchain is updated weekly. Severity: low. Likelihood: high. Mitigation:
  keep fixtures minimal; document the regeneration procedure
  (`TRYBUILD=overwrite make test-ui`, then review the diff).
- Risk: the first `tests/compile_*.rs` target activates the `ui` nextest
  profile and `scripts/exclude-ui-targets.sh` for the first time. Severity:
  low. Likelihood: medium. Mitigation: `EP-M3` runs `make test-ui`,
  `make test-tooling`, and `make coverage`.
- Risk: `proptest` is used before roadmap task 1.2.6 selects the
  property-test tooling. Severity: low. Likelihood: certain. Mitigation:
  decision `D8`, for task 1.2.6 to confirm or replace.
- Risk: readings of the design fixed now (`D9`) need rework once Wireframe's
  semantics are known. Severity: medium. Likelihood: medium. Mitigation: no
  milestone precedes `EP-M1` by default.

## Progress

- [x] (2026-12-17 17:08Z) Reconnaissance completed by a Wyvern team:
  repository conventions, design constraints, and the Wireframe contract.
- [x] (2026-12-17 17:30Z) Initial draft written.
- [x] (2026-12-17 18:20Z) Community-of-experts review applied: formal
  verification, Rust interface design, architecture governance, and delivery.
- [ ] Plan approved by the owner, with `OD-1` to `OD-6` answered.
- [ ] `EP-G0` Wireframe entry gate passes.
- [ ] `EP-M1` Wireframe pin and policy-validation qualification record.
- [ ] `EP-M2` Executable specification and generated cases.
- [ ] `EP-M3` Validated policy type.
- [ ] `EP-M4` Proof tooling and proofs.
- [ ] `EP-M5` Wireframe reservation profile conversion.
- [ ] `EP-M6` Documentation and delivery closure.

## Surprises & discoveries

- Observation: the Wireframe gate is unmet, and so are the gating task's own
  prerequisites. Evidence: Wireframe `main` at
  `edbfb63980f79758085d2f8d73c939d0f6e4532d` (2026-12-17), `docs/roadmap.md`:
  task 21.8.1 is unchecked and "Requires 21.1.1 and 21.1.3", both unchecked.
  Impact: nothing can start.
- Observation: RFC 0007 names no Rust type, integer width, or error type for
  a policy, a profile, or a resource unit. It says "validated profiles" and
  never "reservation profile". Evidence: Wireframe
  `docs/rfcs/rfc-0007-budgets-scheduling-and-assembly.md` at the same revision,
  status "proposed". Impact: the conversion cannot be designed in detail now;
  `EP-M1` closes this.
- Observation: the design does not say which of rules 1–9 Wireframe supplies.
  Evidence: `docs/magitek-design.md` §5.2 says Wireframe supplies "the generic
  parent/child, reserve, and overflow checks", with no per-rule split. Impact:
  owner decision `OD-5`.
- Observation: design §3.3 and the Wireframe roadmap disagree about the
  gate's prerequisites. The design says tasks 21.8.1–21.8.4 "also need
  Wireframe tasks 21.1.1–21.1.3 and 21.2.1"; the Wireframe roadmap makes 21.8.1
  require only 21.1.1 and 21.1.3, and makes 21.2.1 depend on 21.8.1. Evidence:
  design §3.3; Wireframe roadmap tasks 21.2.1 and 21.8.1. Impact: `EP-G0`
  follows the Wireframe roadmap; `EP-M6` corrects the design text.
- Observation: rule 10 cannot be decided in this task.
  Evidence: design §5.2 rule 10 needs "the selected schema/encoder"; roadmap
  task 1.2.6 selects it, and task 2.2.3 states "the encoder validates maximum
  control-envelope fit, including escaped IDs". Impact: owner decision `OD-2`.
- Observation: clause R5b is implied by clause R1b, so it can never be the
  only violated clause. Evidence: R1b gives
  `egress.bytes >= control_bytes + max_outbound + 2`, which exceeds
  `control_bytes`. Found by the formal-verification reviewer. Impact: R5b stays
  for fidelity to the design, with lemma `L-R5B-IMPLIED`.
- Observation: a policy can satisfy rules 1–9 and still leave the shared
  host budget with no ordinary capacity once every connection's protected
  reserve is charged. Evidence: the counterexample in `Verification plan`,
  under "Known non-property". Impact: owner decision `OD-4`.
- Observation: the roadmap assigns property-test tooling selection to task
  1.2.6, yet task 1.1.2 requires "generated boundary cases". Evidence:
  `docs/roadmap.md` tasks 1.1.2 and 1.2.6. Impact: `D8`.
- Observation: `docs/users-guide.md` does not exist, although the
  documentation style guide treats it as canonical. Evidence: directory listing
  at the base revision. Impact: `EP-M3` creates it.
- Observation: Wireframe issue 929 is partly stale. It says harness tasks
  17.3.3 and 17.3.4 are unchecked; both are checked at the inspected revision.
  Its question on whether task 21.8.1 must wait for the Hotline and Modbus toy
  servers (task 21.1.1) is unanswered. Evidence: issue body and roadmap at the
  inspected revision. Impact: the answer decides how soon `EP-G0` can pass.
- Observation (from GitHub, not from the working tree): Wireframe published
  `v0.4.0-alpha1` on 2026-12-02; the design records 0.3.0 as the latest
  release. Impact: none yet. Task 21.8.1 is unchecked on `main`, so no release
  can contain it. The alpha's contents were not inspected.

## Decision log

- D1. Decision: treat Wireframe task 21.8.1 as an entry gate (`EP-G0`), and
  make adding and qualifying the pin the first milestone (`EP-M1`). Rationale:
  the roadmap, ADR 0001 step 2, and Wireframe issue 929 all state the block,
  and ADR 0001 requires qualification "before Magitek roadmap task 1.1.2
  starts". Implementing every mechanism in Magitek now would be the second
  budget library ADR 0001 exists to prevent. Date/Author: 2026-12-17, planning
  agent.
- D2. Decision: do not recommend starting any work before the gate.
  Rationale: the first draft recommended early contract work. Review showed
  that the roadmap, design §13, ADR 0001, and issue 929 each enumerate the
  startable tasks, that an exception needs an ADR amendment, and that readings
  fixed before Wireframe's semantics are known risk rework. The early work is
  small, so waiting costs little. See `OD-1`. Date/Author: 2026-12-17, planning
  agent, after review.
- D3. Decision: expose an unvalidated `ResourcePolicyDraft` with public
  fields and no `Default`, and a validated `ResourcePolicy` with private
  fields, no public constructor, and no mutator. The structural check _parses_
  each raw `u64` into a `NonZeroU32`. Rationale: the type then carries the
  "validated immutable policy" that design §10.1 passes to `ClientBuilder`.
  Parsing during the structural check avoids a second fallible narrowing after
  validation, which would be unreachable code. The draft uses `u64` because a
  narrower type would push hosts into lossy casts before validation can see the
  value. Date/Author: 2026-12-17, planning agent, after review.
- D4. Decision: report every violation, in a fixed order, in one bounded,
  non-empty `PolicyError`. Rationale: the rule set is finite (at most 42
  structural and 23 relational findings), so the diagnostic is bounded, and an
  operator fixes a profile in one pass. First-failure reporting would make the
  result depend on check order. Date/Author: 2026-12-17, planning agent.
- D5. Decision: `ResourcePolicy::try_from` never calls Wireframe. Building
  the Wireframe profile is a separate, later step in `src/admission/`, with its
  own error type. Rationale: the first draft made policy construction depend on
  Wireframe accepting the profile. Review showed that this inverts domain and
  adapter, contradicts the purity constraint, and lets Wireframe's auto-traits
  leak through a stored profile. Design §10.1 already places profile rejection
  in `ClientBuilder`. Date/Author: 2026-12-17, planning agent, after review.
- D6. Decision: the relational kernel reads raw `u64` values and uses
  checked arithmetic on named sub-terms; an overflowing sub-term reports
  `ArithmeticOverflow` for that clause instead of a relation finding.
  Rationale: this makes "reject arithmetic overflow" a reachable, testable
  outcome, and lets lemma `L-RANGE` show that overflow never masks a verdict
  for a structurally valid policy. `L-RANGE` is an internal fact, not a public
  promise: a future three-factor clause could break it. Date/Author:
  2026-12-17, planning agent.
- D7. Decision: the profile carries each mapped limit _exactly_. A converted
  value that differs from the policy's value in either direction is a defect.
  Rationale: the first draft allowed a ceiling to be lowered. Review showed
  that a lowered ceiling can itself break a relation (a smaller egress budget
  can violate R1b). Equality is the only mapping that weakens nothing and
  preserves validity. Date/Author: 2026-12-17, planning agent, after review.
- D8. Decision: use `proptest` for generated cases, provisionally, for
  roadmap task 1.2.6 to confirm. Rationale: `AGENTS.md` names `proptest`, and
  the task cannot meet its success criterion without generated cases.
  Date/Author: 2026-12-17, planning agent.
- D9. Decision: read rule 2 as applying to each stage separately, and rule 9
  (shared bytes) as clause R9d in Table 2. Rationale: these are the literal
  readings, and the example profile satisfies them. Bounding the sum of the
  three stages is not stated in the design. `EP-M3` records the reading in
  design §5.2. The owner confirms these readings by approving the plan.
  Date/Author: 2026-12-17, planning agent.
- D10. Decision: add no cross-field rule that the design does not state.
  Rationale: inventing a rule would reject profiles the design accepts. See
  `OD-4`. Date/Author: 2026-12-17, planning agent.
- D11. Decision: unit types are handwritten tuple structs, not `newt-hype`
  wrappers. Rationale: each carries bespoke validation and a narrow trait
  surface, which is the case `AGENTS.md` reserves for explicit tuple structs,
  and it avoids one more dependency. Date/Author: 2026-12-17, planning agent,
  after review.
- D12. Decision: Verus is used for the policy model only, not for the
  profile mapping. Rationale: under `D7` the mapping is the identity, so a
  proof would only unfold a definition. `AGENTS.md` forbids artificial proof
  obligations for integration work. An exhaustive `match` and read-back tests
  cover it. Date/Author: 2026-12-17, planning agent, after review.

Owner decisions. Only the owner can make these. Each states its default, which
applies if the owner approves the plan without answering.

- OD-1. May any milestone start before `EP-G0` passes? Default A: no.
  Option B: `EP-M2` alone may start, because it adds tests and no production
  code. Option B needs an ADR amendment and edits to the roadmap introduction
  and design §13, all as a separate change that the owner approves; this
  planning change does not make them. Recommendation: A.
- OD-2. May design rule 10 (control-envelope fit with the selected encoder)
  be deferred to roadmap task 2.2.3? Design §5.2 says "the policy constructor
  must" reject all ten configurations, so deferral changes the design. Default:
  yes, with `ResourcePolicy` documented as attesting rules 1–9 only, and design
  §5.2 amended in `EP-M3`. Rationale: no encoder exists until task 1.2.6;
  stable ACP v1 request identifiers may be a string, a 64-bit integer, or null,
  and string escaping depends on the encoder. If refused, this plan is blocked
  on task 1.2.6 as well.
- OD-3. May the crate gain an optional, non-default `serde` feature deriving
  `Deserialize` for the draft types? Default: no; `serde_json` stays a test
  dependency and hosts fill the draft by hand. Recommendation: yes, with
  `deny_unknown_fields` on every draft struct, no `serde(default)`, and
  documentation that the field names track the schema with no stability
  promise, because design §5.1 says the schema is "not a public serialization
  API commitment".
- OD-4. Should the design gain a rule that the shared host budget keeps
  ordinary capacity after every connection's protected reserve, or any relation
  between deadlines? Default: no; this plan implements neither and documents
  the known non-property. An answer is needed before `EP-M4`, because it
  changes the lemma set.
- OD-5. Who evaluates the generic clauses (parent/child, reserve, and
  overflow)? Option 1, the default and recommendation: Magitek evaluates all 23
  clauses as a pure predicate, and Wireframe's own validation runs again when
  the profile is built, as an independent second check. Magitek's diagnostics
  are then exact, and what a `ResourcePolicy` attests does not change when the
  Wireframe pin changes. The cost is that both libraries evaluate the generic
  clauses; Magitek's evaluation is a predicate over integers, not a reservation
  mechanism. Design §5.2's wording ("Wireframe's policy validation supplies the
  generic … checks; Magitek adds the rules") is amended in `EP-M3`. Option 2:
  Magitek evaluates only the ACP-specific clauses and relies on Wireframe for
  the rest. That requires Wireframe's errors to map one-to-one onto clauses,
  makes policy construction call Wireframe, and requires this plan to be
  revised before `EP-M3`.
- OD-6. Is the proof tooling (pinned Verus and Kani, `rust-prover-tools`,
  Makefile targets, and a scheduled workflow) in scope for task 1.1.2? Default
  and recommendation: yes, as the separable milestone `EP-M4`. Design §12 names
  only property generators and a model checker, so this is new tooling. If
  refused, `EP-M4` is removed, the `L-*` lemmas remain unproved statements in
  the design, and property tests are the strongest evidence.

Owner actions, beyond those decisions:

- Deliver Wireframe task 21.8.1, and name the qualified commit. Expected
  result: a 40-character commit identifier on Wireframe's `main` at which the
  roadmap shows `- [x] 21.8.1.`.
- Sign off the qualification record that `EP-M1` produces. Expected result:
  an approving review on the pull request that adds
  `docs/wireframe-qualification.md`.
- Accept ADR 0004 (added as "Proposed" in `EP-M3`).
- Approve network installation of the provers (`make install-verus`,
  `make install-kani`) on the build host, if `OD-6` is accepted.

## Outcomes & retrospective

Not started. To be completed at each milestone and at completion.

## Context and orientation

The inspected base is `origin/main` at
`22f7140a2667d53acc5afd97bdf0bf4c2d8897c3`.

The crate is a single package, `magitek` (`Cargo.toml`: version `0.1.0`,
edition 2024, `publish = false`), with no dependencies, no features, and no
workspace. `src/lib.rs` holds only a module comment. `tests/stub.rs` holds one
placeholder test that the developers' guide says to delete when real tests
arrive. `tests/tooling/` holds a Python `unittest` suite for the build tooling.
No Rust test framework is a dependency yet.

The toolchain is `nightly-2026-11-12` (`rust-toolchain.toml`), updated weekly
by an automated pull request. Clippy denies `unwrap_used`, `expect_used`,
`indexing_slicing`, `integer_division`, `float_arithmetic`,
`cast_possible_truncation`, `cast_possible_wrap`, `cast_precision_loss`,
`missing_assert_message`, `shadow_reuse`, `shadow_same`, `shadow_unrelated`,
`must_use_candidate`, and `missing_const_for_fn`, among others. These apply to
tests as well as production code. `clippy.toml` sets cognitive complexity 9, at
most 4 arguments, and at most 70 lines per function, and bans `std::env::var`.
`arithmetic_side_effects` is not denied.

The gates are Makefile targets. Each exports `RUSTFLAGS` with `-D warnings`, so
a direct `cargo` command does not reproduce a gate and forces a rebuild:

- `make check-fmt` runs `cargo fmt --all -- --check` and `mdtablefix --check`.
- `make lint` runs `interrogate`, the YAML, Actions, and shell linters,
  `cargo doc`, `cargo clippy`, and `whitaker`.
- `make typecheck` runs `cargo check --all-targets --all-features`.
- `make test` runs `cargo nextest run` and then the doctests.
- `make test-ui` runs `tests/compile_*.rs` under the `ui` nextest profile. It
  is a no-operation today because no such file exists.
- `make test-tooling` runs the Python tooling tests.
- `make test-workflow-contracts` checks the workflow files.
- `make audit` runs `cargo audit`.
- `make coverage` runs `cargo llvm-cov`.
- `make markdownlint` runs `markdownlint-cli2` and then `make spelling`.
- `make nixie` validates Mermaid diagrams.
- `make fmt` applies Rust and Markdown formatting.

There is no `kani`, `verus`, or formal target, and no `tools/kani` or
`tools/verus` pin. Hosted continuous integration (CI) in
`.github/workflows/ci.yml` runs the gates on pull requests.
`.github/workflows/mutation-testing.yml` runs `cargo-mutants` daily with
`allow-no-mutants: true`, and a comment there says to remove that setting once
`src` has code.

The governing documents are:

- `docs/magitek-design.md` §5.1 (policy groups and units) and §5.2 (the ten
  cross-field rules), §3.3 (Wireframe reuse), §4.1 (module composition), and
  §10.1 (`ClientBuilder` accepts "a validated immutable policy").
- `docs/contracts/resource-policy.schema.json` and
  `docs/contracts/resource-policy.example.json`. Every field is an integer from
  1 to 2,147,483,647, and `schema_version` is the constant 1.
- `docs/adrs/adr-0001-reuse-wireframe-for-budgeting-and-stream-parsing.md`.
- `docs/adrs/adr-0002-support-application-owned-acp-host-ports.md`, which is
  "Proposed" and keeps host policy in application-owned ports.
- `docs/terms-of-reference.md` goals G1 (every retained resource has a
  declared limit) and G6 (claims are reviewable through evidence), and
  assumption A5.

Terms used below:

- _Draft_: the unvalidated, host-supplied policy values.
- _Structural check_: a check on one field alone (non-zero, at most the
  schema maximum, schema version).
- _Relational check_ or _clause_: a check that relates two or more fields.
- _Disabled limit_: a zero, an absent value, or an "unlimited" sentinel such
  as `u64::MAX`.
- _Reservation profile_: this plan's name, taken from the roadmap, for
  whatever validated policy value Wireframe task 21.8.1 delivers.
- _Oracle_: an independent reference implementation used only by tests and
  proofs, written with arithmetic too wide to overflow.
- _Tight_ draft: a valid draft in which a clause holds with equality.

### Reconciliation of task status and dependencies

- Task 1.1.1 is checked, and the tree matches its evidence. This plan does
  not repeat it. Its evidence line "the crate declares no dependencies" was
  true when written and stops being true at `EP-M1`; the roadmap entry is
  historical evidence and is left unchanged, while the live statement in
  `docs/developers-guide.md` is updated.
- Task 1.1.2 is unchecked and blocked. Its gate, Wireframe 21.8.1, was
  unchecked when the roadmap was written (Wireframe `052065f`, 2026-11-19) and
  is still unchecked at `edbfb63` (2026-12-17). The roadmap introduction
  already says Wireframe's own prerequisites apply transitively.
- Tasks 1.2.2 and 2.1.1 require 1.1.2; tasks 1.2.5 and 4.4.1 consume a
  validated policy. None has started, so no caller exists to update.
- Rule 10 is proposed for deferral to task 2.2.3 (`OD-2`). Property-test
  tooling is used provisionally ahead of task 1.2.6 (`D8`).
- `AGENTS.md` links to an "amendment and supersession" anchor that the
  documentation style guide does not define; the guide's amendment rules are in
  its ADR section. This plan follows those rules and changes neither file.

### Resource accounting map

The policy is static, but each field bounds something on the runtime path. This
map states what each group accounts for, which later task enforces it, and the
outcome the design assigns when the limit is reached. Task 1.1.2 validates the
numbers only; it enforces nothing at runtime.

| Accounted work         | Policy fields                                                                                     | Enforced by | Outcome at the limit (design section)                                             |
| ---------------------- | ------------------------------------------------------------------------------------------------- | ----------- | --------------------------------------------------------------------------------- |
| Bytes                  | `frame.max_*_bytes`, `buffers.*.bytes`, `buffers.max_owned_payload_bytes`, `global.max_owned_*`   | 2.1.1–2.2.3 | Oversized frame fails before retention (§6.1); otherwise explicit overload (§5.3) |
| Frames and items       | `buffers.*.items`, `frame.max_json_depth`, `frame.max_json_nodes`, `buffers.max_decoded_nodes`    | 2.2.1–2.2.2 | Reject before materialization; ingress order preserved (§4.2)                     |
| In-flight requests     | `connection.max_outgoing_requests`, `max_incoming_requests`, `max_active_prompts`, `max_sessions` | 2.1.2, 2.3  | Bounded refusal or explicit connection failure (§7.1)                             |
| Callbacks              | `connection.max_handler_jobs`, `max_cpu_jobs`, `global.max_handler_jobs`, `global.max_cpu_jobs`   | 2.1.2       | Charges persist until the job ends; close reports cleanup (§4.2, §8.1)            |
| Waiting producers      | `connection.max_waiting_calls`, `global.max_waiting_calls`, `deadlines_ms.admission`              | 2.1.2       | First-in, first-out waiters; expiry fails the waiter (§5.3)                       |
| Protected control      | `reserve.egress_control_*`, `reserve.max_control_frame_bytes`                                     | 2.2.3       | Ordinary traffic cannot borrow it; terminate with the pressure cause (§6.2)       |
| Terminal visibility    | `reserve.terminal_event_items`                                                                    | 2.1.1       | A saturated consumer still observes the terminal cause (§7.3)                     |
| Generations and routes | `global.max_connections`, `connection.max_routes`                                                 | 2.1.1       | Permit held until retirement; replacement cannot reset the account (§5.3)         |
| Deadlines              | `deadlines_ms.*`                                                                                  | 2.1.2–3.x   | Expiry is local evidence only; trickles do not reset the frame deadline (§9.2)    |

_Table 1: What each policy group accounts for, and where it is enforced._

Ordering, deadline, cancellation, and overload outcomes for validation itself
are part of its contract. Validation runs to completion in one call, performs a
fixed number of integer operations, and has no suspension point, so there is
nothing to order, time out, or cancel. It cannot be overloaded, because it
retains nothing beyond the bounded error value. Violations are reported in a
fixed order: structural findings in schema field order, then relational
findings in clause order.

## Conformance basis

Upstream artefacts, all at base revision `22f7140` unless stated:

- Terms of reference: `docs/terms-of-reference.md`, goals G1 and G6, and
  assumption A5 (keep dependent tasks blocked if Wireframe does not deliver).
- Technical design: `docs/magitek-design.md` §§2.2, 3.3, 4.1, 5.1, 5.2, and
  10.1.
- ADR 0001 (Accepted) and ADR 0002 (Proposed).
- Policy schema and example in `docs/contracts/`.
- Wireframe RFC 0007 and roadmap task 21.8.1 at Wireframe `edbfb63`. These
  are external proposals, not delivered behaviour.
- Stable ACP v1 schema, for the request identifier type only (read from the
  published schema on 2026-12-17, not from this repository).

Requirements derived from them:

- `REQ-STRUCT`: reject a zero, an out-of-range value, or an unsupported
  schema version in any field (design §5.1).
- `REQ-REL`: reject every configuration that design §5.2 rules 1–9 describe.
- `REQ-OVERFLOW`: decide every relation with checked arithmetic, and report
  overflow instead of wrapping (design §5.2).
- `REQ-NOCLAMP`: never clamp, default, or disable a limit (design §5.1).
- `REQ-IMMUTABLE`: a validated policy cannot be constructed without
  validation and cannot be mutated (design §10.1).
- `REQ-HOSTCONV`: host configuration converts into a validated policy without
  a loader in the core (roadmap 1.1.2; design §2.2).
- `REQ-PROFILE`: a validated policy converts into a Wireframe reservation
  profile without weakening a limit (roadmap 1.1.2).
- `REQ-ACP-LOCAL`: ACP-specific rules stay in Magitek (roadmap 1.1.2).
- `REQ-GENERATED`: generated boundary cases preserve the relations (roadmap
  1.1.2).
- `REQ-WF-CONFINED`: Wireframe types stay inside the admission module
  (design §3.3; ADR 0001).

Observed gaps:

- `GAP-WF`: Wireframe task 21.8.1 is undelivered.
- `GAP-OWNERSHIP`: no per-rule split between Wireframe and Magitek exists.
- `GAP-R10`: rule 10 has no encoder to validate against.
- `GAP-TOOLING`: no test framework or prover is configured.
- `GAP-USERDOC`: `docs/users-guide.md` does not exist.

Trace links:

```plaintext
G1 -> §5.1  -> REQ-STRUCT    -> EP-M2, EP-M3 -> policy::validation::structural_*
G1 -> §5.2  -> REQ-REL       -> EP-M2, EP-M3 -> policy::validation::clause_boundaries
G1 -> §5.2  -> REQ-OVERFLOW  -> EP-M3, EP-M4 -> L-RANGE, verify_total, verify_clause_*
G1 -> §5.1  -> REQ-NOCLAMP   -> EP-M3        -> policy::properties::accepted_is_identity
G1 -> §10.1 -> REQ-IMMUTABLE -> EP-M3        -> tests/compile_policy.rs
§2.2        -> REQ-HOSTCONV  -> EP-M3        -> tests/features/resource_policy.feature
ADR 0001    -> REQ-PROFILE   -> EP-M1, EP-M5 -> policy::profile::read_back_is_exact
ADR 0001    -> REQ-WF-CONFINED -> EP-M5      -> policy::profile::public_api_is_wireframe_free
roadmap     -> REQ-ACP-LOCAL -> EP-M1, EP-M3 -> ownership record; OD-5
G6          -> REQ-GENERATED -> EP-M2, EP-M3 -> policy::properties::*
GAP-WF -> EP-G0, EP-M1; GAP-OWNERSHIP -> EP-M1, OD-5; GAP-R10 -> OD-2
GAP-TOOLING -> EP-M2, EP-M4; GAP-USERDOC -> EP-M3
```

## Verification plan

The proof sketch below was written before the interfaces, and four interface
decisions follow from it: `D3` (parse during the structural check), `D6` (raw
`u64` kernel with named, checked sub-terms), `D7` (exact profile mapping), and
`D4` (all violations, so that comparison with the oracle does not depend on
order). The lemmas are hypotheses about the eventual proof structure.
Implementation may show that some are unnecessary or need to be split; record
any such change here before continuing.

### Abstract model

A policy `p` is a tuple of 41 mathematical integers, one per schema field, plus
`schema_version`. Mathematical integers do not overflow. Write `MAX` for
2,147,483,647 and `DELIM` for 2, the longest supported delimiter. Short names:
`out`, `inc`, and `prompts` for the connection's outgoing-request,
incoming-request, and active-prompt limits; `cf` for
`reserve.max_control_frame_bytes`; `citems` and `cbytes` for the control item
and byte reserves.

The structural predicate `S(p)` holds when `schema_version = 1` and every field
`f` satisfies `1 <= f <= MAX`.

The relational predicate `R(p)` is the conjunction of 23 clauses, numbered
after design §5.2. The last column names each sub-term that machine arithmetic
must compute with a checked operation.

| Clause | Statement                                                     | Checked sub-terms                       |
| ------ | ------------------------------------------------------------- | --------------------------------------- |
| R1a    | `buffers.ingress.bytes >= frame.max_inbound_bytes + DELIM`    | `max_inbound + DELIM`                   |
| R1b    | `buffers.egress.bytes >= cbytes + max_outbound_bytes + DELIM` | `max_outbound + DELIM`, then `+ cbytes` |
| R2a    | `buffers.ingress.bytes <= buffers.max_owned_payload_bytes`    | none                                    |
| R2b    | `buffers.egress.bytes <= buffers.max_owned_payload_bytes`     | none                                    |
| R2c    | `buffers.events.bytes <= buffers.max_owned_payload_bytes`     | none                                    |
| R3     | `buffers.max_owned_payload_bytes <= global.max_owned_...`     | none                                    |
| R4a    | `prompts <= connection.max_sessions`                          | none                                    |
| R4b    | `prompts <= out`                                              | none                                    |
| R4c    | `connection.max_routes >= connection.max_sessions`            | none                                    |
| R4d    | `buffers.max_decoded_nodes >= frame.max_json_nodes`           | none                                    |
| R4e    | `frame.max_identifier_bytes <= frame.max_inbound_bytes`       | none                                    |
| R4f    | `frame.max_identifier_bytes <= frame.max_outbound_bytes`      | none                                    |
| R5a    | `citems < buffers.egress.items`                               | none                                    |
| R5b    | `cbytes < buffers.egress.bytes`                               | none                                    |
| R5c    | `reserve.terminal_event_items < buffers.events.items`         | none                                    |
| R6     | `citems >= out + inc + prompts + 1`                           | each addition, left to right            |
| R7a    | `cbytes >= citems * (cf + DELIM)`                             | `cf + DELIM`, then the product          |
| R7b    | `cf <= frame.max_outbound_bytes`                              | none                                    |
| R8     | `reserve.terminal_event_items >= prompts + 1`                 | `prompts + 1`                           |
| R9a    | `global.max_handler_jobs >= connection.max_handler_jobs`      | none                                    |
| R9b    | `global.max_cpu_jobs >= connection.max_cpu_jobs`              | none                                    |
| R9c    | `global.max_waiting_calls >= connection.max_waiting_calls`    | none                                    |
| R9d    | `global.max_owned_... >= global.max_connections * cbytes`     | the product                             |

_Table 2: The relational predicate. Rule 10 is outside it (`OD-2`)._

A policy is _valid_ when `V(p) = S(p) and R(p)`.

The executable contract over raw `u64` inputs is: the result is `Ok` exactly
when `V(p)` holds. Otherwise the error lists, in the fixed order, every
structural finding, and for each clause exactly one of: nothing (the clause
holds), a relation finding (it fails), or an overflow finding (one of its named
sub-terms exceeds `u64::MAX`, evaluated in the order shown). The oracle
computes the same three-way result with `u128` arithmetic, treating a sub-term
above `u64::MAX` as overflow. Overflow is therefore defined by the model, not
by whatever the implementation happens to do.

### Invariants and lemmas

- `INV-SOUND`: validation returns `Ok` only if `V(p)`. Establishes
  `REQ-STRUCT`, `REQ-REL`.
- `INV-COMPLETE`: if `V(p)`, validation returns `Ok`. No coherent policy is
  refused.
- `INV-EXACT`: on failure, the reported findings equal the oracle's, in the
  fixed order, for every `u64` input. Establishes `D4`.
- `INV-NOCLAMP`: on `Ok`, every accessor returns the draft's value
  unchanged. Establishes `REQ-NOCLAMP`.
- `INV-IMMUTABLE`: no safe code outside the policy module can build a
  `ResourcePolicy` except through validation, or change one. Establishes
  `REQ-IMMUTABLE`.
- `INV-TOTAL`: validation terminates without panic for every `u64` input.
  Establishes `REQ-OVERFLOW`.
- `INV-PROFILE-EXACT`: for every valid policy, profile construction
  succeeds, and each limit read back from the profile equals the policy's
  value; every field is either mapped or listed as an exclusion in the
  qualification record. Establishes `REQ-PROFILE`.
- `L-RANGE`: if `S(p)`, every named sub-term in Table 2 is below `2^63`.
  Machine `u64` arithmetic therefore agrees with the model for every
  structurally valid policy, and an overflow finding can occur only together
  with a structural finding. The largest sub-term is the R7a product, at most
  `MAX * (MAX + 2)`, which is `2^62 - 1`.
- `L-R5B-IMPLIED`: R1b implies R5b for positive fields. R5b can never be the
  only violated clause.
- `L-PROTECTED-BYTES`: if `V(p)`, then `cbytes` is at least
  `(out + inc + prompts + 1) * (cf + DELIM)`. The worst-case protected demand,
  one maximum control frame with its delimiter for every obligation the design
  reserves, fits the byte reserve. This needs R6, R7a, and monotonicity of
  multiplication. The demand must be written out in the lemma, not through a
  function shared with R6; otherwise the negative control below passes silently.
- `L-HOST-AGGREGATE`: if `V(p)`, then `global.max_owned_payload_bytes` is at
  least `max_connections * (out + inc + prompts + 1) * (cf + DELIM)`. The
  protected demand of every admitted connection fits the shared budget. This
  chains R6, R7a, and R9d through a three-factor product.
- `L-FRAME-FITS`: if `V(p)`, one maximum frame plus delimiter in either
  direction fits its stage budget, the connection's owned-payload limit, and
  the shared limit in turn (R1a or R1b, then R2, then R3).
- `L-MARGINS`: if `V(p)`, then `buffers.egress.items` is at least
  `out + inc + prompts + 2`, and `buffers.events.items` is at least
  `prompts + 2`. Ordinary traffic keeps at least one item beyond the protected
  reserves (R6 with R5a; R8 with R5c).
- `L-WITNESS`: `V` is satisfiable, and its clauses are independent. The
  example profile and a named minimal profile satisfy `V`. For every clause
  except R5b, a named policy violates exactly that clause; for R5b, a named
  policy violates exactly R1b and R5b. The all-ones policy fails R1a, which
  shows `R` is not trivially true under `S`.

Known non-property, stated so that nobody assumes it: `V(p)` does not imply
that the shared budget keeps ordinary capacity once every connection's
protected reserve is charged. Counterexample, satisfying every clause:
`out = inc = prompts = 1`, `citems = 4`, `cf = 1`, `cbytes = 12`,
`max_outbound_bytes = 1`, `egress.bytes = 15`,
`buffers.max_owned_payload_bytes = 15`, `max_connections = 2`, and
`global.max_owned_payload_bytes = 24`. Then R9d holds as `24 >= 24`, and the
shared budget has zero bytes left after reserves. Design §5.2 does not forbid
this; `OD-4` asks whether it should.

### Axioms (trusted, not verified here)

- `AXIOM-WF-VALIDATE`: Wireframe's policy validation at the pinned revision
  accepts every profile built from a policy satisfying `V`. Source: the
  delivered interface. Dependent boundary: `src/admission/`. It is exercised by
  the agreement test in `EP-M5`, and a failure stops the work.
- `AXIOM-WF-READBACK`: the limits Wireframe reports for a constructed
  profile are the limits it enforces. Source: Wireframe's enforcement-point map
  (Wireframe task 21.8.10, undelivered). Dependent boundary: the read-back
  tests in `EP-M5`.
- `AXIOM-RUST-INT`: `u64::checked_add` and `checked_mul` return `None`
  exactly on overflow. Source: the Rust standard library.
- `AXIOM-TOOLS`: the pinned Verus and Kani releases are sound for the
  features used. Kani's guarantee is conditional on its harness assumptions.
- `AXIOM-SCHEMA`: `docs/contracts/resource-policy.schema.json` is the
  intended structural contract. The conformance test checks that the typed
  draft and the schema agree on the tested corpus only. One known difference:
  JSON Schema's `integer` accepts `1.0`, which a `u64` field does not.

### Methods per obligation

- Obligation: `INV-SOUND`, `INV-COMPLETE`, `INV-EXACT` at the public
  boundary. Method: parameterized `rstest` table plus `proptest` differential
  test against the oracle. Rationale: the clauses are a finite contract over a
  broad input space; the table documents each boundary, the property test
  covers combinations. Domain: 44 table rows, one each side of every clause
  boundary except R5b's inside row, plus two rows for R5b's joint boundary;
  generated drafts in the classes below. Artefact: `tests/policy/validation.rs`,
  `tests/policy/properties.rs`, `tests/policy/oracle.rs`. Evidence: the
  focused command in `Concrete steps`; an assertion failure against a stub
  before `EP-M3`; green after. Non-vacuity: the oracle shares no code with the
  kernel. Each property counts valid drafts and violated clauses and fails if
  valid drafts are fewer than one in five (`valid * 5 >= total`, to avoid the
  denied integer division) or if any clause is never violated. Negative
  control: change `>=` to `>` in R7a in the kernel; the table row for the
  example profile, which meets R7a with equality, must fail, and so must the
  property, because class (b) starts from tight drafts. Revert.
- Obligation: `INV-TOTAL`.
  Method: Kani bounded model checking, harness `verify_total`. Rationale: the
  kernel is loop-free integer code, so every `u64` input is within reach
  without an unwind bound, and the harness runs the code that ships. Domain:
  every field symbolic over the full `u64` range, no assumption. Artefact:
  `src/policy/kani.rs`. Evidence: `SUCCESSFUL`; it also asserts that a result
  without a structural finding contains no overflow finding. Required covers,
  each `SATISFIED`: an overflow finding is produced; an `Ok` is produced; a
  relation finding is produced. Non-vacuity: the three covers. Negative
  control: replace `checked_mul` with a plain `*` in R7a; the harness must
  report an arithmetic-overflow failure. Revert.
- Obligation: refinement of the six arithmetic clauses (R1a, R1b, R6, R7a,
  R8, R9d) to the oracle. Method: Kani, one harness per clause
  (`verify_clause_r1a`, and so on). Rationale: these are the clauses where
  machine and mathematical arithmetic can differ. The other 17 clauses are
  single comparisons, for which Kani adds nothing over the table. Domain: the
  clause's operands symbolic, under `kani::assume` of the structural range
  `1..=MAX`. By `L-RANGE` this is the only domain in which the verdict matters;
  outside it the result is already an error. Artefact: `src/policy/kani.rs`,
  with the oracle shared through `#[path = "../../tests/policy/oracle.rs"]` so
  that there is one transcription. Evidence: each harness `SUCCESSFUL`; covers
  `clause_holds` and `clause_fails` each `SATISFIED`. Non-vacuity: the two
  covers. Negative control: drop `+ DELIM` from R7a in the kernel;
  `verify_clause_r7a` must fail on the equivalence assertion. Revert. Residual
  gap and measured-intractable protocol: if `cargo kani` cannot compile the
  crate, or a harness breaches the resource tolerance, record the command, wall
  time, and peak memory in the harness inventory, state the narrowed or absent
  claim there, and rely on the differential property test for that clause. Do
  not relaunch a killed harness detached.
- Obligation: `L-RANGE`, `L-R5B-IMPLIED`, `L-PROTECTED-BYTES`,
  `L-HOST-AGGREGATE`, `L-FRAME-FITS`, `L-MARGINS`, `L-WITNESS`. Method: Verus
  proof over the abstract model. Rationale: these hold for all integers. Two
  need nonlinear reasoning about products of up to three symbolic values, which
  bounded checking handles poorly and sampling cannot establish. Later tasks
  (2.1.1, 2.2.3) rely on them: a counterexample would be a deadlock or a
  fabricated overload. Domain: all policies, unbounded integers. Artefact:
  `verus/resource_policy.rs` and sibling files; `make verus`. Evidence: every
  function verified with zero errors, in the no-cheating mode if the pinned
  release supports it. Non-vacuity: `L-WITNESS` shows the antecedent `V(p)` is
  inhabited without assuming it. Negative control: drop the `+ 1` from R6 in
  the model; `L-PROTECTED-BYTES` must fail to verify. Revert. Audit for
  `assume`, `admit`, and `external_body`; none is permitted. Residual gap: the
  Verus model and the test oracle are two transcriptions of Table 2. To narrow
  the gap, the `L-WITNESS` policies are the same literals as the table rows,
  and a tooling test compares the two lists. That is sampled evidence of
  agreement, not a proof of it.
- Obligation: `INV-PROFILE-EXACT`.
  Method: an exhaustive `match` over `PolicyField` in the mapping (so a new
  field cannot be forgotten), plus `proptest` read-back against the real
  Wireframe profile for generated valid policies. Rationale: under `D7` the
  mapping is the identity, so a formal proof would be artificial (`D12`). The
  hand-off is third-party and is tested at its real interface. Artefact:
  `src/admission/profile.rs`, `tests/policy/profile.rs`. Non-vacuity: negative
  control: map `reserve.egress_control_items` to one less than the policy
  value; the read-back property must fail. Revert.
- Obligation: `INV-IMMUTABLE`.
  Method: `trybuild` compile-fail tests. Rationale: this is a compile-time
  contract. Domain: three failing fixtures (struct-literal construction of
  `ResourcePolicy`, assignment to one of its fields,
  `ResourcePolicyDraft::default()`), and one passing fixture. Artefact:
  `tests/compile_policy.rs`, `tests/ui/policy_*.rs`. Evidence: `make test-ui`
  passes. Non-vacuity: the passing fixture builds a policy through `try_from`
  and asserts `Send + Sync`, so the failures are not caused by a broken import.
- Obligation: `INV-NOCLAMP`.
  Method: `proptest` property that every accessor of an accepted policy equals
  the draft's field. Artefact: `tests/policy/properties.rs`. Non-vacuity:
  negative control: make one accessor return one less than the stored value;
  the property must fail. Revert.
- Obligation: stable diagnostics.
  Method: `insta` snapshots of `PolicyError` rendering, one per violation
  variant, each paired with assertions on rule and field identifiers.
  Rationale: the error has several variants whose text operators read. Artefact:
  `tests/policy/snapshots.rs`, `tests/snapshots/`.

Generated classes for the property tests: (a) valid drafts built
constructively, by choosing free fields and deriving dependent fields at or
above their minimum, with a deliberate share of tight drafts; (b) boundary
drafts, a tight draft with one field moved by one across the tight clause; (c)
hostile drafts, any `u64` including 0, 1, `MAX`, `MAX + 1`, and `u64::MAX`.
Constructive generation avoids rejection sampling. The example profile is a
fixed seed case. Failure persistence is configured explicitly
(`FileFailurePersistence::WithSource`), because the default finds no `lib.rs`
above an integration test; the regression files are committed.

### Formal verification decision

Verus is warranted for the model lemmas: they are contractual, unbounded, and
partly nonlinear. Kani is warranted for the kernel's arithmetic: the claim
concerns the shipped code path and is loop-free. Neither is warranted for
diagnostics formatting, field plumbing, the `serde` derive, or the profile
mapping (`D12`); conventional tests cover those. The Wireframe boundary remains
an axiom tested at its real interface. Tests cover every executable path that
the proofs reason about, including the public boundary that no proof touches.
Both tools are subject to `OD-6`.

### Suggested BDD features

Behaviour-driven development (BDD) scenarios use `rstest-bdd`. Path:
`tests/features/resource_policy.feature`, bound in `tests/policy/bdd.rs`. For a
library with no binary, these public-interface scenarios, together with the
profile scenario, are the end-to-end boundary.

```gherkin
Feature: Resource policy validation
  Scenario: A host converts a coherent configuration
    Given the example resource policy
    When the host converts it into a validated policy
    Then the conversion succeeds
    And the validated inbound frame limit is 1048576 bytes

  Scenario: An ingress buffer cannot hold one maximum frame
    Given the example resource policy
    And the field "buffers.ingress.bytes" is 1048577
    When the host converts it into a validated policy
    Then the conversion fails with exactly rule "R1a"

  Scenario: A disabled limit is refused
    Given the example resource policy
    And the field "deadlines_ms.write" is 0
    When the host converts it into a validated policy
    Then the conversion fails because "deadlines_ms.write" is zero

  Scenario: An unlimited sentinel is refused, not clamped
    Given the example resource policy
    And the field "global.max_owned_payload_bytes" is 18446744073709551615
    When the host converts it into a validated policy
    Then the conversion fails because "global.max_owned_payload_bytes" exceeds 2147483647

  Scenario: Every violation is reported together
    Given the example resource policy
    And the field "connection.max_routes" is 8
    And the field "reserve.terminal_event_items" is 8
    When the host converts it into a validated policy
    Then the conversion fails with exactly rules "R4c" and "R8"

  Scenario: A validated policy becomes a Wireframe profile
    Given a validated example resource policy
    When Magitek builds its reservation profile
    Then every profile limit equals the policy's limit
```

The first five scenarios trace to `REQ-STRUCT`, `REQ-REL`, `REQ-NOCLAMP`, and
`REQ-HOSTCONV` in `EP-M3`; the last traces to `REQ-PROFILE` in `EP-M5`. In the
fourth scenario the relational clauses still evaluate: R9d and R3 hold, so the
only finding is the structural one.

## Plan of work

Each milestone follows the same delivery discipline. Write the failing test or
lemma first and record its failure in `Artefacts and notes`. Make it pass.
Refactor. Run the full gate sequence. Commit each coherent step as a checkpoint
whose message ends with the line `[skip ci]`, and push. The commit that
completes a milestone omits that line, so that hosted CI runs once per
milestone. Update this plan's `Progress`, `Surprises & discoveries`, and
`Decision log` in the same commits.

### `EP-G0` Wireframe entry gate

This is a check, not work. It passes when all of these hold: Wireframe roadmap
task 21.8.1 is checked on Wireframe's `main`; its prerequisites 21.1.1 and
21.1.3 are checked, or the Wireframe roadmap no longer lists them; the owner
has named the commit to pin; and that commit exposes a public, documented
policy-validation interface. Re-check with the commands in `Concrete steps`.
While it fails, this plan's status is `BLOCKED` once approved.

### `EP-M1` Wireframe pin and policy-validation qualification record

Assigned: `GAP-WF`, `GAP-OWNERSHIP`, `REQ-ACP-LOCAL`. Requires `EP-G0`. This
milestone is ADR 0001 migration step 2. It is partly a prototype: its probe
code is deleted, and its record is kept.

Add `wireframe` to `Cargo.toml` as an exact Git revision, with a comment citing
ADR 0001. In a scratch test, build Wireframe's validated profile from the
example policy and from three invalid policies. Write
`docs/wireframe-qualification.md` and index it in `docs/contents.md`. The
record states: the revision; the integer type and width of each limit; the
error type and whether it reports one failure or all; which clauses of Table 2
Wireframe checks itself; how an adapter declares protected obligations; whether
a profile's limits can be read back; and, for every policy field, its Wireframe
counterpart and enforcement point, any conservative overcharge, any memory
outside the ledger, or the reason it is excluded. Update
`docs/developers-guide.md`, which says the library has no runtime dependencies.

Go/no-go: proceed only if every Magitek field maps to a Wireframe limit of
equal value or to a recorded exclusion, and Wireframe accepts the example
policy. Otherwise record a deviation in `Decision log`, set the status to
`BLOCKED`, and stop. If the owner chose option 2 of `OD-5`, proceed only if
Wireframe's errors map one-to-one onto clauses.

### `EP-M2` Executable specification and generated cases

Assigned: `REQ-GENERATED`, `GAP-TOOLING`. Independent of Wireframe.

First, a lint probe: add the authorized development dependencies and one
trivial test using each macro family (`rstest`, `proptest!`, an `rstest-bdd`
scenario, a `googletest` matcher), and run `make lint`. A denied lint that
cannot be satisfied without suppression stops the work.

Create one integration test crate, `tests/policy/main.rs`, with submodules. One
crate avoids the dead-code warnings that a `tests/support` module shared
between several crates would raise under `-D warnings`. Add
`tests/policy/oracle.rs`: Table 2 over `u128` with checked operations, one
function per clause returning holds, fails, or overflows. Add
`tests/policy/strategies.rs` with the three generated classes, and
`tests/policy/cases.rs` with the boundary table as `(clause, field, value)`
mutations of the example profile, which is read with `include_str!` directly
from `docs/contracts/resource-policy.example.json` so that it cannot drift.
There are no per-clause fixture files.

Add `tests/policy/contract.rs`. Its tests assert that the example and each
mutated case conform to, or are rejected by,
`docs/contracts/resource-policy.schema.json` as expected; that the oracle
classifies each table row as the row states; and that the generators meet their
class proportions.

Red: write the classification test against a stub oracle that returns "holds"
for everything, and observe assertion failures. Green: implement the oracle.
Delete `tests/stub.rs` in the commit that adds the first real test, and update
`docs/developers-guide.md` and `docs/repository-layout.md`, which name it.

### `EP-M3` Validated policy type

Assigned: `REQ-STRUCT`, `REQ-REL`, `REQ-OVERFLOW`, `REQ-NOCLAMP`,
`REQ-IMMUTABLE`, `REQ-HOSTCONV`, `GAP-USERDOC`. Requires `EP-M1` and `EP-M2`,
and answers to `OD-2`, `OD-3`, and `OD-5`.

Create `src/policy/` as laid out in `Interfaces and dependencies`. The
structural pass parses each field into a `NonZeroU32` with `u32::try_from` and
`NonZeroU32::new`, mapping each failure to a finding. The relational kernel
reads the raw values and implements each clause as its own small function,
collected in a table that one loop iterates, which keeps every function inside
the Clippy thresholds. Deny `clippy::arithmetic_side_effects` in
`[lints.clippy]`, and add the `wrapping_*` and `saturating_*` integer methods to
`disallowed-methods` in `clippy.toml`; if a test macro expansion makes the
crate-wide lint unworkable, apply it as an inner attribute on the policy and
admission modules instead and record why.

Red: add `tests/policy/validation.rs`, `properties.rs`, `bdd.rs` with the
feature file, `snapshots.rs`, and `tests/compile_policy.rs` with its fixtures,
against a stub `try_from` that accepts everything; observe assertion failures.
Green: implement the structural pass, kernel, error, and validated type.
Refactor.

Tests use `googletest` matchers for assertions on violation lists and
`pretty_assertions` for whole-value equality. Accept snapshots by running the
focused command with `INSTA_UPDATE=always`, then reviewing the diff; add
`*.snap.new` to `.gitignore`. Doctests use the hidden-setup pattern from
`docs/rust-doctest-dry-guide.md`, with one shared example draft.

In the same milestone: remove `allow-no-mutants: true` from
`.github/workflows/mutation-testing.yml`; add ADR 0004
(`docs/adrs/adr-0004-validate-resource-policy-in-magitek.md`, status
"Proposed") recording `D3` to `D11` and the answers to `OD-2` and `OD-5`; amend
design §5.2 for the rule 10 deferral, the readings in `D9`, and the clause
ownership; create `docs/users-guide.md`; and update `docs/developers-guide.md`,
`docs/repository-layout.md`, `docs/contents.md`, and `README.md`. If the
`serde` feature exists, also run `cargo check --all-targets` without features,
because every gate uses `--all-features`.

### `EP-M4` Proof tooling and proofs

Assigned: `REQ-OVERFLOW`, `GAP-TOOLING`. Requires `EP-M3` and acceptance of
`OD-6`, and an answer to `OD-4`.

Follow the on-ramps in the `verus` and `kani` skills. Add
`tools/rust-prover-tools/REF`, `tools/verus/VERSION`, `tools/verus/SHA256SUMS`,
`tools/verus/README.md`, and `tools/kani/VERSION`, choosing the newest releases
at that time and recording them here. Add Makefile targets `install-verus`,
`verus`, `install-kani`, `kani-check`, `kani`, and `kani-full`, each delegating
to `prover-tools`, and none reachable from `make all`, `make test`, or
`make lint`. Add `cfg(kani)` to `unexpected_cfgs`. Add contract tests for the
pins and recipes under `tests/tooling/`, with docstrings, because `interrogate`
requires full coverage.

First step: `make kani-check`, then a compile probe of the crate under Kani
(code generation only, using whichever flag the pinned release provides). If
the crate does not compile under Kani's toolchain, apply the
measured-intractable protocol.

Write the Verus files, stating each lemma first and observing it unproved, then
proving it. Defer trigger choices, helper lemmas, and nonlinear tactics until
the verifier reports the actual conditions. Write `src/policy/kani.rs` with
`verify_total` and the six clause harnesses. Add the harness inventory and
proof inventory to `docs/developers-guide.md` in this milestone: name, module,
domain, assumptions, required covers, wall time, peak memory, what is proved,
and what is not. Exclude `src/policy/kani.rs` from `cargo-mutants`. Add
`.github/workflows/formal.yml`, scheduled and manually dispatched, running
`make verus` and `make kani-full`; extend the workflow contract tests. It is
not a required pull-request check. No target is added before its proofs exist,
so no gate is ever vacuously green.

### `EP-M5` Wireframe reservation profile conversion

Assigned: `REQ-PROFILE`, `REQ-WF-CONFINED`. Requires `EP-M3`.

Create `src/admission/` with `profile.rs`. Define the opaque
`ReservationProfile`, which privately holds Wireframe's validated profile, and
`impl TryFrom<&ResourcePolicy> for ReservationProfile`. The mapping is an
exhaustive `match` over `PolicyField`. Declare Magitek's protected obligations
to Wireframe as the design states them: one per outgoing request, incoming
request, and active prompt, plus one for the connection. A Wireframe refusal
becomes a `ProfileError` carrying a bounded Magitek-owned category; it never
carries a Wireframe type.

Red, then green: `tests/policy/profile.rs` with the read-back property, the
agreement test (every generated valid policy builds a profile), a compile-pass
check that `ReservationProfile` is `Send + Sync`, and the last BDD scenario.
Record in `docs/wireframe-qualification.md` that the agreement test and the
ownership table are mandatory re-qualification artefacts for every later pin
change (ADR 0001 step 4).

### `EP-M6` Documentation and delivery closure

Assigned: closure of every trace link. Correct the prerequisite statement in
design §3.3. Reference ADR 0004 from design §5.2. Complete
`docs/users-guide.md` and `docs/developers-guide.md` (reuse policy for the
policy module, test layout, proof commands). Mark roadmap task 1.1.2 complete,
with its evidence. Search for stale claims with
`grep -rn "no dependencies\|no runtime dependencies\|stub" docs README.md`,
ignoring completed plans. Run every gate, then reconcile
`Outcomes & retrospective`.

## Milestones and plateaus

- `EP-M1`. Outcome: Wireframe pinned and qualified for policy validation.
  Requirements: `GAP-WF`, `GAP-OWNERSHIP`. Evidence: the record exists, the
  go/no-go rule passes, and the owner signs it off. Conformance: ADR 0001 step
  2 met; Git revision only; no Wireframe type public; trace links current.
  Recovery: revert the commits, which restores `Cargo.toml`, `Cargo.lock`, and
  the guide. Remaining gaps: no validator. Compatibility: none.
- `EP-M2`. Outcome: an executable specification and generated cases.
  Requirements: `REQ-GENERATED`, `GAP-TOOLING`. Evidence: `contract` tests
  pass. Conformance: no production code; design unchanged; dependencies as
  authorized. Recovery: revert, which restores `tests/stub.rs` and the two
  guides. Remaining gaps: no validator. Compatibility: none.
- `EP-M3`. Outcome: hosts can validate a policy. Requirements: `REQ-STRUCT`
  to `REQ-HOSTCONV`, `GAP-USERDOC`. Evidence: all `policy` tests and
  `make test-ui` pass. Conformance: rules 1–9 enforced by Magitek alone; rule
  10 documented as deferred; `src/policy/` free of Wireframe; public interface
  as listed; design §5.2 and ADR 0004 agree with the code. Recovery: revert; no
  caller exists. Remaining gaps: proofs, profile. Compatibility: none.
- `EP-M4`. Outcome: pinned provers, verified lemmas, and passing harnesses.
  Requirements: `REQ-OVERFLOW`. Evidence: `make verus` and `make kani` pass;
  inventories written. Conformance: no trusted proof body; targets outside
  `make all`; every negative control applied and reverted. Recovery: revert;
  proofs are separate files. Remaining gaps: profile. Compatibility: none.
- `EP-M5`. Outcome: a validated policy yields a Wireframe profile.
  Requirements: `REQ-PROFILE`, `REQ-WF-CONFINED`. Evidence: `profile` tests
  pass. Conformance: every mapped limit equal; Wireframe confined to
  `src/admission/`; no Wireframe type public. Recovery: revert to `EP-M3` or
  `EP-M4`. Remaining gaps: documentation. Compatibility: none.
- `EP-M6`. Outcome: documentation, ADR, and roadmap agree with the code.
  Requirements: all trace links. Evidence: every gate passes. Conformance: no
  stale claim found; roadmap changed only here. Recovery: revert; documentation
  only. Remaining gaps: rule 10 (task 2.2.3), runtime enforcement (phase 2).
  Compatibility: none.

## Concrete steps

All commands run from the repository root. Blocks begin with `set -e` and
`set -o pipefail`, so that a failing gate stops the sequence and `tee` cannot
hide its exit code.

Entry gate `EP-G0`, re-runnable at any time:

```sh
gh api repos/leynos/wireframe/commits/main --jq '.sha'
gh api repos/leynos/wireframe/contents/docs/roadmap.md --jq '.content' \
  | base64 -d | grep -nE '^- \[.\] 21\.(1\.1|1\.3|8\.1)\.'
```

Expected today: three lines beginning `- [ ]`. The gate needs `- [x]` on all
three and a commit named by the owner.

Focused test runs go through `make`, so that they use the gate's flags and do
not force a rebuild in the shared compile queue. A filter limits which tests
run, not what compiles: a broken test file fails every focused run.

```plaintext
EP-M2 red:   make test TEST_FLAGS="--all-targets --all-features \
               -E 'binary(policy) and test(/^contract::/)'"
             -> assertion failures naming misclassified table rows
EP-M2 green: same command -> all tests pass
EP-M3 red:   make test TEST_FLAGS="--all-targets --all-features \
               -E 'binary(policy)'"
             -> assertion failures: stub accepted an invalid draft
EP-M3 green: same command -> all pass; make test-ui -> pass
EP-M4 red:   make verus -> lemmas report unproved postconditions
EP-M4 green: make verus -> every function verified, 0 errors;
             make kani  -> 7 harnesses SUCCESSFUL, all covers SATISFIED
EP-M5 green: make test TEST_FLAGS="--all-targets --all-features \
               -E 'binary(policy) and test(/^profile::/)'" -> all pass
```

Full gate sequence, in this order, before every commit that changes code, and
before every milestone commit:

```sh
set -e; set -o pipefail
P=$(get-project); B=$(git branch --show-current)
for gate in check-fmt lint typecheck test test-ui test-tooling \
    test-workflow-contracts audit coverage markdownlint nixie; do
  make "$gate" 2>&1 | tee "/tmp/$gate-$P-$B.out"
done
```

Proof gates, separate from the ordinary gates, from `EP-M4` onward. Each Kani
harness runs alone under a memory and time cap:

```sh
set -e; set -o pipefail
P=$(get-project); B=$(git branch --show-current)
make verus 2>&1 | tee "/tmp/verus-$P-$B.out"
systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 -- \
  timeout --kill-after=30s 20m \
  make kani KANI_FLAGS="--harness verify_total --exact" \
  2>&1 | tee "/tmp/kani-verify_total-$P-$B.out"
```

Repeat the last command for each clause harness.

Host-only and human-only checks: installing the provers downloads binaries and
needs the owner's approval; the owner delivers and names the Wireframe
revision; hosted CI must be green on the pull request before merge. Rust
compilation on the shared host queues behind the compile-admission supervisor;
a queued build is not a failure and must not be bypassed.

## Validation and acceptance

The work is accepted when a reviewer can observe all of the following:

- Converting the example profile succeeds, and each accessor returns the
  value in `docs/contracts/resource-policy.example.json`.
- For each clause in Table 2 except R5b, a draft one step inside the
  boundary is accepted, and a draft one step outside is refused with exactly
  that clause's identifier and the two compared values. For R5b, the draft one
  step outside is refused with exactly R1b and R5b.
- A zero in any field, a value above 2,147,483,647, and a `schema_version`
  other than 1 are each refused with a structural finding naming the field.
- A draft whose arithmetic overflows `u64` is refused with an overflow
  finding, and nothing panics.
- Code that builds `ResourcePolicy` by struct literal, assigns to its
  fields, or calls `ResourcePolicyDraft::default()` does not compile.
- A validated policy builds a Wireframe profile whose every reported limit
  equals the policy's.
- No Wireframe type appears in `src/policy/` or in any public signature.
- If `OD-6` is accepted: `make verus` verifies every lemma with no trusted
  body, and `make kani` passes every harness with its covers satisfied, or the
  harness inventory records a measured, narrowed claim.
- Each negative control in `Verification plan` was applied, failed for the
  stated reason, and was reverted. Its transcript is in `Artefacts and notes`
  and in the pull request description.

Quality criteria:

- Tests: `make test`, `make test-ui`, and `make test-tooling` pass.
- Verification: every `INV-*` and `L-*` obligation is discharged by its
  stated method, or recorded as an explicit residual gap.
- Lint and typecheck: `make check-fmt`, `make lint`, and `make typecheck`
  pass with no suppression added.
- Supply chain: `make audit` passes with the new dependencies.
- Documentation: `make markdownlint` and `make nixie` pass.
- Performance: none. Validation is a fixed number of integer operations.
- Security: no secret, path, or host value appears in an error; diagnostics
  contain only field identifiers, rule identifiers, and integers.

## Idempotence and recovery

Every step is re-runnable. Gates and proofs do not modify tracked files, except
`make fmt`, snapshot acceptance, and `trybuild` regeneration, which are
deliberate and reviewed. If a milestone fails part-way, revert its commits; no
milestone migrates data or changes a deployed interface. Temporary faults
introduced as negative controls must be reverted before any commit; confirm with
`git status --short` and `git diff --stat`, and delete any
`proptest-regressions` entry or `.snap.new` file the fault produced. If `/tmp`
or the disk fills, stop and tell the owner.

## Artefacts and notes

Reconnaissance observations, 2026-12-17:

```plaintext
magitek origin/main:   22f7140a2667d53acc5afd97bdf0bf4c2d8897c3
wireframe main:        edbfb63980f79758085d2f8d73c939d0f6e4532d
wireframe roadmap:     - [ ] 21.8.1. Implement immutable, expressive
                       resource-policy validation.
                         - Requires 21.1.1 and 21.1.3.   (both unchecked)
wireframe RFC 0007:    Status: proposed
```

The example profile against Table 2, computed by hand and recomputed
independently in review:

```plaintext
R1b  4194304   >= 262272 + 1048576 + 2 = 1310850
R6   64        >= 32 + 16 + 8 + 1      = 57
R7a  262272    == 64 * (4096 + 2)        (met with equality)
R8   9         == 8 + 1                  (met with equality)
R9d  268435456 >= 64 * 262272          = 16785408
```

All other clauses hold with margin. R7a and R8 make the example a tight draft.

Crate versions seen on crates.io on 2026-12-17, to re-check at execution:
`rstest` 0.29.1, `rstest-bdd` 0.6.0, `proptest` 1.12.0, `insta` 1.49.0,
`googletest` 0.14.4, `pretty_assertions` 1.4.1, `trybuild` 1.0.128, `thiserror`
2.0.21, `serde` 1.0.230, `serde_json` 1.0.157, and `jsonschema` 0.66.1.

Signposts. Documents: `docs/polonius.md`,
`docs/reliable-testing-in-rust-via-dependency-injection.md`,
`docs/rust-testing-with-rstest-fixtures.md`, `docs/rust-doctest-dry-guide.md`,
`docs/rstest-bdd-users-guide.md`, `docs/documentation-style-guide.md`, and
`docs/context.md`. Skills: `rust-router`, `rust-types-and-apis`, `rust-errors`,
`rust-unit-testing`, `proptest`, `kani`, `verus`, `rust-verification`,
`nextest`, `arch-decision-records`, `codegraph-mcp`, and `execplans`. Use the
`codegraph` tools for code navigation once the crate has code.

## Interfaces and dependencies

The policy module owns policy representation and validation. Reuse policy:
every other module obtains limits only through `&ResourcePolicy` accessors. No
module re-parses a draft, re-derives a relation, or keeps a second copy of the
clauses. `src/admission/profile.rs` is the only place that maps Magitek fields
to Wireframe limits, and the only place in this task that names a Wireframe
type.

Layout, grouped by policy group so that no file nears 400 lines:
`src/policy/mod.rs`, `connection.rs`, `frame.rs`, `buffers.rs`, `reserve.rs`,
`deadlines.rs`, `global.rs` (each holding that group's draft struct, validated
view, and accessors), `field.rs`, `rule.rs`, `units.rs`, `structural.rs`,
`relational.rs`, `error.rs`, and `kani.rs` (under `#[cfg(kani)]`); then
`src/admission/mod.rs` and `profile.rs`.

Public interface at the end of `EP-M5`. Names may change in review; the set of
items may not grow without escalation.

```rust
/// Unvalidated host-supplied values. Public fields; no `Default`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ResourcePolicyDraft {
    pub schema_version: u64,
    pub connection: ConnectionDraft,
    pub frame: FrameDraft,
    pub buffers: BuffersDraft,   // contains three `StageDraft` values
    pub reserve: ReserveDraft,
    pub deadlines_ms: DeadlinesDraft,
    pub global: GlobalDraft,
}

/// A validated, immutable policy. Private fields; accessors only.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ResourcePolicy { /* private */ }

impl ResourcePolicy {
    pub const SCHEMA_VERSION: u64 = 1;
    pub const MAX_LIMIT: u32 = 2_147_483_647;
    pub const fn connection(&self) -> &ConnectionLimits;
    pub const fn frame(&self) -> &FrameLimits;
    pub const fn buffers(&self) -> &BufferLimits;  // stages: `StageLimits`
    pub const fn reserve(&self) -> &ReserveLimits;
    pub const fn deadlines(&self) -> &Deadlines;
    pub const fn global(&self) -> &GlobalLimits;
}

impl TryFrom<ResourcePolicyDraft> for ResourcePolicy {
    type Error = PolicyError;
}

/// Every violation found, in a fixed order. Never empty.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PolicyError { /* Box<[PolicyViolation]> */ }

impl PolicyError {
    pub fn violations(&self) -> &[PolicyViolation];
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PolicyViolation {
    UnsupportedSchemaVersion { found: u64 },
    ZeroLimit { field: PolicyField },
    AboveMaximum { field: PolicyField, value: u64 },
    Relation { rule: PolicyRule, left: u64, right: u64 },
    ArithmeticOverflow { rule: PolicyRule },
}

/// One identifier per schema field; displays as the dotted schema path.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum PolicyField { /* 41 variants */ }

/// One identifier per clause of Table 2; displays as "R1a", "R7b", ...
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum PolicyRule { /* 23 variants */ }

impl PolicyRule {
    pub const fn fields(self) -> &'static [PolicyField];
}

/// Opaque profile for the admission layer. No Wireframe type is exposed.
pub struct ReservationProfile { /* private */ }

impl TryFrom<&ResourcePolicy> for ReservationProfile {
    type Error = ProfileError;
}
```

`PolicyField` and `PolicyRule` implement `Display` and a
`const fn as_str(self) -> &'static str`. The unit types `ItemCount`,
`ByteCount`, `NodeCount`, and `Depth` are `Copy` tuple structs over
`NonZeroU32` with a `const fn get(self) -> u32`; deadline accessors return
`core::time::Duration`. `PolicyError` and `ProfileError` implement
`std::error::Error` through `thiserror`. `ReservationProfile` exposes a
read-back accessor in Magitek units, whose exact signature `EP-M1` fixes from
the delivered Wireframe interface. Every public value type is `Send + Sync`.
The draft is not `Copy`: it is about 336 bytes.

`schema_version` stays in the draft because the draft mirrors the schema
one-to-one; moving it out was considered and rejected as a second place where
the schema's shape would have to be kept in step.

If `OD-3` is accepted, the draft structs derive `serde::Deserialize` under the
`serde` feature with `deny_unknown_fields` and no defaults. Negative,
fractional, or oversized JSON numbers then fail with the deserializer's error
before `PolicyError` is involved; the user's guide says so.

Dependencies: runtime `thiserror` (caret), `wireframe` (exact Git revision from
`EP-G0`), and optionally `serde` (caret, feature `serde`). Development:
`rstest`, `rstest-bdd`, `rstest-bdd-macros`, `proptest`, `insta`, `googletest`,
`pretty_assertions`, `trybuild`, `serde_json`, and `jsonschema`, all with caret
requirements. No environment variable is read, so no `mockable` seam is needed,
and no file is read at run time, so `cap_std` is not needed.

Out of scope: runtime reservation, admission, and ledgers (tasks 2.1.1 and
2.1.2); framing and decoding (2.2.1, 2.2.2); rule 10 (2.2.3, subject to
`OD-2`); metrics for each field, which arrive with their enforcement points;
default policy values and the largest supported frame (design §13);
`ClientBuilder` and every other item of design §10.1; any configuration loader;
any ACP session behaviour; any change to the policy schema; and any edit to the
roadmap, design, or ADRs during planning.

## Revision note

- 2026-12-17: initial draft. It recorded that the Wireframe entry gate is
  unmet and listed the owner decisions that precede implementation.
- 2026-12-17: revised after a four-reviewer community-of-experts review.
  The gate now includes its prerequisites, and pinning and qualification became
  the first milestone. Policy validation no longer calls Wireframe; the
  hand-off moved to `src/admission/` with an exact mapping. Three lemmas that
  restated clauses were removed, `L-R5B-IMPLIED` and the known non-property
  were added, and the profile proof was dropped as artificial. The Kani plan
  gained defined overflow semantics, reachable covers, and enforced resource
  caps. Tests moved to one integration crate with a mutation table instead of
  per-clause fixture files. Budgets were re-based from 3,200 to 4,800 code
  lines after counting documented public items. The recommendation to start
  work before the gate was withdrawn, and owner decisions `OD-2`, `OD-5`, and
  `OD-6` were added. Milestones were renumbered in execution order. No
  implementation has started, so no remaining work is invalidated.
