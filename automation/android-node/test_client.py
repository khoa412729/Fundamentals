import bridge_probe as b, json, tempfile, pathlib, unittest
class Test(unittest.TestCase):
    def test_response(self):
        key='ab'*32; nonce='12'*16; p=b.encode({'nonce':nonce,'status':'PROBE_ONLY'})
        raw=b.encode({'payload':p,'mac':b.mac(key,'res',p)})
        self.assertEqual(b.verify(key,raw,nonce)['status'],'PROBE_ONLY')
        for bad in (b.encode({'payload':p,'mac':'0'*64}),b.encode({'status':'PROBE_ONLY'})):
            with self.assertRaises(ValueError): b.verify(key,bad,nonce)
        with self.assertRaises(ValueError): b.verify(key,raw,'wrong')
    def test_endpoint(self):
        self.assertEqual(b.endpoint('https://script.google.com/macros/s/ABC/exec'),'https://script.google.com/macros/s/ABC/exec')
        for u in ('http://script.google.com/macros/s/ABC/exec','https://script.google.com.evil.test/macros/s/ABC/exec','https://script.google.com/macros/s/ABC/dev','https://script.google.com/macros/s/ABC/exec?x=1'):
            with self.assertRaises(ValueError): b.endpoint(u)
if __name__=='__main__': unittest.main()
