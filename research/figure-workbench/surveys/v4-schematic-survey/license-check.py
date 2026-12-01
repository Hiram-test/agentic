from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor
import json
ids=['s41467-023-37158-9','s41586-020-2442-2','s41586-024-08173-7','s41467-023-44599-9','s41467-021-26254-3','s41563-024-02007-7','s41586-025-08851-0','s41586-022-05306-8','s41524-022-00873-w','s44310-026-00122-8']
def run(id):
    try:
        u='https://api.crossref.org/works/10.1038/'+id
        with urlopen(Request(u,headers={'User-Agent':'code research reference retrieval'}),timeout=10) as r:
            j=json.load(r)['message']
        print(id,j.get('author',[{}])[0].get('family'),[(a.get('content-version'),a.get('URL')) for a in j.get('license',[])],flush=True)
    except Exception as e:
        print(id,e,flush=True)
with ThreadPoolExecutor(max_workers=10) as e:
    list(e.map(run,ids))
