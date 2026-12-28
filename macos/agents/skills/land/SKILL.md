---
name: land
description: Merges a pull request or stack once CI is clean and every review comment is addressed. Use when asked to land, merge or ship a PR or a stack.
---

# Land a pull request or stack

My instructions say which repositories you can post to and merge in without asking. If they don't cover this one, show me each reply, push or merge and wait for my approval first.

Merge only when both rules hold for every PR being merged:

1. **CI is clean.** Every check on the latest commit has finished, and none failed.
2. **Review comments are addressed.** Each one is either fixed or answered with a reason. This includes comments from bots.

`scripts/pr-ready.sh` checks what GitHub can report. Run it from the repository, using the path to this skill's folder:

```bash
scripts/pr-ready.sh          # every open PR in the current stack, or this branch's PR
scripts/pr-ready.sh 41 42    # specific PRs
```

It exits 0 when everything is ready, 1 when something needs work, and 2 when it couldn't check.

GitHub doesn't track whether general PR comments and review summaries were addressed. The script prints them, so read them and decide. If an automated reviewer is still working on the latest commit, don't merge until it finishes.

## Getting to ready

- Fix failing checks at their cause. Don't skip, weaken or delete a check to make it pass.
- If a job failed for a transient reason, retry only the affected jobs on the current commit. Don't push empty commits or restack to restart CI.
- After pushing a fix, reply on its thread and resolve it. Put the thread ID directly in the `gh api graphql` command, not in a variable, so the review hook can see which repository it belongs to. If you disagree with a person's comment, reply with the reason and leave the thread open for them. The PR waits until it's settled.
- If the repository has no CI, say so and ask before merging.

## Updating a stack

One push can restart CI on every PR whose head changes. Read all available feedback first and group fixes by the branch that owns the code.

1. Inspect the stack with `gh stack view --json`. Record the remote heads with `git ls-remote --branches <remote>`. Avoid `gh stack sync` for inspection because it can rebase and push.
2. Commit the fixes locally. If only the top changed, skip the rebase. Otherwise run `gh stack rebase --upstack --no-trunk` once from the lowest changed branch. Include trunk only to resolve a conflict, satisfy a merge requirement or pick up a required change. If blocked, fix the cause without disturbing unrelated work. Don't merge each parent into its child or force-push branches one at a time.
3. Compare local branch SHAs with the remote heads. In `main ← A ← B ← C`, a fix to B should change only B and C. If A moved too, investigate before pushing. If no heads changed, skip the push.
4. Test the affected layers and the combined result. Run `gh stack push` once for the batch. If adding PRs, use `gh stack submit --auto --open` instead. Verify the new heads and check CI and reviews on those commits.

## Merging

Run the script again just before merging, because a push restarts CI and can bring new comments.

- **Stack:** Run `gh stack merge <pr-number> --yes` once for the requested group. Use the PR at the top of that group. Check it and every open PR below it because they merge together. Avoid landing one layer at a time because GitHub may rebase the rest after each merge. After a partial merge, inspect the remaining heads before doing any local rebase.
- **Single PR:** `gh pr merge <number> --match-head-commit <sha>`, with the SHA the script printed.

Use the merge method the repository already uses. Never use `--admin` or otherwise bypass branch protection. Finish by reporting what merged and anything still open.
