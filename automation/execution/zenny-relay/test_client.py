import unittest,sys,time,json,gzip,base64
from unittest.mock import patch
import zenny_client as z
class Client(unittest.TestCase):
 def setUp(self):
  self.c={'id':'AUTO-V09-20261213','expiresUtc':z.stamp(time.time()+600)}
  self.now=z.stamp(time.time()-5);self.digest='c'*64
  self.row=[self.c['id'],'JOB_OPS_REVIEW','DONE','',self.now,'',json.dumps({'digest':self.digest})]
  self.t={'id':self.c['id'],'scope':'+'.join(z.TASKS),'sourceBlob':z.PIN,'receiptDigest':self.digest,'finishedUtc':self.now,'compressedRow':base64.b64encode(gzip.compress(json.dumps(self.row).encode())).decode()}
 def test_unpack(self):self.assertEqual(z.unpack(self.c,self.t),self.row)
 def test_bad_scope(self):
  with self.assertRaises(ValueError):z.unpack(self.c,{**self.t,'scope':'shell'})
 def test_bad_digest(self):
  with self.assertRaises(ValueError):z.unpack(self.c,{**self.t,'receiptDigest':'d'*64})
 def test_bomb(self):
  t={**self.t,'compressedRow':base64.b64encode(gzip.compress(b'x'*180001)).decode()}
  with self.assertRaises(ValueError):z.unpack(self.c,t)
 def test_wait(self):
  with patch.object(z,'call',return_value={'status':'WAITING'}),patch.object(z.subprocess,'run') as run:
   self.assertEqual(z.tick(self.c),'WAITING');run.assert_not_called()
 def test_replay(self):
  for status in ('RECORDED','ACCEPTED'):
   proof={'id':self.c['id']}
   with patch.object(z,'call',return_value={'status':status,'ticket':self.t,'receipt':proof}),patch.object(z,'local_proof',return_value=proof),patch.object(z.subprocess,'run') as run:
    self.assertEqual(z.tick(self.c),status);run.assert_not_called()
 def test_conflict(self):
  with patch.object(z,'call',return_value={'status':'RECORDED','ticket':self.t,'receipt':{}}),patch.object(z,'local_proof',return_value={'id':self.c['id']}),patch.object(z.subprocess,'run') as run:
   with self.assertRaises(ValueError):z.tick(self.c)
   run.assert_not_called()
 def test_stale(self):
  with patch.object(z,'call',return_value={'status':'READY','ticket':self.t,'publishedUtc':z.stamp(time.time()-361)}),patch.object(z.subprocess,'run') as run:
   with self.assertRaises(ValueError):z.tick(self.c)
   run.assert_not_called()
if __name__=='__main__':unittest.main()
