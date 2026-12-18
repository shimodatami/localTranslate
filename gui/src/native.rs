use raw_window_handle::{HasWindowHandle, RawWindowHandle};
use std::ptr::null_mut;
use windows_sys::Win32::{
    Foundation::*,
    Graphics::Gdi::*,
    System::Threading::*,
    UI::{HiDpi::GetDpiForWindow, WindowsAndMessaging::*},
};

pub const CORNER_RADIUS: f32 = 16.;

pub fn handle(w: &gpui::Window) -> isize {
    let RawWindowHandle::Win32(h) = HasWindowHandle::window_handle(w).unwrap().as_raw() else {
        unreachable!()
    };
    h.hwnd.get()
}
pub fn first() -> bool {
    unsafe {
        let name: Vec<u16> = "Local\\shimodatami.localTranslate.GPUI\0"
            .encode_utf16()
            .collect();
        let m = CreateMutexW(null_mut(), 0, name.as_ptr());
        if !m.is_null() && GetLastError() == ERROR_ALREADY_EXISTS {
            let name: Vec<u16> = "localTranslate\0".encode_utf16().collect();
            let h = FindWindowW(std::ptr::null(), name.as_ptr());
            if !h.is_null() {
                ShowWindow(h, SW_SHOW);
                SetForegroundWindow(h);
            }
            return false;
        }
        true
    }
}
pub fn hide(h: isize, source: isize) {
    unsafe {
        if GetForegroundWindow() == h as HWND && IsWindowVisible(source as HWND) != 0 {
            SetForegroundWindow(source as HWND);
        }
        ShowWindow(h as HWND, SW_HIDE);
    }
}
pub fn layout(h: isize, height: f32, open: bool) {
    unsafe {
        let h = h as HWND;
        // A zero-style top level receives WS_CAPTION implicitly. Remove its invisible 8px hit strip.
        let style = GetWindowLongW(h, GWL_STYLE) as u32;
        if style & WS_CAPTION != 0 {
            SetWindowLongW(h, GWL_STYLE, ((style & !WS_CAPTION) | WS_POPUP) as i32);
            SetWindowPos(
                h,
                HWND_TOPMOST,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED,
            );
        }
        let scale = GetDpiForWindow(h) as f32 / 96.;
        let (w, t) = (
            (400. * scale).round() as i32,
            (height * scale).ceil() as i32,
        );
        let mut rect = RECT::default();
        GetWindowRect(h, &mut rect);
        let mut p = POINT {
            x: rect.left,
            y: rect.top,
        };
        if open {
            GetCursorPos(&mut p);
        }
        let mon = MonitorFromPoint(p, MONITOR_DEFAULTTONEAREST);
        let mut info = MONITORINFO {
            cbSize: size_of::<MONITORINFO>() as _,
            ..Default::default()
        };
        if GetMonitorInfoW(mon, &mut info) == 0 {
            return;
        }
        let area = info.rcWork;
        if open {
            p.x += 18;
            p.y += if p.y + t + 28 > area.bottom {
                -t - 18
            } else {
                20
            };
        }
        let x =
            p.x.clamp(area.left + 6, (area.right - w - 6).max(area.left + 6));
        let y =
            p.y.clamp(area.top + 6, (area.bottom - t - 6).max(area.top + 6));
        if !open
            && (
                rect.left,
                rect.top,
                rect.right - rect.left,
                rect.bottom - rect.top,
            ) == (x, y, w, t)
            && GetWindowRgnBox(h, &mut rect) > 1
        {
            return;
        }
        SetWindowPos(
            h,
            HWND_TOPMOST,
            x,
            y,
            w,
            t,
            if open { SWP_SHOWWINDOW } else { SWP_NOACTIVATE },
        );
        // This binary region excludes the corner tips from input, not the visible curve.
        // Keep its cut well outside the translucent pixels painted by GPUI.
        let d = (2. * (CORNER_RADIUS / 2.) * scale).round() as i32;
        let region = CreateRoundRectRgn(0, 0, w + 1, t + 1, d, d);
        if !region.is_null() && SetWindowRgn(h, region, 1) == 0 {
            DeleteObject(region);
        }
        if open {
            SetForegroundWindow(h);
        }
    }
}
