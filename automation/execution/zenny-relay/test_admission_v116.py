"""Native Windows admission tests only; no queue operations or actual marker."""
import datetime as dt,json,sys,types,unittest,copy
from pathlib import Path
# Pure admission validation: never import the production runtime.
sys.modules['local_runtime']=types.SimpleNamespace(ROOT=Path(r'D:\AI-Workspace'),DB=None)
import acc_bridge_v116 as b
import run_acc_bridge_v116 as launch
PIN='935105b2281f70a78f95c92e52a5a77f54e4fac8'
ROW=json.loads(Path(sys.argv.pop(1)).read_text(encoding='utf-8'))
NOW=b.utc('2026-12-13T00:30:00.000Z')
class Admission(unittest.TestCase):
 def setUp(self):
  self.r={'version':'1.1.6','revision':20,'sourceBlob':PIN}
  self.h={'version':'1.1.6','mode':'RUN','status':'OK','observedUtc':'2026-12-13T00:29:00.000Z'}
  self.m={'classification':'VERIFIED_DEPLOYMENT_READBACK','release':self.r,'cdRunId':1,'cdConclusion':'success','sourceReadback':PIN,'manifestUnchanged':True,'verifiedUtc':'2026-12-12T23:55:00.000Z'}
  self.e={'row':copy.deepcopy(ROW),'release':self.r,'health':self.h}
 def test_exact(self):
  self.assertEqual(launch.validate_admission(self.e,self.m,NOW)['acc_id'],ROW[0])
 def test_prior_release(self):
  self.r.update(version='1.1.4',revision=18)
  with self.assertRaises(ValueError):launch.validate_admission(self.e,self.m,NOW)
 def test_wrong_blob(self):
  self.r['sourceBlob']='0'*40
  with self.assertRaises(ValueError):launch.validate_admission(self.e,self.m,NOW)
 def test_failed_deployment(self):
  self.m['cdConclusion']='failure'
  with self.assertRaises(ValueError):launch.validate_admission(self.e,self.m,NOW)
 def test_paused(self):
  self.h['mode']='PAUSE'
  with self.assertRaises(ValueError):launch.validate_admission(self.e,self.m,NOW)
 def test_stale(self):
  self.h['observedUtc']='2026-12-13T00:19:59.000Z'
  with self.assertRaises(ValueError):launch.validate_admission(self.e,self.m,NOW)
 def test_checkpoint_tamper(self):
  self.e['row'][6]=self.e['row'][6].replace('"digest":"','"digest":"0',1)
  with self.assertRaises(ValueError):launch.validate_admission(self.e,self.m,NOW)
 def test_future_worker(self):
  self.h['observedUtc']='2026-12-13T00:31:00.000Z'
  with self.assertRaises(ValueError):launch.validate_admission(self.e,self.m,NOW)
if __name__=='__main__':unittest.main()
