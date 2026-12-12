"""Generate the seven-page PBIR report with explicit fields and synced slicers."""
import json
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL
ROOT=Path(__file__).resolve().parent/'CricketAnalytics.Report'
BASE='https://developer.microsoft.com/json-schemas/fabric/item/report/'
def uid(text):return uuid5(NAMESPACE_URL,'cricket/report/'+text).hex[:20]
def write(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def lit(value):return {'expr':{'Literal':{'Value':"'"+str(value).replace("'","''")+"'"}}}
def num(value):return {'expr':{'Literal':{'Value':str(value)+'D'}}}
def flag(value):return {'expr':{'Literal':{'Value':str(value).lower()}}}
def c(table,name):return (table,name,False)
def m(name):return ('dim_phase',name,True)
def field(value):return {'Measure' if value[2] else 'Column':{'Expression':{'SourceRef':{'Entity':value[0]}},'Property':value[1]}}
def projection(value):return {'field':field(value),'queryRef':value[0]+'.'+value[1],'nativeQueryRef':value[1],'displayName':value[1].replace('_',' ')}

class Report:
    def __init__(self):
        self.pages=[]
        write(ROOT/'definition.pbir',{'version':'4.0','datasetReference':{'byPath':{'path':'../CricketAnalytics.SemanticModel'}}})
        write(ROOT/'definition/version.json',{'$schema':BASE+'definition/versionMetadata/1.0.0/schema.json','version':'2.0.0'})
        write(ROOT/'definition/report.json',{'$schema':BASE+'definition/report/3.0.0/schema.json',
              'themeCollection':{'baseTheme':{'name':'CY24SU06','reportVersionAtImport':{'visual':'1.8.0','page':'1.3.0','report':'2.0.0'},'type':'SharedResources'}},
              'settings':{'useStylableVisualContainerHeader':True,'exportDataMode':'AllowSummarized','defaultDrillFilterOtherVisuals':True}})
    def page(self,title,subtitle,phase=False,drill=False):
        self.current=uid(title);self.pages.append(self.current);self.seq=0
        page={'$schema':BASE+'definition/page/2.0.0/schema.json','name':self.current,'displayName':title,
              'displayOption':'FitToPage','width':1440,'height':960,
              'objects':{'background':[{'properties':{'color':{'solid':{'color':lit('#F2F5F8')}},'transparency':num(0)}}]}}
        if drill:
            page['pageBinding']={'name':'player_profile','type':'Drillthrough','parameters':[{'name':'player','boundFilter':'player_filter','fieldExpr':field(c('dim_player','player_id'))}],'acceptsFilterContext':'Default'}
            page['filterConfig']={'filters':[{'name':'player_filter','field':field(c('dim_player','player_id')),'type':'Categorical','howCreated':'Drillthrough'}]}
        write(ROOT/f'definition/pages/{self.current}/page.json',page)
        self.text(title,subtitle,24,12,1392,72)
        filters=[c('dim_competition','competition_name'),c('dim_season','season'),c('dim_team','team_name'),c('dim_venue','venue_name')]
        if phase:filters.append(c('dim_phase','phase'))
        width=1392/len(filters)
        for i,value in enumerate(filters):
            self.visual('slicer',value[1].replace('_',' ').title(),24+i*width,94,width-16,76,{'Values':[value]},
                        {'data':[{'properties':{'mode':lit('Dropdown')}}]},sync=value[0]+'.'+value[1])
        self.text('Cricsheet public match data','Source: cricsheet.org · Match JSON and registers: Open Data Commons Attribution 1.0',24,908,1392,42,small=True)
    def visual(self,kind,title,x,y,w,h,roles=None,objects=None,sync=None,sort=None):
        self.seq+=1;name=uid(self.current+str(self.seq))
        visual={'visualType':kind,'visualContainerObjects':{
            'title':[{'properties':{'show':flag(kind not in ('textbox',)),'text':lit(title),'fontSize':num(12),'fontColor':{'solid':{'color':lit('#173B45')}}}}],
            'background':[{'properties':{'show':flag(True),'color':{'solid':{'color':lit('#FFFFFF')}},'transparency':num(0)}}]}}
        if roles:visual['query']={'queryState':{role:{'projections':[projection(f) for f in values]} for role,values in roles.items()}}
        if sort:visual['query']['sortDefinition']={'sort':[{'field':field(sort),'direction':'Descending'}]}
        if objects:visual['objects']=objects
        if sync:visual['syncGroup']={'groupName':sync,'fieldChanges':True,'filterChanges':True}
        write(ROOT/f'definition/pages/{self.current}/visuals/{name}/visual.json',{
            '$schema':BASE+'definition/visualContainer/2.4.0/schema.json','name':name,
            'position':{'x':x,'y':y,'width':w,'height':h,'z':self.seq,'tabOrder':self.seq},'visual':visual})
    def text(self,title,subtitle,x,y,w,h,small=False):
        self.visual('textbox','',x,y,w,h,objects={'general':[{'properties':{'paragraphs':[
            {'textRuns':[{'value':title,'textStyle':{'fontSize':'10pt' if small else '25pt','fontWeight':'bold','color':'#173B45'}}]},
            {'textRuns':[{'value':subtitle,'textStyle':{'fontSize':'9pt' if small else '11pt','color':'#536975'}}]}]}}]})
    def cards(self,names):
        width=1392/len(names)
        for i,name in enumerate(names):self.visual('card',name,24+i*width,188,width-16,106,{'Values':[m(name)]})
    def table(self,title,values,x=24,y=316,w=1392,h=570,sort=None):self.visual('tableEx',title,x,y,w,h,{'Values':values},sort=sort)
    def finish(self):write(ROOT/'definition/pages/pages.json',{'$schema':BASE+'definition/pagesMetadata/1.0.0/schema.json','pageOrder':self.pages,'activePageName':self.pages[0]})

def build():
    r=Report();r.page('Season overview','Explore IPL and men’s T20 internationals. Regular innings statistics exclude super overs.')
    r.cards(['Matches','Runs','Wickets','Avg First-Innings Score','Sixes'])
    r.visual('lineChart','Runs per match by season',24,316,884,280,{'Category':[c('dim_season','season')],'Y':[m('Runs per Match')]})
    r.table('Batting first and chasing',[c('dim_competition','competition_name'),m('Batting First Wins'),m('Chase Wins'),m('No Results')],932,316,484,280)
    r.table('Season scorecard',[c('dim_season','season'),m('Matches'),m('Runs'),m('Wickets'),m('Sixes'),m('Avg First-Innings Score'),m('D/L Matches')],24,620,1392,266)
    r.page('Batting','Full-innings scorecards; right-click a player to drill through to Player profile.')
    r.cards(['Runs','Balls Faced','Strike Rate','Batting Average'])
    r.table('Run scorers',[c('dim_player','player_name'),m('Runs'),m('Batting Innings'),m('Balls Faced'),m('Strike Rate'),m('Batting Average'),m('Boundary %'),m('Dot Ball % (batting)')],24,316,884,570,sort=m('Runs'))
    r.visual('scatterChart','Strike rate and average',932,316,484,280,{'Category':[c('dim_player','player_name')],'X':[m('Strike Rate')],'Y':[m('Batting Average')],'Size':[m('Runs')]})
    r.visual('clusteredColumnChart','Batting runs by phase',932,620,484,266,{'Category':[c('dim_phase','phase')],'Y':[m('Runs')]})
    r.page('Bowling','Bowler figures exclude byes and leg byes. Overs use overs.balls notation.',phase=True)
    r.cards(['Bowler Wickets','Overs Bowled','Economy','Bowling Average'])
    r.table('Wicket takers',[c('dim_player','player_name'),m('Bowler Wickets'),m('Overs Bowled'),m('Economy'),m('Bowling Average'),m('Bowling Strike Rate'),m('Dot Ball % (bowling)')],24,316,884,570,sort=m('Bowler Wickets'))
    r.table('Extras recorded',[m('Wides'),m('No-balls'),m('Byes'),m('Leg byes')],932,316,484,220)
    r.visual('clusteredColumnChart','Economy by phase',932,560,484,326,{'Category':[c('dim_phase','phase')],'Y':[m('Economy')]})
    r.page('Phases','Powerplay: overs 1–6 · Middle: 7–15 · Death: 16–20',phase=True)
    r.cards(['Run Rate','Total Runs','Wickets'])
    r.visual('lineChart','Run rate by over',24,316,884,270,{'Category':[c('fact_delivery','over_number')],'Y':[m('Run Rate')]})
    r.visual('clusteredColumnChart','Wickets by over',932,316,484,270,{'Category':[c('fact_delivery','over_number')],'Y':[m('Wickets')]})
    r.visual('lineChart','Phase run-rate trends by season',24,610,1392,276,{'Category':[c('dim_season','season')],'Series':[c('dim_phase','phase')],'Y':[m('Run Rate')]})
    r.page('Teams and head-to-head','Win rates exclude no-results. Ties stay in the denominator and are not wins.')
    r.cards(['Matches','No Results','Batting First Wins','Chase Wins'])
    r.table('Team record',[c('dim_team','team_name'),m('Matches'),m('Wins'),m('Win %')],24,316,600,570)
    r.visual('pivotTable','Head-to-head matches with deliveries',648,316,768,570,{'Rows':[c('fact_delivery','batting_team')],'Columns':[c('fact_delivery','bowling_team')],'Values':[m('Head-to-head Matches')]})
    r.page('Venues and toss','Rain-adjusted matches are included in completed first-innings averages and flagged.')
    r.cards(['Avg First-Innings Score','Toss Winner Win %','Chase Success %','D/L Matches'])
    r.table('Venue scores and chasing',[c('dim_venue','venue_name'),m('Avg First-Innings Score'),m('Chase Success %'),m('Matches'),m('D/L Matches')],24,316,884,570)
    r.table('Toss decisions',[c('fact_match','toss_decision'),m('Matches'),m('Toss Winner Win %')],932,316,484,570)
    r.page('Player profile','Choose a player or use drill-through from a player row. Full-innings and phase views are separate.',drill=True)
    r.visual('slicer','Player',24,184,1392,80,{'Values':[c('dim_player','player_name')]},{'data':[{'properties':{'mode':lit('Dropdown')}}]})
    r.table('Player by season',[c('dim_season','season'),m('Runs'),m('Balls Faced'),m('Strike Rate'),m('Batting Average'),m('Bowler Wickets'),m('Economy')],24,288,1392,250)
    r.table('Batting by phase',[c('dim_phase','phase'),m('Runs'),m('Balls Faced'),m('Strike Rate')],24,562,680,324)
    r.table('Batting against opponents',[c('fact_delivery','bowling_team'),m('Runs'),m('Balls Faced'),m('Strike Rate')],728,562,688,324)
    r.finish();print('Generated seven PBIR pages with synced slicers and source attribution.')
if __name__=='__main__':build()
