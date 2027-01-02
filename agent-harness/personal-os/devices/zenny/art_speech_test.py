"""Speech timing tests run with stock Python, independently of Blender."""
import copy
import unittest

from art_speech import speech_expressions


def at(track, frame):
    for (left, a),(right, b) in zip(track, track[1:]):
        if left <= frame <= right:
            return a+(b-a)*(frame-left)/(right-left)
    raise AssertionError('Uncovered frame')


class SpeechTests(unittest.TestCase):
    def check_tracks(self, result, frames):
        self.assertEqual(set(result), {'MouthClosed','MouthOpen','MouthWide','MouthRound',
                                       'MouthPucker','LipBite','TongueUp'})
        for track in result.values():
            self.assertEqual(track[0][0],1)
            self.assertEqual(track[-1],[frames+1,0.])
            self.assertTrue(all(type(n) is int and 0<=value<=1 for n,value in track))
            self.assertTrue(all(a[0]<b[0] for a,b in zip(track,track[1:])))
        for n in range(1,frames+2):
            self.assertLessEqual(sum(at(row,n) for row in result.values()),1.0000001)

    def test_rhubarb_inline_with_metadata(self):
        speech = dict(metadata=dict(soundFile='ignored.wav',duration=1.8),
                      mouthCues=[dict(start=i/5,end=(i+1)/5,value=label)
                                 for i,label in enumerate('ABCDEFGHX')])
        original = copy.deepcopy(speech)
        result = speech_expressions(speech,30,54)
        self.assertEqual(speech,original)
        self.check_tracks(result,54)
        for i,key in enumerate(['MouthClosed','MouthWide','MouthOpen','MouthOpen',
                                'MouthRound','MouthPucker','LipBite','TongueUp']):
            self.assertGreater(at(result[key],4+i*6),.3)
        self.assertFalse(any(at(track,52) for track in result.values()))

    def test_offglide_and_hard_onset(self):
        data = dict(cues=[dict(start=.2,end=.6,ipa='ˈɯə˧˩'),
                          dict(start=.6,end=.8,ipa='p̚')],offset=.1,blend=0)
        result = speech_expressions(data,10,10)
        self.check_tracks(result,10)
        self.assertEqual(at(result['MouthWide'],3),0)
        self.assertAlmostEqual(at(result['MouthWide'],4),.36)
        self.assertAlmostEqual(at(result['MouthOpen'],6),.42)
        self.assertEqual(at(result['MouthClosed'],8),1)
        self.assertEqual(at(result['MouthClosed'],10),0)

    def test_short_contact_takes_precedence(self):
        for consonant in ['m','ɓ','b','p','ŋ͡m','k͡p']:
            data = dict(cues=[dict(start=.004,end=.011,ipa=consonant),
                              dict(start=.011,end=.016,ipa='i')])
            result = speech_expressions(data,24000/1001,18)
            self.check_tracks(result,18)
            self.assertEqual(at(result['MouthClosed'],1),1)
            self.assertEqual(at(result['MouthWide'],1),0)

    def test_fractional_time_without_cumulative_drift(self):
        rate = 30000/1001
        data = dict(cues=[dict(start=500.12,end=500.13,ipa='v')])
        result = speech_expressions(data,rate,10000000)
        self.assertEqual(at(result['LipBite'],1+round(500.125*rate)),1)
        self.assertLess(len(result['LipBite']),10)

    def test_coarticulation_and_rest(self):
        data = dict(cues=[dict(start=0,end=.2,ipa='aː'),dict(start=.2,end=.4,ipa='u'),
                          dict(start=.65,end=.9,viseme='TongueUp'),
                          dict(start=.9,end=1,viseme='rest')],blend=.1,strength=.8)
        result = speech_expressions(data,60,60)
        self.check_tracks(result,60)
        self.assertAlmostEqual(at(result['MouthOpen'],13),.4)
        self.assertAlmostEqual(at(result['MouthPucker'],13),.4)
        self.assertEqual(at(result['TongueUp'],45),.8)
        self.assertTrue(all(at(track,31)==0 for track in result.values()))

    def test_trim_and_neutral(self):
        result = speech_expressions(dict(cues=[dict(start=.1,end=1.,ipa='l')],offset=-.2),25,1)
        self.assertEqual(result['TongueUp'],[[1,1.],[2,0.]])
        empty = speech_expressions(dict(mouthCues=[]),25,2)
        self.check_tracks(empty,2)
        self.assertTrue(all(at(row,1)==0 for row in empty.values()))

    def test_invalid_data(self):
        cue = dict(start=0,end=.1,ipa='m')
        for obj in [None,{}, dict(cues='voice.json'),dict(mouthCues=[],cues=[]),
                    dict(cues=[],path='voice.wav'),dict(cues=[],blend=-1),
                    dict(cues=[],strength=True),dict(cues=[],offset=float('nan')),
                    dict(cues=[cue,cue]),dict(cues=[cue],offset=4),
                    dict(mouthCues=[dict(start=0,end=.1,value='J')]),
                    *[dict(cues=[dict(cue,**update)]) for update in
                      [dict(end=0),dict(end=float('inf')),dict(start=-1),
                       dict(ipa='unknown'),dict(ipa=''),dict(viseme='LipBite')]]]:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                speech_expressions(obj,24,24)
        for fps,frames in [(0,4),(True,4),(30,0),(30,1.5)]:
            with self.assertRaises(ValueError):
                speech_expressions(dict(cues=[]),fps,frames)


if __name__ == '__main__':
    unittest.main()
