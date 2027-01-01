"""Run on an installed Windows build. All test outputs are new private jobs."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(exe, pin):
    assert digest(exe) == pin

    def cli(*args, fail=False):
        result = subprocess.run([exe, 'art', *args], capture_output=True)
        assert bool(result.returncode) == fail, (args, result.stdout[:200])
        return json.loads(result.stdout)

    def rpc(name, **args):
        messages = [
            dict(id=1, method='initialize', params=dict(protocolVersion='2025-06-18', capabilities={},
                                                       clientInfo=dict(name='Studio', version='1'))),
            dict(method='notifications/initialized', params={}),
            dict(id=2, method='tools/call', params=dict(name='zenny_art_'+name, arguments=args))]
        payload = ''.join(json.dumps(dict(m, jsonrpc='2.0'))+'\n' for m in messages)
        reply = subprocess.check_output([exe,'mcp'],input=payload.encode())
        result = json.loads(reply.splitlines()[-1])['result']
        assert not result['isError'], result
        receipt = json.loads(result['content'][0]['text'])
        if name=='inspect':
            image=result['content'][1]
            assert image['mimeType']=='image/png'
            assert hashlib.sha256(base64.b64decode(image['data'])).hexdigest()==receipt['png']
        return receipt

    cli('study','../wet',fail=True)
    cli('study','flight_mix',fail=True)
    for study in ('wet','physical_paint','signal'):
        planned = rpc('study', study=study, parent='') if study!='physical_paint' else cli('study',study)
        job = planned['job']
        print(study, job, flush=True)
        assert planned['status']=='PLANNED' and planned['intentSha256']
        assert cli('run',job)['status']=='EXPORTED'
        original = cli('export',job)
        if study == 'signal':
            edits = Path(__file__).resolve().parent/'studies/flight_edits.json'
            cli('soundtrack',job,edits,'0'*64,fail=True)
            cli('layers',job,'0','0.5',fail=True)
            first = rpc('soundtrack',job=job,edits='')
            second = cli('soundtrack',job,edits,digest(edits))
            assert len(first['tracks'])==len(second['tracks'])==2
            assert len(second['tracks'][0]['envelope'])==3
        else:
            cli('layers',job,'-1','0.5',fail=True)
            cli('layers',job,'0','NaN',fail=True)
            cli('soundtrack',job,fail=True)
            first = rpc('layers',job=job,layer='0',opacity='0.5')
            cli('layers',job,'0','0.8',first['summary'],'0'*64,fail=True)
            second = rpc('revise',job=job,layer='0',opacity='0.8',
                         source=first['summary'],sha256=first['sha256'])
            assert first['layers'][0]['opacity']==0.5 and second['layers'][0]['opacity']==0.8
            assert first['sources']==[original['ora']] and second['sources']==[first['sha256']]
            assert second['baseSha256']==first['sha256']
            assert rpc('inspect',revision=second['revision'])['png']==second['png']
            if study=='physical_paint':
                pins={}
                for key,revision in [('A',first),('B',second)]:
                    png=Path(revision['summary']).with_name('final.png')
                    pins[key]=dict(path=str(png),sha256=digest(png))
                recipe=png.with_name('compare-test.json')
                recipe.write_text(json.dumps(dict(operation='compare',inputs=pins)),encoding='utf8')
                board=cli('produce',recipe,digest(recipe))
                assert rpc('inspect',revision=board['revision'])['png']==board['sha256']
                note=png.with_name('negative-test.json')
                note.write_text(json.dumps(dict(project='QA',observation='Wrong revision kind',
                    revision=board['revision'])),encoding='utf8')
                cli('note',job,note,digest(note),fail=True)
                if original['png'] not in (first['png'],second['png']):
                    note.write_text(json.dumps(dict(project='QA',observation='Missing original',
                        comparison=board['revision'])),encoding='utf8')
                    cli('note',job,note,digest(note),fail=True)
        assert first['summary'] != second['summary']
        for output in (first,second):
            path = Path(output['summary'])
            assert output['status']=='VERIFIED' and digest(path)==output['sha256']
            assert json.loads((path.parent/'handoff.json').read_bytes()) == output
        assert cli('export',job)['png']==original['png']
        print('verified',study,second['summary'],flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]),sys.argv[2])
