"""Run with pywin32 + Pillow on a Windows interactive desktop. Only sends input to owned windows."""
import os,sys,time,subprocess,pathlib,ctypes as c,tkinter as tk,json,tempfile
import win32gui as w,win32process as wp,win32api as a,win32con as k
from PIL import Image
from corners import check_frame
from alpha import pair,check
root=pathlib.Path(__file__).resolve().parents[1]
exe=root/'out'/'localTranslate.exe'
user=c.windll.user32
user.SetProcessDPIAware()
profile=pathlib.Path(tempfile.mkdtemp(dir=os.environ['TMPDIR']))
prefs=profile/'settings.json'
env=dict(os.environ,LOCALTRANSLATE_PROFILE=str(profile))
def wait(test,seconds=4):
    start=time.monotonic()
    while time.monotonic()-start<seconds:
        win.update(); v=test()
        if v:return v
        time.sleep(.012)
    raise AssertionError(test.__name__+' timeout, foreground pid '+str(pid(w.GetForegroundWindow())))
def pid(h):return wp.GetWindowThreadProcessId(h)[1] if h else 0
def ours():
    found=[]
    w.EnumWindows(lambda h,_: found.append(h) if pid(h)==app.pid and w.GetWindowText(h)=='localTranslate' and w.IsWindowVisible(h) else None,None)
    return found[0] if found else 0
def keys(owner,*combo):
    assert pid(w.GetForegroundWindow())==owner and not any(a.GetAsyncKeyState(v)&32768 for v in (16,17,18,91,92))
    for key in combo:a.keybd_event(key,0,0,0)
    for key in reversed(combo):a.keybd_event(key,0,2,0)
def press(h,x,y):
    assert ours()==h
    at=(y<<16)|x
    for m,b in [(512,0),(513,1),(514,0)]:w.PostMessage(h,m,b,at);time.sleep(.045)
    time.sleep(.15)
def shot(h,name):
    x,y,r,b=w.GetWindowRect(h); width,height=r-x,b-y
    assert w.GetClientRect(h)[2:]==(width,height), "transparent frame outside GPUI surface"
    g=c.windll.gdi32
    reg=g.CreateRectRgn(0,0,0,0)
    assert user.GetWindowRgn(h,reg)==3,'no rounded region'
    assert not g.PtInRegion(reg,1,1) and g.PtInRegion(reg,width//2,1)
    assert all(w.GetAncestor(w.WindowFromPoint((x+dx,y+dy)),2)==h for dx,dy in [(25,25),(width-25,25),(width//2,height-10)])
    g.DeleteObject(reg)
    im=check(*pair(h,app.pid,pathlib.Path(name).stem))
    im.save(root/'out'/name);print('CAPTURE',name,im.size)
    assert len(im.getcolors(100000) or [])>40
    check_frame(im)
if sys.argv[1:2]==['--frame-only']:
    if len(sys.argv)>2:exe=pathlib.Path(sys.argv[2]).resolve()
    assert not w.FindWindow('Zed::Window','localTranslate'), 'Quit the resident widget first'
    info=subprocess.STARTUPINFO();info.dwFlags=subprocess.STARTF_USESHOWWINDOW;info.wShowWindow=k.SW_SHOWNOACTIVATE
    trivia='--trivia' in sys.argv
    if trivia:prefs.write_text(json.dumps(dict(Mods=2,Vk=74,Notes=True,Helper='gemma3:12b')))
    app=subprocess.Popen([exe],cwd=os.environ['WINDIR'],startupinfo=info,env=env)
    try:
        for _ in range(100):
            h=ours()
            if h:break
            time.sleep(.05)
        assert h and w.GetClassName(h)=='Zed::Window'
        time.sleep(.65);shot(h,'frame-idle.png')
        press(h,129,76)
        for ch in ('cypress' if trivia else 'clue'):w.PostMessage(h,k.WM_CHAR,ord(ch),1);time.sleep(.02)
        w.PostMessage(h,k.WM_KEYDOWN,k.VK_RETURN,1);w.PostMessage(h,k.WM_KEYUP,k.VK_RETURN,1)
        for _ in range(150):
            if w.GetClientRect(h)[3]>400:break
            time.sleep(.2)
        assert w.GetClientRect(h)[3]>400,w.GetClientRect(h)
        time.sleep(.25);shot(h,'trivia-cypress.png' if trivia else 'frame-result.png')
        if trivia:
            original=w.GetClientRect(h)
            press(h,158,256);shot(h,'trivia-source.png')
            assert w.GetClientRect(h)[3]>original[3]
            press(h,158,256);assert w.GetClientRect(h)==original
        press(h,335,26);height=w.GetClientRect(h)[3];assert 225<=height<=240,height;shot(h,'frame-settings.png')
        press(h,262,150);time.sleep(.3);assert w.GetClientRect(h)[3]>=height+136
        shot(h,'frame-models.png')
        press(h,262,150);assert w.GetClientRect(h)[3]==height
        press(h,360,109);assert not json.loads(prefs.read_text())['Notes']
        press(h,262,150);time.sleep(.3);press(h,135,225)
        assert json.loads(prefs.read_text())['Helper']=='gemma3:12b'
        press(h,262,150);time.sleep(.3);press(h,135,193)
        assert json.loads(prefs.read_text())['Helper']=='gemma3:4b'
        press(h,360,109);assert json.loads(prefs.read_text())['Notes']
        press(h,357,height-24);assert app.wait(4)==0
        print('PASS native frames, resize and controls')
    finally:
        if app.poll() is None:app.terminate();app.wait(5)
    sys.exit(0)
win=tk.Tk();win.title('localTranslate · QA selection');win.geometry('400x85+180+220');ed=tk.Entry(win);ed.pack(fill='x');win.update()
app=subprocess.Popen([exe],cwd=os.environ['WINDIR'],stderr=subprocess.PIPE,env=env)
try:
    h=wait(ours,8);print('PASS launched',app.pid,h);time.sleep(1)
    print('GPUI class',w.GetClassName(h),w.GetWindowRect(h));shot(h,'idle.png')
    from ctypes.wintypes import MSG
    msg=MSG(); own=w.GetAncestor(ed.winfo_id(),2)
    assert user.RegisterHotKey(0,313,0,133)
    try:
        assert not any(a.GetAsyncKeyState(x)&32768 for x in (16,17,18,91,92))
        a.keybd_event(133,0,0,0);a.keybd_event(133,0,2,0);time.sleep(.06)
        assert user.PeekMessageW(c.byref(msg),0,786,786,1)
        print('QA SetForegroundWindow',user.SetForegroundWindow(own));ed.focus_force();win.update()
    finally:user.UnregisterHotKey(0,313)
    wait(lambda:pid(w.GetForegroundWindow())==os.getpid())
    ed.insert(0,'pre break the ice post');ed.selection_range(4,17);win.update();t=time.monotonic();keys(os.getpid(),17,74)
    wait(lambda:w.GetForegroundWindow()==h);print('PASS Ctrl+J foreground ms',round((time.monotonic()-t)*1000));assert w.GetWindowLong(h,-20)&8
    time.sleep(1.35);shot(h,'widget.png');assert w.GetWindowRect(h)[3]-w.GetWindowRect(h)[1]>218
    colors={s:sum(n for n,c in (Image.open(root/'out'/'widget.png').getcolors(150000) or []) if c==(*bytes.fromhex(s),255)) for s in ['fbbbad','ee8695','4a7a96','333f58','292831']}
    print(colors);assert all(colors.values())
    for key in (160,161):
        keys(app.pid,key);time.sleep(.06)
        assert w.GetForegroundWindow()==h and not any(a.GetAsyncKeyState(v)&32768 for v in (16,17,18,91,92))
    print('PASS both shift keys, no Win or other modifier left down')
    keys(app.pid,27);wait(lambda:not w.IsWindowVisible(h) and pid(w.GetForegroundWindow())==os.getpid());print('PASS Esc restores original')
    ed.delete(0,'end');ed.insert(0,'今日は猫です');ed.selection_range(3,4);win.update();keys(os.getpid(),17,74);wait(lambda:w.GetForegroundWindow()==h and w.IsWindowVisible(h));time.sleep(1.1);shot(h,'reverse.png');print('PASS hidden -> foreground')
    press(h,335,26);shot(h,'settings.png')
    assert 160<w.GetWindowRect(h)[3]-w.GetWindowRect(h)[1]<235
    if os.environ.get('LT_CHECK_PREFS')=='1':
        assert not prefs.exists()
        def bind(key,expected):
            press(h,291,68);keys(app.pid,17,key);time.sleep(.25)
            assert prefs.exists() and json.loads(prefs.read_text())=={'Mods':2,'Vk':expected,'Notes':True,'Helper':'gemma3:4b'}
            assert not user.RegisterHotKey(0,317,2,expected)
        bind(75,75)
        assert user.RegisterHotKey(0,318,2,74);user.UnregisterHotKey(0,318)
        bind(74,74);print('PASS remap to Ctrl+K, release J, restore J')
        press(h,360,109); time.sleep(.15);assert not json.loads(prefs.read_text())['Notes']
        press(h,360,109); time.sleep(.15);assert json.loads(prefs.read_text())['Notes']
        print('PASS notes toggle')
        press(h,335,26);time.sleep(.65);press(h,332,122);shot(h,'speech.png');time.sleep(1.2)
        # Direct messages to our own entry; never type into a different foreground app.
        press(h,129,76)
        for vk in (36,46,46):
            w.PostMessage(h,256,vk,1);w.PostMessage(h,257,vk,1);time.sleep(.03)
        for ch in 'apple':w.PostMessage(h,258,ord(ch),1);time.sleep(.03)
        w.PostMessage(h,256,13,1);w.PostMessage(h,257,13,1)
        time.sleep(1.1);shot(h,'manual.png');press(h,335,26)
    press(h,357,w.GetClientRect(h)[3]-24);assert app.wait(4)==0;print('PASS GPUI native quit')
finally:
    if app.poll() is None:app.terminate();app.wait(5)
    assert app.stderr is not None
    print('exit',app.returncode,app.stderr.read()[-900:].decode('utf8','replace'));win.destroy()
