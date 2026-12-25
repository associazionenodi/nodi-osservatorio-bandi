"""Offline paired test. Supply HTML by ID, optional ID__N files with .url sidecars and guide."""
import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import patch
import document_intelligence as d

def run(folder,engine=d,observed=None):
    records=[]
    sources={}
    root=Path(folder)
    guide=root/'guide'
    def offline(url):
        if url=='https://erasmus-plus.ec.europa.eu/erasmus-programme-guide' and guide.is_file():
            return guide.read_bytes(),url,'text/html'
        raise OSError('offline')
    for x in json.loads(Path('review-index.json').read_text()):
        key=str(x['id'])
        path=root/key
        cache={}
        for file in [path]+[p.with_suffix('') for p in sorted(root.glob(key+'__*.url'))]:
            if not file.is_file():
                continue
            url=x['official'] if file==path else file.with_suffix('.url').read_text().strip()
            raw=file.read_bytes()
            digest=hashlib.sha256(raw).hexdigest()
            if raw.startswith(b'%PDF'):
                pages,total=engine.pdf_pages(raw,budget=0)
            else:
                text,_=engine.links(raw,url)
                pages=[dict(page=None,text=text,method='HTML',tables=0)]
                total=1
            sources[file.name]=dict(sha256=digest,pages=total,url=url)
            cache[url]=(url,digest,pages,total,[])
        if not cache:
            continue
        item=dict(id=x['id'],title=x['title'],official=x['official'],documents=list(cache))
        with patch.object(engine,'fetch_bytes',side_effect=offline):
            review=engine.review(item,cache,float('inf'))
        if observed is not None:observed[key]=review
        records.append(dict(id=x['id'],documentReview=review))
    result=engine.research.evaluate(records,json.loads(Path('reference-sample.json').read_text()))
    if guide.is_file():
        sources['guide']=dict(sha256=hashlib.sha256(guide.read_bytes()).hexdigest(),url='https://erasmus-plus.ec.europa.eu/erasmus-programme-guide')
    result.update(sources=sources,scope='Acquisizioni isolate senza OCR, senza revisioni manuali o dati conservati')
    return result

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
