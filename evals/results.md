# Evaluation results

## Search

How high the right code ranks, for 11 questions about `pallets/itsdangerous`.
Run with `python -m evals.run`.

| Version | Top 5 | Top 10 | Top 20 |
|---|---|---|---|
| Handmade search, PostgreSQL | 9/11 | 10/11 | 11/11 |
| LangChain | 9/11 | 10/11 | 11/11 |

The app sends the top 10 to Gemini. The one question that misses ("How does it know a
token is too old?", #13) is why Gemini can also look up code by name.

## Finding bugs

7 short code samples with a planted bug, and 3 without one.
Run with `python -m evals.run_bugs`.

| Version | Bugs found | False alarms |
|---|---|---|
| One call | 7/7 | 0 |
| With double-check | 7/7 | 0 |

These samples are too easy to show whether the double-check helps. Harder ones are needed.
