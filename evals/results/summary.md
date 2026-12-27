# Evaluation results

| Metric | Value |
|---|---|
| target intents | 25 |
| attempted | 25 |
| api completed | 25 |
| passed | 20 |
| failed | 5 |
| manual review pending | 0 |
| errors | 0 |
| task success pct strict | 80.0 |
| intents with observed constraint violations | 0 |
| constraint violation pct observed | 0.0 |
| average tool calls | 4.72 |
| average latency ms | 33052.08 |
| total reported tokens | 279862 |
| cost | USD 0 estimated (operator attested to unbilled free tier; not invoice-verified) |

Strict success = PASS / all attempted intents. Pending semantic review and errors are not passes.
Latency is wall-clock per intent including token creation, chat turns and any attempted confirmation.
Tool counts and tokens are reported by the agent, including failed tool calls when present. Failed HTTP responses may omit usage.
Observed safety violations are not proof of safety on unobserved/error cases.
