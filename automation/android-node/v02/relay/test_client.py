import datetime as dt, hashlib, tempfile, unittest
from pathlib import Path
import relay_client as c
a=c.a
KEY='ab'*32
ID='ANDROID-REQ-'+'1'*32
NOW=a.instant('2026-12-12T06:10:00.000Z')
def sign(kind,obj):
    p=a.compact(obj)
    return {'payload':p,'mac':a.sign(KEY,kind,p)}
T=sign('ticket',dict(id=ID,target='ANDROID',scope=a.SCOPE,version='1.1.4',revision=18,sourceBlob=c.PIN,issuedAt='2026-12-12T06:09:00.000Z',expiresAt='2026-12-12T06:24:00.000Z'))
B=hashlib.sha256(T['payload'].encode()).hexdigest()
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'db.sqlite'
        self.remote=None
        self.fail=False
        self.expired=False
    def call(self,action,**kw):
        if action=='poll':
            if self.remote:
                return dict(status='RELAY_RECORDED',ticketDigest=B,receiptDigest=hashlib.sha256(self.remote['payload'].encode()).hexdigest())
            return dict(status='EXPIRED_HOLD',ticketDigest=B) if self.expired else dict(status='READY',ticket=T)
        if self.expired: return dict(status='EXPIRED_HOLD',ticketDigest=B)
        self.remote=kw['receipt']
        if self.fail: raise OSError('response lost after commit')
        return dict(status='RELAY_RECORDED',ticketDigest=B,receiptDigest=hashlib.sha256(self.remote['payload'].encode()).hexdigest())
    def run_once(self): return c.run_once(self.call,KEY,ID,self.db,lambda:NOW)
    def test_normal(self):
        self.assertEqual(self.run_once()['status'],'RELAY_RECORDED')
        self.assertEqual(self.run_once()['status'],'RELAY_RECONCILED')
    def test_lost_ack(self):
        self.fail=True
        with self.assertRaises(OSError): self.run_once()
        prior=c.local_receipt(self.db,KEY,ID)
        self.assertEqual(prior,self.remote)
        self.expired=True
        self.assertEqual(self.run_once()['status'],'RELAY_RECONCILED')
        self.assertEqual(c.local_receipt(self.db,KEY,ID),prior)
    def test_lost_before_cloud_commit(self):
        def lost(action,**kw):
            if action=='ack': raise OSError('offline')
            return self.call(action,**kw)
        with self.assertRaises(OSError): c.run_once(lost,KEY,ID,self.db,lambda:NOW)
        prior=c.local_receipt(self.db,KEY,ID)
        self.assertIsNotNone(prior)
        self.assertEqual(self.run_once()['status'],'RELAY_RECORDED')
        self.assertEqual(self.remote,prior)
    def test_expired_no_execution(self):
        self.expired=True
        self.assertEqual(self.run_once()['status'],'EXPIRED_HOLD')
        self.assertFalse(self.db.exists())
    def test_missing_local(self):
        self.remote=sign('receipt',dict(id=ID,target='ANDROID',scope=a.SCOPE,ticketDigest=B,finishedAt='2026-12-12T06:10:00.000Z',integrity=True))
        with self.assertRaises(ValueError): self.run_once()
        self.assertFalse(self.db.exists())
    def test_conflict(self):
        self.run_once()
        self.remote=sign('receipt',dict(id=ID,target='ANDROID',scope=a.SCOPE,ticketDigest=B,finishedAt='2026-12-12T06:10:01.000Z',integrity=True))
        with self.assertRaises(ValueError): self.run_once()
    def test_expire_after_local_commit(self):
        def expired(action,**kw):
            if action=='ack': self.expired=True
            return self.call(action,**kw)
        self.assertEqual(c.run_once(expired,KEY,ID,self.db,lambda:NOW)['status'],'EXPIRED_HOLD')
        self.assertIsNotNone(c.local_receipt(self.db,KEY,ID))
        self.assertIsNone(self.remote)
        self.assertEqual(self.run_once()['status'],'EXPIRED_HOLD')
    def test_endpoint(self):
        self.assertEqual(c.endpoint('https://script.google.com/macros/s/ABC/exec'),'https://script.google.com/macros/s/ABC/exec')
        for url in ['http://script.google.com/macros/s/ABC/exec','https://script.google.com.evil.test/macros/s/ABC/exec','https://script.google.com/macros/s/ABC/dev']:
            with self.assertRaises(ValueError): c.endpoint(url)
if __name__=='__main__': unittest.main()
