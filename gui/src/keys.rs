pub fn chord(key: &str, ctrl: bool, alt: bool, shift: bool, win: bool) -> Option<(u32, u32)> {
    if win || !(ctrl || alt) {
        return None;
    }
    let vk = if key.len() == 1 && key.as_bytes()[0].is_ascii_alphanumeric() {
        key.as_bytes()[0].to_ascii_uppercase() as u32
    } else {
        111 + key
            .strip_prefix('f')?
            .parse::<u32>()
            .ok()
            .filter(|v| (1..=11).contains(v))?
    };
    let mods = (alt as u32) | ((ctrl as u32) << 1) | ((shift as u32) << 2);
    if mods == 2 && vk == 67 {
        return None;
    }
    Some((mods, vk))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn hotkeys() {
        assert_eq!(chord("j", true, false, false, false), Some((2, 74)));
        assert_eq!(chord("k", true, false, true, false), Some((6, 75)));
        assert_eq!(chord("shift", false, false, true, false), None);
        assert_eq!(chord("j", false, false, true, false), None);
        assert_eq!(chord("j", true, false, true, true), None);
        assert_eq!(chord("c", true, false, false, false), None);
    }
}
