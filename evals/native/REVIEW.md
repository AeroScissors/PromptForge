# Independent review of the portable kit

This review copy derives from the supplied Phase 2.1.1 kit. Its original build manifest identifies e1b2509. Duet reported a later branch head f081d0a. The live repository was not checked. No changes were pushed. D and E, their four packaged distributions, all fixtures and the development plan are byte-identical to the supplied kit. The sealed datasets are absent.

## What changed

- The original kit’s plan check tried to read Git commits from an archive. The reviewed copy verifies the exported source hashes and commit IDs, rebuilds the packages from those sources, and compares the generated plan with both saved plan files.
- The original instructions prepared an extra help request and then increased limits without the required approval flag. Sections 4 and 5 now use a single manifest. The pilot is E on R-HELP-01. A separate continuation command checks that the pilot succeeded without edits, uses the existing approval flag for a deliberate limit increase, skips the completed run and executes at most 19 remaining cases. The persistent ledger is unchanged.
- Two mock integration tests exercise the pilot and continuation. The portable plan test is enabled. Tests that rely on POSIX mock executables skip on Windows to avoid launching real command-line tools. Use WSL for the fuller test suite.
- Empty template handlers produced warnings in a simulated DOM. Real visual confirmation is pending. The added browser page embeds exact template bytes and appends a reporting probe in sandboxed frames. The Playwright checker now rejects missing screenshot pairs and failed tracked clicks, requires numeric canvas checksums and compares UI reloads at the same width and view. It still needs a browser run. An animation can affect screenshot comparisons.

## Evidence boundary

The supplied kit ran 195 tests here, with 175 passes and 20 skips. The original archive did not contain the Git history needed for every test. The revised kit has extra mock checks. Codex CLI 0.172.0-alpha.2 passed flag preflight. The Claude executable and Playwright browser binary were unavailable in this workspace. No native model calls, production installation, online uploads to model providers or holdout runs occurred. The help pilot uses account allowance only when you run section 4. Check your provider billing settings before execution.
