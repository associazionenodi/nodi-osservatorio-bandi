import io,zipfile,time,unittest,shutil,subprocess,tempfile
from pathlib import Path
import universal_acquisition as u
def zip_bytes(entries):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
        for name,value in entries:z.writestr(name,value)
    return b.getvalue()
def fake_pdf(raw,deadline):
    return [dict(page=1,text="Contributo massimo € 100.000",method="testo",tables=0)],1
class UniversalTests(unittest.TestCase):
    def test_magic(self):
        self.assertEqual(u.detect(b"%PDF-1.7","https://example.org/download","application/octet-stream"),"PDF")
        self.assertEqual(u.detect(b"\x89PNG\r\n\x1a\n"),"IMAGE")
    def test_excel(self):
        import openpyxl
        wb=openpyxl.Workbook();ws=wb.active;ws.title="Budget";ws.append(["Contributo massimo",100000]);ws["B1"].number_format='€ #,##0';ws.append(["Cofinanziamento",.2]);ws["B2"].number_format="0%"
        b=io.BytesIO();wb.save(b)
        raw=b.getvalue()
        self.assertEqual(u.detect(raw,"https://example.org/download"),"XLSX")
        pages,total,inv=u.unpack(raw,"download","XLSX",fake_pdf,time.monotonic()+10)
        self.assertEqual(total,1);self.assertEqual(pages[0]["locator"],"Foglio Budget")
        self.assertIn("20%",pages[0]["text"])
        self.assertIn("€ 100000",pages[0]["text"])
    def test_archive(self):
        raw=zip_bytes([("Avviso.pdf",b"%PDF-1.7"),("../escape.pdf",b"%PDF-1.7"),("unread.dat",b"unknown")])
        pages,total,inv=u.unpack(raw,"archive.zip","ZIP",fake_pdf,time.monotonic()+10)
        self.assertEqual(pages[0]["member"],"Avviso.pdf")
        self.assertTrue(inv[0]["partial"])
        self.assertTrue(any("non consentito" in x["status"] for x in inv))
        self.assertEqual(len(pages),1)
    def test_nested(self):
        raw=zip_bytes([("inner.zip",zip_bytes([("Bando.pdf",b"%PDF-1.7")]))])
        pages,total,inv=u.unpack(raw,"archive.zip","ZIP",fake_pdf,time.monotonic()+10)
        self.assertEqual(pages[0]["member"],"inner.zip / Bando.pdf")
    def test_signed(self):
        if not shutil.which("openssl"):self.skipTest("openssl non installato")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"payload").write_bytes(b"%PDF-1.7\nexample")
            subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-keyout",str(p/"key"),"-out",str(p/"cert"),"-subj","/CN=NODI test","-days","1"],check=True,capture_output=True,timeout=20)
            subprocess.run(["openssl","cms","-sign","-binary","-nodetach","-in",str(p/"payload"),"-signer",str(p/"cert"),"-inkey",str(p/"key"),"-outform","DER","-out",str(p/"signed")],check=True,capture_output=True,timeout=20)
            raw=(p/"signed").read_bytes()
            payload,status=u.cms_content(raw)
            self.assertEqual(payload,(p/"payload").read_bytes())
            self.assertIn("non accertate",status)
    def test_versions(self):
        prev=[dict(url="https://example.org/bando",sha256="a")]
        curr=[dict(url="https://example.org/bando",sha256="b")]
        self.assertEqual(len(u.versions(prev,curr)),1)
