# MORGEN BRIEF

Independent commentary on financial markets and M&A — **https://morgen-brief.github.io**

## How to publish an article

Each article is a Markdown file. Same file name in each language = translations of the same article.

```
content/
  en/  it/  es/
    about.md              → About page
    markets/<slug>.md     → Financial Markets (Markets Wrap)
    ma/<slug>.md          → M&A deal analysis
data/deals.yaml           → rows of the M&A Deal Tracker table (`group:` = industrial | healthcare | energy)
```

Article header:

```markdown
---
title: "Markets Wrap — Week 51: ..."
date: 2026-12-18
author: Marco Moretti
summary: One or two sentences shown in lists and on Google.
tags: [Equities, Rates]
sector: energy        # M&A articles only: industrial | healthcare | energy
---

Text in Markdown. Tables, lists, **bold**, links and images all work.
```

Every push to `main` rebuilds and publishes the site automatically (GitHub Actions, ~1 minute).

## Working in two

Markets and M&A live in separate folders, so two authors can work at the same time without conflicts. Edit files directly on github.com, in VS Code, or send the text to Claude to format and publish.

## Build locally (optional)

```bash
pip install -r requirements.txt
python3 build.py
python3 -m http.server -d _site 8000   # open http://localhost:8000
```

Set `show_sample_banner: false` in `site.yaml` once the sample articles are replaced.
