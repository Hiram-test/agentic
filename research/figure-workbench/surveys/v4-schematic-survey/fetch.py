from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen, Request
from PIL import Image
import io, os, fitz
nature={
'origami':'s41467-023-37158-9','chem-mobile':'s41586-020-2442-2','chem-explore':'s41586-024-08173-7','chem-graph':'s41467-023-44599-9','insar':'s41467-021-26254-3','metasheet':'s41563-024-02007-7','chiral':'s41586-025-08851-0','imaging':'s41586-022-05306-8','meta-fab':'s41563-023-01485-5','kirigami':'s41524-022-00873-w','metalens':'s44310-026-00122-8',
}
pdfs={
'octobot':('https://escholarship.org/content/qt1182x4zm/qt1182x4zm_noSplash_2a11d6f3e7c979f48c35981f869ec1d8.pdf',[1,2,3,4]),
'droid':('https://arxiv.org/pdf/2403.12945',[1,2]),
'mip-nerf':('https://arxiv.org/pdf/2103.13415',[1,2,4]),
'nerf':('https://arxiv.org/pdf/2003.08934',[1,2,3]),
'3dgs':('https://arxiv.org/pdf/2308.04079',[1,2,3,4,5]),
'rt2':('https://arxiv.org/pdf/2307.15818',[1,2]),
'dreamfusion':('https://arxiv.org/pdf/2209.14988',[1,2,3,4]),
'ligo':('https://arxiv.org/pdf/1602.03837',[1,2,3,4,5]),
'splat-antialias':('https://openaccess.thecvf.com/content/CVPR2024/papers/Yan_Multi-Scale_3D_Gaussian_Splatting_for_Anti-Aliased_Rendering_CVPR_2024_paper.pdf',[1,2,3,4]),
}
def read(url):
    with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=10) as r:
        return r.read()
def fetch_nature(entry):
    name,key=entry
    j,yy,n,c=key[1:].split('-')
    for ext in ['png','jpg','jpeg']:
        url=f'https://media.springernature.com/full/springer-static/image/art%3A10.1038%2F{key}/MediaObjects/{j}_20{yy[-2:]}_{int(n)}_Fig1_HTML.{ext}'
        try:
            im=Image.open(io.BytesIO(read(url))).convert('RGB')
            im.save(f'sources/{name}.png')
            return name,im.size
        except Exception as e:
            failure=str(e)
    return name,failure
def fetch_pdf(entry):
    name,(url,pages)=entry
    try:
        body=read(url)
        Path(f'sources/{name}.pdf').write_bytes(body)
        with fitz.open(stream=body,filetype='pdf') as d:
            for p in pages:
                d[p-1].get_pixmap(matrix=fitz.Matrix(1.4,1.4),alpha=False).save(f'sources/{name}-{p}.png')
        return name,pages
    except Exception as e:
        return name,str(e)
parser = ArgumentParser(description='Fetch figures and source PDFs directly from their publishers.')
parser.add_argument('--all-candidates', action='store_true', help='include examples screened for the survey')
args = parser.parse_args()
os.chdir(Path(__file__).resolve().parent)
Path('sources').mkdir(exist_ok=True)
if not args.all_candidates:
    nature = {key: nature[key] for key in ('origami', 'chem-explore', 'insar', 'imaging', 'kirigami')}
    pdfs = {'ligo': pdfs['ligo']}

with ThreadPoolExecutor(max_workers=12) as pool:
    for result in pool.map(fetch_nature,nature.items()):
        print(*result,flush=True)
    for result in pool.map(fetch_pdf,pdfs.items()):
        print(*result,flush=True)
