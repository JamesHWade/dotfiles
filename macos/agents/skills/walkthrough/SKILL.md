---
name: walkthrough
description: Walks through a screen, user flow or command step by step. Use when asked to explain a flow or before building a substantial new screen or interaction. Skip routine fixes, refactors and small edits.
---

# Walkthrough

Describe what the person sees and does, one step at a time. For a package or command-line tool, show the calls, output and errors.

## Explain a flow

When the user asks for a walkthrough alone, explain it in chat. Ground an existing flow in the product or code. Label proposed behavior clearly. Stop after the explanation. Save a spec or start implementation only if requested.

## Build a substantial change

For a new screen or a significant change to how someone completes a task, describe the proposed flow before building. Skip this step for small changes, fixes and refactors.

- Cover first use, nothing to show, coming back later and failure.
- Use a mock-up where words aren't enough.
- List where this differs from the issue or spec.
- List the choices that are costly to change later.
- End with the checks that would show it works.

Leave out implementation details. Save the walkthrough where the project keeps specs, or show it in chat if there's no such place.

Use `ask-me` to get one approval for the proposed flow. If the user already approved that flow, proceed directly. Build through completion, then compare the result with each step and report any differences.
