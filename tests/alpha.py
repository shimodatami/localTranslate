"""Measure window opacity using actual desktop composition, not a region mask."""
from pathlib import Path
from math import hypot
import sys, time, ctypes
from PIL import ImageGrab, Image
import win32gui as win, win32process as wp, win32con as k

out = Path(__file__).resolve().parents[1]/'out'/'alpha-check'


def pair(hwnd, owner, name):
    out.mkdir(parents=True,exist_ok=True)
    box = win.GetWindowRect(hwnd)
    x,y,right,bottom = box
    width,height = right-x,bottom-y
    assert win.GetClientRect(hwnd)[2:] == (width,height)
    assert win.GetClassName(hwnd)=='Zed::Window' and win.GetWindowText(hwnd)=='localTranslate'
    frames=[]
    for style,shade in [(k.SS_WHITERECT,255),(k.SS_BLACKRECT,0)]:
        assert wp.GetWindowThreadProcessId(hwnd)[1]==owner and win.IsWindowVisible(hwnd)
        bg=win.CreateWindowEx(k.WS_EX_TOOLWINDOW|k.WS_EX_NOACTIVATE|k.WS_EX_TOPMOST,'STATIC','',k.WS_POPUP|style,x-3,y-3,width+6,height+6,0,0,0,None)
        try:
            win.SetWindowPos(bg,hwnd,x-3,y-3,width+6,height+6,k.SWP_NOACTIVATE|k.SWP_SHOWWINDOW)
            win.UpdateWindow(bg);win.PumpWaitingMessages()
            dc=win.GetDC(bg)
            try:
                win.FillRect(dc,win.GetClientRect(bg),win.GetStockObject(k.WHITE_BRUSH if shade else k.BLACK_BRUSH))
            finally:
                win.ReleaseDC(bg,dc)
            ctypes.windll.gdi32.GdiFlush();ctypes.windll.dwmapi.DwmFlush();time.sleep(.06)
            assert win.GetWindowRect(hwnd)==box and wp.GetWindowThreadProcessId(hwnd)[1]==owner
            for dx,dy in [(22,25),(width-22,25),(width//2,height-5),(26,height-25),(width-26,height-25)]:
                assert win.WindowFromPoint((x+dx,y+dy))==hwnd
            raw=ImageGrab.grab((x-2,y-2,right+2,bottom+2),all_screens=True).convert('RGB')
            assert all(raw.getpixel(p)==(shade,)*3 for p in [(0,0),(width+3,0),(0,height+3),(width+3,height+3)]),raw.getpixel((0,0))
            frames.append(raw.crop((2,2,width+2,height+2)))
        finally:
            win.DestroyWindow(bg)
    white,black=frames
    white.save(out/(name+'-white.png'));black.save(out/(name+'-black.png'))
    return white,black


def check(white,black):
    w,h=white.size
    r=16*w/400
    # A black/white background swap changes each channel by 255*(1-alpha).
    counts=[];errors=[]
    rgba=black.convert('RGBA')
    for x0,sx in [(0,1),(w-1,-1)]:
        for y0,sy in [(0,1),(h-1,-1)]:
            count=0;error=0
            for i in range(round(r)+1):
                for j in range(round(r)+1):
                    pos=(x0+sx*i,y0+sy*j)
                    b=black.getpixel(pos);a=white.getpixel(pos)
                    diff=[v-u for u,v in zip(b,a)]
                    assert max(diff)-min(diff)<=3,(pos,diff)
                    alpha=255-round(sum(diff)/3)
                    if 5<alpha<250:count+=1
                    ideal=min(1,max(0,r+.5-hypot(r-i-.5,r-j-.5)))
                    error=max(error,abs(alpha/255-ideal))
                    rgb=tuple(min(255,round(v*255/alpha)) if alpha else 0 for v in b)
                    rgba.putpixel(pos,(*rgb,alpha))
            counts.append(count);errors.append(round(error,3))
    print('partial-alpha pixels per corner',counts,'peak coverage error',errors)
    assert min(counts)>=int(.8*r) and max(errors)<.18,'outer edge lacks smooth alpha coverage'
    return rgba


if __name__=='__main__':
    ctypes.windll.user32.SetProcessDPIAware()
    h=win.FindWindow('Zed::Window','localTranslate')
    assert h and wp.GetWindowThreadProcessId(h)[1]==int(sys.argv[1])
    check(*pair(h,int(sys.argv[1]),sys.argv[2]))
