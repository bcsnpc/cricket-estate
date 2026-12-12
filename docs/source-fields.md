# Source fields

The source is Cricsheet JSON, format version recorded in `meta.data_version`.
The original document stays intact in native Azure SQL `json` and as an unparsed
string in Bronze. Silver is the first estate layer that parses match documents.

Format reference: https://cricsheet.org/format/json/ and https://cricsheet.org/format/.
Registers: https://cricsheet.org/register/.

| JSON path | Use |
| --- | --- |
| `meta.data_version`, `created`, `revision` | Retained in the original document for provenance. |
| `info.dates` | First date becomes the match date; latest date determines the recent load batch. All dates remain in source. |
| `info.gender`, `match_type` | Source validation of the selected men’s T20 releases. |
| `info.balls_per_over`, `overs` | Recorded over length and scheduled innings length. |
| `info.teams` | Match teams, opposing team lookup and team dimension. List position does not imply batting order. |
| `info.players` | Recorded playing lists, including replacement/substitution cases when supplied. |
| `info.registry.people` | Authoritative mapping of each recorded person spelling to a stable Cricsheet identifier. |
| `info.venue`, `city` | Original venue/city plus canonical venue identity resolved through the venue register. |
| `info.event.name`, `event.stage`, `season` | Event and season labels. Season stays text, including split-year seasons. |
| `info.officials` | Officials and their roles, including umpire, reserve, TV umpire and referee lists. |
| `info.toss.winner`, `decision` | Toss winner and bat/field decision. |
| `info.outcome.winner`, `by.runs`, `by.wickets` | Winner and winning margin, when supplied. |
| `info.outcome.result` | Tie, no result or abandoned flag; absence means ordinary completed outcome. |
| `info.outcome.method` | D/L or DLS flag. |
| `info.outcome.eliminator`, `bowl_out` | Tie-break winner and flag, kept separate from a regular-innings win. |
| `info.player_of_match` | Person-of-the-match flags on the match’s people records. |
| `innings[].team`, `super_over` | Batting team and super-over marker. Bowling team comes from the other match team. |
| `innings[].target.runs`, `target.overs` | Recorded chase target and target overs. |
| `innings[].declared`, `forfeited`, `penalty_runs.pre`, `post` | Retained innings properties and penalty awards outside individual deliveries. |
| `innings[].overs[].over` | Zero-based source over index; displayed as one-based in Silver. |
| `innings[].overs[].deliveries[]` | Actual delivery list, including wides and no-balls. The list index supplies the delivery sequence. |
| `deliveries[].batter`, `bowler`, `non_striker` | Recorded names resolved through the match registry. |
| `deliveries[].runs.batter`, `extras`, `total` | Bat runs, extras and total runs. |
| `deliveries[].runs.non_boundary` | Excludes all-run fours or sixes from boundary counts when explicitly marked. |
| `deliveries[].extras.wides`, `noballs`, `byes`, `legbyes`, `penalty` | Extra type flags and run amounts. Missing types mean zero. |
| `deliveries[].wickets[].kind`, `player_out` | Dismissal classification and the person out, which can differ from the striker. |
| `wickets[].fielders[].name`, `substitute` | Named fielders and substitute flag. Missing names remain unknown. |

`match_id` and `json_path` accompany every Silver record. Paths include the actual
innings, over and delivery array indexes. They are evidence locations, not inferred
scoreboard ball labels. The original field spelling is preserved in the source.

People register CSV columns are retained as supplied in `src.person_register`.
`identifier` is the join key; `unique_name` supplies the display name. `names.csv`
is downloaded for alias inspection, but an ambiguous alias never overrides the
match’s registry mapping. Venue register names are matched after trimming and
case folding; the original spelling is also retained.
