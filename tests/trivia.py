"""Probe the installed host with synthetic words and an isolated profile."""
import json, os, re, subprocess, sys, tempfile, time, queue, threading, zipfile
from pathlib import Path
bundle=Path(sys.argv[1]).resolve()
model=sys.argv[2] if len(sys.argv)>2 else 'gemma3:12b'
profile=Path(tempfile.mkdtemp(dir=os.environ['TMPDIR']))
(profile/'settings.json').write_text(json.dumps(dict(Mods=5,Vk=121,Notes=True,Helper=model)))
edited={'window':'時間帯','nice':'繊細','spill the beans':'let the cat out of the bag',
        'break the ice':'砕氷船','trivia':'small beer','goodbye':'so long','daisy':'boots','muscle':'mussel'}
terms=sys.argv[3:] or ['cypress','coffee','moon','garden','flower','alphabet','salary',*edited,'zzxy qqq unlisted']
with subprocess.Popen([bundle/'engine/TranslateHost.exe','--stdio'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,encoding='utf8',env=dict(os.environ,LOCALTRANSLATE_PROFILE=str(profile))) as proc:
    reader,writer=proc.stdout,proc.stdin
    assert reader and writer
    q=queue.Queue()
    threading.Thread(target=lambda:[q.put(json.loads(s)) for s in reader],daemon=True).start()
    results={}
    try:
        for i,word in enumerate(terms):
            start=time.monotonic()
            print(json.dumps(dict(cmd='lookup',id=i,text=word)),file=writer,flush=True)
            first=q.get(timeout=110);assert first['kind']=='result' and first['id']==i
            elapsed=round((time.monotonic()-start)*1000)
            msg=q.get(timeout=110)
            if msg['kind']=='dictionary':
                assert msg['id']==i
                msg=q.get(timeout=110)
            assert msg['kind']=='notes' and msg['id']==i and msg['helper']==model
            results[word]=msg
            print(word,elapsed,round((time.monotonic()-start)*1000),msg.get('triviaSource'),msg['trivia'] or '(empty)',msg['error'],flush=True)
    finally:
        print('{"cmd":"quit"}',file=writer,flush=True);assert proc.wait(6)==0
path=Path('out/trivia-build')/(bundle.name+'-'+model.replace(':','-')+'.json')
path.parent.mkdir(exist_ok=True);path.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
for word,m in results.items():
    if word in edited:
        assert m['triviaSource']=='edited' and edited[word] in m['trivia'] and edited[word] not in m['origin'],word
    assert not m['error'] and m['example'] and m['usage'],word
    if word=='cypress':
        assert 'cypress' in m['example'].lower() and 'cyprus' not in m['example'].lower(),m['example']
        assert 'キプロス' not in m['usage'] and 'イトスギ' in m['tip'] and 'Cyprus' in m['tip'],m
        assert '舟' not in m['trivia'] and re.search('葉|常緑|木材|針葉|球果',m['trivia']),m
    if word in ('cypress','coffee','moon','garden','flower','alphabet'):
        assert m['trivia'] and m['trivia']!=m['origin'] and m['triviaSource']=='ai',word
        assert not re.search('語源|由来|派生|起源|同根|ラテン語|古英語|原義|語根|から来た',m['trivia']),word
        assert m['evidence'] and m['evidence'] not in m['reference'],word
        with zipfile.ZipFile('src/wordnet.zip') as z:
            row=next(s for s in z.read(word[:2]).decode().splitlines() if s.startswith(word+'\t'))
            assert all(s in row.split('\t')[1:] for s in m['evidence'].splitlines()),word
    if word=='salary':assert '証拠' in m['trivia'] and not m['generated']
    if word=='alphabet':assert 'pictograms' in m['reference'] and 'elementary stages' in m['evidence']
    if not m['reference'] and not m.get('evidence'):assert not m['trivia']
print('PASS',model,len(results))
