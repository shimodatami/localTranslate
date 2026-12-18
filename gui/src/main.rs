#![windows_subsystem = "windows"]
#![allow(non_snake_case)]
mod keys;
mod native;
mod panel;
use gpui::{prelude::*, *};
use gpui_component::{
    Root, Theme, ThemeMode,
    input::{Input, InputEvent, InputState},
};
use serde_json::{Value, json};
use std::{
    io::{BufRead, BufReader, Write},
    os::windows::process::CommandExt,
    process::{ChildStdin, Command, Stdio},
};

struct Widget {
    h: isize,
    prev: isize,
    input: Entity<InputState>,
    focus: FocusHandle,
    pipe: Option<ChildStdin>,
    id: u64,
    config: bool,
    record: bool,
    notes: bool,
    helper: String,
    models: Vec<String>,
    picking: bool,
    key: String,
    status: String,
    warning: String,
    answer: Value,
    copy: bool,
    playing: bool,
    raw: bool,
    show_evidence: bool,
}
impl Widget {
    fn new(w: &mut Window, cx: &mut Context<Self>) -> Self {
        let input = cx.new(|cx| InputState::new(w, cx).placeholder("単語やフレーズを入力"));
        let h = native::handle(w);
        let mut s = Self {
            h,
            prev: 0,
            input,
            focus: cx.focus_handle(),
            pipe: None,
            id: 0,
            config: false,
            record: false,
            notes: true,
            helper: String::new(),
            models: Vec::new(),
            picking: false,
            key: "Ctrl + J".into(),
            status: String::new(),
            warning: String::new(),
            answer: Value::Null,
            copy: false,
            playing: false,
            raw: false,
            show_evidence: false,
        };
        cx.subscribe_in(&s.input, w, |this, _, ev: &InputEvent, w, cx| match ev {
            InputEvent::PressEnter { .. } => this.lookup(w, cx),
            InputEvent::Change => {
                this.reset();
                cx.notify()
            }
            _ => {}
        })
        .detach();
        let weak = cx.weak_entity();
        w.on_window_should_close(cx, move |w, cx| {
            let _ = weak.update(cx, |this, cx| this.dismiss(w, cx));
            false
        });
        let file = std::env::current_exe()
            .unwrap()
            .parent()
            .unwrap()
            .join("engine/TranslateHost.exe");
        if let Ok(mut child) = Command::new(file)
            .arg("--stdio")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .creation_flags(0x08000000)
            .spawn()
        {
            s.pipe = child.stdin.take();
            let out = child.stdout.take().unwrap();
            let (tx, rx) = async_channel::bounded(32);
            std::thread::spawn(move || {
                for line in BufReader::new(out).lines().map_while(Result::ok) {
                    if let Ok(data) = serde_json::from_str::<Value>(&line) {
                        if tx.send_blocking(data).is_err() {
                            break;
                        }
                    }
                }
                let _ = child.wait();
            });
            cx.spawn_in(w, async move |weak, cx| {
                while let Ok(data) = rx.recv().await {
                    if weak
                        .update_in(cx, |this, w, cx| this.receive(data, w, cx))
                        .is_err()
                    {
                        return;
                    }
                }
                let _ = weak.update_in(cx, |this, w, cx| {
                    this.pipe = None;
                    this.status = "翻訳エンジンが停止しました。再起動してください".into();
                    native::layout(this.h, 144., true);
                    w.activate_window();
                    cx.notify()
                });
            })
            .detach();
            s.send(json!({"cmd":"init","pid":std::process::id(),"hwnd":h}));
        } else {
            s.status = "engine フォルダーを確認してください".into();
        }
        s.input.update(cx, |field, cx| field.focus(w, cx));
        s
    }
    fn send(&mut self, v: Value) {
        if let Some(pipe) = self.pipe.as_mut() {
            if writeln!(pipe, "{v}").is_ok() {
                return;
            }
        }
        self.status = "翻訳エンジンに接続できません".into()
    }
    fn reset(&mut self) {
        self.id += 1;
        self.answer = Value::Null;
        self.copy = false;
        self.playing = false;
        self.raw = false;
        self.show_evidence = false;
        self.status.clear();
        self.send(json!({"cmd":"cancel"}));
    }
    fn dismiss(&mut self, w: &mut Window, cx: &mut Context<Self>) {
        native::hide(self.h, self.prev);
        self.prev = 0;
        self.reset();
        self.config = false;
        self.picking = false;
        self.record = false;
        self.input.update(cx, |i, cx| i.set_value("", w, cx));
        cx.notify();
    }
    fn lookup(&mut self, _: &mut Window, cx: &mut Context<Self>) {
        let text = self.input.read(cx).value().trim().to_string();
        self.reset();
        if !text.is_empty() {
            self.status = "翻訳中…".into();
            self.send(json!({"cmd":"lookup","text":text,"id":self.id}));
        }
        cx.notify()
    }
    fn configure(&mut self, show: bool, w: &mut Window, cx: &mut Context<Self>) {
        self.config = show;
        self.picking = false;
        self.record = false;
        if show {
            w.focus(&self.focus, cx)
        } else {
            self.input.update(cx, |i, cx| i.focus(w, cx));
        }
        cx.notify();
    }
    fn receive(&mut self, v: Value, w: &mut Window, cx: &mut Context<Self>) {
        if v["id"].as_u64().is_some_and(|id| id != self.id) {
            return;
        }
        let get = |key: &str| v[key].as_str().unwrap_or_default().to_owned();
        match get("kind").as_str() {
            "ready" => {
                let notes = v["notes"] == true;
                let helper = get("helper");
                let refresh = (self.notes != notes || (notes && self.helper != helper))
                    && (!self.answer.is_null() || self.status == "翻訳中…");
                self.helper = helper;
                self.notes = notes;
                self.key = get("label");
                self.warning = get("error");
                self.record = false;
                if v["registered"] == false {
                    self.configure(true, w, cx)
                }
                if refresh {
                    self.lookup(w, cx)
                }
            }
            "models" => {
                self.models = v["models"]
                    .as_array()
                    .into_iter()
                    .flatten()
                    .filter_map(|name| name.as_str().map(str::to_owned))
                    .collect();
                self.warning = get("error");
                if !self.warning.is_empty() {
                    self.picking = false;
                }
            }
            "selection" | "show" => {
                self.prev = v["source"].as_i64().unwrap_or_default() as isize;
                if get("kind") == "selection" {
                    self.reset();
                    let text = get("text");
                    let long = text.encode_utf16().count() > 512;
                    self.input.update(cx, |i, cx| {
                        i.set_value(if long { String::new() } else { text.clone() }, w, cx)
                    });
                    if long {
                        self.status = "512文字以内で選択してください".into()
                    } else if text.is_empty() {
                        self.status = "取得できません。貼り付けて Enter".into()
                    }
                }
                self.configure(v["settings"] == true, w, cx);
                native::layout(self.h, 144., true);
                w.activate_window();
                if get("kind") == "selection" && self.status.is_empty() {
                    self.lookup(w, cx)
                }
            }
            "submit" => {
                if !self.config {
                    self.lookup(w, cx)
                }
            }
            "result" | "dictionary" | "notes" => {
                self.status = if v["notes"] == true && v["kind"] != "notes" {
                    "補足を生成中…".into()
                } else {
                    get("error")
                };
                self.answer = v;
            }
            "error" => {
                self.playing = false;
                self.status = get("error")
            }
            "spoken" => {
                self.playing = false;
                if v["ok"] != true {
                    self.status = "音声出力を確認してください".into()
                }
            }
            "quit" => cx.quit(),
            _ => {}
        }
        cx.notify()
    }
    fn keydown(&mut self, e: &KeyDownEvent, w: &mut Window, cx: &mut Context<Self>) {
        let key = e.keystroke.key.as_str();
        let m = e.keystroke.modifiers;
        if key == "escape" {
            if self.picking {
                self.picking = false;
            } else if self.record {
                self.record = false;
                self.warning.clear()
            } else if self.config {
                self.configure(false, w, cx)
            } else {
                self.dismiss(w, cx)
            }
        } else if self.record {
            if let Some((mods, vk)) = keys::chord(key, m.control, m.alt, m.shift, m.platform) {
                self.send(json!({"cmd":"key","mods":mods,"vk":vk}));
            } else {
                self.warning = "Ctrl または Alt と英数字・F1〜F11 を指定".into()
            }
        } else {
            return;
        }
        cx.stop_propagation();
        w.prevent_default();
        cx.notify();
    }
    fn action(&mut self, id: &str, w: &mut Window, cx: &mut Context<Self>) {
        match id {
            "config" => self.configure(!self.config, w, cx),
            "close" => self.dismiss(w, cx),
            "go" => self.lookup(w, cx),
            "copy" => {
                cx.write_to_clipboard(ClipboardItem::new_string(self.get("text")));
                self.copy = true;
                let id = self.id;
                cx.spawn(async move |me, cx| {
                    cx.background_executor()
                        .timer(std::time::Duration::from_millis(900))
                        .await;
                    let _ = me.update(cx, |s, cx| {
                        if s.id == id {
                            s.copy = false;
                            cx.notify()
                        }
                    });
                })
                .detach();
            }
            "speak" => {
                self.playing = true;
                self.send(json!({"cmd":"speak"}))
            }
            "reference" => self.raw = !self.raw,
            "evidence" => self.show_evidence = !self.show_evidence,
            "models" => {
                self.picking = !self.picking;
                self.record = false;
                self.warning.clear();
                if self.picking {
                    self.models.clear();
                    self.send(json!({"cmd":"models"}));
                }
            }
            "toggle" => {
                self.picking = false;
                self.send(json!({"cmd":"toggle"}));
            }
            "record" => {
                self.picking = false;
                self.record = !self.record;
                self.warning.clear();
                w.focus(&self.focus, cx)
            }
            "quit" => {
                self.send(json!({"cmd":"quit"}));
                cx.quit()
            }
            _ => {}
        }
        cx.notify();
    }
    fn get(&self, key: &str) -> String {
        self.answer[key].as_str().unwrap_or_default().to_owned()
    }
}
fn main() {
    if !native::first() {
        return;
    }
    gpui_platform::application().run(|cx| {
        gpui_component::init(cx);
        Theme::change(ThemeMode::Dark, None, cx);
        let colors = &mut Theme::global_mut(cx).colors;
        colors.background = rgb(panel::BG).into();
        colors.foreground = rgb(panel::PEACH).into();
        colors.muted_foreground = rgb(panel::PEACH).into();
        colors.caret = rgb(panel::ROSE).into();
        colors.selection = rgb(panel::BLUE).into();
        Theme::sync_base(cx);
        let bounds = Bounds::centered(None, size(px(400.), px(144.)), cx);
        cx.open_window(
            WindowOptions {
                window_bounds: Some(WindowBounds::Windowed(bounds)),
                kind: WindowKind::PopUp,
                window_background: WindowBackgroundAppearance::Transparent,
                titlebar: Some(TitlebarOptions {
                    title: Some("localTranslate".into()),
                    appears_transparent: true,
                    ..Default::default()
                }),
                is_resizable: false,
                is_minimizable: false,
                ..Default::default()
            },
            |w, cx| {
                let view = cx.new(|cx| Widget::new(w, cx));
                cx.new(|cx| Root::new(view, w, cx).bg(transparent_black()))
            },
        )
        .detach();
        cx.activate(true);
    });
}
