import base64, hashlib, json, sys
from pathlib import Path
from updater import version
p=Path(sys.argv[1]); v=sys.argv[2]; version(v)
data=p.read_bytes(); encoded=base64.b64encode(data)
if len(encoded)>900000: raise ValueError('Архив превышает лимит канала')
name='GeoLead_'+v+'.zip.b64'; Path(name).write_bytes(encoded)
Path('release.json').write_text(json.dumps({'version':v,'path':name,'sha256':hashlib.sha256(data).hexdigest()},indent=2))
