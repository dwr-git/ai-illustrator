//! AI Вектор: what the page hands the editor besides documents. Our file (studio/bridge/studio_bridge.rs), copied into
//! `apps/vectorcraft-web/src/` by `studio/build/prepare.py`; the upstream sources stay untouched.
//!
//! `window.__aiillustratorNative.addFont(name, bytes)`: a TrueType or OpenType font for documents; returns whether it was
//! taken (`false` for a file that isn't a font or a face that is there already).

use wasm_bindgen::{JsCast as _, JsValue, closure::Closure};

/// The largest font file taken from the page.
const MAX_FONT_BYTES: u32 = 64 << 20;

/// Installs `window.__aiillustratorNative`.
pub fn install(ctx: egui::Context) {
    let Some(window) = web_sys::window() else { return };
    let add = Closure::<dyn FnMut(String, js_sys::Uint8Array) -> bool>::new(move |name: String, bytes: js_sys::Uint8Array| {
        let taken = bytes.length() > 0 && bytes.length() <= MAX_FONT_BYTES && vectorcraft_text::FontDb::global().add_font(bytes.to_vec()) > 0;
        if taken {
            ctx.request_repaint();
        } else {
            log::info!("font {name}: not added");
        }
        taken
    });
    let api = js_sys::Object::new();
    let _ = js_sys::Reflect::set(&api, &JsValue::from_str("addFont"), add.as_ref().unchecked_ref());
    let _ = js_sys::Reflect::set(&window, &JsValue::from_str("__aiillustratorNative"), &api);
    // The page lives as long as the app: the closure is never dropped.
    add.forget();
}
