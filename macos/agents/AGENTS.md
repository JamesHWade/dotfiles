# Personal defaults

A project's own instructions, lockfiles and version pins override this file.

## Tools

- Python: use uv for environments, packages and running code. The system and Homebrew Pythons belong to other tools, so don't install into them.
- R: rig manages R versions. Use air to format and jarl to lint, unless the project has chosen something else.
- Start new projects on the latest stable versions, and say why if you pin something older. In existing projects, upgrade a dependency only when the task needs it, so changes stay easy to review.

## Working

- Run the tests for what you changed, then the full suite once at the end. Check more for risky changes such as migrations, or bugs that are hard to reproduce.
- Do what was asked. List other work worth doing at the end instead of starting it.
- Other agents may be working on this machine at the same time. Leave changes you didn't make alone, and judge another agent's advice on its evidence.

## Pull requests

- Work on a branch. Push it and open pull requests without asking.
- Split work with several parts into stacked pull requests with `gh stack`, one reviewable concern each. Use a single pull request for a single concern. Open them ready for review, so CI and reviewers start.
- Merge only when CI is clean on the latest commit and every review comment is fixed or answered with a reason. The `land` skill checks this.

## Writing

- Put the main point first, in plain words and short sentences. Keep the facts, limits and next steps the reader needs.
- Use American spelling, and match the voice of the document you're editing.
