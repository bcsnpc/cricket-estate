"""Public field documentation shared by Delta metadata and the semantic model."""
FIELDS={
'match_id':'Cricsheet match identifier from the source JSON file name.',
'json_path':'Path to this record in the original complete match JSON document.',
'source_batch':'Identifier of the Azure SQL load batch that supplied the source document.',
'competition':'Source competition code: IPL or men T20 internationals.',
'season':'Season label exactly as supplied by Cricsheet, retained as text.',
'match_date':'First recorded calendar date of the match, in ISO date form.',
'venue_id':'Canonical venue register identifier, or stable hash when not registered.',
'venue_name':'Canonical venue name from the downloaded Cricsheet venue register.',
'venue_original':'Venue spelling exactly as recorded in the source match.',
'city':'City recorded in the source match; empty when not supplied.',
'team1':'First team in the source team list, not necessarily the team batting first.',
'team2':'Second team in the source team list.',
'balls_per_over':'Number of legal balls in one over according to the source match.',
'player_id':'Cricsheet registry person identifier, preserved across name spellings.',
'player_name':'Unique display name from the People register, falling back to source spelling.',
'recorded_name':'Person spelling recorded in this match registry.',
'team_name':'Team represented by this player innings or team dimension row.',
'team':'Team name as recorded in the match team or playing XI list.',
'opponent':'Opposing team for this batting or bowling innings.',
'batter_id':'Cricsheet identifier of the striker facing this delivery.',
'bowler_id':'Cricsheet identifier of the bowler delivering this ball.',
'non_striker_id':'Cricsheet identifier of the batter at the non-striker end.',
'batter_name':'Striker name as recorded on this delivery.',
'bowler_name':'Bowler name as recorded on this delivery.',
'innings_number':'One-based position of the innings in the source match document.',
'delivery_id':'Stable key of match, innings, over, ball and sequence.',
'over_number':'One-based over number within the innings.',
'ball_number':'Next legal ball position within the over; illegal deliveries can share it.',
'sequence':'One-based actual delivery sequence within the source over.',
'phase':'Powerplay for overs 1–6; Middle for 7–15; Death for 16–20.',
'is_super_over':'True for a tie-break super-over innings.',
'is_legal_ball':'True when the delivery is neither a wide nor a no-ball.',
'is_wide':'True when wides are recorded on the delivery.',
'is_noball':'True when no-ball extras are recorded on the delivery.',
'is_bye':'True when bye extras are recorded on the delivery.',
'is_legbye':'True when leg-bye extras are recorded on the delivery.',
'is_four':'True for four runs off the bat unless marked as non-boundary runs.',
'is_six':'True for six runs off the bat unless marked as non-boundary runs.',
'is_non_boundary':'True when the source explicitly marks bat runs as not from a boundary.',
'is_dot_ball':'True when no total runs, including extras, are recorded on the delivery.',
'is_batting_dot':'True for a faced non-wide delivery with no runs off the bat.',
'batter_runs':'Runs off the bat on this delivery.',
'extras_runs':'All extras recorded in the delivery runs object.',
'total_runs':'Total runs including extras; at match grain also includes innings penalty awards.',
'runs':'Runs at the row grain: batting runs in batting facts, extra runs in extras.',
'balls_faced':'Faced legal deliveries plus no-balls; wides excluded.',
'runs_conceded':'Bat runs plus wides and no-balls; byes and leg byes excluded.',
'legal_balls':'Count of deliveries that are neither wides nor no-balls.',
'dismissals':'Times out, excluding retired hurt. At batting innings grain belongs to player out.',
'bowler_wickets':'Wickets credited to the bowler; run outs, retired and obstruction excluded.',
'wickets':'Dismissals excluding retired hurt, including run outs.',
'first_innings_score':'Regular first-innings total including extras and innings penalty awards.',
'first_innings_penalty':'Penalty runs awarded outside deliveries in the first regular innings.',
'second_innings_penalty':'Penalty runs awarded outside deliveries in the second regular innings.',
'is_completed':'True when a first-innings score exists and outcome is not no result or abandoned.',
'is_dl':'True when the source outcome method is D/L or DLS.',
'is_no_result':'True when source result is no result or abandoned.',
'is_tie':'True when the source result is a tie, even if a tie-break decided a winner.',
'is_super_over_decided':'True when an eliminator or bowl-out winner is recorded.',
'winner':'Winner recorded by the source; empty if none recorded.',
'result':'Source outcome result, or completed when no special result is recorded.',
'method':'Recorded result method, such as D/L or DLS; empty if absent.',
'batting_team':'Team batting in this innings.',
'bowling_team':'Team bowling in this innings.',
'batting_first':'Team batting in the first regular innings.',
'chasing_team':'Team batting in the second regular innings.',
'toss_winner':'Team that won the toss.',
'decision':'Decision made by the toss winner: bat or field.',
'toss_decision':'Decision made by the toss winner: bat or field.',
'player_out_id':'Cricsheet identifier of the dismissed or retiring player.',
'is_dismissal':'True for a wicket event other than retired hurt.',
'is_bowler_wicket':'True when the dismissal is credited to the bowler.',
'input_documents':'Source documents considered by this parse record.',
'input_deliveries':'Actual delivery entries read from the source document.',
'output_deliveries':'Delivery rows retained after key de-duplication.',
'duplicates_removed':'Input delivery entries removed by the delivery key.',
'unresolved_names':'Distinct names missing from the match person registry.'}
TABLE_DESCRIPTIONS={
'match_document':'One unchanged source match JSON string per file hash, with arrival and load metadata.',
'person_register':'People register rows copied unchanged from the source CSV-backed SQL table.',
'load_batch':'Source arrival batches with received timestamp and expected document count.',
'matches':'One row per complete source match document with match metadata and outcome flags.',
'match_teams':'One row per source team entry in each match.',
'playing_xis':'One row per recorded player and team in the source playing lists.',
'officials':'One row per named official and officiating role in a match.',
'toss':'One row per match toss decision.',
'results':'One row per match outcome, including rain and tie-break flags.',
'innings':'One row per source innings, including super overs and targets.',
'deliveries':'One row per actual source delivery, uniquely keyed within its match.',
'extras':'One row per recorded extra type on a delivery.',
'wickets':'One row per source wicket event, with player-out identity and attribution.',
'fielders':'One row per fielder named on a wicket event.',
'people':'One row per name and person identifier in each match registry.',
'venues':'One source venue spelling and canonical venue identity per match.',
'dq_results':'One parsing reconciliation record per source match.',
'fact_delivery':'One row per actual delivery. Super overs are retained and flagged.',
'fact_batting_innings':'One row per batter appearance in a regular innings, including non-strikers who never faced.',
'fact_bowling_innings':'One row per bowler in a regular innings, excluding super overs.',
'fact_match':'One row per match, enriched with toss and regular-innings totals.',
'dim_player':'One row per Cricsheet person identifier appearing in a playing list.',
'dim_team':'One row per distinct source team name.',
'dim_venue':'One row per canonical Cricsheet venue identity.',
'dim_competition':'One row per selected source competition.',
'dim_season':'One row per source season label.',
'dim_date':'One row per match calendar date.',
'dim_phase':'One row per standard over phase.'}

def describe(column):
    if column in FIELDS:return FIELDS[column]
    if column in ('wides','noballs','byes','legbyes','penalty'):return column.replace('_',' ').capitalize()+' runs recorded at this row grain.'
    return column.replace('_',' ').capitalize()+' recorded at the table grain; missing source text is retained as empty text.'

def described(frame):
    from pyspark.sql import functions as F
    return frame.select(*[F.col('`'+field.name+'`').alias(field.name,
                         metadata={**field.metadata,'comment':describe(field.name)}) for field in frame.schema])

def annotate(spark,path,table):
    text=TABLE_DESCRIPTIONS[table].replace("'","''")
    spark.sql("ALTER TABLE delta.`"+path+"` SET TBLPROPERTIES ('comment'='"+text+"')")
    for field in spark.read.format('delta').load(path).schema:
        if field.metadata.get('comment')==describe(field.name):continue
        comment=describe(field.name).replace("'","''")
        spark.sql("ALTER TABLE delta.`"+path+"` ALTER COLUMN `"+field.name+"` COMMENT '"+comment+"'")

def record_counts(spark,root,tables,label):
    import json
    from notebookutils import fs
    fs.mkdirs(root+'Files/validation')
    result={}
    for name in tables:
        frame=spark.read.format('delta').load(root+'Tables/'+name)
        result[name]={'rows':frame.count(),'columns':[
            {'name':field.name,'type':field.dataType.simpleString(),'description':field.metadata.get('comment','')}
            for field in frame.schema]}
    fs.put(root+'Files/validation/'+label+'.json',json.dumps(result),True)
