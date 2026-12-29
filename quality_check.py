import json
from pathlib import Path
data=json.loads(Path("bandi.json").read_text())
stats=json.loads(Path("document-status.json").read_text())
sources=json.loads(Path("source-status.json").read_text())
assert len(data)==stats["total"]
assert len({str(x["id"]) for x in data})==len(data)
assert all(x.get("dataQuality",{}).get("status") in ("Aperto","Scaduto","In apertura","Da verificare") for x in data)
assert all(x["dataQuality"]["status"]!="Aperto" or all(x.get("verifiedFields",{}).get(k) for k in ("openingDate","deadlineDate")) for x in data)
assert sources.get("checked")
print(json.dumps({"total":len(data),"availability":stats.get("availability"),"classificationIncomplete":stats.get("classificationIncomplete"),"missingOfficial":stats.get("missingOfficial")},ensure_ascii=False))

assert stats.get("protocolFields")==60
assert stats.get("protocolRecords")==len(data)
assert all(len(x["fascicolo"]["fields"])==60 for x in data)
for x in data:
    for field in x["fascicolo"]["fields"].values():
        for ref in field["references"]:
            assert ref.get("quote") and ref.get("url")
print("Protocollo 60 campi: integrità strutturale OK; non equivale a verifica documentale")

# The current reference set and the historical paired cohort are distinct.
from collections import Counter
benchmark=json.loads(Path("benchmark-results.json").read_text())
reference=json.loads(Path("reference-sample.json").read_text())
baseline=json.loads(Path("benchmark-baseline-160.json").read_text())
details=benchmark["details"]
keys=lambda rows: {(str(x["id"]),x["field"]):x for x in rows}
current=keys(details)
old=keys(baseline["details"])
expected={(str(i),k):v["value"] for i,fields in reference.items() for k,v in fields.items()}
assert benchmark["sampleRecords"]==len(reference), "Reference sample size mismatch"
assert len(current)==len(details)==benchmark["fields"]==len(expected)
assert set(current)==set(expected)
assert all(current[k]["expected"]==v for k,v in expected.items())
assert dict(Counter(x["status"] for x in details))==benchmark["counts"]
assert all(x["status"] in ("match","different","missing","conflict") for x in details)
assert len(old)==len(baseline["details"])==baseline["fields"]
paired=[(old[k],v) for k,v in current.items() if k in old and old[k]["expected"]==v["expected"]]
revisions=json.loads(Path("reference-revisions.json").read_text())
changed={(str(r["id"]),r["field"]):r for r in revisions["changes"]}
for k,v in old.items():
    assert k in current, "Historical cohort lost"
    if v["expected"]!=current[k]["expected"]:
        assert k in changed and changed[k]["previous"]["value"]==v["expected"] and changed[k]["current"]["value"]==current[k]["expected"], "Undocumented reference change"
groups=benchmark["comparison"]["groups"]
for name,pairs in (("all",paired),("legacy10",[p for p in paired if p[0]["baselineMethod"]=="benchmark 16.0"]),("directNew",[p for p in paired if p[1].get("referenceStatus")=="direct"]),("indexedOnly",[p for p in paired if p[1].get("referenceStatus")=="indexed-only"])):
    n=len(pairs)
    before=sum(a["status"]=="match" for a,b in pairs)
    after=sum(b["status"]=="match" for a,b in pairs)
    assert groups[name]==dict(fields=n,beforeMatches=before,afterMatches=after,beforePercent=round(100*before/n,2) if n else None,afterPercent=round(100*after/n,2) if n else None), name
print(f"Benchmark: {len(reference)} schede, {len(details)} campi, {len(paired)} confronti storici appaiati")

assert all(x.get("fascicolo",{}).get("version")=="16.5" for x in data)
assert stats.get("informationQuality",{}).get("uniqueRecords")==sum(x.get("archiveQuality",{}).get("duplicateOf") is None and x.get("archiveQuality",{}).get("kind")!="indice generico" for x in data)
for x in data:
    h=x.get("historicalFunding",{})
    if h:
        assert h["statistics"]["representative"] is False
        assert h["statistics"]["metric"]=="Contributi deliberati; non massimali ufficiali"
        assert h["statistics"]["count"]==len(h["statistics"]["observations"])

coverage=stats["completeness"]
assert coverage["version"]=="16.5"
assert coverage["records"]==stats["informationQuality"]["uniqueRecords"]
assert all(sum(counts.values())==coverage["records"] for counts in coverage["fields"].values())
assert all(set(x["completeness"]["status"])==set(x["fascicolo"]["fields"]) for x in data)
supp=benchmark["supplement"]
extension=json.loads(Path("sample-165.json").read_text())
assert not extension.keys() & reference.keys()
assert supp["sampleRecords"]==len(extension)
assert supp["fields"]==len(supp["details"])==sum(len(v) for v in extension.values())
assert supp["counts"]==dict(Counter(d["status"] for d in supp["details"]))
assert all(extension[str(d["id"])][d["field"]]["value"]==d["expected"] for d in supp["details"])
