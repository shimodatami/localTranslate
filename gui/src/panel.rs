use super::*;
// Twilight 5 by Star — https://lospec.com/palette-list/twilight-5
pub const BG: u32 = 0x292831;
pub const SLATE: u32 = 0x333f58;
pub const BLUE: u32 = 0x4a7a96;
pub const ROSE: u32 = 0xee8695;
pub const PEACH: u32 = 0xfbbbad;
fn icon(path: &str, color: u32) -> impl IntoElement {
    let svg_data = format!(
        r#"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24"><path stroke="white" stroke-linejoin="round" stroke-linecap="round" fill="none" stroke-width="1.9" d="{path}"/></svg>"#
    );
    svg()
        .data(svg_data.as_bytes())
        .size(px(19.))
        .text_color(rgb(color))
}
fn row() -> Div {
    div().flex().flex_row().items_center()
}
fn control(id: &'static str, cx: &Context<Widget>) -> Stateful<Div> {
    row()
        .id(id)
        .justify_center()
        .flex_shrink_0()
        .cursor_pointer()
        .rounded(px(9.))
        .hover(|v| v.bg(rgb(BLUE)))
        .on_click(cx.listener(move |s, _, w, cx| s.action(id, w, cx)))
}
fn button(id: &'static str, path: &str, on: bool, cx: &Context<Widget>) -> impl IntoElement {
    control(id, cx)
        .size(px(32.))
        .when(on, |v| v.bg(rgb(ROSE)))
        .child(icon(path, if on { BG } else { PEACH }))
}
fn text(t: impl Into<SharedString>, sz: f32, c: u32) -> Div {
    div().text_size(px(sz)).text_color(rgb(c)).child(t.into())
}
fn rule() -> Div {
    div().h(px(1.)).w_full().flex_shrink_0().bg(rgb(BLUE))
}
impl Render for Widget {
    fn render(&mut self, _w: &mut Window, cx: &mut Context<Self>) -> impl IntoElement {
        let h = self.h;
        let value = self.input.read(cx).value();
        let ja = value.chars().any(
            |c| matches!(c,'\u{3040}'..='\u{30ff}'|'\u{3400}'..='\u{9fff}'|'\u{ff66}'..='\u{ff9f}'),
        );
        let label = if self.config {
            "設定"
        } else if value.is_empty() {
            "EN    /    JA"
        } else if ja {
            "JA    →    EN"
        } else {
            "EN    →    JA"
        };
        // Windows maps this hitbox to HTCAPTION; start_window_move is a no-op there.
        let header=row().w_full().h(px(32.)).child(row().flex_1().h_full().gap(px(9.)).cursor_move()
            .window_control_area(WindowControlArea::Drag)
            .child(icon("M3 8 H20 L15 3 M21 16 H4 L9 21",ROSE)).child(text(label,12.,PEACH).font_weight(FontWeight::SEMIBOLD)))
            .child(button("config","M3 7H7 M13 7H21 M3 17H11 M17 17H21 M7 7A3 3 0 1 1 13 7 A3 3 0 1 1 7 7 M11 17A3 3 0 1 1 17 17 A3 3 0 1 1 11 17",self.config,cx))
            .child(button("close","M6 6L18 18 M6 18L18 6",false,cx));
        let mut body = div()
            .flex()
            .flex_col()
            .w_full()
            .flex_shrink_0()
            .pt(px(9.))
            .pb(px(16.))
            .px(px(16.))
            .gap(px(10.))
            .child(header);
        if self.config {
            body = body
                .child(
                    row()
                        .justify_between()
                        .child(text("ショートカット", 14., PEACH))
                        .child(
                            control("record", cx)
                                .bg(rgb(SLATE))
                                .w(px(224.))
                                .h(px(34.))
                                .child(text(
                                    if self.record {
                                        "キーを押す…".to_owned()
                                    } else {
                                        self.key.clone()
                                    },
                                    14.,
                                    PEACH,
                                )),
                        ),
                )
                .when(self.record || !self.warning.is_empty(), |b| {
                    b.child(text(
                        if self.warning.is_empty() {
                            "Esc でキャンセル".to_owned()
                        } else {
                            self.warning.clone()
                        },
                        12.,
                        ROSE,
                    ))
                })
                .child(
                    row()
                        .justify_between()
                        .child(text("発音・トリビア・例文", 14., PEACH))
                        .child(
                            control("toggle", cx)
                                .w(px(44.))
                                .h(px(24.))
                                .bg(rgb(if self.notes { ROSE } else { SLATE }))
                                .child(
                                    div()
                                        .rounded_full()
                                        .size(px(16.))
                                        .bg(rgb(PEACH))
                                        .when(self.notes, |d| d.ml(px(18.)))
                                        .when(!self.notes, |d| d.mr(px(18.))),
                                ),
                        ),
                )
                .child(
                    row()
                        .justify_between()
                        .child(text("補助モデル", 14., PEACH))
                        .child(
                            control("models", cx)
                                .bg(rgb(SLATE))
                                .w(px(224.))
                                .h(px(34.))
                                .px(px(10.))
                                .justify_between()
                                .child(
                                    text(self.helper.clone(), 13., PEACH)
                                        .flex_1()
                                        .min_w_0()
                                        .truncate(),
                                )
                                .child(icon(
                                    if self.picking {
                                        "M6 15L12 9L18 15"
                                    } else {
                                        "M6 9L12 15L18 9"
                                    },
                                    ROSE,
                                )),
                        ),
                )
                .when(self.picking, |b| {
                    let mut choices = div().flex().flex_col().bg(rgb(SLATE)).rounded(px(9.));
                    if self.models.is_empty() {
                        choices = choices.child(text("Ollama を確認中…", 13., PEACH).p(px(9.)));
                    }
                    for (i, name) in self.models.iter().cloned().enumerate() {
                        let selected = name == self.helper;
                        choices = choices.child(
                            row()
                                .id(("helper", i))
                                .w_full()
                                .min_h(px(34.))
                                .px(px(12.))
                                .gap(px(6.))
                                .rounded(px(8.))
                                .cursor_pointer()
                                .hover(|v| v.bg(rgb(BLUE)))
                                .child(
                                    text(name.clone(), 13., if selected { ROSE } else { PEACH })
                                        .flex_1()
                                        .min_w_0(),
                                )
                                .when(selected, |v| v.child(icon("M4 12L10 18L21 6", ROSE)))
                                .on_click(cx.listener(move |s, _, _, cx| {
                                    s.picking = false;
                                    s.send(json!({"cmd":"helper", "name":name}));
                                    cx.notify();
                                })),
                        );
                    }
                    b.child(choices)
                })
                .child(rule())
                .child(
                    row()
                        .justify_between()
                        .child(text("翻訳   ·   PLaMo 3 Translate 2B", 12., PEACH))
                        .child(
                            control("quit", cx)
                                .w(px(50.))
                                .h(px(30.))
                                .child(text("終了", 13., ROSE)),
                        ),
                );
        } else {
            body = body.child(
                row()
                    .w_full()
                    .h(px(46.))
                    .bg(rgb(SLATE))
                    .border_1()
                    .border_color(rgb(BLUE))
                    .rounded(px(11.))
                    .px(px(6.))
                    .gap(px(6.))
                    .child(
                        div().flex_1().min_w_0().text_size(px(18.)).child(
                            Input::new(&self.input)
                                .text_size(px(17.))
                                .text_color(rgb(PEACH))
                                .appearance(false)
                                .bordered(false)
                                .focus_bordered(false)
                                .aria_label("原文"),
                        ),
                    )
                    .child(button("go", "M4 12H20 M13 5L20 12L13 19", true, cx)),
            );
            let translation = self.get("text");
            if !translation.is_empty() {
                let size = if translation.chars().count() > 36 {
                    17.
                } else {
                    23.
                };
                body = body.child(
                    row()
                        .w_full()
                        .gap(px(3.))
                        .child(
                            text(translation, size, PEACH)
                                .line_height(px(size + 9.))
                                .font_weight(FontWeight::SEMIBOLD)
                                .flex_1()
                                .min_w_0(),
                        )
                        .child(button(
                            "speak",
                            "M2 9H6L11 4V20L6 15H2Z M15 8Q19 12 15 16 M18 5Q25 12 18 19",
                            self.playing,
                            cx,
                        ))
                        .child(button(
                            "copy",
                            if self.copy {
                                "M4 12L10 18L21 6"
                            } else {
                                "M9 9H20V20H9Z M5 15H4V4H15V5"
                            },
                            self.copy,
                            cx,
                        )),
                );
            }
            if !self.status.is_empty() {
                body = body.child(text(self.status.clone(), 12., PEACH))
            } else if self.answer.is_null() {
                body = body.child(
                    row()
                        .gap(px(9.))
                        .child(text(self.key.clone(), 12., ROSE).font_weight(FontWeight::MEDIUM))
                        .child(text("選択して翻訳   ·   入力して Enter", 12., PEACH)),
                )
            }
            if self.notes && (self.answer["kind"] == "notes" || self.answer["kind"] == "dictionary")
            {
                let mut details = div().flex().flex_col().gap(px(6.)).child(rule());
                let origin = if self.raw { "reference" } else { "origin" };
                for (label, key) in [
                    ("発音", "ipa"),
                    ("語源", origin),
                    ("トリビア", "trivia"),
                    ("用法", "tip"),
                    ("例文", "example"),
                    ("和訳", "usage"),
                ] {
                    let value = self.get(key);
                    if value.is_empty() {
                        continue;
                    }
                    if key == "trivia" {
                        let evidence = self.get("evidence");
                        let linked = !evidence.is_empty();
                        let original = self.show_evidence && linked;
                        let title = if original {
                            "原文   ·   WordNet 3.1"
                        } else if self.answer["triviaSource"] == "ai" {
                            "トリビア   ·   WordNet / AI"
                        } else if self.answer["generated"] == true {
                            "トリビア   ·   WordNet / 機械訳"
                        } else {
                            "トリビア"
                        };
                        let card = div()
                            .flex()
                            .flex_col()
                            .gap(px(3.))
                            .rounded(px(10.))
                            .bg(rgb(SLATE))
                            .px(px(12.))
                            .py(px(9.))
                            .child(text(title, 12., ROSE).font_weight(FontWeight::SEMIBOLD))
                            .child(
                                text(if original { evidence } else { value }, 14., PEACH)
                                    .line_height(px(22.)),
                            );
                        details =
                            if linked {
                                details.child(card.id("evidence").cursor_pointer().on_click(
                                    cx.listener(|s, _, w, cx| s.action("evidence", w, cx)),
                                ))
                            } else {
                                details.child(card)
                            };
                        continue;
                    }
                    let info = if key == "ipa" {
                        format!("/{value}/")
                    } else {
                        value
                    };
                    let line = div()
                        .flex()
                        .flex_row()
                        .w_full()
                        .line_height(px(21.))
                        .child(
                            text(if key == "reference" { "原典" } else { label }, 12., ROSE)
                                .w(px(44.))
                                .flex_shrink_0()
                                .font_weight(FontWeight::SEMIBOLD),
                        )
                        .child(
                            text(info, if key == "ipa" { 15. } else { 13. }, PEACH)
                                .flex_1()
                                .min_w_0(),
                        );
                    details = if label == "語源" {
                        details.child(
                            line.id("reference")
                                .cursor_pointer()
                                .hover(|v| v.bg(rgb(SLATE)))
                                .on_click(cx.listener(|s, _, w, cx| s.action("reference", w, cx))),
                        )
                    } else {
                        details.child(line)
                    };
                }
                body = body.child(details);
            }
        }
        div()
            .size_full()
            .font_family("Segoe UI")
            .text_color(rgb(PEACH))
            .bg(rgb(BG))
            .rounded(px(native::CORNER_RADIUS))
            .relative()
            .p(px(1.))
            .overflow_hidden()
            .track_focus(&self.focus)
            .capture_key_down(cx.listener(Self::keydown))
            // The inset outline and the translucent outer contour stay fixed while scrolling.
            .child(
                div()
                    .absolute()
                    .top(px(1.))
                    .bottom(px(1.))
                    .left(px(1.))
                    .right(px(1.))
                    .rounded(px(native::CORNER_RADIUS - 1.))
                    .border_1()
                    .border_color(rgb(BLUE)),
            )
            .child(
                div()
                    .size_full()
                    .on_children_prepainted(move |items, _w, cx| {
                        if let Some(b) = items.first() {
                            let height = (f32::from(b.size.height) + 2.).ceil().clamp(124., 510.);
                            cx.foreground_executor()
                                .spawn(async move { native::layout(h, height, false) })
                                .detach();
                        }
                    })
                    .id("scroll")
                    .overflow_y_scroll()
                    .child(body),
            )
    }
}
