"""Timed speech data to editable shape keys. No audio, process or path access."""
import math


_SPEECH_KEYS = ('MouthClosed', 'MouthOpen', 'MouthWide', 'MouthRound',
                'MouthPucker', 'LipBite', 'TongueUp')
_SPEECH_REST = (0.,) * len(_SPEECH_KEYS)


def _speech_pose(**weights):
    return tuple(weights.get(key, 0.) for key in _SPEECH_KEYS)


# Rhubarb letters describe drawings. The rig has self-contained targets, so
# adding a second full-strength jaw opening would double the displacement.
_SPEECH_DRAWINGS = {
    'A': _speech_pose(MouthClosed=1.),
    'B': _speech_pose(MouthWide=.32, MouthOpen=.08),
    'C': _speech_pose(MouthOpen=.48, MouthWide=.47),
    'D': _speech_pose(MouthOpen=1.),
    'E': _speech_pose(MouthRound=.85, MouthOpen=.15),
    'F': _speech_pose(MouthPucker=1.),
    'G': _speech_pose(LipBite=1.),
    'H': _speech_pose(TongueUp=1.),
    'X': _SPEECH_REST,
}


def _speech_phones(value):
    """One IPA segment per cue, with offglides for compound vowels."""
    import unicodedata

    # Preserve vowel identity (including Vietnamese ơ and ư shorthand).
    # Tone, stress and length do not independently select a mouth target.
    phone = ''.join(c for c in unicodedata.normalize('NFC', value.strip())
                    if c not in 'ˈˌːˑ˥˦˧˨˩¹²³⁴⁵' and not unicodedata.combining(c))
    if phone in ('sil', 'pau', 'sp'):
        return [_SPEECH_REST]
    for key, phones in (
            ('A', ('p','b','ɓ','m','pʰ','kp','ŋm')),
            ('G', ('f','v','ɱ')),
            ('H', ('l','ɭ')),
            ('B', ('t','tʰ','d','ɗ','n','ɲ','ŋ','k','ɡ','g','ɣ','x','h','ʔ','ʈ',
                   'c','ɟ','s','z','ʂ','ʐ','ʃ','ʒ','tɕ','tʃ','dʒ','r','ɾ','ɹ','ʝ','ç'))):
        if phone in phones:
            return [_SPEECH_DRAWINGS[key]]
    vowels = {
        'aăɑɐ': _SPEECH_DRAWINGS['D'],
        'ɛæ': _SPEECH_DRAWINGS['C'],
        'iɪj': _speech_pose(MouthWide=.88, MouthOpen=.08),
        'e': _speech_pose(MouthWide=.66, MouthOpen=.25),
        'əɤơɜʌ': _speech_pose(MouthOpen=.42, MouthWide=.13),
        'ɯɨư': _speech_pose(MouthWide=.36, MouthOpen=.18),
        'oɔɒ': _SPEECH_DRAWINGS['E'],
        'uʊwy': _SPEECH_DRAWINGS['F'],
    }
    result = []
    for symbol in phone:
        for symbols, pose in vowels.items():
            if symbol in symbols:
                result.append(pose)
                break
        else:
            raise ValueError('Unsupported IPA segment '+value+'; use a timed viseme')
    if not result:
        raise ValueError('Empty IPA segment')
    return result


def _speech_cues(speech):
    if (not isinstance(speech, dict) or ('mouthCues' in speech) == ('cues' in speech)
            or set(speech)-{'mouthCues','cues','metadata','blend','offset','strength'}):
        raise ValueError('Use inline Rhubarb mouthCues or timed IPA/viseme cues')
    rhubarb = 'mouthCues' in speech
    cues = speech['mouthCues' if rhubarb else 'cues']
    if not isinstance(cues, list):
        raise ValueError('Expected a list of mouth cues')
    previous = 0.
    for i, cue in enumerate(cues):
        allowed = ('value',) if rhubarb else ('ipa','viseme')
        keys = set(cue) - {'start','end'} if isinstance(cue, dict) else set()
        if len(keys)!=1 or not keys.issubset(allowed):
            raise ValueError(f'Expected one speech target at cue {i}')
        kind = keys.pop()
        start, end, value = cue.get('start'), cue.get('end'), cue[kind]
        if (not all(type(t) in (int,float) and math.isfinite(t) for t in (start,end))
                or not previous <= start < end or not isinstance(value,str)):
            raise ValueError(f'Check non-overlapping seconds and label at speech cue {i}')
        previous = end
        if kind == 'ipa':
            poses = _speech_phones(value)
        elif kind == 'viseme' and value in _SPEECH_KEYS:
            poses = [_speech_pose(**{value:1.})]
        elif kind == 'viseme' and value == 'rest':
            poses = [_SPEECH_REST]
        elif kind == 'value' and value in _SPEECH_DRAWINGS:
            poses = [_SPEECH_DRAWINGS[value]]
        else:
            raise ValueError(f'Unknown {kind} at speech cue {i}')
        left = start
        for j, pose in enumerate(poses, 1):
            right = end if j == len(poses) else start+(end-start)*j/len(poses)
            yield left, right, pose
            left = right


def speech_expressions(speech, fps, frames):
    """Return seven sorted 1-based linear key tracks, plus neutral return at N+1.

    Times are absolute seconds before offset. Build continuous holds first,
    then sample only frame neighbors of transitions. Memory follows cue count.
    """
    from bisect import bisect_right

    if not isinstance(speech, dict):
        raise ValueError('Expected speech data')
    blend = speech.get('blend', .06)
    strength = speech.get('strength', 1.)
    offset = speech.get('offset', 0.)
    if (type(frames) is not int or frames < 1
            or not all(type(t) in (int,float) and math.isfinite(t) for t in (fps,offset,blend,strength))
            or fps<=0 or blend<0 or not 0<=strength<=1):
        raise ValueError('Check speech rate, duration, blend, offset and strength')

    spans = []
    duration = frames/fps
    cursor = 0.
    for left, right, pose in _speech_cues(speech):
        start, end = max(0.,left+offset), min(duration,right+offset)
        if start>=end:
            continue
        if start>cursor:
            spans.append((cursor,start,_SPEECH_REST))
        spans.append((start,end,pose))
        cursor = end
    if not spans and (speech.get('cues') or speech.get('mouthCues')):
        raise ValueError('Speech cues are outside the shot')
    if cursor<duration:
        spans.append((cursor,duration,_SPEECH_REST))

    knots = []
    samples = {0, frames-1, frames}
    contacts = {}
    for start, end, pose in spans:
        # Adjacent holds crossfade, bounded by each segment's midpoint.
        # Start consonant contact at onset. Pin short closures to a visible
        # frame even if the entire event falls between two frame starts.
        ramp = min(blend/2,(end-start)/2)
        contact = pose[0] or pose[5]
        onset = start if start==0 or contact else start+ramp
        release = max(onset,end-ramp)
        for when in (onset,release):
            # E.g. a 0.1 s offset + 0.2 s onset is frame index 3 at 10 Hz.
            t = when*fps
            if abs(t-round(t)) <= 2*math.ulp(t):
                t = round(t)
            knots.append((t,pose))
            n = math.floor(t)
            samples.update((n-1,n,n+1))
        if contact or (pose != _SPEECH_REST and (end-start)*fps < 1):
            n = min(frames-1, math.floor((start+end)*.5*fps+.5))
            # At low frame rates two targets can compete for one frame.
            priority = (pose[0],pose[5],end-start)
            if n not in contacts or priority>contacts[n][0]:
                contacts[n] = priority,pose
            samples.update((n-1,n,n+1))

    times = [t for t,_ in knots]
    tracks = {key:[] for key in _SPEECH_KEYS}
    for n in sorted(samples):
        if not 0<=n<=frames:
            continue
        if n==frames:
            active = _SPEECH_REST
        elif n in contacts:
            active = contacts[n][1]
        else:
            i = bisect_right(times,n)-1
            t, active = knots[i]
            if i+1<len(knots):
                stop, following = knots[i+1]
                ratio = (n-t)/(stop-t)
                active = tuple(x+(y-x)*ratio for x,y in zip(active, following))
        for key, value in zip(_SPEECH_KEYS, active):
            track = tracks[key]
            weight = round(value*strength, 8)
            if len(track)>=2 and track[-2][1]==track[-1][1]==weight:
                track.pop()
            track.append([n+1,weight])
    return tracks
