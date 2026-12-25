# DuoAI Studio — 21-part implementation roadmap

**Repository:** `hisir-sys/duo`  
**Target branch:** `main`  
**Plan:** 21 parts × 20 implementation milestones = **420 planned commits**.

This roadmap is an execution checklist, not a claim that the work is already complete. Each numbered item is a distinct change to implement, test, and commit when it produces a meaningful, reviewable diff. Do not create empty commits or split one unchanged artifact into artificial commits. Preserve existing functionality and the seven established screens. Keep the Electron renderer separated from the Python core, keep provider credentials in the OS credential vault, and preserve the proposal-only worker safety boundary.

## Part 01 — Core architecture and reliability

- [ ] 01. Audit module boundaries and ownership
- [ ] 02. Document runtime entry points
- [ ] 03. Validate application configuration
- [ ] 04. Centralize typed configuration access
- [ ] 05. Add startup dependency diagnostics
- [ ] 06. Normalize application errors
- [ ] 07. Add structured diagnostic events
- [ ] 08. Add correlation IDs to operations
- [ ] 09. Define service lifecycle contracts
- [ ] 10. Harden graceful shutdown
- [ ] 11. Add startup timeout handling
- [ ] 12. Add bounded background task handling
- [ ] 13. Validate persisted state on load
- [ ] 14. Add safe defaults for missing state
- [ ] 15. Add migration version tracking
- [ ] 16. Test configuration migrations
- [ ] 17. Test startup failure recovery
- [ ] 18. Test shutdown with active work
- [ ] 19. Document architecture decisions
- [ ] 20. Run full baseline regression suite

## Part 02 — Electron–Python bridge

- [ ] 01. Audit IPC allow-list
- [ ] 02. Version the bridge protocol
- [ ] 03. Validate incoming payload schemas
- [ ] 04. Validate outgoing response schemas
- [ ] 05. Add request correlation IDs
- [ ] 06. Add bounded request timeouts
- [ ] 07. Handle child-process startup failure
- [ ] 08. Handle unexpected child exit
- [ ] 09. Implement controlled bridge restart
- [ ] 10. Bound stdout and stderr buffers
- [ ] 11. Reject oversized protocol messages
- [ ] 12. Validate JSON-lines framing
- [ ] 13. Prevent duplicate in-flight request IDs
- [ ] 14. Add bridge health diagnostics
- [ ] 15. Test malformed request handling
- [ ] 16. Test malformed response handling
- [ ] 17. Test timeout and cancellation
- [ ] 18. Test process restart recovery
- [ ] 19. Document bridge operations
- [ ] 20. Run bridge contract regression tests

## Part 03 — Provider integration

- [ ] 01. Audit provider adapter interfaces
- [ ] 02. Normalize provider capability metadata
- [ ] 03. Validate provider model identifiers
- [ ] 04. Improve connection-test diagnostics
- [ ] 05. Add request timeout policy
- [ ] 06. Add retry policy for transient errors
- [ ] 07. Add rate-limit handling
- [ ] 08. Normalize provider error categories
- [ ] 09. Add provider availability state
- [ ] 10. Handle missing credentials safely
- [ ] 11. Keep secrets out of renderer state
- [ ] 12. Keep secrets out of logs
- [ ] 13. Validate model discovery responses
- [ ] 14. Add provider capability tests
- [ ] 15. Add timeout tests
- [ ] 16. Add rate-limit tests
- [ ] 17. Add credential failure tests
- [ ] 18. Add adapter contract tests
- [ ] 19. Document provider setup
- [ ] 20. Run provider integration suite

## Part 04 — Master Orchestrator

- [ ] 01. Audit planning input validation
- [ ] 02. Normalize goal parsing
- [ ] 03. Validate project context boundaries
- [ ] 04. Improve dependency graph validation
- [ ] 05. Detect cyclic task dependencies
- [ ] 06. Validate task count limits
- [ ] 07. Validate stage ordering
- [ ] 08. Add plan schema versioning
- [ ] 09. Add stable task identifiers
- [ ] 10. Improve planning error messages
- [ ] 11. Persist plan provenance
- [ ] 12. Invalidate stale plans on goal changes
- [ ] 13. Add plan summary metadata
- [ ] 14. Add plan validation tests
- [ ] 15. Add dependency graph tests
- [ ] 16. Add invalid-plan tests
- [ ] 17. Add context-boundary tests
- [ ] 18. Document planning contracts
- [ ] 19. Verify provider fallback behavior
- [ ] 20. Run orchestrator regression suite

## Part 05 — Multi-agent coordination

- [ ] 01. Audit role assignment rules
- [ ] 02. Validate worker role capabilities
- [ ] 03. Improve task-to-role matching
- [ ] 04. Add explicit task ownership
- [ ] 05. Prevent duplicate task assignment
- [ ] 06. Validate dependency readiness
- [ ] 07. Add bounded concurrency controls
- [ ] 08. Add per-role concurrency limits
- [ ] 09. Add cancellation propagation
- [ ] 10. Add worker heartbeat metadata
- [ ] 11. Track queued and active states
- [ ] 12. Handle worker result timeouts
- [ ] 13. Handle worker crashes
- [ ] 14. Preserve partial results
- [ ] 15. Add coordination event history
- [ ] 16. Test dependency scheduling
- [ ] 17. Test duplicate assignment prevention
- [ ] 18. Test cancellation propagation
- [ ] 19. Document coordination lifecycle
- [ ] 20. Run multi-agent regression suite

## Part 06 — Worker execution engine

- [ ] 01. Audit isolated workspace creation
- [ ] 02. Validate workspace path containment
- [ ] 03. Add deterministic workspace naming
- [ ] 04. Clean abandoned temporary workspaces safely
- [ ] 05. Validate proposal file paths
- [ ] 06. Reject unsafe proposal paths
- [ ] 07. Bound proposal file sizes
- [ ] 08. Validate proposal encodings
- [ ] 09. Preserve proposal metadata
- [ ] 10. Add worker execution provenance
- [ ] 11. Normalize worker result schemas
- [ ] 12. Add explicit worker completion states
- [ ] 13. Handle partial worker failures
- [ ] 14. Add worker output limits
- [ ] 15. Test workspace isolation
- [ ] 16. Test path traversal rejection
- [ ] 17. Test oversized proposal rejection
- [ ] 18. Test worker recovery
- [ ] 19. Document proposal-only execution boundary
- [ ] 20. Run worker engine suite

## Part 07 — Project management

- [ ] 01. Audit project persistence schema
- [ ] 02. Validate project creation inputs
- [ ] 03. Normalize project identifiers
- [ ] 04. Prevent duplicate project records
- [ ] 05. Validate project root selection
- [ ] 06. Handle unavailable project folders
- [ ] 07. Improve project list loading
- [ ] 08. Add project metadata validation
- [ ] 09. Add project update timestamps
- [ ] 10. Add project archive semantics
- [ ] 11. Preserve existing project data
- [ ] 12. Add project migration tests
- [ ] 13. Add project creation tests
- [ ] 14. Add duplicate project tests
- [ ] 15. Add unavailable-folder tests
- [ ] 16. Add project persistence tests
- [ ] 17. Add project selection recovery
- [ ] 18. Document project storage
- [ ] 19. Verify local-only project behavior
- [ ] 20. Run project regression suite

## Part 08 — Workspace and file operations

- [ ] 01. Audit workspace inspection limits
- [ ] 02. Validate selected root directory
- [ ] 03. Enforce path containment on reads
- [ ] 04. Reject unsupported file encodings safely
- [ ] 05. Bound file read sizes
- [ ] 06. Bound directory traversal depth
- [ ] 07. Filter generated and binary files
- [ ] 08. Handle deleted files during browsing
- [ ] 09. Handle permission errors
- [ ] 10. Add stable file identity metadata
- [ ] 11. Prevent stale file responses
- [ ] 12. Add workspace loading states
- [ ] 13. Add empty-folder states
- [ ] 14. Test path containment
- [ ] 15. Test file size limits
- [ ] 16. Test unsupported encodings
- [ ] 17. Test permission failures
- [ ] 18. Test stale request handling
- [ ] 19. Document workspace boundaries
- [ ] 20. Run workspace regression suite

## Part 09 — Code editing and diff engine

- [ ] 01. Define edit proposal schema
- [ ] 02. Validate edit target paths
- [ ] 03. Capture original file fingerprints
- [ ] 04. Detect stale edit proposals
- [ ] 05. Generate unified diffs
- [ ] 06. Normalize line endings safely
- [ ] 07. Preserve file encoding where supported
- [ ] 08. Validate patch application
- [ ] 09. Reject ambiguous patch targets
- [ ] 10. Add per-file edit results
- [ ] 11. Add multi-file transaction metadata
- [ ] 12. Improve conflict explanations
- [ ] 13. Add diff rendering fixtures
- [ ] 14. Test stale proposal detection
- [ ] 15. Test patch application
- [ ] 16. Test line-ending preservation
- [ ] 17. Test ambiguous target rejection
- [ ] 18. Test multi-file failure handling
- [ ] 19. Document edit and diff contracts
- [ ] 20. Run editing regression suite

## Part 10 — Review Center and approvals

- [ ] 01. Audit review run persistence
- [ ] 02. Normalize review result states
- [ ] 03. Add stable review item identifiers
- [ ] 04. Improve artifact discovery
- [ ] 05. Add approval state model
- [ ] 06. Require explicit approval before apply
- [ ] 07. Show changed-file summaries
- [ ] 08. Show proposal provenance
- [ ] 09. Add rejected proposal reasons
- [ ] 10. Add review history filters
- [ ] 11. Handle missing artifacts
- [ ] 12. Handle already-applied proposals
- [ ] 13. Add review persistence tests
- [ ] 14. Add approval transition tests
- [ ] 15. Add artifact discovery tests
- [ ] 16. Add missing artifact tests
- [ ] 17. Add apply/rollback review tests
- [ ] 18. Document review lifecycle
- [ ] 19. Verify approval boundaries
- [ ] 20. Run review regression suite

## Part 11 — Testing and quality assurance

- [ ] 01. Inventory existing test coverage
- [ ] 02. Add backend unit-test gaps
- [ ] 03. Add bridge contract fixtures
- [ ] 04. Add provider adapter fixtures
- [ ] 05. Add orchestrator edge cases
- [ ] 06. Add worker failure scenarios
- [ ] 07. Add workspace security tests
- [ ] 08. Add proposal apply/rollback tests
- [ ] 09. Add renderer utility tests
- [ ] 10. Add UI component interaction tests
- [ ] 11. Add accessibility smoke tests
- [ ] 12. Add Electron startup smoke test
- [ ] 13. Add Linux build verification
- [ ] 14. Add Windows packaging checks
- [ ] 15. Add deterministic test data
- [ ] 16. Remove flaky test timing assumptions
- [ ] 17. Improve failure diagnostics
- [ ] 18. Document test commands
- [ ] 19. Run complete Python suite
- [ ] 20. Run TypeScript and production build

## Part 12 — Shared memory

- [ ] 01. Audit memory storage schema
- [ ] 02. Validate memory record inputs
- [ ] 03. Add memory schema version
- [ ] 04. Preserve user-approved write boundary
- [ ] 05. Prevent automatic unapproved writes
- [ ] 06. Add memory source metadata
- [ ] 07. Add memory timestamps
- [ ] 08. Handle corrupted memory safely
- [ ] 09. Add bounded memory retrieval
- [ ] 10. Add duplicate memory detection
- [ ] 11. Add memory edit validation
- [ ] 12. Add memory deletion validation
- [ ] 13. Add persistence tests
- [ ] 14. Add migration tests
- [ ] 15. Add corrupted-state tests
- [ ] 16. Add approval-boundary tests
- [ ] 17. Add retrieval-boundary tests
- [ ] 18. Document memory privacy model
- [ ] 19. Verify secrets are excluded
- [ ] 20. Run memory regression suite

## Part 13 — Agent monitoring and telemetry

- [ ] 01. Define normalized agent status states
- [ ] 02. Track worker lifecycle timestamps
- [ ] 03. Track task queue wait time
- [ ] 04. Track task execution duration
- [ ] 05. Track provider request duration
- [ ] 06. Add per-run summary metrics
- [ ] 07. Add failure category counts
- [ ] 08. Add stale heartbeat detection
- [ ] 09. Add telemetry retention limits
- [ ] 10. Keep telemetry local
- [ ] 11. Exclude prompts and secrets from logs
- [ ] 12. Add monitoring empty states
- [ ] 13. Add monitoring loading states
- [ ] 14. Test lifecycle metric updates
- [ ] 15. Test stale heartbeat detection
- [ ] 16. Test retention behavior
- [ ] 17. Test secret redaction
- [ ] 18. Document telemetry events
- [ ] 19. Verify UI reflects backend state
- [ ] 20. Run monitoring regression suite

## Part 14 — Task queues and parallel execution

- [ ] 01. Audit existing scheduling behavior
- [ ] 02. Define queue item schema
- [ ] 03. Add queue priority validation
- [ ] 04. Add bounded queue capacity
- [ ] 05. Prevent duplicate queued tasks
- [ ] 06. Add fair scheduling policy
- [ ] 07. Enforce global concurrency cap
- [ ] 08. Enforce provider concurrency cap
- [ ] 09. Propagate cancellation to queued work
- [ ] 10. Recover interrupted queue state
- [ ] 11. Handle queue persistence failures
- [ ] 12. Expose queue progress metadata
- [ ] 13. Add queue ordering tests
- [ ] 14. Add capacity tests
- [ ] 15. Add duplicate prevention tests
- [ ] 16. Add concurrency limit tests
- [ ] 17. Add cancellation tests
- [ ] 18. Add restart recovery tests
- [ ] 19. Document queue guarantees
- [ ] 20. Run scheduling regression suite

## Part 15 — Error handling and recovery

- [ ] 01. Inventory user-visible failure paths
- [ ] 02. Normalize recoverable error codes
- [ ] 03. Improve actionable error messages
- [ ] 04. Add retry eligibility rules
- [ ] 05. Prevent retries for unsafe operations
- [ ] 06. Add bounded retry counts
- [ ] 07. Add exponential backoff where appropriate
- [ ] 08. Preserve failed run diagnostics
- [ ] 09. Recover interrupted run metadata
- [ ] 10. Handle partial provider outages
- [ ] 11. Handle unavailable project roots
- [ ] 12. Handle disk-full failures
- [ ] 13. Add recovery state tests
- [ ] 14. Add retry policy tests
- [ ] 15. Add partial outage tests
- [ ] 16. Add interrupted run tests
- [ ] 17. Add disk failure tests
- [ ] 18. Document recovery behavior
- [ ] 19. Verify no silent data loss
- [ ] 20. Run fault-injection regression suite

## Part 16 — Security and permissions

- [ ] 01. Audit Electron security settings
- [ ] 02. Audit preload API surface
- [ ] 03. Audit IPC sender validation
- [ ] 04. Audit folder picker trust boundary
- [ ] 05. Validate all filesystem paths
- [ ] 06. Audit symlink handling
- [ ] 07. Enforce file operation size limits
- [ ] 08. Audit subprocess invocation boundaries
- [ ] 09. Keep shell execution disabled for workers
- [ ] 10. Audit credential vault usage
- [ ] 11. Redact sensitive diagnostics
- [ ] 12. Validate imported project metadata
- [ ] 13. Add security regression fixtures
- [ ] 14. Test untrusted IPC sender rejection
- [ ] 15. Test path traversal rejection
- [ ] 16. Test symlink boundary behavior
- [ ] 17. Test secret redaction
- [ ] 18. Document security assumptions
- [ ] 19. Review dependency advisories
- [ ] 20. Run security-focused test suite

## Part 17 — UI functionality and interaction polish

- [ ] 01. Audit all seven existing screens
- [ ] 02. Remove misleading preview-only actions
- [ ] 03. Add clear loading states
- [ ] 04. Add clear empty states
- [ ] 05. Add actionable error states
- [ ] 06. Improve keyboard navigation
- [ ] 07. Add consistent focus indicators
- [ ] 08. Verify accessible labels
- [ ] 09. Verify reduced-motion behavior
- [ ] 10. Improve responsive layout behavior
- [ ] 11. Improve search empty states
- [ ] 12. Improve filter persistence where appropriate
- [ ] 13. Add interaction tests for navigation
- [ ] 14. Add interaction tests for provider settings
- [ ] 15. Add interaction tests for projects
- [ ] 16. Add interaction tests for review flows
- [ ] 17. Verify light theme contrast
- [ ] 18. Verify dark theme contrast
- [ ] 19. Verify no functionality regressions
- [ ] 20. Run renderer build and UI smoke checks

## Part 18 — Performance and resource management

- [ ] 01. Measure renderer startup baseline
- [ ] 02. Measure Python bridge startup baseline
- [ ] 03. Profile large project listings
- [ ] 04. Bound renderer polling work
- [ ] 05. Avoid redundant backend refreshes
- [ ] 06. Cancel obsolete renderer requests
- [ ] 07. Reduce unnecessary component rerenders
- [ ] 08. Bound log and history rendering
- [ ] 09. Add pagination for long histories
- [ ] 10. Bound cached project context
- [ ] 11. Clean stale temporary artifacts safely
- [ ] 12. Measure worker memory usage
- [ ] 13. Add resource diagnostics
- [ ] 14. Test large project listing behavior
- [ ] 15. Test long history rendering
- [ ] 16. Test polling cleanup
- [ ] 17. Test cancellation cleanup
- [ ] 18. Document performance baselines
- [ ] 19. Verify idle resource behavior
- [ ] 20. Run performance regression checks

## Part 19 — Windows packaging and installer

- [ ] 01. Audit Electron builder configuration
- [ ] 02. Verify application identifier
- [ ] 03. Verify product naming
- [ ] 04. Verify installer output naming
- [ ] 05. Verify per-user installation behavior
- [ ] 06. Verify install-directory selection
- [ ] 07. Verify desktop shortcut creation
- [ ] 08. Verify start-menu shortcut creation
- [ ] 09. Verify Python backend resource inclusion
- [ ] 10. Verify frozen backend startup path
- [ ] 11. Verify packaged credential vault behavior
- [ ] 12. Verify upgrade installation behavior
- [ ] 13. Verify uninstall cleanup boundaries
- [ ] 14. Add Windows packaging smoke checks
- [ ] 15. Test missing backend resource handling
- [ ] 16. Test packaged bridge startup
- [ ] 17. Test clean install
- [ ] 18. Test upgrade path
- [ ] 19. Document reproducible Windows build
- [ ] 20. Generate release candidate artifact

## Part 20 — Integration and release validation

- [ ] 01. Run Python unit suite
- [ ] 02. Run bridge contract suite
- [ ] 03. Run provider adapter suite
- [ ] 04. Run orchestrator suite
- [ ] 05. Run worker suite
- [ ] 06. Run workspace security suite
- [ ] 07. Run review/apply/rollback suite
- [ ] 08. Run TypeScript typecheck
- [ ] 09. Run Vite production build
- [ ] 10. Run Electron startup smoke test
- [ ] 11. Validate Linux launch workflow
- [ ] 12. Validate Windows packaging workflow
- [ ] 13. Review CI failures
- [ ] 14. Fix integration regressions
- [ ] 15. Verify migration compatibility
- [ ] 16. Verify local data preservation
- [ ] 17. Verify credential secrecy
- [ ] 18. Verify no cloud video or remote file transfer assumptions
- [ ] 19. Prepare release notes
- [ ] 20. Record release validation results

## Part 21 — Final product polish and documentation

- [ ] 01. Review all seven screens end-to-end
- [ ] 02. Verify Home dashboard data accuracy
- [ ] 03. Verify Projects workflows
- [ ] 04. Verify Agents live status
- [ ] 05. Verify Master Control Room workflow
- [ ] 06. Verify Workspace inspection workflow
- [ ] 07. Verify Review Center workflow
- [ ] 08. Verify Settings provider workflow
- [ ] 09. Polish terminology consistency
- [ ] 10. Polish status and error copy
- [ ] 11. Verify theme consistency
- [ ] 12. Verify keyboard and accessibility behavior
- [ ] 13. Update root README
- [ ] 14. Update desktop UI README
- [ ] 15. Update architecture documentation
- [ ] 16. Update security documentation
- [ ] 17. Update troubleshooting guide
- [ ] 18. Update release checklist
- [ ] 19. Capture final test and build evidence
- [ ] 20. Prepare final release summary

## Execution rules

1. Work on `main` after checking the current branch head.
2. Pull/reconcile the latest repository state before each implementation batch.
3. Make one meaningful change per commit; keep commits small and descriptive.
4. Run the narrowest relevant tests after each change and broader suites at integration checkpoints.
5. Never claim a build or test passed unless it was actually run and its result was inspected.
6. Do not overwrite user data, weaken path validation, expose provider credentials, or allow worker agents to execute arbitrary shell commands.
7. Keep all changes on the requested branch; do not merge or create a release without explicit instruction.
8. Mark a milestone complete only after its code change and validation are complete.


## Live execution status

- **Verified commits on this work branch:** 47 / 420 planned.
- **Current focus:** Electron–Python bridge reliability, provider payload validation, persisted worker history, and Review Center run loading.
- **Latest verified branch head:** `9528143128428300f93a7e92c81411804a24a04c`.
- **Validation:** GitHub Actions is triggered for pushed changes; check the latest run before treating a batch as passed.
- **Counting rule:** Count only distinct, meaningful commits with reviewable code, tests, or documentation changes. A push or a cancelled CI run does not count as a completed feature.
