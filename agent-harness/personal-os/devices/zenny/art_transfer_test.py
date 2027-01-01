"""Deterministic transfer tests. No live network or shared cache."""
from hashlib import sha1, sha256
from io import BytesIO
from pathlib import Path
import tempfile
import json
import os
import unittest
from unittest.mock import patch

import art_assets as shelf

DATA = b"verified file"
URL = "https://dl.polyhaven.org/data.hdr"


class Response(BytesIO):
    def __init__(self, data, status=200, stall=False, **headers):
        super().__init__(data)
        self.status, self.headers, self.stall = status, headers, stall

    def read1(self, size):
        if self.stall and self.tell():
            raise TimeoutError("mock idle socket")
        return self.read(size)


class Transfer(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "asset.hdr"
        self.info = dict(url=URL,name=self.path.name,size=len(DATA))

    def transfer(self, response, **requested):
        with patch.object(shelf, "fetch", return_value=response) as fetch:
            try:
                shelf.transfer(self.root, self.path, self.info)
            finally:
                fetch.assert_called_once_with(URL, **requested)

    def interrupt(self, **headers):
        with self.assertRaises(TimeoutError):
            self.transfer(Response(DATA[:3],stall=True,**headers))

    def test_idle_and_range(self):
        with patch.object(shelf, "build_opener") as opener:
            shelf.fetch(URL,offset=3,etag='"v1"')
            call = opener.return_value.open.call_args
            self.assertGreater(call.kwargs["timeout"],0)
            headers = dict(call.args[0].header_items())
            self.assertEqual(headers["Range"],"bytes=3-")
            self.assertEqual(headers["If-range"],'"v1"')

    def test_digest_and_ambient_continuation(self):
        hdr = {"X-Bz-Content-Sha1":sha1(DATA,usedforsecurity=False).hexdigest()}
        self.interrupt(**hdr)
        self.assertFalse(self.path.exists())
        self.assertFalse(list(self.root.glob("*/credit.json")))
        hdr.update({"Content-Range":"bytes 3-12/13","Content-Length":"10"})
        self.transfer(Response(DATA[3:],206,**hdr),offset=3,etag=None)
        self.assertEqual(self.path.read_bytes(),DATA)
        self.assertEqual(self.info["resumedBytes"],3)
        self.assertEqual(list(self.root.iterdir()),[self.path])

    def test_changed_or_ignored_range(self):
        self.interrupt(ETag='"old"')
        with self.assertRaises(ValueError):
            self.transfer(Response(DATA[3:],206,ETag='"old"',**{"Content-Range":"bytes 4-12/13"}),
                          offset=3,etag='"old"')
        with self.assertRaises(ValueError):
            self.transfer(Response(DATA[3:],206,ETag='"new"',**{"Content-Range":"bytes 3-12/13"}),
                          offset=3,etag='"old"')
        # If-Range mismatch may deliver an entire new representation.
        self.transfer(Response(DATA[::-1],ETag='"new"'),offset=3,etag='"old"')
        self.assertEqual(self.path.read_bytes(),DATA[::-1])
        self.assertNotIn("resumedBytes",self.info)

    def test_pinned_corrupt_suffix_not_published(self):
        self.info["sha256"] = sha256(DATA).hexdigest()
        def listing(*args):
            yield dict(variant="1k",files=[self.info.copy()])
        with patch.object(shelf,"variants",side_effect=listing):
            responses = [Response(DATA[:3]),Response(b"x"*10,206,**{"Content-Range":"bytes 3-12/13"}),
                         Response(DATA[3:],206,**{"Content-Range":"bytes 3-12/13"})]
            with patch.object(shelf,"fetch",side_effect=responses):
                for message in ("Incomplete","checksum"):
                    with self.assertRaisesRegex(ValueError,message):
                        shelf.cache(self.root,"poly","sample","1k")
                    self.assertFalse(list(self.root.glob("*/credit.json")))
                folder, receipt = shelf.cache(self.root,"poly","sample","1k")
                self.assertEqual(receipt,shelf.verify(folder))
                self.assertEqual((folder/self.path.name).read_bytes(),DATA)

    def test_ignore_tampered_prefix(self):
        self.interrupt(ETag='"v1"')
        damaged = next(self.root.glob("*.part"))
        damaged.write_bytes(b"bad")
        self.transfer(Response(DATA))
        self.assertEqual(self.path.read_bytes(),DATA)
        self.assertEqual(damaged.read_bytes(),b"bad")

    def test_no_validator(self):
        self.interrupt(ETag='W/"weak"')
        self.assertFalse(list(self.root.glob("*.part")))
        with self.assertRaises(ValueError):
            self.transfer(Response(DATA[3:],206))

    def test_aggregate_and_dependency_scan(self):
        shelf_root = self.root/"ZennyHarnessArt"/"assets"
        ref = "a"*64
        folder = shelf_root/ref
        folder.mkdir(parents=True)
        data = {"model.gltf": json.dumps(dict(images=[dict(uri='base%20color.png'),
                        dict(uri='data:image/png;base64,AA')],buffers=[dict(uri='../outside')])).encode(),
                "base color.png": b"texture", "OFL.txt": b"license",
                "graph.ptex":b'{"nodes":[{"file":"input.png","export_paths":{"file":"render.png"}}]}',
                "mesh.obj": b"mtllib mesh.mtl", "mesh.mtl":b"map_Kd base color.png"}
        files = []
        for name,payload in data.items():
            (folder/name).write_bytes(payload)
            files.append(dict(name=name,size=len(payload),sha256=sha256(payload).hexdigest()))
        (folder/"credit.json").write_text(json.dumps(dict(source="local",license="example",files=files)))
        with patch.dict(os.environ,LOCALAPPDATA=str(self.root)),patch.object(shelf,"fetch",side_effect=AssertionError):
            report = shelf.request("credits","local",ref+","+ref,"")
            self.assertEqual(len(report['assets']),1)
            self.assertEqual(report['assets'][0]['license'],"example")
            self.assertEqual({d['reference'] for d in report['dependencies'] if not d['included']},
                             {'../outside','input.png'})
            self.assertEqual(sum(d['included'] for d in report['dependencies']),3)
            with self.assertRaises(ValueError):
                shelf.request("credits","local","../outside","")
            (folder/"mesh.obj").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                shelf.request("credits","local",ref,"")

    def test_font_lookup(self):
        public = dict(family="Abel",designers=["MADType"],isOpenSource=True,subsets=["latin"])
        with patch.object(shelf,"query",return_value={"familyMetadataList":[public,dict(public,isOpenSource=False)]}):
            family, = shelf.find("font","madtype Abel")
            self.assertEqual(family["id"],"abel")
        with patch.object(shelf,"query",return_value=[]), self.assertRaisesRegex(ValueError,"license"):
            list(shelf.variants("font","abel"))


if __name__ == "__main__":
    unittest.main()
