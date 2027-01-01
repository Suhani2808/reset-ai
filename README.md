# Reset

**Live app:** https://coruscating-dusk-7e7b9d.netlify.app, a 90-day game against who you were yesterday.

This repo is not the live app's source. It holds the planning engine I am testing for it: a coach that plans your day around the time and energy you really have.

**Status:** the engine is a working prototype that runs locally.

![Reset screen](docs/screen.png)

## The problem
Habit apps record what you did. They rarely tell you what to do today when you are tired, short of time and behind on something important.

## What it does
- Measures streaks, the last 7 days against the 21 before, and weekdays you usually miss
- Names what is wrong: slipping, weekday gap, overload or low energy
- Plans at most 3 actions that fit your available minutes, with a reason for each
- Shows the full decision trace

## How it works
```mermaid
flowchart LR
  A[Habits and goals] --> B[Observe] --> C[Diagnose] --> D[Prioritise] --> E[Retrieve advice] --> F[Plan] --> G{Fits the day?}
  G -->|yes| H[Show plan and reasons]
  G -->|no| I[Reject]
```
The steps are plain functions, so this is a fixed agent workflow, not a free-roaming agent. An LLM is optional and only rewords the closing note.

## Reset coach
[Try the coach](https://suhani2808.github.io/portfolio/coach/). Say what went wrong today and get one small next step from the 16 advice cards. Anything that sounds like a crisis always shows the Tele-MANAS helpline, before any search.

On questions written after it was finished, word search found the right card for 6 of 17 and refused 5 of 5 that don't belong. Meaning search, an optional 23 MB download, found 7. Neither used a wrong card, but both miss a lot of everyday wording. [Run the test yourself](https://suhani2808.github.io/portfolio/bot/lab/).

## Run it
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py            # open http://localhost:5001
python -m pytest         # tests
python evals/run.py      # the results below
```

Optional: set `ANTHROPIC_API_KEY` for LLM wording. Never commit the key.

## Results
| Test | Result |
|---|---|
| Right advice card is the top result | 19 of 20 |
| Right advice card is in the top 3 | 20 of 20 |

The 20 test questions were written alongside the cards, so this is a check that retrieval works, not proof of how it does with real users.

## Decisions and trade-offs
| Decision | Why | Cost |
|---|---|---|
| Rules decide, the LLM only rewords | Repeatable, testable and free | Less flexible conversation |
| TF-IDF instead of embeddings | Only 16 short cards | Misses very unusual wording |
| Maximum 3 actions | A plan should reduce load | Cannot plan a whole day |
| Low energy shrinks habits | Keeps the routine alive | Slower progress on some days |

## Limits
- Single user with no login, so run it on your own computer
- Thresholds are my product guesses and need testing with users

## Where it could go
- Metric to prove first: share of users who still check in during week 4
- Next: 10 user interviews, reminders, login, then test embeddings against TF-IDF

Built by Suhani Malhotra.
