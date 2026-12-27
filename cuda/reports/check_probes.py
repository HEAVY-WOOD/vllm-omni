"""Audit paired GPU tests using only the archived observations and native transfer log."""
from pathlib import Path
import collections
import json
import sys

def check(root,part):
    p=Path(root)/("probe-"+part)
    report=json.loads((p/"result.json").read_text())
    events=[json.loads(line) for line in (p/"events.jsonl").read_text().splitlines()]
    native=(p/"run.log").read_text()
    records=[json.loads(line[6:]) for line in native.splitlines() if line.startswith("PROBE ")]
    assert report["passed"] and report["which"]==part
    assert ("Pool exhausted" in native)==(part=="before")
    assert "Using TCP transport" in native
    init=[r for r in events if r["event"]=="init"]
    assert {r["stage"] for r in init}=={0,1}
    for item in init:
        assert item['registered'] and item['is_cuda'] and item['pool']=="cuda:0"
        assert item['visible']==str(item['stage']) and item['protocol']=="tcp" and f"/src/{part}/" in item["source"]
    checks=[e for e in records if e["phase"]=="payload checked"]
    assert len(checks)==2 and all(e["loopback_rx"]>=e["wire_payload"] for e in checks)
    assert {e["serialized"] for e in checks}=={True,False}
    block=report["single"]
    assert block["sender"]["capacity"]==block["final_free"]==4096 and block["bytes_checked"]==128
    assert block["free_after_release"]==4096*int(part=="after")
    assert block["reclaimed"]==int(part=="after") and block["first_followup_ok"]==(part=="after")
    receipts=collections.Counter(e["size"] for e in events if e["event"]=="get")
    assert receipts[128]>=1
    races=report["race"]
    for r in races:
        if not r["confirmed"]:continue
        assert 65536<=r["rx_start"]<=r["rx_end"]<r["active_bytes"]==16777216
        assert r["reclaimed"]==1 and r["free_during"]==4096 and r["other_bytes"]==128
        assert r["final_free"]==16777216+8192
    if part=="after":
        assert sum(r["confirmed"] for r in races)==3 and receipts[16777216]==len(races)
        assert receipts[128]==len(races)+1
    assert not any(e["event"]=="error" for e in events)
    return dict(cuda_verified=True,control_payloads=checks,free_after_release=block["free_after_release"],
                immediate_reuse=block["first_followup_ok"],confirmed_overlaps=report["confirmed_overlaps"],
                attempted_overlap=len(races),received_sizes=dict(receipts))
if __name__=="__main__": print(json.dumps({part:check(sys.argv[1],part) for part in ("before","after")},indent=2))
