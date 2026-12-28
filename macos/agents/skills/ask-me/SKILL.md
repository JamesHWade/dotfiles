---
name: ask-me
description: Asks the user questions they can answer in a few clicks, with the evidence next to the choices. Use before asking the user any question or putting a decision to them, including questions that come from another skill.
---

# Ask me

This covers how to ask, not when. It isn't a reason to ask more.

## Write the question

- Look up the facts first. Ask only for the decision.
- Ask everything you can ask now in one round. Leave out any question that depends on an answer you don't have yet.
- Make each question stand on its own. Say what it changes, and show what I need to decide: the numbers, the code, the screenshot or the error.
- Give real options that differ in ways I care about, and compare them on the same facts. Say which one you recommend and why.
- Keep the words few. Use a table, a diagram or a picture where it's quicker to read than a sentence.
- For approval to post, merge, delete or spend, show exactly what will happen and don't mark a recommendation.

## Pick the quickest way to answer

1. **Your built-in question picker**, such as `AskUserQuestion` or `request_user_input`. Use it whenever you have one and the questions fit its limits. My click goes straight back to you.
   - Put the recommended option first, and the deciding fact in its description.
   - If options have previews, use them for code, layouts or small tables.
   - If the evidence is a chart, screenshot or long comparison, show that in the chat first, then open the picker. In T3 Code, use `html_render` for a page or `send_to_user` for Markdown.
2. **A question page**, described below. Use it when you have no picker, when there are too many questions for one, or when I need to see the options side by side.
3. **Plain text**, for one simple question when you have no picker. Word it so "yes" accepts your recommendation.

## Make a question page

Write the questions as JSON in a temporary folder, then run the script from this skill's folder:

```bash
scripts/ask-page.py /path/to/questions.json    # writes /path/to/questions.html
```

```json
{
  "title": "Session storage",
  "context": "One line on what these answers unblock.",
  "questions": [
    {
      "title": "Where should sessions live?",
      "why": "Changing this later means a migration.",
      "evidence_html": "<table>...</table>",
      "options": [
        {
          "label": "SQLite",
          "detail": "One file next to the app.",
          "facts": {"Setup": "None", "Writes at once": "One"},
          "recommended": true
        },
        {
          "label": "Postgres",
          "detail": "A separate server.",
          "facts": {"Setup": "A server to run", "Writes at once": "Many"}
        }
      ]
    },
    {"title": "What should the first release leave out?"}
  ]
}
```

- Only `title`, `questions` and each option's `label` are required.
- `facts` are short comparisons. Give every option the same ones in the same order.
- `multi: true` lets me pick several. Leave out `options` for a written answer, and use `placeholder` to show an example.
- A recommended option starts out picked, so I only change what I disagree with.
- `evidence_html` goes above the options, and `visual_html` goes inside one. Both take HTML such as tables, `<pre>`, inline SVG, and images with absolute paths. Use `currentColor` and the classes `good`, `bad` and `warn`, so they work in light and dark. Escape any text you didn't write.

Show the page where I'll see it soonest:

- **T3 Code:** show it in the chat. Pass the file's path to `html_preview` to check it, then to `html_render`. Only full-access threads accept a path. In other threads, skip the preview and pass the file's contents to `html_render` as `html`, unchanged. Those threads also refuse local images, so open a page that has them in the browser.
- **Anywhere else on this Mac:** run `open` on the file. Also give me its full path.
- **No screen on this machine**, such as a cloud or SSH session: ask in plain text, with numbered questions and lettered options.

Then end your turn with one line that says what you need. Don't repeat the questions. I'll press **Copy answers** and paste the result. If I leave a question unanswered, use a sensible default and tell me which. Never treat silence as approval.
