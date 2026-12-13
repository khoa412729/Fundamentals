"""Current host compatibility; exact deployment and historical receipt verification."""
import acc_adapter_v118 as previous
import acc_adapter as old
import acc_receipt_current as b
import hashlib,json
from pathlib import Path
ROOT=old.ROOT
need=old.need
read=old.read
HERE=Path(__file__).resolve().parent
PROFILES=[{'version':v,'revision':r,'sourceBlob':h} for (v,r),h in b.PROFILES.items()]
def deps():
    need(hashlib.sha256((HERE/'acc_adapter_v118.py').read_bytes()).hexdigest()=='bf8bbf1f3fccc7f3fd9509bb7434947214c25c6f1ffe75d8dea3b58ebe510376','historical adapter pin')
    need(hashlib.sha256((HERE/'acc_receipt_current.py').read_bytes()).hexdigest()=='25f89654e84fb2eb49173d2a5265e89ab1e447fa42affbb1d705aaf842a59e56','receipt verifier pin')
    return previous.deps()
def marker_name(release):
    r=old.project_release(release)
    need(r in PROFILES,'release profile')
    return 'acc-v'+r['version'].replace('.','')+'-deployment.json'
def admission(env,marker,now,bridge):
    need(set(env)=={'row','release','health'},'inbox envelope')
    r=old.project_release(env['release']);h=env['health']
    if r in (previous.PROFILE,previous.PREVIOUS):return previous.admission(env,marker,now,bridge)
    need(r in PROFILES,'release profile')
    need(set(marker)=={'classification','release','cdRunId','cdConclusion','sourceReadback','manifestUnchanged','verifiedUtc'},'deployment evidence shape')
    need(marker['classification']=='VERIFIED_DEPLOYMENT_READBACK' and marker['release']==r and type(marker['cdRunId']) is int and marker['cdRunId']>0 and marker['cdConclusion']=='success' and marker['sourceReadback']==r['sourceBlob'] and marker['manifestUnchanged'] is True,'deployment evidence')
    need(set(h)=={'version','mode','status','observedUtc'} and h['version']==r['version'] and h['mode']=='RUN' and h['status']=='OK','worker not ready')
    at=b.utc(h['observedUtc']);deployed=b.utc(marker['verifiedUtc'])
    need(deployed<=at<=now and 0<=(now-at).total_seconds()<=600,'stale or predeployment worker')
    row=env['row'];receiptVersion=json.loads(row[3])['runtimeVersion']
    profiles=[p for p in PROFILES if p['version']==receiptVersion and p['revision']<=r['revision']]
    need(len(profiles)==1,'receipt version')
    need(b.utc(row[4])>=deployed if profiles[0]==r else b.utc(row[4])<=deployed,'receipt deployment ordering')
    return b.validate(row,profiles[0],now)
