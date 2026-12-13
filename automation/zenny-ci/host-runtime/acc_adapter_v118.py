"""CI-only profile migration; retain original adapter and source pins."""
import acc_adapter as old
import acc_receipt_v118 as b
import datetime as dt, hashlib, json
from pathlib import Path
ROOT=old.ROOT
need=old.need
read=old.read
HERE=Path(__file__).resolve().parent
PROFILE={'version':'1.1.8','revision':22,'sourceBlob':'06abc2e15117911ef0001e04a53cf55f1ae117ec'}
PREVIOUS={'version':'1.1.6','revision':20,'sourceBlob':'935105b2281f70a78f95c92e52a5a77f54e4fac8'}
def deps():
    need(hashlib.sha256((HERE/'acc_adapter.py').read_bytes()).hexdigest()=='7e7cccb96ccb7751b1c0cdb4698b065a364326b61c2fd1a04d54db504b2ee894','original adapter pin')
    need(hashlib.sha256((HERE/'acc_receipt_v118.py').read_bytes()).hexdigest()=='6a03ad175151d2121db41de91c315ed162212c2adee89584103af8700164f90d','receipt validator pin')
    return old.deps()
def admission(env,marker,now,bridge):
    need(set(env)=={'row','release','health'},'inbox envelope')
    r=old.project_release(env['release']);h=env['health']
    if r==PREVIOUS:return old.admission(env,marker,now,bridge)
    need(r==PROFILE,'release profile')
    need(set(marker)=={'classification','release','cdRunId','cdConclusion','sourceReadback','manifestUnchanged','verifiedUtc'},'deployment evidence shape')
    need(marker['classification']=='VERIFIED_DEPLOYMENT_READBACK' and marker['release']==r and type(marker['cdRunId']) is int and marker['cdRunId']>0 and marker['cdConclusion']=='success' and marker['sourceReadback']==r['sourceBlob'] and marker['manifestUnchanged'] is True,'deployment evidence')
    need(set(h)=={'version','mode','status','observedUtc'} and h['version']==r['version'] and h['mode']=='RUN' and h['status']=='OK','worker not ready')
    at=b.utc(h['observedUtc']);deployed=b.utc(marker['verifiedUtc'])
    need(deployed<=at<=now and 0<=(now-at).total_seconds()<=600,'stale or predeployment worker')
    row=env['row'];receiptVersion=json.loads(row[3])['runtimeVersion']
    need(receiptVersion in ('1.1.6','1.1.8'),'receipt version')
    # Completed historical receipts are immutable, not rewritten to current version.
    if receiptVersion=='1.1.6':
        need(b.utc(row[4])<=deployed,'old receipt after migration')
        return b.validate(row,PREVIOUS,now)
    need(b.utc(row[4])>=deployed,'new receipt predates deployment')
    return b.validate(row,PROFILE,now)
