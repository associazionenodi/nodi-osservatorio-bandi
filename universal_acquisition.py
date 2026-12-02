"""Bounded acquisition of public annexes. No macros, formulas or archive members are executed."""
import io,zipfile,stat,re,os,subprocess,tempfile,time,hashlib,datetime,urllib.parse
from collections import Counter
from pathlib import PurePosixPath
MAX_BYTES=40_000_000
MAX_EXPANDED=80_000_000
MAX_MEMBERS=150
MAX_DEPTH=2
MAX_CELLS=100_000
SUPPORTED=("PDF","DOCX","XLSX","XLS","ZIP","P7M","IMAGE","HTML")
def detect(raw,url="",mime=""):
    p=urllib.parse.urlsplit(url).path.lower()
    mime=mime.lower().split(";")[0]
    if raw.startswith(b"%PDF-"):return "PDF"
    if raw.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):return "XLS" if p.endswith(".xls") or "excel" in mime else "OLE"
    if raw.startswith((b"\x89PNG\r\n\x1a\n",b"\xff\xd8\xff",b"II*\x00",b"MM\x00*",b"GIF87a",b"GIF89a")):return "IMAGE"
    if raw.startswith(b"RIFF") and raw[8:12]==b"WEBP":return "IMAGE"
    if raw.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            names=set(z.namelist())
            if "xl/workbook.xml" in names:return "XLSX"
            if "word/document.xml" in names:return "DOCX"
        return "ZIP"
    if p.endswith(".p7m") or "pkcs7" in mime or raw.startswith(b"-----BEGIN PKCS7") or raw.startswith(b"-----BEGIN CMS") or (raw[:1]==b"\x30" and b"\x06\x09\x2a\x86\x48\x86\xf7\x0d\x01\x07\x02" in raw[:80]):return "P7M"
    if "html" in mime or re.search(br"<(?:!doctype\s+html|html|head|body)\b",raw[:4096],re.I):return "HTML"
    return "UNKNOWN"
def archive_entries(raw,budget):
    """In-memory only; reject traversal, links, encrypted and bomb-like entries."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if len(infos)>MAX_MEMBERS:raise ValueError("troppi elementi ZIP")
        if sum(i.file_size for i in infos)>MAX_EXPANDED:raise ValueError("dimensione ZIP espansa eccessiva")
        for i in infos:
            if i.is_dir():continue
            name=i.filename.replace("\\","/")
            p=PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or re.match(r"^[A-Za-z]:",name) or stat.S_ISLNK(i.external_attr>>16):
                yield name,None,"percorso o collegamento non consentito";continue
            if i.flag_bits&1:
                yield name,None,"file cifrato";continue
            if i.file_size>MAX_BYTES or i.file_size>max(1,i.compress_size)*200 or i.file_size>budget[0]:
                yield name,None,"limite espansione";continue
            budget[0]-=i.file_size
            with z.open(i) as f:
                data=f.read(i.file_size+1)
            if len(data)!=i.file_size:yield name,None,"dimensione inattesa";continue
            yield name,data,None
def check_office(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if len(infos)>2000 or sum(i.file_size for i in infos)>MAX_EXPANDED or any(i.file_size>MAX_BYTES or i.file_size>max(1,i.compress_size)*300 or i.flag_bits&1 for i in infos):
            raise ValueError("limite contenitore Office")
def cell_text(v,fmt=""):
    if v is None:return ""
    if isinstance(v,(int,float)) and not isinstance(v,bool):
        if "%" in fmt:return f"{v*100:g}%"
        if "€" in fmt or "EUR" in fmt.upper():return f"€ {v:g}"
    if isinstance(v,(datetime.date,datetime.datetime)):return v.isoformat()
    return str(v)[:2000]
def sheet_pages(raw,kind,deadline):
    pages=[];cells=0;partial=False
    if kind=="XLSX":
        check_office(raw)
        import openpyxl
        wb=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True,keep_links=False)
        try:
            total=len(wb.worksheets)
            for ws in wb.worksheets:
                lines=[];n=0
                for row in ws.iter_rows(max_col=min(ws.max_column or 1,200)):
                    if time.monotonic()>=deadline or cells>=MAX_CELLS:partial=True;break
                    cells+=len(row)
                    vals=[cell_text(c.value,c.number_format or "") for c in row]
                    if any(vals):lines.append(" | ".join(vals));n+=1
                pages.append(dict(page=None,locator="Foglio "+ws.title,text="\n".join(lines),method=kind,tables=n,partial=partial))
                if partial:break
        finally:wb.close()
    else:
        import xlrd
        wb=xlrd.open_workbook(file_contents=raw,on_demand=True,formatting_info=True)
        total=wb.nsheets
        try:
            for ws in wb.sheets():
                lines=[];n=0
                for r in range(ws.nrows):
                    if time.monotonic()>=deadline or cells>=MAX_CELLS:partial=True;break
                    row=ws.row(r)[:200];cells+=len(row);vals=[]
                    for c in row:
                        v=c.value
                        if c.ctype==xlrd.XL_CELL_DATE:
                            try:v=xlrd.xldate_as_datetime(v,wb.datemode)
                            except ValueError:pass
                        xf=wb.xf_list[c.xf_index] if c.xf_index is not None else None
                        fmt=wb.format_map.get(xf.format_key).format_str if xf and xf.format_key in wb.format_map else ""
                        vals.append(cell_text(v,fmt))
                    if any(vals):lines.append(" | ".join(vals));n+=1
                pages.append(dict(page=None,locator="Foglio "+ws.name,text="\n".join(lines),method=kind,tables=n,partial=partial))
                if partial:break
        finally:wb.release_resources()
    return pages,total
def cms_content(raw):
    """Extract signed payload. Cryptographic integrity is separate from certificate trust."""
    form="PEM" if raw.startswith(b"-----BEGIN") else "DER"
    with tempfile.TemporaryDirectory() as d:
        src=os.path.join(d,"source");dest=os.path.join(d,"payload")
        with open(src,"wb") as f:f.write(raw)
        cmd=["openssl","cms","-verify","-binary","-inform",form,"-in",src,"-noverify","-out",dest]
        p=subprocess.run(cmd,capture_output=True,timeout=20)
        if p.returncode!=0:raise ValueError("firma CMS non verificata o contenuto non incorporato")
        if os.path.getsize(dest)>MAX_BYTES:raise ValueError("contenuto P7M troppo grande")
        with open(dest,"rb") as f:return f.read(),"Integrità crittografica verificata; attendibilità certificato e validità giuridica non accertate"
def unpack(raw,url,kind,pdf_reader,deadline,depth=0,budget=None,member=""):
    """Return passages plus inventory, including unsupported/failed members."""
    if budget is None:budget=[MAX_EXPANDED]
    digest=hashlib.sha256(raw).hexdigest()
    info=dict(format=kind,member=member or None,sha256=digest,status="da analizzare")
    if depth>MAX_DEPTH or time.monotonic()>=deadline:
        info.update(status="limite profondità o tempo",partial=True);return [],1,[info]
    try:
        if kind=="PDF":
            pages,total=pdf_reader(raw,deadline=deadline)
        elif kind=="DOCX":
            check_office(raw)
            from docx import Document
            d=Document(io.BytesIO(raw))
            text="\n".join(p.text for p in d.paragraphs)+"\n"+"\n".join(" | ".join(c.text for c in row.cells) for tb in d.tables for row in tb.rows)
            pages=[dict(page=None,text=text,method=kind,tables=len(d.tables))];total=1
        elif kind in ("XLS","XLSX"):
            pages,total=sheet_pages(raw,kind,deadline)
        elif kind=="IMAGE":
            from PIL import Image
            import pytesseract
            with Image.open(io.BytesIO(raw)) as im:
                if im.width*im.height>25_000_000:raise ValueError("immagine troppo grande")
                text=pytesseract.image_to_string(im.convert("RGB"),lang="ita+eng",timeout=15)
            pages=[dict(page=None,text=text,method="OCR immagine",tables=0)];total=1
        elif kind in ("ZIP","P7M"):
            pages=[];children=[];total=0
            if kind=="ZIP":entries=archive_entries(raw,budget)
            else:
                payload,signature=cms_content(raw);info["signature"]=signature
                entries=[(PurePosixPath(urllib.parse.urlsplit(url).path).name.removesuffix(".p7m") or "contenuto firmato",payload,None)]
            for name,data,error in entries:
                path=(member+" / " if member else "")+name
                if error or time.monotonic()>=deadline:
                    children.append(dict(member=path,status=error or "limite temporale",partial=True));total+=1;continue
                try:
                    k=detect(data,name)
                    pp,tt,ii=unpack(data,name,k,pdf_reader,deadline,depth+1,budget,path)
                    pages.extend(pp);total+=tt;children.extend(ii)
                except Exception as e:
                    children.append(dict(member=path,status="errore: "+type(e).__name__,partial=True));total+=1
            info.update(status="letto" if pages else "testo assente",partial=not pages or any(c.get("partial") for c in children))
            return pages,total,[info]+children
        else:raise ValueError("formato non supportato")
        for p in pages:
            p.update(member=member or None,contentSha256=digest)
        info.update(status="letto" if any(p["text"].strip() for p in pages) else "testo assente",partial=len(pages)<total or not pages or any(p.get("partial") or not p["text"].strip() for p in pages))
        return pages,total,[info]
    except Exception as e:
        info.update(status="errore: "+type(e).__name__,detail=str(e)[:160],partial=True)
        return [],1,[info]
def versions(previous,current):
    old={d.get("url"):d for d in previous if d.get("sha256")}
    out=[]
    for d in current:
        p=old.get(d.get("url"))
        if p and d.get("sha256") and p["sha256"]!=d["sha256"]:
            out.append(dict(url=d["url"],previousSha256=p["sha256"],sha256=d["sha256"],checked=d.get("checked"),status="Documento modificato: verificare rettifiche e dati precedenti"))
    return out
def metrics(data):
    docs=[d for x in data for d in x.get("documentReview",{}).get("documents",[])]
    members=[m for d in docs for m in d.get("inventory",[])]
    return dict(acquisitionFormats=dict(Counter(d.get("format","non classificato") for d in docs)),acquisitionReadableFormats=dict(Counter(d.get("format","non classificato") for d in docs if d.get("status")=="letto")),archiveMembers=len([m for m in members if m.get("member")]),archiveMembersRead=len([m for m in members if m.get("member") and m.get("status")=="letto"]),documentVersionChanges=sum(len(x.get("documentReview",{}).get("versionChanges",[])) for x in data),dynamicPages=sum(bool(d.get("dynamic")) for d in docs))

def render_public(url,ua,robots,deadline):
    """Bounded same-origin browser fallback. No login, clicks, form submissions or anti-bot bypass."""
    if os.getenv("NODI_DYNAMIC","0")!="1" or time.monotonic()+15>=deadline:return None
    origin=urllib.parse.urlsplit(url)
    base=origin.scheme+"://"+origin.netloc
    rp=robots.get(base)
    if origin.scheme!="https" or not rp or not rp.can_fetch(ua,url):return None
    if not getattr(render_public,"remaining",20):return None
    render_public.remaining=getattr(render_public,"remaining",20)-1
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch()
            try:
                context=browser.new_context(user_agent=ua,accept_downloads=False,service_workers="block")
                def route(r):
                    target=urllib.parse.urlsplit(r.request.url)
                    allowed=(target.scheme,target.netloc)==(origin.scheme,origin.netloc) and rp.can_fetch(ua,r.request.url)
                    if allowed and r.request.method=="GET" and r.request.resource_type not in ("image","media","font"):r.continue_()
                    else:r.abort()
                context.route("**/*",route)
                page=context.new_page()
                response=page.goto(url,wait_until="domcontentloaded",timeout=10000)
                if response is None or response.status>=400:return None
                page.wait_for_timeout(1500)
                data=page.content().encode()
                return data if len(data)<=4_000_000 else None
            finally:browser.close()
    except Exception:return None
