"""Human action items, stored separately from research notes."""
import datetime
import json
import os
from pathlib import Path
import re
import secrets

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def validate(data):
    if not isinstance(data, dict):
        raise ValueError('action must be an object')
    def string(key, required=False, limit=10000):
        value = data.get(key, '')
        if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
            raise ValueError('invalid '+key)
        return value.strip()
    kind = string('kind', True)
    if kind not in ('decision', 'feedback'):
        raise ValueError('kind must be decision or feedback')
    options = data.get('options', [])
    if not isinstance(options, list) or len(options)>10:
        raise ValueError('invalid options')
    result = []
    for o in options:
        if not isinstance(o, dict):
            raise ValueError('invalid option')
        name, consequence, script = (o.get(k, '') for k in ('name','consequence','script'))
        if not all(isinstance(x,str) and len(x)<=10000 for x in (name, consequence, script)) or not name.strip() or not consequence.strip():
            raise ValueError('option requires name and consequence')
        result.append({'name':name.strip(), 'consequence':consequence.strip(), 'script':script})
    if len({o['name'] for o in result}) != len(result):
        raise ValueError('option names must be unique')
    if kind == 'decision' and len(result)<2:
        raise ValueError('decisions require at least two options')
    recommendation = string('recommendation')
    if recommendation and recommendation not in [o['name'] for o in result]:
        raise ValueError('recommendation must name an option')
    return {'title':string('title', True, 240), 'kind':kind, 'why':string('why', True),
            'context':string('context'), 'source':string('source'), 'locator':string('locator'),
            'quote':string('quote'), 'options':result, 'recommendation':recommendation}

def create(directory, data):
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    item = validate(data)
    item.update(id=secrets.token_hex(8), created=now(), priority='high', status='open', events=[])
    with (directory/(item['id']+'.json')).open('x', encoding='utf-8') as f:
        json.dump(item, f, ensure_ascii=False, indent=2); f.write('\n')
    return item

def read_all(directory):
    directory = Path(directory)
    return sorted((json.loads(p.read_text(encoding='utf-8')) for p in directory.glob('*.json')),
                  key=lambda a:(a['created'], a['id']), reverse=True)

def disposition(directory, ident, state, note, choice=''):
    if not isinstance(ident,str) or not re.fullmatch(r'[0-9a-f]{16}',ident):
        raise ValueError('invalid action id')
    if state not in ('open','deferred','done','dismissed') or not isinstance(note,str) or not note.strip():
        raise ValueError('state and disposition note required')
    path = Path(directory)/(ident+'.json')
    item = json.loads(path.read_text(encoding='utf-8'))
    if choice and choice not in [o['name'] for o in item['options']]:
        raise ValueError('unknown option')
    item['status'] = state
    item['events'].append({'time':now(), 'status':state, 'note':note.strip(), 'choice':choice})
    tmp = path.with_suffix('.tmp-'+secrets.token_hex(8))
    try:
        tmp.write_text(json.dumps(item, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)
    return item
