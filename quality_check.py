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

benchmark=json.loads(Path("benchmark-results.json").read_text())
reference=json.loads(Path("reference-sample.json").read_text())
assert benchmark["sampleRecords"]==len(reference)
assert benchmark["fields"]==sum(len(v) for v in reference.values())
assert benchmark["fields"]==sum(benchmark["counts"].values())
assert 0<=benchmark["comparison"]["groups"]["all"]["fields"]<=benchmark["fields"]
assert {(str(x["id"]),x["field"]) for x in benchmark["details"]}=={(str(i),k) for i,fields in reference.items() for k in fields}
assert all(x.get("fascicolo",{}).get("version")=="16.4" for x in data)
assert stats.get("informationQuality",{}).get("uniqueRecords")==sum(x.get("archiveQuality",{}).get("duplicateOf") is None and x.get("archiveQuality",{}).get("kind")!="indice generico" for x in data)
assert len({(str(x["id"]),x["field"]) for x in benchmark["details"]})==benchmark["fields"]
print("Benchmark: denominatore verificato rispetto al registro; confronto appaiato sul sottoinsieme comune")
