"""Read back actual pictures and decoded sound from a local multi-shot delivery."""
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
import wave

from art_video import _timeline, cut, digest

try:
    from PIL import Image
except ImportError:
    Image=None

ENC=shutil.which('ffmpeg')
PROBE=shutil.which('ffprobe')


class Timeline(unittest.TestCase):
    def test_boundaries(self):
        paths={'a':Path('src.mp4')}
        base=dict(width=1920,height=1080,fps=23.976)
        first=dict(input='a',duration=2)
        _,_,rows,n,_=_timeline(dict(base,shots=[first,dict(first,fade=.25)]),paths)
        self.assertEqual((rows[1]['startFrame'],n),(42,90))
        for patch in [dict(fade=-1),dict(fade=2.1),dict(duration=.00001),dict(duration=True),
                      dict(duration=float('nan')),dict(panTo=[.2,0]),dict(crop=[.5,0,.6,1]),
                      dict(input='b'),dict(panTo=['iw',0]),dict(filter='unknown')]:
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                _timeline(dict(base,shots=[first,dict(first,**patch)]),paths)
        with self.assertRaises(ValueError):
            _timeline(dict(base,shots=[first,dict(first,fade=1.25),dict(first,fade=1)]),paths)


@unittest.skipUnless(ENC and PROBE and Image,'Install FFmpeg, FFprobe and Pillow for delivery tests')
class Delivery(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.paths={k:self.root/(k+'.png') for k in ('red','blue')}
        for k,path in self.paths.items():
            Image.new('RGB',(96,64),k).save(path)
        self.base=dict(operation='cut',width=96,height=64,fps=20)
        self.red=dict(input='red',duration=1)
        self.blue=dict(input='blue',duration=1)

    def make(self,name,shots,**fields):
        out=self.root/name
        out.mkdir()
        recipe=dict(self.base,shots=shots,**fields)
        result=cut(ENC,PROBE,recipe,self.paths,out)
        path=out/result['main']
        self.assertEqual(digest(path),result['video']['sha256'])
        return path,result['video']

    def pixels(self,path):
        frames=subprocess.check_output([ENC,'-v','error','-i',path,'-map','0:v:0',
                                        '-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
        return [frames[i:i+3] for i in range(0,len(frames),96*64*3)]

    def test_dissolve_sound_and_recut(self):
        sound=self.paths['sound']=self.root/'beat.wav'
        with wave.open(str(sound),'wb') as wav:
            wav.setparams((1,2,48000,0,'NONE',''))
            wav.writeframes(struct.pack('<hh',20000,17000)*1200+bytes(2400))
        original={k:digest(v) for k,v in self.paths.items()}
        movie,video=self.make('cut',[self.red,dict(self.blue,fade=.25)],audioOffset=.5)
        self.assertEqual((video['frames'],video['audioDelaySamples']),(35,24000))
        rgb=self.pixels(movie)
        self.assertGreater(rgb[0][0],240)
        self.assertLess(abs(rgb[17][0]-rgb[17][2]),10)
        self.assertTrue(100<rgb[17][2]<155)
        self.assertGreater(rgb[-1][2],240)
        pcm=subprocess.check_output([ENC,'-v','error','-i',movie,'-map','0:a:0','-f','s16le','pipe:1'])
        samples=[abs(x[0]) for x in struct.iter_unpack('<h',pcm)]
        self.assertLess(max(samples[:23000]),250)
        self.assertGreater(max(samples[24000:26000]),10000)
        self.assertLess(max(samples[28000:]),250)
        self.assertEqual(original,{k:digest(v) for k,v in self.paths.items()})
        with self.assertRaises(ValueError):
            cut(ENC,PROBE,dict(self.base,shots=[self.red,self.blue]),self.paths,movie.parent)
        self.assertEqual(digest(movie),video['sha256'])
        self.paths={'clip':movie}
        first={'input':'clip','in':1.2,'duration':.35}
        edit,d=self.make('trim',[first,dict(first,**{'in':.1})])
        self.assertFalse(d['audio'])
        self.assertEqual(d['frames'],14)
        rgb=self.pixels(edit)
        self.assertGreater(rgb[6][2],240)
        self.assertGreater(rgb[7][0],240)
        with self.assertRaisesRegex(ValueError,'Short or unreadable'):
            self.make('past-end',[dict(first,duration=2)])

    def test_pan(self):
        path=self.paths['red']
        self.paths={'red':path}
        with Image.open(path) as source,Image.open(self.root/'blue.png') as second:
            im=Image.new('RGB',(192,64))
            im.paste(source)
            im.paste(second,(96,0))
            im.save(path.with_name('pan.png'))
        self.paths['red']=self.root/'pan.png'
        movie,d=self.make('pan',[dict(self.red,crop=[0,0,.5,1],panTo=[.5,0])],fps=23.976)
        rgb=self.pixels(movie)
        self.assertEqual(d['frames'],24)
        self.assertGreater(rgb[0][0],240)
        self.assertGreater(rgb[-1][2],240)


if __name__=='__main__':
    unittest.main()
