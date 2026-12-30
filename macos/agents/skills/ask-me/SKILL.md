---
name: ask-me
description: Asks the user questions they can answer in a few clicks, with the evidence next to the choices. Use before asking the user any question or putting a decision to them, including questions that come from another skill.
---

# Ask me

Look up facts first. Use a sensible default for small, reversible choices. When you need my decision, ask everything you can in one round. Save dependent questions for later.

## Write the question

- Make each question stand on its own. Explain what changes and show the evidence I need to decide.
- Give me distinct options. Compare them on the same facts and explain your recommendation.
- For permission to post, merge, delete or spend, show exactly what will happen. Leave the choice to me without recommending or preselecting an answer. Silence never counts as approval.

## Pick the quickest way to answer

1. Use the built-in picker when the questions fit. Put the recommended option first with the deciding fact in its description. Use previews for short examples or small tables. Show longer comparisons before the picker. In T3 Code, use `send_to_user` for Markdown or `html_preview` followed by `html_render` for a page.
2. For side-by-side choices, questions that exceed the picker's limits or several questions without a picker, read [Make a question page](question-page.md).
3. For one simple question without a picker, ask in plain text. Make it easy to answer with “yes” or “no.”
