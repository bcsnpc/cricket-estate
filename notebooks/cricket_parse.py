"""Silver rules for a complete, unchanged Cricsheet document. No network access."""
import hashlib
import json
import re

TABLES=('matches','match_teams','playing_xis','officials','toss','results','innings',
        'deliveries','extras','wickets','fielders','people','venues','dq_results')
NOT_OUT={'retired hurt','retired not out'}
BOWLER_DISMISSALS={'bowled','caught','caught and bowled','lbw','stumped','hit wicket'}

def key(*values):
    return hashlib.sha256('|'.join(map(str,values)).encode()).hexdigest()[:24]

def parse_document(source, venue_aliases, person_names):
    document=json.loads(source['document']); info=document['info']; match=str(source['match_id'])
    tables={name:[] for name in TABLES}
    registry=info.get('registry',{}).get('people',{}); unresolved=set()
    def person(name):
        identifier=registry.get(name)
        if identifier is None:
            unresolved.add(name); identifier='unresolved:'+key(name)
        return identifier
    def add(table,path,**values):
        row={'match_id':match,'json_path':path,'source_batch':source['load_batch_id'],**values}
        tables[table].append(row); return row
    original=info['venue']; venue=venue_aliases.get(original.strip().casefold())
    venue_id=venue['identifier'] if venue else 'venue:'+key(original.strip().casefold())
    venue_name=venue['unique_name'] if venue else original.strip()
    teams=info['teams']; outcome=info.get('outcome',{}); result=outcome.get('result','completed')
    base={'competition':source['competition'],'season':str(info['season']),
          'match_date':str(info['dates'][0]),'venue_id':venue_id,'venue_name':venue_name,
          'venue_original':original,'city':info.get('city',''),'team1':teams[0],
          'team2':teams[1] if len(teams)>1 else '', 'balls_per_over':int(info['balls_per_over'])}
    winner=outcome.get('winner',''); method=outcome.get('method','')
    flags={'result':result,'winner':winner,'method':method,'is_dl':method in ('D/L','DLS'),
           'is_no_result':result in ('no result','abandoned'),'is_tie':result=='tie',
           'is_super_over_decided':bool(outcome.get('eliminator') or outcome.get('bowl_out')),
           'eliminator_winner':outcome.get('eliminator',outcome.get('bowl_out','')),
           'margin_runs':int(outcome.get('by',{}).get('runs',0)),
           'margin_wickets':int(outcome.get('by',{}).get('wickets',0))}
    add('matches','$.info',**base,event_name=info.get('event',{}).get('name',''),
        event_stage=str(info.get('event',{}).get('stage','')),
        scheduled_overs=int(info.get('overs',0)),**flags)
    add('venues','$.info.venue',venue_id=venue_id,venue_name=venue_name,venue_original=original,city=base['city'])
    for index,team in enumerate(teams):add('match_teams',f'$.info.teams[{index}]',team=team)
    for team,names in info.get('players',{}).items():
        for index,name in enumerate(names):
            add('playing_xis',f'$.info.players.{team}[{index}]',team=team,player_id=person(name),player_name=name)
    for category,names in info.get('officials',{}).items():
        for index,name in enumerate(names):add('officials',f'$.info.officials.{category}[{index}]',official_role=category,person_id=person(name),person_name=name)
    toss=info.get('toss',{})
    add('toss','$.info.toss',toss_winner=toss.get('winner',''),decision=toss.get('decision',''))
    add('results','$.info.outcome',**flags)
    for name,identifier in registry.items():
        add('people','$.info.registry.people.'+name,player_id=identifier,recorded_name=name,
            player_name=person_names.get(identifier,name),is_player=any(name in names for names in info.get('players',{}).values()),
            is_player_of_match=name in info.get('player_of_match',[]))
    delivery_in=0; seen=set()
    for innings_index,innings in enumerate(document.get('innings',[])):
        innings_number=innings_index+1; super_over=bool(innings.get('super_over',False))
        batting=innings['team']; bowling=next((team for team in teams if team!=batting),'')
        target=innings.get('target',{}); innings_runs=0; innings_wickets=0; legal_balls=0
        for over_index,over in enumerate(innings.get('overs',[])):
            over_number=int(over['over'])+1
            phase='Powerplay' if over_number<=6 else 'Middle' if over_number<=15 else 'Death' if over_number<=20 else 'Beyond 20'
            legal_in_over=0
            for sequence,delivery in enumerate(over['deliveries'],1):
                delivery_in+=1; ball=legal_in_over+1
                delivery_id=key(match,innings_number,over['over'],ball,sequence)
                if delivery_id in seen:continue
                seen.add(delivery_id)
                path=f'$.innings[{innings_index}].overs[{over_index}].deliveries[{sequence-1}]'
                extras=delivery.get('extras',{}); wide=int(extras.get('wides',0)); noball=int(extras.get('noballs',0))
                byes=int(extras.get('byes',0)); legbyes=int(extras.get('legbyes',0)); penalty=int(extras.get('penalty',0))
                runs=delivery['runs']; bat=int(runs['batter']); total=int(runs['total']); legal=not(wide or noball)
                wickets=delivery.get('wickets',[])
                dismissed=sum(w['kind'] not in NOT_OUT for w in wickets)
                credited=sum(w['kind'] in BOWLER_DISMISSALS for w in wickets)
                common={**base,'innings_number':innings_number,'is_super_over':super_over,
                        'batting_team':batting,'bowling_team':bowling,'delivery_id':delivery_id,
                        'over_number':over_number,'ball_number':ball,'sequence':sequence,'phase':phase}
                add('deliveries',path,**common,batter_id=person(delivery['batter']),bowler_id=person(delivery['bowler']),
                    non_striker_id=person(delivery['non_striker']),batter_name=delivery['batter'],bowler_name=delivery['bowler'],
                    batter_runs=bat,extras_runs=int(runs['extras']),total_runs=total,wides=wide,noballs=noball,byes=byes,legbyes=legbyes,penalty=penalty,
                    is_legal_ball=legal,is_wide=bool(wide),is_noball=bool(noball),is_bye=bool(byes),is_legbye=bool(legbyes),
                    is_four=bat==4 and not runs.get('non_boundary',False),is_six=bat==6 and not runs.get('non_boundary',False),
                    is_non_boundary=bool(runs.get('non_boundary',False)),is_dot_ball=total==0,is_batting_dot=not wide and bat==0,
                    balls_faced=int(not wide or (source["competition"]=="ipl" and str(info["season"])=="2025")),runs_conceded=bat+wide+noball,dismissals=dismissed,bowler_wickets=credited)
                for kind,value in extras.items():add('extras',path+'.extras.'+kind,delivery_id=delivery_id,innings_number=innings_number,extra_type=kind,runs=int(value))
                for wi,wicket in enumerate(wickets):
                    wicket_id=key(delivery_id,wi); wicketpath=path+f'.wickets[{wi}]'
                    add('wickets',wicketpath,delivery_id=delivery_id,wicket_id=wicket_id,innings_number=innings_number,
                        player_out_id=person(wicket['player_out']),kind=wicket['kind'],is_dismissal=wicket['kind'] not in NOT_OUT,
                        is_bowler_wicket=wicket['kind'] in BOWLER_DISMISSALS,is_super_over=super_over)
                    for fi,fielder in enumerate(wicket.get('fielders',[])):
                        name=fielder.get('name','')
                        add('fielders',wicketpath+f'.fielders[{fi}]',wicket_id=wicket_id,delivery_id=delivery_id,
                            fielder_id=person(name) if name else '',fielder_name=name,is_substitute=bool(fielder.get('substitute',False)))
                legal_in_over+=int(legal);legal_balls+=int(legal);innings_runs+=total;innings_wickets+=dismissed
        add('innings',f'$.innings[{innings_index}]',**base,innings_number=innings_number,batting_team=batting,bowling_team=bowling,
            is_super_over=super_over,total_runs=innings_runs,legal_balls=legal_balls,wickets=innings_wickets,
            target_runs=int(target.get('runs',0)),target_overs=float(target.get('overs',0)),
            declared=bool(innings.get('declared',False)),forfeited=bool(innings.get('forfeited',False)),
            penalty_pre=int(innings.get('penalty_runs',{}).get('pre',0)),penalty_post=int(innings.get('penalty_runs',{}).get('post',0)))
    add('dq_results','$',input_documents=1,input_deliveries=delivery_in,output_deliveries=len(tables['deliveries']),
        duplicates_removed=delivery_in-len(tables['deliveries']),unresolved_names=len(unresolved))
    return tables
