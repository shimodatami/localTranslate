import json,subprocess,os,pathlib,threading,queue
p=pathlib.Path('out/engine/TranslateHost.exe').resolve()
proc=subprocess.Popen([p,'--stdio'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8')
assert proc.stdout is not None and proc.stdin is not None
rx=queue.Queue()
threading.Thread(target=lambda:[rx.put(json.loads(x)) for x in proc.stdout],daemon=True).start()
def send(**data):proc.stdin.write(json.dumps(data)+'\n');proc.stdin.flush()
try:
    send(cmd='init',pid=os.getpid(),hwnd=0)
    message=rx.get(timeout=4);print(message);assert message['kind']=='ready' and message['registered']
    send(cmd='lookup',id=101,text='break the ice');msg=rx.get(timeout=65);print(msg);assert msg['id']==101 and msg['text']=='場を和ませる'
    msg=rx.get(timeout=10);assert msg['kind']=='dictionary' and '氷' in msg['trivia'] and not msg['generated']
    msg=rx.get(timeout=90);print(msg);assert msg['kind']=='notes' and msg['ipa'] and msg['origin'] and msg['example'] and msg['reference']
    send(cmd='lookup',id=102,text='猫');msg=rx.get(timeout=20);assert msg['id']==102 and msg['text']=='cat'
    send(cmd='quit');assert proc.wait(5)==0;print('PASS host IPC + shutdown')
finally:
    proc.stdin.close()
    if proc.poll()==None:proc.terminate()
