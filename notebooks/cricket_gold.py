"""Star projections; source views use the Silver table names below."""
QUERIES={
'dim_player':"""SELECT player_id, MAX(player_name) AS player_name FROM people
 WHERE is_player GROUP BY player_id""",
'dim_team':"SELECT DISTINCT team AS team_name FROM match_teams",
'dim_venue':"SELECT venue_id,MAX(venue_name) AS venue_name,MAX(city) AS city FROM venues GROUP BY venue_id",
'dim_competition':"SELECT DISTINCT competition, CASE WHEN competition='ipl' THEN 'Indian Premier League' ELSE 'Men T20 internationals' END AS competition_name FROM matches",
'dim_season':"SELECT DISTINCT season FROM matches",
'dim_date':"SELECT DISTINCT match_date, SUBSTRING(CAST(match_date AS STRING),1,4) AS calendar_year, SUBSTRING(CAST(match_date AS STRING),6,2) AS calendar_month FROM matches",
'dim_phase':"SELECT DISTINCT phase FROM deliveries",
'fact_delivery':"SELECT * FROM deliveries",
'fact_batting_innings':"""WITH participants AS (
 SELECT DISTINCT match_id,innings_number,batter_id AS player_id,batting_team AS team_name,bowling_team AS opponent,
 competition,season,match_date,venue_id FROM deliveries WHERE NOT is_super_over
 UNION
 SELECT DISTINCT match_id,innings_number,non_striker_id AS player_id,batting_team AS team_name,bowling_team AS opponent,
 competition,season,match_date,venue_id FROM deliveries WHERE NOT is_super_over
), scored AS (
 SELECT match_id,innings_number,batter_id AS player_id,batting_team AS team_name,bowling_team AS opponent,
 competition,season,match_date,venue_id,SUM(batter_runs) AS runs,SUM(balls_faced) AS balls_faced,
 SUM(CASE WHEN is_four THEN 1 ELSE 0 END) AS fours,SUM(CASE WHEN is_six THEN 1 ELSE 0 END) AS sixes,
 SUM(CASE WHEN is_batting_dot THEN 1 ELSE 0 END) AS dot_balls
 FROM deliveries WHERE NOT is_super_over
 GROUP BY match_id,innings_number,batter_id,batting_team,bowling_team,competition,season,match_date,venue_id
), b AS (
 SELECT p.*,COALESCE(s.runs,0) AS runs,COALESCE(s.balls_faced,0) AS balls_faced,
 COALESCE(s.fours,0) AS fours,COALESCE(s.sixes,0) AS sixes,COALESCE(s.dot_balls,0) AS dot_balls
 FROM participants p LEFT JOIN scored s ON p.match_id=s.match_id AND p.innings_number=s.innings_number AND p.player_id=s.player_id
), w AS (
 SELECT match_id,innings_number,player_out_id,SUM(CASE WHEN is_dismissal THEN 1 ELSE 0 END) AS dismissals
 FROM wickets WHERE NOT is_super_over GROUP BY match_id,innings_number,player_out_id
) SELECT b.*,COALESCE(w.dismissals,0) AS dismissals FROM b LEFT JOIN w
 ON b.match_id=w.match_id AND b.innings_number=w.innings_number AND b.player_id=w.player_out_id""",
'fact_bowling_innings':"""SELECT match_id,innings_number,bowler_id AS player_id,bowling_team AS team_name,batting_team AS opponent,
 competition,season,match_date,venue_id,SUM(runs_conceded) AS runs_conceded,
 SUM(CASE WHEN is_legal_ball THEN 1 ELSE 0 END) AS legal_balls,SUM(bowler_wickets) AS bowler_wickets,
 SUM(wides) AS wides,SUM(noballs) AS noballs,SUM(byes) AS byes,SUM(legbyes) AS legbyes,
 SUM(CASE WHEN is_dot_ball AND is_legal_ball THEN 1 ELSE 0 END) AS dot_balls
 FROM deliveries WHERE NOT is_super_over
 GROUP BY match_id,innings_number,bowler_id,bowling_team,batting_team,competition,season,match_date,venue_id""",
'fact_match':"""WITH i AS (
 SELECT match_id,SUM(total_runs+penalty_pre+penalty_post) AS total_runs,SUM(wickets) AS wickets,
 MAX(CASE WHEN innings_number=1 THEN total_runs+penalty_pre+penalty_post END) AS first_innings_score,
 MAX(CASE WHEN innings_number=1 THEN penalty_pre+penalty_post ELSE 0 END) AS first_innings_penalty,
 MAX(CASE WHEN innings_number=2 THEN penalty_pre+penalty_post ELSE 0 END) AS second_innings_penalty,
 MAX(CASE WHEN innings_number=1 THEN batting_team END) AS batting_first,
 MAX(CASE WHEN innings_number=2 THEN batting_team END) AS chasing_team
 FROM innings WHERE NOT is_super_over GROUP BY match_id
) SELECT m.*,t.toss_winner,t.decision AS toss_decision,i.total_runs,i.wickets,i.first_innings_score,i.first_innings_penalty,i.second_innings_penalty,i.batting_first,i.chasing_team,
 CASE WHEN NOT m.is_no_result AND i.first_innings_score IS NOT NULL THEN true ELSE false END AS is_completed
 FROM matches m LEFT JOIN toss t ON m.match_id=t.match_id LEFT JOIN i ON m.match_id=i.match_id"""
}
