import datetime as dt,json,unittest
import host_contract_v112 as h
class Test(unittest.TestCase):
    def setUp(self):
        self.now=h.utc("2026-12-11T00:03:00.000Z")
        self.id="ZALO-REQ-pilot20261211"
        s=dict(schema=1,kind="ZALO_HOST_DISPATCH",requestId=self.id,scope=h.SCOPE,issuedAt="2026-12-11T00:00:00.000Z",expiresAt="2026-12-11T00:15:00.000Z",hostRequired=True,version="1.1.2")
        e=dict(state=s,digest=h.sha(h.canonical(s)))
        self.row=[self.id,h.REQ,"DONE",h.canonical(e),s["issuedAt"],"",""]
        self.ticket=h.validate_ticket(self.row,self.now)
        self.aggregate=dict(status="READ_PASS",scope=h.SCOPE,count=4,categories=dict(TEST=2,OTHER=2,REVIEW_CANDIDATE=0),review_required=0,raw_messages_exported=False,auto_create=False)
        r=h.canonical(dict(exit_code=0,data=self.aggregate))
        self.job=dict(ikey=self.ticket["localKey"],workflow="zalo_read_summary",status="succeeded",attempts=1,id="1"*32,result=r,digest=h.sha(r))
    def test_release_current_blocked(self):
        with self.assertRaises(ValueError):
            h.validate_release({"sourceBlob":"2ea4af7af21802bd538a029eac9ebfda1f9f9121","revision":15,"version":"1.1.1"},["PING","JOB_OPS_REVIEW"],"2026-12-11T00:02:30.000Z",self.now)
    def test_candidate_release_contract(self):
        h.validate_release({"sourceBlob":h.candidate_sha(),"revision":16,"version":"1.1.2"},[h.REQ,h.REC],"2026-12-11T00:02:30.000Z",self.now)
    def test_missing_registry(self):
        with self.assertRaises(ValueError):
            h.validate_release({"sourceBlob":h.candidate_sha(),"revision":16,"version":"1.1.2"},[h.REQ],"2026-12-11T00:02:30.000Z",self.now)
    def test_stale(self):
        with self.assertRaises(ValueError):h.validate_ticket(self.row,h.utc("2026-12-11T00:15:00.000Z"))
    def test_wrong_command(self):
        row=self.row.copy();row[1]="JOB_OPS_REVIEW"
        with self.assertRaises(ValueError):h.validate_ticket(row,self.now)
    def test_tampered(self):
        row=self.row.copy();v=json.loads(row[3]);v["state"]["scope"]="all chats";row[3]=h.canonical(v)
        with self.assertRaises(ValueError):h.validate_ticket(row,self.now)
    def test_receipt(self):
        r=h.receipt_row(self.ticket,self.job,"2026-12-11T00:02:59.000Z",self.now)
        self.assertEqual(r[:3],["ZALO-REC-pilot20261211",h.REC,"PENDING"])
        self.assertEqual(json.loads(r[6])["ticketDigest"],self.ticket["ticketDigest"])
    def test_no_unrelated_job(self):
        with self.assertRaises(ValueError):h.receipt_row(self.ticket,dict(self.job,ikey="old-pilot"),"2026-12-11T00:02:59.000Z",self.now)
    def test_no_retry(self):
        with self.assertRaises(ValueError):h.receipt_row(self.ticket,dict(self.job,attempts=2),"2026-12-11T00:02:59.000Z",self.now)
    def test_bad_hash(self):
        with self.assertRaises(ValueError):h.receipt_row(self.ticket,dict(self.job,digest="0"*64),"2026-12-11T00:02:59.000Z",self.now)
    def test_no_raw_text(self):
        with self.assertRaises(ValueError):h.check_aggregate(dict(self.aggregate,text="private"))
    def test_count_consistency(self):
        with self.assertRaises(ValueError):h.check_aggregate(dict(self.aggregate,count=5))
if __name__=="__main__":unittest.main(verbosity=2)
