"""Offline Microsoft TOM parse check. Supply an already-downloaded library folder."""
import argparse,sys
from pathlib import Path
def check(library,project):
    import clr
    sys.path.insert(0,str(library.resolve()))
    clr.AddReference(str(library/'Microsoft.AnalysisServices.Core.dll'))
    clr.AddReference(str(library/'Microsoft.AnalysisServices.Tabular.dll'))
    from Microsoft.AnalysisServices.Tabular import TmdlSerializer
    database=TmdlSerializer.DeserializeDatabaseFromFolder(str(project.resolve()))
    print('TMDL parsed:',database.Model.Tables.Count,'tables;',sum(t.Measures.Count for t in database.Model.Tables),'measures')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--library',type=Path,required=True)
    parser.add_argument('--project',type=Path,default=Path('powerbi/CricketAnalytics.SemanticModel/definition'))
    args=parser.parse_args();check(args.library,args.project)
