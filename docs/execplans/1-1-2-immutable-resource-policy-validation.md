# 1.1.2 Implement immutable resource-policy validation

This ExecPlan (execution plan) is a living document. The sections `Constraints`,
`Tolerances`, `Risks`, `Progress`, `Surprises & discoveries`, `Decision log`,
`Outcomes & retrospective`, `Conformance basis`, and `Verification plan` must
be kept up to date as work proceeds.

Status: DRAFT (awaiting owner approval; the Wireframe entry gate `EP-G0` is not
met at the inspected revisions, so approval alone does not unblock
implementation)

Branch: `1-1-2-immutable-resource-policy-validation`

Roadmap item: `1.1.2` in `docs/roadmap.md`.

## Purpose / big picture

Magitek is a Rust library that will act as a bounded client for stable Agent
Client Protocol (ACP) v1. "Bounded" means that every byte, frame, in-flight
request, callback, and waiting producer the library retains is charged against
a declared limit. Those limits arrive as one _resource policy_: 41 positive
integers in six groups (`connection`, `frame`, `buffers`, `reserve`,
`deadlines_ms`, and `global`), whose shape
`docs/contracts/resource-policy.schema.json` proposes.

Today the crate is an empty stub. A host application has no way to hand Magitek
a policy, and nothing checks that a policy is coherent. A JSON Schema can check
that each number is a positive integer, but it cannot check relations between
numbers. A policy can pass the schema and still be impossible to honour: for
example, an ingress buffer smaller than one maximum frame, or a protected
control reserve that consumes the whole egress budget.

After this work a host can build a plain `ResourcePolicyDraft` from its own
configuration, convert it with `ResourcePolicy::try_from(draft)`, and observe
one of two results. A coherent draft yields an immutable `ResourcePolicy` whose
limits can be read but never changed, and which converts into a Wireframe
reservation profile without weakening any limit. An incoherent draft yields a
`PolicyError` that names every violated rule and field, with no limit silently
clamped, defaulted, or disabled.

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

- Implementation begins only after the owner approves this plan. No standing
  instruction authorizes earlier execution.
- Entry gate `EP-G0` is a hard constraint. `docs/roadmap.md` blocks task 1.1.2
  on Wireframe roadmap task 21.8.1, and
  `docs/adrs/adr-0001-reuse-wireframe-for-budgeting-and-stream-parsing.md`
  (migration step 2) requires the Wireframe dependency to be pinned to a
  qualified revision or exact release before the task starts. Milestones
  `EP-M0`, `EP-M3`, `EP-M4`, and `EP-M5` must not start until `EP-G0` passes.
  Milestones `EP-M1` and `EP-M2` are independent of Wireframe, but may start
  before `EP-G0` only if the owner selects option B of owner decision `OD-1`.
- Do not implement a private replacement for a Wireframe mechanism. ADR 0001
  forbids a silent fallback; a replacement needs a superseding architectural
  decision record (ADR).
- Wireframe types must not appear in Magitek's public interface. Design §3.3
  keeps them inside the transport and admission modules.
- The core crate must not gain a configuration loader, storage engine,
  authentication client, or container runtime (roadmap task 1.1.1). The host
  owns configuration loading (design §2.2).
- ACP-specific rules stay in Magitek (roadmap task 1.1.2 success criterion).
- No limit may be clamped, defaulted, widened, or treated as unlimited.
  Violations fail construction.
- Validation is pure and synchronous. It must not allocate in proportion to a
  policy value, perform input or output, read the environment, or read a clock.
- Repository rules in `AGENTS.md` apply: no file longer than 400 lines; every
  module begins with a `//!` comment; public items carry Rustdoc with examples;
  no `unsafe`; no `.expect()` or `.unwrap()` in production code; lints are not
  silenced; every assertion carries a message; comments and documentation use
  en-GB-oxendict spelling; dependencies use caret requirements, except the
  documented exact Wireframe pin.
- `docs/polonius.md` applies to any borrow-sensitive accessor. Accessors on
  the validated policy return references or `Copy` values; do not add defensive
  clones.
- Do not introduce `assume`, `admit`, `external_body`, or any trusted proof
  body to make a proof pass. An unproved statement stays in this plan as
  unproved.
- Authorized new development dependencies: `rstest`, `rstest-bdd`,
  `rstest-bdd-macros`, `proptest`, `insta`, `googletest`, `pretty_assertions`,
  `trybuild`, `serde_json`, and `jsonschema`. Authorized new runtime
  dependencies: `thiserror`, and `wireframe` at the pin that `EP-G0` records.
  An optional `serde` runtime dependency behind a non-default `serde` feature
  is authorized only if the owner accepts `OD-3`. Anything else triggers the
  dependency tolerance.
- No source-compatibility machinery. The crate is unreleased (`0.1.0`,
  `publish = false`), so interfaces change atomically with their callers.
- Completed plans in `docs/execplans/` are historical and must not be edited.
- The roadmap checkbox for 1.1.2 changes only in `EP-M5`, after every
  acceptance item has evidence.

## Tolerances (exception triggers)

The comparison base is `origin/main` at
`22f7140a2667d53acc5afd97bdf0bf4c2d8897c3`. Budgets measure net lines
(additions minus deletions). This ExecPlan file is excluded from every count.
Generated files are excluded and listed separately: `Cargo.lock`, `typos.toml`,
and `tests/snapshots/*.snap`.

Count with these commands, run from the repository root:

```sh
git diff --numstat origin/main...HEAD -- 'src' 'tests' 'verus' 'scripts' \
  ':!tests/snapshots' ':!tests/fixtures'
git diff --numstat origin/main...HEAD -- 'Cargo.toml' 'Makefile' 'tools' \
  '.github' '.config' 'tests/fixtures' 'clippy.toml' 'typos.local.toml'
git diff --numstat origin/main...HEAD -- 'docs' 'README.md' \
  ':!docs/execplans'
```

Classification is whole-file. Rust, Python, Gherkin feature files, and Verus
sources are code. Manifests, the `Makefile`, tool pins, workflow files, and
JSON fixtures are configuration. Markdown outside `docs/execplans/` is
documentation.

- Files: more than 60 changed non-ExecPlan files stops the work.
- Code: more than 3,200 net lines stops the work.
- Configuration: more than 500 net lines stops the work.
- Documentation: more than 900 net lines stops the work.
- Interface: any public item beyond those in `Interfaces and dependencies`
  stops the work.
- Dependencies: any dependency beyond those authorized in `Constraints` stops
  the work.
- Architecture: stop if the delivered Wireframe interface cannot express a
  Magitek limit without weakening it, requires a Wireframe type in Magitek's
  public interface, or requires Magitek to reimplement a mechanism that ADR
  0001 assigns to Wireframe.
- Iterations: three failed attempts at the same gate or proof obligation
  stops the work.
- Time: a milestone that exceeds eight working hours stops the work.
- Proof resources: stop a Kani harness that exceeds 8 GiB or 20 minutes, and
  a Verus run that exceeds 10 minutes; apply the measured-intractable protocol
  in `Verification plan` instead of raising the cap.
- Ambiguity: stop when two readings of a design rule give different verdicts
  for some policy and this plan does not record the chosen reading.

Budget basis: the tree holds 4 lines of Rust source and one 14-line stub test,
so the estimate is built bottom-up from the interfaces below. About 900 lines
of production Rust across nine modules, 1,500 lines of tests and test support,
350 lines of proofs, and 150 lines of tooling tests give 2,900; the limit adds
roughly ten per cent. The only comparable history is
`docs/execplans/import-rust-template-repo-baseline.md`, whose budgets (3,500
code, 3,500 configuration, 15,000 documentation, 100 files) were never raised;
its revision notes record no increase. The second existing plan is
documentation-only and states no budget. There is therefore no evidence of
repeated underestimation to correct for, and no history for a product feature
of this kind.

## Risks

- Risk: Wireframe task 21.8.1 stays undelivered for a long period.
  Severity: high. Likelihood: high. Mitigation: `EP-G0` is explicit and cheap
  to re-check; `OD-1` lets the owner release Wireframe-independent work; the
  plan stays `BLOCKED` rather than building a private replacement.
- Risk: the delivered Wireframe interface differs from Request for Comments
  (RFC) 0007, which is still "proposed" and names no Rust types, integer
  widths, or error type. Severity: high. Likelihood: medium. Mitigation:
  `EP-M0` inspects the delivered interface before any conversion code is
  written, and has a go/no-go rule.
- Risk: Magitek and Wireframe both check the generic rules, and the two
  verdicts disagree. Severity: medium. Likelihood: medium. Mitigation: the
  rule-ownership record in `EP-M0`, and the differential property test of the
  composite validator against an independent oracle.
- Risk: the Kani equivalence harness is intractable because it multiplies
  two symbolic 64-bit values. Severity: medium. Likelihood: medium. Mitigation:
  one harness per rule, measured under a memory cap; the measured-intractable
  protocol narrows the claim and records the gap.
- Risk: Verus and Kani each bundle their own Rust toolchain, which differs
  from the repository's `nightly-2026-11-12` pin. Severity: low. Likelihood:
  high. Mitigation: proofs live in `verus/` as standalone files; Kani harnesses
  are confined to `#[cfg(kani)]` modules over plain integer code.
- Risk: the first `tests/compile_*.rs` target activates the `ui` nextest
  profile and `scripts/exclude-ui-targets.sh` for the first time. Severity:
  low. Likelihood: medium. Mitigation: `EP-M3` runs `make test-ui`,
  `make test-tooling`, and `make coverage` when it adds the target.
- Risk: `proptest` is used before roadmap task 1.2.6 formally selects the
  property-test tooling. Severity: low. Likelihood: certain. Mitigation:
  recorded as decision `D8` and in the new ADR, for task 1.2.6 to confirm or
  replace.
- Risk: snapshot tests churn when a diagnostic is reworded. Severity: low.
  Likelihood: medium. Mitigation: snapshot only the rendered `PolicyError`
  text, and pair each snapshot with semantic assertions on rule and field
  identifiers.

## Progress

- [x] (2026-12-17 17:08Z) Reconnaissance completed: repository conventions,
  design constraints, and the Wireframe contract inspected.
- [x] (2026-12-17) Initial draft written.
- [ ] Community-of-experts review applied.
- [ ] Plan approved by the owner, with `OD-1` to `OD-4` answered.
- [ ] `EP-G0` Wireframe entry gate passes.
- [ ] `EP-M1` Contract fixtures and executable specification.
- [ ] `EP-M2` Proof tooling and model proofs.
- [ ] `EP-M0` Wireframe pin, qualification record, and rule ownership.
- [ ] `EP-M3` Validated policy type and Magitek-owned rules.
- [ ] `EP-M4` Wireframe reservation profile conversion.
- [ ] `EP-M5` Documentation and delivery closure.

## Surprises & discoveries

- Observation: the Wireframe gate is unmet, and the prerequisites of the
  gating task are also unmet. Evidence: Wireframe `main` at
  `edbfb63980f79758085d2f8d73c939d0f6e4532d` (2026-12-17), `docs/roadmap.md`:
  tasks 21.1.1, 21.1.3, 21.8.1, 21.2.1, and 21.8.2 are unchecked. Impact: no
  milestone that touches Wireframe can start.
- Observation: RFC 0007 names no Rust type, integer width, or error type for
  a policy, a profile, or a resource unit, and never uses the phrase
  "reservation profile". Evidence: Wireframe
  `docs/rfcs/rfc-0007-budgets-scheduling-and-assembly.md` at the same revision,
  status "proposed". Impact: the conversion cannot be designed in detail now;
  `EP-M0` exists to close this.
- Observation: the design does not say which of rules 1–9 Wireframe supplies.
  Evidence: `docs/magitek-design.md` §5.2 says Wireframe supplies "the generic
  parent/child, reserve, and overflow checks", without a per-rule split.
  Impact: rule ownership is provisional until `EP-M0`.
- Observation: rule 10 cannot be decided in this task.
  Evidence: design §5.2 rule 10 needs "the selected schema/encoder"; roadmap
  task 1.2.6 selects it and task 2.2.3 states "the encoder validates maximum
  control-envelope fit, including escaped IDs". Impact: rule 10 is deferred; see
  `D5`.
- Observation: the roadmap assigns property-test tooling selection to task
  1.2.6, yet task 1.1.2 requires "generated boundary cases". Evidence:
  `docs/roadmap.md` tasks 1.1.2 and 1.2.6. Impact: see `D8`.
- Observation: `docs/users-guide.md` does not exist, although the
  documentation style guide treats it as canonical. Evidence: directory listing
  at the base revision. Impact: `EP-M5` creates it.
- Observation: Wireframe published `v0.4.0-alpha1` on 2026-12-02, after the
  design recorded 0.3.0 as the latest release. Evidence: GitHub releases for
  `leynos/wireframe`. Impact: none yet; task 21.8.1 is unchecked on `main`, so
  no release can contain it. The contents of the alpha were not inspected.
- Observation: Wireframe issue 929 is partly stale. It says harness tasks
  17.3.3 and 17.3.4 are unchecked; both are checked at the inspected revision.
  Its question on whether task 21.8.1 must wait for the Hotline and Modbus toy
  servers (task 21.1.1) is unanswered. Evidence: issue body and roadmap at the
  inspected revision. Impact: the answer decides how soon `EP-G0` can pass; see
  `OD-2`.

## Decision log

- D1. Decision: treat Wireframe task 21.8.1 as an entry gate (`EP-G0`) and
  write the plan so that work behind the gate is not started early. Rationale:
  the roadmap, ADR 0001, and Wireframe issue 929 all state the block. The
  rejected alternative, implementing every check in Magitek now, creates the
  second budget library that ADR 0001 exists to prevent. Date/Author:
  2026-12-17, planning agent.
- D2. Decision: separate Wireframe-independent contract, fixture, and proof
  work (`EP-M1`, `EP-M2`) from Wireframe-dependent work, and leave the choice
  to start it early to the owner (`OD-1`). Rationale: the specification of a
  coherent policy is Magitek's own and does not depend on Wireframe's
  interface, but the roadmap currently lists only tasks 1.1.3, 1.1.4, 1.2.1,
  and 1.2.7 as startable. Starting early without a recorded decision would be
  silent drift. Date/Author: 2026-12-17, planning agent.
- D3. Decision: expose two types, an unvalidated `ResourcePolicyDraft` with
  public fields and no `Default`, and a validated `ResourcePolicy` with private
  fields, no public constructor, and no mutator. Rationale: the type system
  then carries the "validated immutable policy" that design §10.1 passes to
  `ClientBuilder`. The rejected alternative, one type with a `validate` method,
  lets an unvalidated value reach the runtime. Date/Author: 2026-12-17,
  planning agent.
- D4. Decision: report every violation, in a fixed order, in one bounded
  `PolicyError`. Rationale: the rule set is finite (at most 42 structural and
  23 relational findings), so the diagnostic is bounded, and an operator fixes
  a profile in one pass. The rejected alternative, first failure only, hides
  overflow behind range findings and makes the result depend on check order.
  Date/Author: 2026-12-17, planning agent.
- D5. Decision: defer design rule 10 (control-envelope fit with the selected
  encoder) to roadmap task 2.2.3, and state in the type's documentation that
  `ResourcePolicy` attests rules 1–9 only. Rationale: no encoder is selected
  until task 1.2.6. ACP v1 request identifiers may be a string, a 64-bit
  integer, or null, and string escaping depends on the encoder, so any bound
  written now would be invented. Design §5.2 already says a syntactically valid
  profile cannot waive that obligation. Date/Author: 2026-12-17, planning agent.
- D6. Decision: the relational kernel takes raw `u64` values and uses checked
  arithmetic, while the structural check separately bounds each field by the
  schema maximum 2,147,483,647. Rationale: this makes "reject arithmetic
  overflow" a reachable, testable outcome instead of dead code, and lets lemma
  `L-RANGE` prove that overflow can never mask a verdict for an in-range
  policy. Date/Author: 2026-12-17, planning agent.
- D7. Decision: give each limit a direction. A _ceiling_ is weakened by
  raising it; a _reserve_ (protected minimum) is weakened by lowering it; a
  _deadline_ is weakened by lengthening it. Rationale: "without weakening a
  limit" is otherwise ambiguous for the `reserve` group, where a smaller
  converted value is the unsafe direction. This came from sketching lemma
  `L-NO-WEAKEN` before the API. Date/Author: 2026-12-17, planning agent.
- D8. Decision: use `proptest` for generated cases now, and record the choice
  as provisional for roadmap task 1.2.6 to confirm. Rationale: `AGENTS.md` names
  `proptest`, and the task cannot meet its success criterion without generated
  cases. Date/Author: 2026-12-17, planning agent.
- D9. Decision: read rule 2 as applying to each stage separately, and rule 9
  (shared bytes) as the shared owned-payload limit being at least the
  connection count multiplied by the control byte reserve (clause R9d in Table
  2). Rationale: these are the literal readings, and the example profile
  satisfies them. The stricter reading of rule 2, bounding the sum of the three
  stages, is not stated in the design. `EP-M5` records the reading in design
  §5.2. Date/Author: 2026-12-17, planning agent.
- D10. Decision: add no cross-field rule that the design does not state. In
  particular, add no ordering rule between deadlines. Rationale: design §5.2
  lists no deadline relation; inventing one would reject profiles the design
  accepts. The question is recorded as `OD-4`. Date/Author: 2026-12-17,
  planning agent.

Owner decisions required before or during execution:

- OD-1. May `EP-M1` and `EP-M2` start before `EP-G0` passes? Option A (the
  default, and what the roadmap says today): no; all work waits. Option B: yes;
  this needs a separate roadmap change that words the exception, because the
  planning change must leave the roadmap untouched. Recommendation: B, because
  those milestones add tests, fixtures, and proofs but no production validator,
  so they cannot duplicate Wireframe.
- OD-2. Which Wireframe revision or release is qualified for task 21.8.1?
  Only the owner, as Wireframe maintainer, can deliver task 21.8.1, answer
  issue 929's question about its prerequisites, and name the revision.
- OD-3. May the crate gain an optional, non-default `serde` feature that
  derives `Deserialize` for `ResourcePolicyDraft`? Recommendation: yes. A
  derive is not a configuration loader, and without it every host must copy 41
  fields by hand. If refused, `serde` stays a development dependency used only
  by tests.
- OD-4. Should the design gain relations between deadlines (for example,
  cancellation grace no longer than close), or a rule that the shared host
  budget keeps ordinary capacity after all protected reserves? Neither is in
  design §5.2. This plan implements neither.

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

The toolchain is `nightly-2026-11-12` (`rust-toolchain.toml`). Clippy denies
`unwrap_used`, `expect_used`, `indexing_slicing`, `integer_division`,
`cast_possible_truncation`, `cast_possible_wrap`, `missing_assert_message`, and
`missing_const_for_fn`, among others; `clippy.toml` sets cognitive complexity
9, at most 4 arguments, and at most 70 lines per function, and bans
`std::env::var`. `arithmetic_side_effects` is not denied.

The gates are Makefile targets:

- `make check-fmt` runs `cargo fmt --all -- --check` and `mdtablefix --check`.
- `make lint` runs `interrogate`, the YAML, Actions, and shell linters,
  `cargo doc`, `cargo clippy`, and `whitaker`.
- `make typecheck` runs `cargo check --all-targets --all-features`.
- `make test` runs `cargo nextest run` and then the doctests.
- `make test-ui` runs `tests/compile_*.rs` under the `ui` nextest profile. It
  is a no-operation today because no such file exists.
- `make test-tooling` runs the Python tooling tests.
- `make markdownlint` runs `markdownlint-cli2` and then `make spelling`.
- `make nixie` validates Mermaid diagrams.
- `make fmt` applies Rust and Markdown formatting.

There is no `kani`, `verus`, or formal target, and no `tools/kani` or
`tools/verus` pin. Hosted continuous integration (CI) in
`.github/workflows/ci.yml` runs the gates on pull requests;
`mutation-testing.yml` runs `cargo-mutants` daily.

The governing documents are:

- `docs/magitek-design.md` §5.1 (policy groups and units) and §5.2 (the ten
  cross-field rules), §3.3 (Wireframe reuse), and §10.1 (`ClientBuilder`
  accepts "a validated immutable policy").
- `docs/contracts/resource-policy.schema.json` and
  `docs/contracts/resource-policy.example.json`. Every field is an integer from
  1 to 2,147,483,647, and `schema_version` is the constant 1.
- `docs/adrs/adr-0001-reuse-wireframe-for-budgeting-and-stream-parsing.md`.
- `docs/adrs/adr-0002-support-application-owned-acp-host-ports.md`, which is
  "Proposed" and keeps host policy in application-owned ports.
- `docs/terms-of-reference.md` goals G1 (every retained resource has a
  declared limit) and G6 (claims are reviewable through evidence).

Terms used below:

- _Draft_: the unvalidated, host-supplied policy values.
- _Structural check_: a check on one field alone (non-zero, at most the
  schema maximum, schema version).
- _Relational check_: a check that relates two or more fields.
- _Disabled limit_: a zero, an absent value, or an "unlimited" sentinel such
  as `u64::MAX`.
- _Reservation profile_: this plan's name, taken from the roadmap, for
  whatever validated policy value Wireframe task 21.8.1 delivers. RFC 0007
  calls it a "validated profile" and does not name a type.
- _Oracle_: an independent reference implementation used only by tests,
  written with arithmetic too wide to overflow.

### Reconciliation of task status and dependencies

- Task 1.1.1 is checked, and the tree matches its evidence: documented
  commands exist and the crate declares no dependencies. This plan does not
  repeat it.
- Task 1.1.2 is unchecked and blocked. Its gate, Wireframe 21.8.1, was
  unchecked when the roadmap was written (Wireframe `052065f`, 2026-11-19) and
  is still unchecked at `edbfb63` (2026-12-17).
- Design §3.3 states the transitive prerequisites that the roadmap entry
  omits: Wireframe tasks 21.1.1 and 21.1.3 gate 21.8.1. Both are unchecked.
- Tasks 1.2.2 and 2.1.1 require 1.1.2; tasks 1.2.5 and 4.4.1 consume a
  validated policy. None has started, so no caller exists to update.
- Rule 10 is deferred to task 2.2.3 (`D5`). Property-test tooling is used
  provisionally ahead of task 1.2.6 (`D8`).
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
| Waiting producers      | `connection.max_waiting_calls`, `global.max_waiting_calls`, `deadlines_ms.admission`              | 2.1.2       | First-in, first-out waiters; expiry fails the waiter, never unbounded (§5.3)      |
| Protected control      | `reserve.egress_control_*`, `reserve.max_control_frame_bytes`                                     | 2.2.3       | Ordinary traffic cannot borrow it; terminate with the pressure cause (§6.2)       |
| Terminal visibility    | `reserve.terminal_event_items`                                                                    | 2.1.1       | A saturated consumer still observes the terminal cause (§7.3)                     |
| Generations and routes | `global.max_connections`, `connection.max_routes`                                                 | 2.1.1       | Permit held until retirement; replacement cannot reset the account (§5.3)         |
| Deadlines              | `deadlines_ms.*`                                                                                  | 2.1.2–3.x   | Expiry is local evidence only; trickles do not reset the frame deadline (§9.2)    |

_Table 1: What each policy group accounts for, and where it is enforced._

Ordering, deadline, cancellation, and overload outcomes for validation itself
are simple, and are part of its contract. Validation runs to completion in one
call, performs a fixed number of integer operations, and has no suspension
point, so there is nothing to order, time out, or cancel. It cannot be
overloaded, because it retains nothing beyond the bounded error value.
Violations are reported in a fixed order: structural findings in schema field
order, then relational findings in rule order.

## Conformance basis

Upstream artefacts, all at base revision `22f7140` unless stated:

- Terms of reference: `docs/terms-of-reference.md`, goals G1 and G6, and
  assumption A5 (keep dependent tasks blocked if Wireframe does not deliver).
- Technical design: `docs/magitek-design.md` §§3.3, 5.1, 5.2, and 10.1.
- ADR 0001 (Accepted) and ADR 0002 (Proposed).
- Policy schema and example in `docs/contracts/`.
- Wireframe RFC 0007 and roadmap task 21.8.1 at Wireframe `edbfb63`. These
  are external proposals, not delivered behaviour.
- Stable ACP v1 schema, for the request identifier type only.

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

Observed gaps:

- `GAP-WF`: Wireframe task 21.8.1 is undelivered.
- `GAP-OWNERSHIP`: no per-rule split between Wireframe and Magitek exists.
- `GAP-R10`: rule 10 has no encoder to validate against.
- `GAP-TOOLING`: no test framework or prover is configured.
- `GAP-USERDOC`: `docs/users-guide.md` does not exist.

Trace links:

```plaintext
G1 -> §5.1 -> REQ-STRUCT    -> EP-M1, EP-M3 -> policy_validation::structural_*
G1 -> §5.2 -> REQ-REL       -> EP-M1, EP-M3 -> policy_validation::rule_boundaries
G1 -> §5.2 -> REQ-OVERFLOW  -> EP-M2, EP-M3 -> L-RANGE, kani verify_rule_*
G1 -> §5.1 -> REQ-NOCLAMP   -> EP-M3        -> policy_properties::accepted_is_identity
G1 -> §10.1 -> REQ-IMMUTABLE -> EP-M3       -> tests/compile_policy.rs
§2.2 -> REQ-HOSTCONV        -> EP-M3        -> tests/features/resource_policy.feature
ADR 0001 -> REQ-PROFILE     -> EP-M0, EP-M4 -> L-NO-WEAKEN, policy_profile::*
ADR 0001 -> REQ-ACP-LOCAL   -> EP-M0        -> rule-ownership record
G6 -> REQ-GENERATED         -> EP-M1, EP-M3 -> policy_properties::*
GAP-WF -> EP-G0; GAP-OWNERSHIP -> EP-M0; GAP-R10 -> D5 (task 2.2.3)
GAP-TOOLING -> EP-M1, EP-M2; GAP-USERDOC -> EP-M5
```

## Verification plan

The proof sketch below was written before the interfaces, and three interface
decisions follow from it: `D6` (raw `u64` kernel with a separate range check),
`D7` (directed limits), and `D4` (all violations, so that the oracle comparison
is order-independent). The lemmas are hypotheses about the eventual proof
structure. Implementation may show that some are unnecessary or need to be
split; record any such change here before continuing.

### Abstract model

A policy `p` is a tuple of 41 mathematical integers, one per schema field, plus
`schema_version`. Mathematical integers do not overflow. Write `MAX` for
2,147,483,647 and `DELIM` for 2, the longest supported delimiter.

The structural predicate `S(p)` holds when `schema_version = 1` and every field
`f` satisfies `1 <= f <= MAX`.

The relational predicate `R(p)` is the conjunction of these clauses, numbered
after design §5.2:

| Clause | Statement                                                                                                               |
| ------ | ----------------------------------------------------------------------------------------------------------------------- |
| R1a    | `buffers.ingress.bytes >= frame.max_inbound_bytes + DELIM`                                                              |
| R1b    | `buffers.egress.bytes >= reserve.egress_control_bytes + frame.max_outbound_bytes + DELIM`                               |
| R2     | each of `buffers.ingress.bytes`, `buffers.egress.bytes`, `buffers.events.bytes` is `<= buffers.max_owned_payload_bytes` |
| R3     | `buffers.max_owned_payload_bytes <= global.max_owned_payload_bytes`                                                     |
| R4a    | `connection.max_active_prompts <= connection.max_sessions`                                                              |
| R4b    | `connection.max_active_prompts <= connection.max_outgoing_requests`                                                     |
| R4c    | `connection.max_routes >= connection.max_sessions`                                                                      |
| R4d    | `buffers.max_decoded_nodes >= frame.max_json_nodes`                                                                     |
| R4e    | `frame.max_identifier_bytes <= frame.max_inbound_bytes` and `<= frame.max_outbound_bytes`                               |
| R5a    | `reserve.egress_control_items < buffers.egress.items`                                                                   |
| R5b    | `reserve.egress_control_bytes < buffers.egress.bytes`                                                                   |
| R5c    | `reserve.terminal_event_items < buffers.events.items`                                                                   |
| R6     | `reserve.egress_control_items >= max_outgoing_requests + max_incoming_requests + max_active_prompts + 1`                |
| R7a    | `reserve.egress_control_bytes >= reserve.egress_control_items * (reserve.max_control_frame_bytes + DELIM)`              |
| R7b    | `reserve.max_control_frame_bytes <= frame.max_outbound_bytes`                                                           |
| R8     | `reserve.terminal_event_items >= connection.max_active_prompts + 1`                                                     |
| R9a–c  | `global.max_handler_jobs`, `global.max_cpu_jobs`, `global.max_waiting_calls` are each `>=` the `connection` field       |
| R9d    | `global.max_owned_payload_bytes >= global.max_connections * reserve.egress_control_bytes`                               |

_Table 2: The relational predicate. Rule 10 is deferred (`D5`)._

A policy is _valid_ when `V(p) = S(p) and R(p)`. The expected result of
validation is `Ok` exactly when `V(p)` holds; otherwise the error lists exactly
the violated structural findings and relational clauses. A relational clause
whose machine arithmetic overflows is reported as an overflow of that clause,
never as satisfied.

A _profile plan_ is the Magitek-owned, pure description of what the conversion
asks of Wireframe: a finite list of entries, each with a resource class, a
scope (shared host, connection generation, or stage), a direction (ceiling,
reserve, or deadline), and a value. The conversion is `plan(p)` followed by a
mechanical hand-off of each entry to the Wireframe constructor. Splitting the
conversion this way keeps the provable part free of Wireframe types.

### Invariants and lemmas

- `INV-SOUND`: validation returns `Ok` only if `V(p)`. Establishes
  `REQ-STRUCT`, `REQ-REL`.
- `INV-COMPLETE`: if `V(p)`, validation returns `Ok`. Establishes that no
  coherent policy is refused.
- `INV-EXACT`: on failure, the reported set equals the violated set, in the
  fixed order. Establishes `D4`.
- `INV-NOCLAMP`: on `Ok`, every accessor returns the draft's value unchanged.
  Establishes `REQ-NOCLAMP`.
- `INV-IMMUTABLE`: no safe code outside the policy module can build a
  `ResourcePolicy` except through validation, or change one. Establishes
  `REQ-IMMUTABLE`.
- `INV-TOTAL`: validation terminates without panic for every `u64` input.
  Establishes `REQ-OVERFLOW`.
- `L-RANGE`: if `S(p)`, every intermediate value of every clause of `R` is
  below `2^63`. Therefore machine `u64` arithmetic agrees with the model for
  every structurally valid policy, and an overflow finding can occur only
  together with a structural finding.
- `L-PROTECTED-FITS`: if `V(p)`, the worst-case protected demand, one control
  frame of `max_control_frame_bytes + DELIM` bytes for each of
  `max_outgoing_requests + max_incoming_requests + max_active_prompts + 1`
  obligations, fits within both `egress_control_items` and
  `egress_control_bytes`. This needs R6, R7a, and monotonicity of
  multiplication.
- `L-ORDINARY-REMAINS`: if `V(p)`, then after the whole protected reserve is
  set aside, ordinary egress still admits one item and one maximum outbound
  frame with its delimiter, ingress admits one maximum inbound frame, and the
  event stage admits one ordinary item beyond the terminal reserve.
- `L-HIERARCHY`: if `V(p)`, one maximum frame plus delimiter in either
  direction fits its stage, the connection, and the shared host budget in turn.
  This is the precise meaning of "no impossible reservation".
- `L-HOST-AGGREGATE`: if `V(p)`, the worst-case protected bytes of
  `max_connections` simultaneous connections fit within
  `global.max_owned_payload_bytes`. This chains R6, R7a, and R9d.
- `L-TERMINAL`: if `V(p)`, every active prompt and the connection itself can
  each hold one terminal event slot at once.
- `L-WITNESS`: `V` is satisfiable. The example profile satisfies it, and so
  does a named minimal profile. The all-ones policy does not, which shows that
  `R` is not trivially true under `S`.
- `L-NO-WEAKEN`: for every valid `p` and every entry `e` of `plan(p)` derived
  from field `f`: if `e` is a ceiling or a deadline then `e.value <= f`, and if
  `e` is a reserve then `e.value >= f`. Also, every field appears in at least
  one entry or in a recorded exclusion, so no limit is dropped.
- `L-PLAN-TOTAL`: if `V(p)`, every entry of `plan(p)` fits the integer width
  that the delivered Wireframe interface uses, so the hand-off needs no
  narrowing that could fail or truncate. This depends on `L-RANGE` and on the
  width recorded in `EP-M0`.

None of these lemmas restates a definition. Each derives a consequence from the
conjunction of clauses, or relates machine arithmetic to the model.

### Axioms (trusted, not verified here)

- `AXIOM-WF-VALIDATE`: Wireframe's policy validation at the pinned revision
  rejects what its documentation says it rejects. Source: the delivered
  interface and its tests. Dependent boundary: the composite validator. It is
  exercised, not trusted blindly, by the differential property test in `EP-M4`.
- `AXIOM-WF-READBACK`: the limits Wireframe reports for a constructed profile
  are the limits it enforces. Source: Wireframe's enforcement-point map
  (Wireframe task 21.8.10, not yet delivered). Dependent boundary: the
  read-back tests in `EP-M4`.
- `AXIOM-RUST-INT`: `u64::checked_add` and `checked_mul` return `None`
  exactly on overflow. Source: the Rust standard library.
- `AXIOM-TOOLS`: the pinned Verus and Kani releases are sound for the
  features used. Kani's guarantee is conditional on its harness bounds.
- `AXIOM-SCHEMA`: `docs/contracts/resource-policy.schema.json` is the
  intended structural contract. The conformance test checks that the typed
  draft and the schema agree on the fixture corpus.

### Methods per obligation

- Obligation: `INV-SOUND`, `INV-COMPLETE`, `INV-EXACT` at the public
  boundary. Method: parameterized `rstest` table plus `proptest` differential
  test against the oracle. Rationale: the rules are a finite contract with a
  broad input space; the table documents each boundary, the property test
  covers combinations. Domain: one case each side of every clause boundary
  (about 40 rows); generated drafts in three classes, described below. Artefact:
  `tests/policy_validation.rs`, `tests/policy_properties.rs`,
  `tests/support/policy_oracle.rs`. Evidence:
  `cargo nextest run --all-features -E 'binary(policy_validation)
  or binary(policy_properties)'`;
  red before `EP-M3` because the type does not exist; green after.
  Non-vacuity: the oracle is written with `u128` arithmetic and shares no code
  with the kernel. Generators record the proportion of valid drafts and the
  clause violated; fewer than 20 per cent valid, or any clause never violated,
  fails the test. Negative control: change `>=` to `>` in R7a in the kernel and
  confirm that the example profile, which meets R7a with equality, makes both
  tests fail; revert.
- Obligation: `INV-TOTAL` and refinement of the production kernel to the
  oracle over all `u64` inputs. Method: Kani bounded model checking, one
  harness per relational clause. Rationale: the kernel is loop-free integer
  code, so the whole 64-bit domain is within reach without an unwind bound, and
  the harness checks the code that ships. Domain: every field symbolic over the
  full `u64` range; no assumptions. Artefact: `src/policy/kani.rs`, target
  `make kani`. Evidence: each harness reports `SUCCESSFUL`; required covers
  `overflow_reached`, `violated_reached`, and `satisfied_reached` are each
  `SATISFIED`. Non-vacuity: the three covers. Negative control: replace
  `checked_mul` with `wrapping_mul` in R7a and confirm the harness fails on the
  equivalence assertion, not on setup; revert. Residual gap: if a harness
  exceeds the proof-resource tolerance, apply the measured-intractable
  protocol: record time and memory, restrict that clause's harness to operands
  below `2^32` with a cover showing the bound is reached, state the narrowed
  claim in the harness inventory, and rely on the property test for the
  remainder.
- Obligation: `L-RANGE`, `L-PROTECTED-FITS`, `L-ORDINARY-REMAINS`,
  `L-HIERARCHY`, `L-HOST-AGGREGATE`, `L-TERMINAL`, `L-WITNESS`. Method: Verus
  proof over the abstract model. Rationale: these hold for all integers, and
  several need nonlinear reasoning about products of three symbolic values,
  which bounded checking handles poorly and sampling cannot establish. Domain:
  all policies, unbounded integers. Artefact: `verus/resource_policy.rs` and
  sibling files, target `make verus`. Evidence: `make verus` reports every
  function verified with zero errors, using the no-cheating mode where the
  pinned release supports it. Non-vacuity: `L-WITNESS` proves the antecedent
  `V(p)` is inhabited without assuming it. Negative control: weaken R6 by
  dropping the `+ 1` in the model and confirm `L-PROTECTED-FITS` fails to
  verify; revert. Audit the proof for `assume`, `admit`, and `external_body`;
  none is permitted. Residual gap: the Verus model and the test oracle are two
  transcriptions of Table 2. A shared fixture corpus and review link them; no
  tool proves them equal.
- Obligation: `L-NO-WEAKEN`, `L-PLAN-TOTAL`.
  Method: Verus proof over the profile plan, plus read-back tests against the
  real Wireframe profile. Rationale: the plan is pure Magitek data, so the
  property is provable; the hand-off to Wireframe is third-party and is tested
  at its real interface. Domain: all valid policies for the proof; generated
  valid policies for the read-back. Artefact:
  `verus/resource_policy_profile.rs`, `tests/policy_profile.rs`. Evidence:
  `make verus`; `cargo nextest run --all-features -E 'binary(policy_profile)'`.
  Non-vacuity: negative control: map `reserve.egress_control_items` to a
  smaller value in `plan` and confirm both the proof and the read-back test
  fail; revert.
- Obligation: `INV-IMMUTABLE`.
  Method: `trybuild` compile-fail tests. Rationale: this is a compile-time
  contract. Domain: three fixtures: struct-literal construction, field
  assignment, and `ResourcePolicyDraft::default()`. Artefact:
  `tests/compile_policy.rs`, `tests/ui/policy_*.rs`. Evidence: `make test-ui`
  passes; each fixture fails to compile with the recorded diagnostic.
  Non-vacuity: a compile-pass fixture builds a policy through `try_from`, so
  the failures are not caused by a broken import.
- Obligation: `INV-NOCLAMP`.
  Method: `proptest` property that every accessor of an accepted policy equals
  the draft's field. Artefact: `tests/policy_properties.rs`. Non-vacuity:
  negative control: make one accessor return `min(value, MAX - 1)`; the
  property must fail; revert.
- Obligation: stable diagnostics.
  Method: `insta` snapshots of `PolicyError` rendering, one per violation
  variant, paired with assertions on rule and field identifiers. Rationale: the
  error has several variants whose text operators read. Artefact:
  `tests/policy_snapshots.rs`, `tests/snapshots/`.

Generated classes for the property tests: (a) valid drafts built
constructively, by choosing free fields and deriving dependent fields at or
above their minimum; (b) boundary drafts, a valid draft with one field moved by
one across a clause boundary; (c) hostile drafts, any `u64` including 0, 1,
`MAX`, `MAX + 1`, and `u64::MAX`. Constructive generation avoids rejection
sampling. Regression files under `proptest-regressions/` are committed.

### Formal verification decision

Verus is warranted for the model lemmas and the no-weakening property. They are
contractual: later tasks (2.1.1, 2.2.3) rely on a valid policy leaving room for
protected control work, and a counterexample would be a silent deadlock or a
fabricated overload. They are also unbounded and nonlinear.

Kani is warranted for the kernel's arithmetic, because the claim is about the
shipped machine code path and is loop-free.

Neither is warranted for diagnostics formatting, the draft's field plumbing, the
`serde` derive, or the hand-off calls into Wireframe; conventional tests cover
those. Stronger methods would add nothing at the Wireframe boundary, which
remains an axiom tested at its real interface. Tests still cover every
executable path that the proofs reason about.

### Suggested BDD features

Behaviour-driven development (BDD) scenarios use `rstest-bdd`. Proposed path:
`tests/features/resource_policy.feature`, bound in `tests/policy_bdd.rs`.

```gherkin
Feature: Resource policy validation
  Scenario: A host converts a coherent configuration
    Given the example resource policy
    When the host converts it into a validated policy
    Then the conversion succeeds
    And the validated inbound frame limit is 1048576 bytes

  Scenario: An ingress buffer cannot hold one maximum frame
    Given the example resource policy
    And the ingress byte budget is 1048577
    When the host converts it into a validated policy
    Then the conversion fails with rule "R1a"
    And the failure names the field "buffers.ingress.bytes"

  Scenario: A disabled limit is refused
    Given the example resource policy
    And the write deadline is 0 milliseconds
    When the host converts it into a validated policy
    Then the conversion fails because "deadlines_ms.write" is zero

  Scenario: An unlimited sentinel is refused, not clamped
    Given the example resource policy
    And the maximum owned payload is 18446744073709551615 bytes
    When the host converts it into a validated policy
    Then the conversion fails because the value exceeds 2147483647

  Scenario: Every violation is reported together
    Given the example resource policy
    And the route limit is 8
    And the terminal event reserve is 8 items
    When the host converts it into a validated policy
    Then the failure lists exactly rules "R4c" and "R8"

  Scenario: A validated policy becomes a Wireframe profile
    Given a validated example resource policy
    When Magitek converts it into a reservation profile
    Then no ceiling is higher and no reserve is lower than the policy states
```

The first five scenarios trace to `REQ-STRUCT`, `REQ-REL`, `REQ-NOCLAMP`, and
`REQ-HOSTCONV` in `EP-M3`; the last traces to `REQ-PROFILE` in `EP-M4`. Runner:
`cargo nextest run --all-features -E 'binary(policy_bdd)'`.

## Plan of work

### `EP-G0` Wireframe entry gate

This is a check, not a milestone of work. It passes when all of these hold:
Wireframe roadmap task 21.8.1 is checked on Wireframe's `main`; the owner names
the commit or release to pin (`OD-2`); and that revision exposes a public,
documented policy-validation interface. Re-check with the commands in
`Concrete steps`. Until it passes, set this plan's status to `BLOCKED` once
approved work (if any) is exhausted.

### `EP-M1` Contract fixtures and executable specification

Assigned: `REQ-GENERATED`, `GAP-TOOLING`. Independent of Wireframe; starts
before `EP-G0` only under `OD-1` option B.

Add the authorized development dependencies to `Cargo.toml`. Add
`tests/support/policy_oracle.rs`, a transcription of Table 2 over `u128` with
one function per clause and a function returning the set of violated clause
identifiers. Add `tests/support/policy_strategies.rs` with the three generated
classes. Add a fixture corpus under `tests/fixtures/resource_policy/` as JSON
files: the example profile, a minimal valid profile, and one file per clause
that violates exactly that clause.

Add `tests/policy_contract.rs`. Its tests assert that every fixture conforms to
`docs/contracts/resource-policy.schema.json` (using `jsonschema`), that the
oracle classifies each fixture as its file name states, and that the generators
meet their class proportions. Fixtures are embedded with `include_str!`, so the
tests perform no file access at run time.

Red-Green-Refactor: write the fixture-classification test first and observe it
fail because the oracle does not exist; add the oracle; then refactor. Delete
`tests/stub.rs` in the same commit that adds the first real test, and update
`docs/developers-guide.md`, which names the stub.

### `EP-M2` Proof tooling and model proofs

Assigned: `REQ-OVERFLOW` (model part), `GAP-TOOLING`. Independent of Wireframe;
starts before `EP-G0` only under `OD-1` option B.

Follow the on-ramp in the `verus` and `kani` skills. Add
`tools/rust-prover-tools/REF`, `tools/verus/VERSION`, `tools/verus/SHA256SUMS`,
`tools/verus/README.md`, and `tools/kani/VERSION`, choosing the newest releases
at that time and recording them here. Add Makefile targets `install-verus`,
`verus`, `install-kani`, `kani-check`, and `kani`, each delegating to
`prover-tools`; keep them out of `make all`, `make test`, and `make lint`.
Until harnesses exist, `make kani` prints
`FORMAL-SKIP: kani not yet implemented` and exits zero unless
`FORMAL_STRICT=1`. Add contract tests for the pins and recipes under
`tests/tooling/`, with docstrings, because `interrogate` requires full
coverage. Add `cfg(kani)` to `unexpected_cfgs` in `Cargo.toml`.

Write `verus/resource_policy.rs` (the model `S`, `R`, `V`),
`verus/resource_policy_lemmas.rs` (`L-RANGE`, `L-PROTECTED-FITS`,
`L-ORDINARY-REMAINS`, `L-HIERARCHY`, `L-HOST-AGGREGATE`, `L-TERMINAL`), and
`verus/resource_policy_witness.rs` (`L-WITNESS`). State each lemma first and
observe it unproved; then prove it. Defer trigger choices, helper lemmas, and
nonlinear-arithmetic tactics until the verifier reports the actual conditions.

Add a scheduled and manually dispatched workflow `.github/workflows/formal.yml`
that runs `make verus` and `make kani`, and extend the workflow contract tests
to cover it. It is not a required pull-request check.

### `EP-M0` Wireframe pin, qualification record, and rule ownership

Assigned: `GAP-WF`, `GAP-OWNERSHIP`, `REQ-ACP-LOCAL`. Requires `EP-G0`. This is
a prototyping milestone that resolves named uncertainties; its probe code is
deleted, and its record is kept.

Add `wireframe` to `Cargo.toml` as an exact Git revision, or as an exact `=`
version if a release contains the interface, with a comment citing ADR 0001. In
a scratch test, construct Wireframe's validated profile from the example
policy. Record in a new `docs/wireframe-qualification.md`: the revision; the
integer width and type of each limit; the error type; which of clauses R1a to
R9d Wireframe checks itself; how an adapter declares protected obligations; and
whether a constructed profile's limits can be read back.

Go/no-go: proceed if every Magitek field maps to a Wireframe limit or to a
recorded exclusion, and no mapping needs a weaker value. Otherwise record a
deviation, set the status to `BLOCKED`, and stop.

### `EP-M3` Validated policy type and Magitek-owned rules

Assigned: `REQ-STRUCT`, `REQ-REL`, `REQ-OVERFLOW`, `REQ-NOCLAMP`,
`REQ-IMMUTABLE`, `REQ-HOSTCONV`. Requires `EP-M0`, `EP-M1`, and `EP-M2`.

Create `src/policy/` with the modules listed in `Interfaces and dependencies`.
The kernel in `src/policy/rules.rs` implements exactly the clauses that the
`EP-M0` record assigns to Magitek; clauses that Wireframe checks are not
reimplemented. The kernel module carries
`#![deny(clippy::arithmetic_side_effects)]`, so an unchecked operator fails
`make lint`.

Red: add `tests/policy_validation.rs` (the boundary table),
`tests/policy_properties.rs`, `tests/policy_bdd.rs` with the feature file,
`tests/policy_snapshots.rs`, and `tests/compile_policy.rs`; observe each fail
for a missing type. Green: implement the draft, structural check, kernel,
error, and validated type. Refactor: split any function over the Clippy
thresholds. Then add `src/policy/kani.rs` and replace the `FORMAL-SKIP` stub
with the real harness list.

Tests use `googletest` matchers for structured assertions on violation lists and
`pretty_assertions` for whole-value equality.

### `EP-M4` Wireframe reservation profile conversion

Assigned: `REQ-PROFILE`. Requires `EP-M3`.

Add `src/policy/plan.rs` (the pure profile plan with directed entries) and
`src/policy/profile.rs` (the private hand-off to Wireframe). The validated
policy is complete only when Wireframe also accepts the profile, so a Wireframe
refusal becomes a `PolicyViolation` variant that carries a bounded
Magitek-owned category, never a Wireframe type. Add
`verus/resource_policy_profile.rs` for `L-NO-WEAKEN` and `L-PLAN-TOTAL`, and
`tests/policy_profile.rs` for the read-back and the composite differential test
against the oracle. Add the last BDD scenario.

### `EP-M5` Documentation and delivery closure

Add `docs/adrs/adr-0004-validate-resource-policy-before-wireframe-profile.md`
recording `D3` to `D9`, the rule-ownership split, and the proof-driven
representation choices; reference it from design §5.2. Update design §5.2 with
the readings in `D9`, the deferral in `D5`, and the ownership split. Create
`docs/users-guide.md` with the policy interface, the error contract, and the
`serde` feature. Update `docs/developers-guide.md` with the test layout, the
proof and harness inventories, the reuse policy for the policy module, and the
proof commands. Update `docs/repository-layout.md`, `docs/contents.md`, and
`README.md`. Mark roadmap task 1.1.2 complete and add its evidence. Run every
gate. Search for stale claims with
`grep -rn "no dependencies\|stub" docs README.md`, excluding completed plans.

## Milestones and plateaus

- `EP-M1`. Outcome: an executable, Wireframe-free specification and fixture
  corpus. Requirements: `REQ-GENERATED`, `GAP-TOOLING`. Evidence:
  `policy_contract` tests pass. Conformance: no production code added; no
  Wireframe dependency; design unchanged; dependencies as authorized; trace
  links current. Recovery: revert the milestone's commits; nothing depends on
  them. Remaining gaps: no validator. Compatibility: none.
- `EP-M2`. Outcome: pinned provers and verified model lemmas. Requirements:
  `REQ-OVERFLOW` (model). Evidence: `make verus` verifies all lemmas;
  `make kani` reports `FORMAL-SKIP`. Conformance: no `assume` or `admit`;
  targets outside `make all`. Recovery: revert; proofs are standalone.
  Remaining gaps: no production kernel to check. Compatibility: none.
- `EP-M0`. Outcome: a pinned Wireframe dependency and a qualification
  record. Requirements: `GAP-WF`, `GAP-OWNERSHIP`. Evidence: the record exists
  and the go/no-go rule passes. Conformance: ADR 0001 migration step 2
  satisfied; no Wireframe type public. Recovery: remove the dependency line and
  the record. Remaining gaps: no conversion. Compatibility: none.
- `EP-M3`. Outcome: hosts can validate a policy. Requirements: `REQ-STRUCT`
  to `REQ-HOSTCONV`. Evidence: all `policy_*` tests, `make test-ui`, and
  `make kani` pass. Conformance: rules 1–9 enforced by the composite of Magitek
  and Wireframe; rule 10 documented as deferred; public interface as listed.
  Recovery: revert; no caller exists. Remaining gaps: profile conversion.
  Compatibility: none.
- `EP-M4`. Outcome: a validated policy yields a Wireframe profile.
  Requirements: `REQ-PROFILE`. Evidence: `policy_profile` tests pass and
  `make verus` verifies `L-NO-WEAKEN`. Conformance: no limit weakened; no
  Wireframe type public. Recovery: revert to `EP-M3`. Remaining gaps:
  documentation. Compatibility: none.
- `EP-M5`. Outcome: documentation, ADR, and roadmap agree with the code.
  Evidence: every gate passes. Recovery: documentation-only; revert. Remaining
  gaps: rule 10 (task 2.2.3), runtime enforcement (phase 2). Compatibility:
  none.

## Concrete steps

All commands run from the repository root. Enable `pipefail` so that `tee`
cannot hide a failing exit code.

Entry gate `EP-G0`, re-runnable at any time:

```sh
gh api repos/leynos/wireframe/commits/main --jq '.sha'
gh api repos/leynos/wireframe/contents/docs/roadmap.md --jq '.content' \
  | base64 -d | grep -n '21\.8\.1\.'
```

Expected today: a line beginning `- [ ] 21.8.1.`. The gate passes only when it
begins `- [x] 21.8.1.` and `OD-2` names a revision.

Focused commands, per milestone:

```plaintext
EP-M1 red:   cargo nextest run --all-features -E 'binary(policy_contract)'
             -> compile error: unresolved module `policy_oracle`
EP-M1 green: same command -> all tests pass
EP-M2 red:   make verus -> lemma bodies report unproved postconditions
EP-M2 green: make verus -> "verification results:: N verified, 0 errors"
EP-M3 red:   cargo nextest run --all-features -E 'binary(/^policy_/)'
             -> compile error: unresolved import `magitek::policy`
EP-M3 green: same command -> all tests pass; make test-ui -> pass;
             make kani -> every harness SUCCESSFUL, covers SATISFIED
EP-M4 green: cargo nextest run --all-features -E 'binary(policy_profile)'
             -> pass; make verus -> 0 errors
```

Full gate sequence, run in this order at the end of every milestone:

```sh
set -o pipefail
B=1-1-2-immutable-resource-policy-validation
make check-fmt    2>&1 | tee /tmp/check-fmt-magitek-$B.out
make lint         2>&1 | tee /tmp/lint-magitek-$B.out
make typecheck    2>&1 | tee /tmp/typecheck-magitek-$B.out
make test         2>&1 | tee /tmp/test-magitek-$B.out
make test-ui      2>&1 | tee /tmp/test-ui-magitek-$B.out
make test-tooling 2>&1 | tee /tmp/test-tooling-magitek-$B.out
make markdownlint 2>&1 | tee /tmp/markdownlint-magitek-$B.out
make nixie        2>&1 | tee /tmp/nixie-magitek-$B.out
```

Proof gates, separate from the ordinary gates, from `EP-M2` onward:

```sh
set -o pipefail
make verus 2>&1 | tee /tmp/verus-magitek-$B.out
make kani  2>&1 | tee /tmp/kani-magitek-$B.out
```

Host-only and human-only checks: installing the provers (`make install-verus`,
`make install-kani`) downloads binaries and needs network access; the owner
delivers and names the Wireframe revision (`OD-2`); hosted CI must be green on
the pull request before merge. Rust compilation on the shared host queues
behind the compile-admission supervisor; a queued build is not a failure.

## Validation and acceptance

The work is accepted when a reviewer can observe all of the following:

- Converting the example profile succeeds, and each accessor returns the
  value in `docs/contracts/resource-policy.example.json`.
- For each clause in Table 2, a draft one step inside the boundary is
  accepted and a draft one step outside is refused with that clause's
  identifier and the fields involved.
- A zero in any field, a value above 2,147,483,647, and `schema_version`
  other than 1 are each refused with a structural finding.
- A draft whose arithmetic overflows `u64` is refused with an overflow
  finding and does not panic.
- Code that builds `ResourcePolicy` by struct literal, assigns to its fields,
  or calls `ResourcePolicyDraft::default()` does not compile.
- A validated policy converts into a Wireframe profile whose reported limits
  are no weaker than the policy's, in the directed sense of `D7`.
- `make verus` verifies every lemma in `Verification plan` with no trusted
  body, and `make kani` passes every harness with its covers satisfied, or the
  harness inventory records a measured, narrowed claim.
- Each negative control listed in `Verification plan` was applied, failed for
  the stated reason, and was reverted; the transcript is in
  `Artefacts and notes`.

Quality criteria:

- Tests: `make test`, `make test-ui`, and `make test-tooling` pass.
- Verification: every `INV-*` and `L-*` obligation is discharged by its
  stated method, or recorded as an explicit residual gap.
- Lint and typecheck: `make check-fmt`, `make lint`, and `make typecheck`
  pass with no suppression added.
- Documentation: `make markdownlint` and `make nixie` pass.
- Performance: none. Validation is a fixed number of integer operations.
- Security: no secret, path, or host value appears in an error; diagnostics
  contain only field identifiers and integers.

## Idempotence and recovery

Every step is re-runnable. Gates and proofs do not modify tracked files, except
`make fmt` and snapshot acceptance, which are deliberate. If a milestone fails
part-way, revert its commits; no milestone migrates data or changes a deployed
interface. Temporary faults introduced as negative controls must be reverted
before commit; confirm with `git status --short` and `git diff --stat`. If
`/tmp` or the disk fills, stop and tell the owner.

## Artefacts and notes

Reconnaissance observations, 2026-12-17:

```plaintext
magitek origin/main:   22f7140a2667d53acc5afd97bdf0bf4c2d8897c3
wireframe main:        edbfb63980f79758085d2f8d73c939d0f6e4532d
wireframe roadmap:     - [ ] 21.8.1. Implement immutable, expressive
                       resource-policy validation.
                         - Requires 21.1.1 and 21.1.3.   (both unchecked)
wireframe RFC 0007:    Status: proposed
wireframe releases:    v0.4.0-alpha1 (2026-12-02), v0.3.0 (2026-04-06)
```

The example profile against Table 2, computed by hand: R1b
`4194304 >= 262272 + 1048576 + 2`; R6 `64 >= 32 + 16 + 8 + 1 = 57`; R7a
`262272 = 64 * (4096 + 2)`, met with equality; R8 `9 = 8 + 1`, met with
equality; R9d `268435456 >= 64 * 262272 = 16785408`. All other clauses hold
with margin. R7a and R8 are therefore ready-made boundary fixtures.

Current crate versions observed on crates.io on 2026-12-17: `rstest` 0.29.1,
`rstest-bdd` 0.6.0, `proptest` 1.12.0, `insta` 1.49.0, `googletest` 0.14.4,
`pretty_assertions` 1.4.1, `trybuild` 1.0.128, `thiserror` 2.0.21, `serde`
1.0.230, `serde_json` 1.0.157, `jsonschema` 0.66.1. Re-check at execution.

Signposts. Documents: `docs/polonius.md`,
`docs/reliable-testing-in-rust-via-dependency-injection.md`,
`docs/rust-testing-with-rstest-fixtures.md`, `docs/rust-doctest-dry-guide.md`,
`docs/rstest-bdd-users-guide.md`, `docs/documentation-style-guide.md`, and
`docs/context.md`. Skills: `rust-router`, `rust-types-and-apis`, `rust-errors`,
`rust-unit-testing`, `proptest`, `kani`, `verus`, `rust-verification`,
`nextest`, `arch-decision-records`, `codegraph-mcp`, and `execplans`.

## Interfaces and dependencies

The policy module owns policy representation and validation. Reuse policy:
every other module obtains limits only from `&ResourcePolicy` accessors; no
module re-parses a draft, re-derives a relation, or holds a second copy of the
rules. The profile plan is the only place that maps Magitek fields to Wireframe
limits.

Module layout under `src/policy/`: `mod.rs` (exports), `draft.rs`, `field.rs`,
`units.rs`, `rules.rs`, `error.rs`, `validated.rs`, `plan.rs`, `profile.rs`, and
`kani.rs` (under `#[cfg(kani)]`).

Public interface at the end of `EP-M4`, with names subject to review:

```rust
/// Unvalidated host-supplied values. Public fields, no `Default`.
pub struct ResourcePolicyDraft {
    pub schema_version: u64,
    pub connection: ConnectionDraft,
    pub frame: FrameDraft,
    pub buffers: BuffersDraft,
    pub reserve: ReserveDraft,
    pub deadlines_ms: DeadlinesDraft,
    pub global: GlobalDraft,
}

/// A validated, immutable policy. Private fields; accessors only.
pub struct ResourcePolicy { /* private */ }

impl TryFrom<ResourcePolicyDraft> for ResourcePolicy {
    type Error = PolicyError;
}

/// Every violation found, in a fixed order. Bounded by the rule count.
pub struct PolicyError { /* Box<[PolicyViolation]> */ }

#[non_exhaustive]
pub enum PolicyViolation {
    UnsupportedSchemaVersion { found: u64 },
    ZeroLimit { field: PolicyField },
    AboveMaximum { field: PolicyField, value: u64, maximum: u64 },
    Relation { rule: PolicyRule, fields: &'static [PolicyField] },
    ArithmeticOverflow { rule: PolicyRule },
    ProfileRefused { category: ProfileRefusal },
}

/// One identifier per schema field; renders as the dotted schema path.
pub enum PolicyField { /* 41 variants */ }

/// One identifier per clause in Table 2; renders as "R1a", "R7b", ...
pub enum PolicyRule { /* 20 variants */ }
```

Accessors return unit newtypes from `units.rs` (`ItemCount`, `ByteCount`,
`NodeCount`, `Depth`) backed by `NonZeroU32`, and `core::time::Duration` for
deadlines. `PolicyError` implements `std::error::Error` through `thiserror`.
The crate-private items are `rules::violations(&RawPolicy) -> Violations`,
`plan::profile_plan(&ResourcePolicy) -> ProfilePlan`, and the `profile`
hand-off, whose signature `EP-M0` fixes.

Dependencies: runtime `thiserror` (caret), `wireframe` (exact pin from
`EP-G0`), and optional `serde` (caret, feature `serde`, subject to `OD-3`).
Development: `rstest`, `rstest-bdd`, `rstest-bdd-macros`, `proptest`, `insta`,
`googletest`, `pretty_assertions`, `trybuild`, `serde_json`, and `jsonschema`,
all with caret requirements. No environment variable is read, so no `mockable`
seam is needed.

Out of scope: runtime reservation, admission, and ledgers (tasks 2.1.1 and
2.1.2); framing and decoding (2.2.1, 2.2.2); rule 10 (2.2.3); metrics for each
field, which arrive with their enforcement points; default policy values and
the largest supported frame (design §13); any configuration loader; any ACP
session behaviour; and any change to the policy schema.

## Revision note

- 2026-12-17: initial draft. It records that the Wireframe entry gate is
  unmet, separates Wireframe-independent work from dependent work, and lists
  the owner decisions that precede implementation.
