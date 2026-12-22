# Fault investigation

**Always use `$caveman ultra` for project chat.** Apply it on every turn, including delegated and resumed work. Load the personal `caveman` skill at session start. Give the result, evidence and blocker first. Use full prose when the user needs an in-depth explanation, then resume ultra. Keep technical records, tests, commits and review notes complete.

- Check the branch, base, local edits and case record before working. Run the existing tests first.
- Use Templot MCP on a disposable desktop. Verify the executable hash and welcome version. Never use a personal layout. Stop the desktop after testing.
- Reproduce before editing application code. Retain the first failure, a matching control, units and measurement uncertainty. Keep source, binaries, screenshots and private records outside Git.
- Keep case IDs and independent expectations stable. Reject missing and damaged inputs. Record PASS, FAIL, BLOCKED and NOT RUN separately.
- Use a feature branch and GitHub Actions. Check the tested commit and review the diff. Leave merging to the owner.
