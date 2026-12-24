---
name: land
description: Merge a pull request or stack once it meets my merge rules. Use when asked to land or merge a PR or a stack.
---

# Land a pull request or stack

This is for repositories owned by `JamesHWade`. In anyone else's repository, show me each reply, push or merge and wait for my approval first.

Merge only when both rules hold for every PR being merged:

1. **CI is clean.** Every check on the latest commit has finished, and none failed.
2. **Review comments are addressed.** Each one is either fixed or answered with a reason. This includes comments from bots.

`scripts/pr-ready.sh` checks what GitHub can report. Run it from the repository, using the path to this skill's folder:

```bash
scripts/pr-ready.sh          # every open PR in the current stack, or this branch's PR
scripts/pr-ready.sh 41 42    # specific PRs
```

It exits 0 when everything is ready, 1 when something needs work, and 2 when it couldn't check.

GitHub doesn't track whether general PR comments and review summaries were addressed. The script prints them, so read them and decide. If an automated reviewer is still working on the latest commit, wait for it.

## Getting to ready

- Fix failing checks at their cause. Don't skip, weaken or delete a check to make it pass.
- In a stack, make each fix on the branch that owns the code, then rebase the branches above it. The `gh-stack` skill has the commands.
- After pushing a fix, reply on its thread and resolve it. Put the thread ID directly in the `gh api graphql` command, not in a variable, so the review hook can see which repository it belongs to. If you disagree with a person's comment, reply with the reason and leave the thread open for them. The PR waits until it's settled.
- If the repository has no CI, say so and ask before merging.

## Merging

Run the script again just before merging, because a push restarts CI and can bring new comments.

- **Stack:** `gh stack merge <pr-number> --yes`. This merges that PR and every open PR below it, so check all of them.
- **Single PR:** `gh pr merge <number> --match-head-commit <sha>`, with the SHA the script printed.

Use the merge method the repository already uses. Never use `--admin` or otherwise bypass branch protection. Finish by reporting what merged and anything still open.
