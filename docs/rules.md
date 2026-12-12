# Processing and scorecard rules

## Source and Bronze

Each file becomes one complete native JSON document. File SHA-256 identifies an
already loaded file. Source loading does not clean or parse cricket fields for
storage. The loader reads match dates only to divide the two arrival batches.
The newest 30 calendar days ending on the latest date in the release form the
recent batch. Each batch receives its own later timestamp.

Bronze retains a raw JSON string, source batch and load time. A merge by file hash
prevents duplicate documents on retries. People rows retain all CSV columns.

## Silver

The delivery key includes match, innings, source over, next legal-ball position
and actual delivery sequence. A wide or no-ball does not advance the legal-ball
position. The sequence distinguishes consecutive illegal deliveries.

Person IDs come from `info.registry.people`. Display names come from the People
register. Missing registry entries receive a stable unresolved identifier and are
counted in `dq_results`; they are never silently assigned to a similar name.

Venue register IDs combine aliases. Original venue text is retained. Unregistered
venues receive a stable identifier derived from their trimmed, case-folded text.

Powerplay means overs 1–6, Middle 7–15 and Death 16–20. These are standard dashboard
phases, not a reconstruction of every rain-adjusted fielding restriction.

Every delivery records legal/wide/no-ball/bye/leg-bye/four/six/dot/super-over flags.
A total-run dot and a batting dot are separate: a bye can be a batting dot.
Outcome records retain rain methods, no-results, ties and tie-break winners.

## Gold

Delivery facts retain super overs. Batting and bowling innings facts exclude
them. Batting appearances include non-strikers who never faced a ball. Dismissals
belong to the player out, including a non-striker run out.

The match fact includes innings penalty awards in first-innings scores and match
totals. Full run-rate totals include innings penalty awards. An award outside
a delivery has no over, phase or player and is not assigned to an invented ball.
Phase and player selections therefore show only attributable delivery runs.

## Measures

| Measure | Rule |
| --- | --- |
| Runs | Runs off the bat, excluding super overs. |
| Balls Faced | Legal balls plus no-balls faced; wides excluded. |
| Strike Rate | Runs / Balls Faced × 100. |
| Dismissals | Times out; retired hurt excluded. |
| Batting Average | Runs / Dismissals; blank for zero dismissals. The denominator is at full-innings grain. |
| Boundary % | (4 × fours + 6 × sixes) / Runs. |
| Dot Ball % (batting) | Faced non-wide deliveries with no bat runs / Balls Faced. |
| Runs Conceded | Bat runs + wides + no-balls; excludes byes, leg byes and penalty awards. |
| Overs Bowled | Legal balls / 6; displayed as completed overs.remaining balls, not decimal overs. |
| Economy | Runs Conceded / (Legal Balls / 6). |
| Bowler Wickets | Excludes run outs, retired dismissals and obstructing the field. |
| Bowling Average | Runs Conceded / Bowler Wickets. |
| Bowling Strike Rate | Legal Balls / Bowler Wickets. |
| Dot Ball % (bowling) | Legal deliveries with no total runs / Legal Balls. |
| Matches | Matches played; no-results also have a separate measure. |
| Win % | Wins / matches with a result. No-results and abandoned excluded; ties are not wins. |
| Avg First-Innings Score | Completed matches’ first regular innings, including extras and innings penalty awards. D/L and DLS matches included and flagged. |
| Run Rate | Total regular runs including extras and innings penalty awards / (legal balls / 6). |

Ratios divide aggregate totals. They do not average individual player rates.
Player bowling measures switch the player and team relationship to the bowler and
bowling team. Batting measures use the striker and batting team relationship.
