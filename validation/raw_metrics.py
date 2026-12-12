"""Independent scorecard calculations: reads raw files, never Silver or Gold."""
import argparse,json,csv,hashlib
from collections import Counter,defaultdict
from pathlib import Path

def calculate(root):
    files=sorted((root/'ipl').glob('*.json'))
    seasons=Counter(str(json.loads(p.read_bytes())['info']['season']) for p in files)
    season=max(s for s,n in seasons.items() if n>=50)
    venue_register={r['identifier']:r for r in csv.DictReader((root/'venues.csv').open(encoding='utf8'))}
    aliases={r['name'].strip().casefold():r['identifier'] for r in csv.DictReader((root/'venue_names.csv').open(encoding='utf8'))}
    aliases.update({r['name'].strip().casefold():r['identifier'] for r in venue_register.values()})
    batting=defaultdict(lambda:Counter());bowling=defaultdict(lambda:Counter());innings=defaultdict(set)
    total=Counter();venues=defaultdict(list)
    for path in files:
        doc=json.loads(path.read_bytes());info=doc['info']
        if str(info['season'])!=season:continue
        registry=info['registry']['people'];total['matches']+=1
        for number,inning in enumerate(doc['innings'],1):
            if inning.get('super_over'):continue
            score=inning.get('penalty_runs',{}).get('pre',0)+inning.get('penalty_runs',{}).get('post',0)
            for over in inning['overs']:
                for ball in over['deliveries']:
                    bat=registry[ball['batter']];bowl=registry[ball['bowler']];extra=ball.get('extras',{});r=ball['runs']['batter']
                    wide=extra.get('wides',0);no=extra.get('noballs',0);legal=not(wide or no)
                    batting[bat]['runs']+=r;batting[bat]['balls']+=not wide
                    innings[bat].add((path.stem,number))
                    bowling[bowl]['conceded']+=r+wide+no;bowling[bowl]['legal']+=legal
                    total['runs']+=r;total['sixes']+=r==6 and not ball['runs'].get('non_boundary',False);total['legal_balls']+=legal;score+=ball['runs']['total']
            if number==1 and info.get('outcome',{}).get('result') not in ('no result','abandoned'):
                original=info['venue'].strip().casefold()
                venue_id=aliases.get(original,'venue:'+hashlib.sha256(original.encode()).hexdigest()[:24])
                venues[venue_id].append(score)
    metrics=[]
    def add(name,value,**scope):metrics.append({'measure':name,'competition':'ipl','season':season,'scope':scope,'value':value})
    add('Matches',total['matches']);add('Runs',total['runs']);add('Sixes',total['sixes']);add('Legal Balls',total['legal_balls'])
    for player,values in sorted(batting.items(),key=lambda item:(-item[1]['runs'],item[0]))[:3]:
        add('Runs',values['runs'],player_id=player);add('Balls Faced',values['balls'],player_id=player)
        add('Strike Rate',values['runs']/values['balls']*100,player_id=player)
    for player,values in sorted(bowling.items(),key=lambda item:(-item[1]['legal'],item[0]))[:2]:
        add('Economy',values['conceded']/(values['legal']/6),player_id=player)
        add('Runs Conceded',values['conceded'],player_id=player)
    venue,values=max(venues.items(),key=lambda item:len(item[1]));add('Avg First-Innings Score',sum(values)/len(values),venue_id=venue)
    for competition in ('ipl','t20i'):
        for path in sorted((root/competition).glob('*.json')):
            doc=json.loads(path.read_bytes());regular=[i for i in doc['innings'] if not i.get('super_over')]
            penalties=sum(i.get('penalty_runs',{}).get('pre',0)+i.get('penalty_runs',{}).get('post',0) for i in regular)
            if not penalties:continue
            balls=[b for i in regular for o in i['overs'] for b in o['deliveries']]
            runs=sum(b['runs']['total'] for b in balls)+penalties
            legal=sum(not(b.get('extras',{}).get('wides',0) or b.get('extras',{}).get('noballs',0)) for b in balls)
            for measure,value in [('Total Runs',runs),('Run Rate',runs/(legal/6))]:
                metrics.append({'measure':measure,'competition':competition,'season':str(doc['info']['season']),
                                'scope':{'match_id':path.stem},'value':value})
    return metrics

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();metrics=calculate(args.data_root);args.output.write_text(json.dumps(metrics,indent=2));print('Independent raw scorecard metrics:',len(metrics))
