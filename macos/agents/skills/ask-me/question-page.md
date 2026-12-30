# Make a question page

Write the questions as JSON in a temporary folder. Run the script from the skill's folder.

```bash
uv run --no-project scripts/ask-page.py /path/to/questions.json    # writes /path/to/questions.html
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
- A recommended option starts out picked. Leave approval questions unselected.
- `evidence_html` goes above the options, and `visual_html` goes inside one. Both take HTML such as tables, `<pre>`, inline SVG, and images with absolute paths. Use `currentColor` and the classes `good`, `bad` and `warn`, so they work in light and dark. Escape any text you didn't write.

## Show the page

- In T3 Code, check the page with `html_preview`, then show it in chat with `html_render`. In full-access threads, pass the file's absolute path. In other threads, pass its contents as `html` to both tools. If the page needs local images and the thread can't display them, open the file in the browser.
- Elsewhere on this Mac, run `open` on the file and give me its full path.
- Without a screen, ask in plain text with numbered questions and lettered options.

After showing a page, tell me in one line to press **Copy answers** and paste the result. Avoid repeating the questions. Use defaults for skipped items only when the choice is small and reversible, and say what you chose. Never infer approval.
