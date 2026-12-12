"""Validate PBIR against Microsoft's published schemas, without any estate access."""
import copy,json
from functools import lru_cache
from pathlib import Path
import requests
from jsonschema import validators
from referencing import Registry,Resource
from referencing.jsonschema import DRAFT7

@lru_cache(maxsize=128)
def schema(url):
    response=requests.get(url,timeout=60)
    if response.status_code==404 and url.endswith('/schema.embedded.json'):
        # Some published versions refer to an old spelling of this same file.
        url=url.replace('https://developer.microsoft.com/json-schemas/',
                        'https://raw.githubusercontent.com/microsoft/json-schemas/main/')
        response=requests.get(url.replace('/schema.embedded.json','/schema-embedded.json'),timeout=60)
    response.raise_for_status();return response.json()

def check(root):
    count=0
    for path in root.rglob('*.json'):
        value=json.loads(path.read_text(encoding='utf8'))
        if '$schema' not in value:continue
        document=copy.deepcopy(value)
        # Desktop's supported syncGroup property is absent from the published
        # visual schema. Its bindings are checked separately in test_artifacts.
        if 'visual' in document:document['visual'].pop('syncGroup',None)
        definition=schema(document['$schema'])
        registry=Registry(retrieve=lambda uri:Resource.from_contents(schema(uri),default_specification=DRAFT7))
        registry=registry.with_resource(document['$schema'],Resource.from_contents(definition,default_specification=DRAFT7))
        validator=validators.validator_for(definition)(definition,registry=registry)
        errors=list(validator.iter_errors(document))
        if errors:raise ValueError(str(path.relative_to(root))+': '+str(list(errors[0].path))+' '+errors[0].message)
        count+=1
    print('Published PBIR schemas passed:',count,'files; slicer sync bindings checked separately.')
if __name__=='__main__':check(Path('powerbi/CricketAnalytics.Report/definition'))
