"""Run with the resident widget closed. Use an isolated settings location."""
import json, os, pathlib, subprocess, queue, threading, sys, tempfile, re
root = pathlib.Path(__file__).resolve().parents[1]
exe = (root / (sys.argv[1] if len(sys.argv)>1 else 'out') / 'engine/TranslateHost.exe').resolve()
profile = pathlib.Path(tempfile.mkdtemp(dir=os.environ['TMPDIR']))
pref = profile/'localTranslate/settings.json'
pref.parent.mkdir()
pref.write_text('{"Mods":5,"Vk":121,"Notes":true}')

def start():
    p=subprocess.Popen([exe,'--stdio'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8',env=dict(os.environ,LOCALTRANSLATE_PROFILE=str(pref.parent)))
    reader,writer=p.stdout,p.stdin
    assert reader is not None and writer is not None
    q=queue.Queue()
    threading.Thread(target=lambda:[q.put(json.loads(x)) for x in reader],daemon=True).start()
    def request(cmd, **args):
        writer.write(json.dumps(dict(cmd=cmd,**args))+'\n');writer.flush()
        return q.get(timeout=12)
    return p,request,q

def end():
    assert p.stdin is not None
    p.stdin.write('{"cmd":"quit"}\n');p.stdin.flush();assert p.wait(5)==0

p,send,q=start()
try:
    ready=send('init',pid=os.getpid(),hwnd=0)
    print(ready); assert ready.get('helper')=='gemma3:4b' and ready['notes'] and ready['label']=='Alt + Shift + F10'
    choices=send('models')['models'];print(choices)
    assert 'gemma3:4b' in choices and 'bge-m3:latest' not in choices and all('plamo' not in s.lower() for s in choices)
    assert send('helper',name='not-installed:cloud')['error'] and 'Helper' not in json.loads(pref.read_text())
    alternative=next(x for x in choices if x.startswith('qwen') and '64k' not in x)
    assert send('helper',name=alternative)['helper']==alternative
    assert json.loads(pref.read_text())['Helper']==alternative
finally:end()
p,send,q=start()
try:
    assert send('init',pid=os.getpid(),hwnd=0)['helper']==alternative
    for i, (term,detail) in enumerate([('Clue!', 'テセウス'), ('salary','証拠'),('serendipity','1754'),('break the ice','氷'),('alphabet',''),('unlisted zzxy phrase','')]):
        if i==1:assert send('helper',name='gemma3:4b')['helper']=='gemma3:4b'
        first=send('lookup',id=i,text=term);assert first['kind']=='result' and first['id']==i
        msg=q.get(timeout=110)
        if msg['kind']=='dictionary':
            assert msg['id']==i and detail in msg['trivia'];msg=q.get(timeout=110)
        print(term,msg,flush=True)
        assert msg['kind']=='notes' and msg['id']==i and msg['example'] and msg['usage'] and not msg['error']
        assert msg['helper']==(alternative if i==0 else 'gemma3:4b')
        if msg['tip']:assert re.search('[ぁ-ん]',msg['tip']),msg['tip']
        if detail:assert detail in msg['trivia'] and not msg['generated'] and msg['reference']
        if term=='alphabet':assert msg['generated'] and msg['trivia'] and 'elementary stages' in msg['evidence'] and 'pictograms' in msg['reference']
        if not msg['reference'] and not msg['evidence']:assert not msg['trivia']
    print('PASS persisted model selection, source-backed trivia, English examples and no-source handling')
finally:end()
