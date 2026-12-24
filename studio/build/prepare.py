#!/usr/bin/env python3
"""Готовит исходный проект (VectorCraft) к сборке AI Вектор. Запускается перед trunk (studio/build/package.sh).

Исходный код в репозитории лежит БЕЗ наших правок — ровно как в storytold/vectorcraft (ревизия в
studio/UPSTREAM). Всё, чем AI Вектор отличается внутри редактора, — несколько точечных замен ниже; они
делаются в рабочей копии на машине сборки. Обновление на свежий исходный проект поэтому простое: заменить
дерево исходников, оставить studio/, apps/vectorcraft-web-boot/ и .github/, запустить сборку. Если исходный
проект изменил место, которое мы правим, сборка остановится здесь и назовёт его.

Повторный запуск ничего не портит: сделанная замена распознаётся и пропускается.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
NAME = 'AI Вектор'
# Адрес-метка: по нему страница (studio/web/studio.js) узнаёт кнопку «Все приложения» и уходит на homeUrl.
HOME_MARK = 'https://studio.invalid/home'
done = []


def edit(path, old, new, what, count=1):
    p = ROOT / path
    s = p.read_text(encoding='utf-8')
    if new in s:
        done.append(f'= {what}')
        return
    if s.count(old) != count:
        sys.exit(f'prepare.py: {path}: «{what}» — ожидалось {count} вхождений, найдено {s.count(old)}. '
                 'Исходный проект изменил это место: поправьте замену в studio/build/prepare.py.')
    p.write_text(s.replace(old, new), encoding='utf-8')
    done.append(f'+ {what}')


# 0. Служебная программа сборки исходного проекта (xtask: её зовёт trunk, чтобы разложить шрифты) читает при
#    компиляции его файл .github/workflows/ci.yml. В репозитории он лежит как studio/upstream/ci.yml, чтобы
#    GitHub не запускал чужие проверки; на время сборки кладём его на место.
import shutil
ci = ROOT / '.github/workflows/ci.yml'
if not ci.exists():
    shutil.copyfile(ROOT / 'studio/upstream/ci.yml', ci)
    done.append('+ ci.yml исходного проекта для xtask')

# 1. Сохранения отдаются странице («Мои файлы» на сервере), если она их берёт: window.STUDIO_SAVES(path, bytes) → true.
edit('apps/vectorcraft-web/src/api.rs',
     'pub fn capture(path: &str, bytes: &[u8]) -> bool {\n',
     'pub fn capture(path: &str, bytes: &[u8]) -> bool {\n'
     '    if studio_takes(path, bytes) {\n        return true;\n    }\n',
     'сохранения — странице')
api = ROOT / 'apps/vectorcraft-web/src/api.rs'
if 'fn studio_takes' not in api.read_text(encoding='utf-8'):
    with api.open('a', encoding='utf-8') as f:
        f.write('''
/// AI Вектор: the page keeps documents on its server («Мои файлы», `studio/web/studio.js`). It says so by
/// defining `window.STUDIO_SAVES(path, bytes)`, which returns true for a file it took.
fn studio_takes(path: &str, bytes: &[u8]) -> bool {
    let ask = js_sys::Function::new_with_args("path,bytes", "const s = window.STUDIO_SAVES; return !!(typeof s === 'function' && s(path, bytes));");
    ask.call2(&JsValue::NULL, &JsValue::from_str(path), &js_sys::Uint8Array::from(bytes).into()).ok().and_then(|v| v.as_bool()).unwrap_or(false)
}
''')

# 2. Язык интерфейса по умолчанию — русский (а не язык браузера); ?lang=en в адресе по-прежнему работает.
edit('apps/vectorcraft-web/src/web.rs',
     'let mut tags: Vec<String> = query_param("lang").into_iter().collect();',
     'let mut tags: Vec<String> = query_param("lang").or_else(|| Some("ru".to_string())).into_iter().collect();',
     'русский по умолчанию')

# 3. Вид по умолчанию: тёмный интерфейс с фиолетовым акцентом (ближе всего к оформлению Dewiar), миллиметры.
edit('crates/engine/src/prefs.rs', 'ui_brightness: s("mediumDark"),', 'ui_brightness: s("dark"),', 'тёмный интерфейс')
edit('crates/engine/src/prefs.rs', 'ui_accent: s("coral"),', 'ui_accent: s("violet"),', 'фиолетовый акцент')
edit('crates/engine/src/prefs.rs', 'units_general: s("points"),', 'units_general: s("millimeters"),', 'миллиметры')

# 4. Вместо кнопки Discord в шапке — «Все приложения» (возврат на сайт); наружу программа не ссылается.
edit('crates/engine/src/cmd/help.rs', 'pub const DISCORD_URL: &str = "https://discord.gg/artcraft";',
     f'pub const DISCORD_URL: &str = "{HOME_MARK}";', 'адрес кнопки «Все приложения»')
edit('crates/ui-egui/src/community.rs',
     'let icon = IconSpec::svg(IconId::new("message-circle")).data_color(DataColor::new(DISCORD));\n'
     '    let shown = Button::new(tl!("Discord")).icon(icon).tooltip(tl!("Join the ArtCraft community on Discord (discord.gg/artcraft)")).show(ui);',
     'let icon = IconSpec::svg(IconId::new("house")).data_color(DataColor::new(DISCORD));\n'
     '    let shown = Button::new("Все приложения").icon(icon).tooltip("Вернуться на главную страницу со всеми приложениями").show(ui);',
     'кнопка «Все приложения»')
edit('crates/ui-egui/src/chrome.rs', 'Trailing::Discord => Some(1),', 'Trailing::Discord => None,', 'кнопка видна при любой ширине')

# 4a. Значок в окне «О программе» и на стартовом экране — наш (assets/app-icon/ai-illustrator-mark-128.png).
edit('crates/ui-egui/src/brand.rs', 'assets/app-icon/hicolor/128x128/apps/ai.storyteller.vectorcraft.png',
     'assets/app-icon/ai-illustrator-mark-128.png', 'значок программы')

# 4б. Стартовый экран: А4 первым, без чужого сообщества; новый документ — А4 в миллиметрах; имена по-русски.
H = 'crates/ui-egui/src/canvas/home.rs'
edit(H, 'const TEMPLATES: [&str; 6] = ["Letter", "A4", "Web 1920×1080", "Phone 390×844", "Postcard", "Social Square Post 1080×1080"];',
     'const TEMPLATES: [&str; 6] = ["A4", "A3", "Web 1920×1080", "Phone 390×844", "Social Square Post 1080×1080", "Letter"];', 'стартовый экран: А4 первым')
edit(H, 'Template::new(s.name.clone(), s.name.clone(), s.size_label())', 'Template::new(s.name.clone(), crate::i18n::tr(app.ui_language(), &s.name).to_string(), s.size_label())', 'стартовый экран: названия размеров')
edit(H, 'if !discord.is_empty() {', 'if !discord.is_empty() && !discord.starts_with("https://studio.invalid") {', 'стартовый экран: без сообщества')
edit('crates/engine/src/cmd/newdoc.rs', '            name: "Letter".into(),\n            width: 612.0,\n            height: 792.0,\n            units: Unit::Points,',
     '            name: "A4".into(),\n            width: 210.0 * 72.0 / 25.4,\n            height: 297.0 * 72.0 / 25.4,\n            units: Unit::Millimeters,', 'новый документ — А4, мм')
edit('crates/engine/src/session/documents.rs', 'format!("Untitled-{}", self.untitled_counter', 'format!("Без имени-{}", self.untitled_counter', 'имя нового документа', 2)
for _f, _n in (('crates/engine/src/cmd/newdoc.rs', 1), ('crates/engine/src/cmd/layer.rs', 3), ('crates/ui-egui/src/dialogs/artboard_options.rs', 1)):
    edit(_f, 'format!("Artboard {}"', 'format!("Монтажная область {}"', 'имена монтажных областей: ' + _f.rsplit('/', 1)[1], _n)
# Единицы: «мм» и «см».
D = 'crates/doc/src/units.rs'
edit(D, '            Unit::Millimeters => "mm",\n            Unit::Centimeters => "cm",\n', '            Unit::Millimeters => "мм",\n            Unit::Centimeters => "см",\n', 'единицы: мм и см')
edit(D, '        "mm" => Some(Unit::Millimeters),\n        "cm" => Some(Unit::Centimeters),\n', '        "mm" | "мм" => Some(Unit::Millimeters),\n        "cm" | "см" => Some(Unit::Centimeters),\n', 'единицы: ввод')
edit(D, '    fn named_in(units: &[Unit], name: &str) -> Option<Unit> {\n', '''    fn named_in(units: &[Unit], name: &str) -> Option<Unit> {
        // Studio: the suffixes are Russian, the commands still say "mm" and "cm".
        let name = match name.trim().to_lowercase().as_str() {
            "mm" | "мм" => "millimeters",
            "cm" | "см" => "centimeters",
            _ => name,
        };
''', 'единицы: имена в командах')
# Шрифты со страницы: мост window.__aiillustratorNative.addFont.
shutil.copyfile(ROOT / 'studio/bridge/studio_bridge.rs', ROOT / 'apps/vectorcraft-web/src/studio_bridge.rs')
edit('apps/vectorcraft-web/src/main.rs', 'mod fonts;\n', 'mod fonts;\n#[cfg(target_arch = "wasm32")]\nmod studio_bridge;\n', 'мост страницы')
edit('apps/vectorcraft-web/src/web.rs', '                crate::fonts::spawn_background_fonts(ctx.clone());\n', '                crate::fonts::spawn_background_fonts(ctx.clone());\n                crate::studio_bridge::install(ctx.clone());\n', 'мост страницы включён')
# Уроки панели «Обучение» — по-русски, прямо в тексте уроков.
_ours = [l.split('\t') for l in (ROOT / 'studio/i18n/ru.tsv').read_text(encoding='utf-8').split('\n') if l.count('\t') == 2 and not l.startswith('#')]
_c = ROOT / 'crates/ui-egui/src/panels/learn/catalog.rs'
_s = _c.read_text(encoding='utf-8')
_n = 0
for _, _en, _ru in _ours:
    if f'"{_en}"' in _s:
        _s = _s.replace(f'"{_en}"', f'"{_ru}"')
        _n += 1
_c.write_text(_s, encoding='utf-8')
done.append(f'+ уроки по-русски: {_n} строк')

# 4y. Подсказки к параметрам сохранения: переведённые — показываем, технические английские — нет. Рабочая среда — по-русски.
_o = 'crates/ui-egui/src/dialogs/save_options.rs'
edit(_o, '    let row = |kind| Param::new(o.name, label.clone(), kind).tooltip(o.description);\n', '    let row = |kind| with_tip(Param::new(o.name, label.clone(), kind), o.description);\n', 'подсказки сохранения (1)')
edit(_o, 'let check = Param::new(o.name, label.trim_end_matches(\':\').to_string(), ParamKind::bool(false)).tooltip(o.description);',
     'let check = with_tip(Param::new(o.name, label.trim_end_matches(\':\').to_string(), ParamKind::bool(false)), o.description);', 'подсказки сохранения (2)')
edit(_o, '/// The row or rows of option `o` of format `f`: a menu', """/// `param` with the translated tooltip `text`; without a translation the technical English text stays out.
fn with_tip(param: Param, text: &'static str) -> Param {
    let shown = crate::i18n::t(text);
    if shown == text { param } else { param.tooltip(shown.to_owned()) }
}

/// The row or rows of option `o` of format `f`: a menu""", 'подсказки сохранения (3)')
edit('crates/ui-egui/src/workspaces.rs', '    let shown = WorkspaceSwitcher::new(&app.ui.workspaces.set).commands(rows)', """    let mut set = app.ui.workspaces.set.clone();
    for w in &mut set.builtin {
        w.name = crate::i18n::t(&w.name).to_owned();
    }
    let shown = WorkspaceSwitcher::new(&set).commands(rows)""", 'название рабочей среды')

# 4z. Меньше программа — быстрее загрузка страницы, и сборке хватает памяти: окна, команды и редкие форматы собираются
#     «на размер», рисование и геометрия — по-прежнему на скорость.
_cargo = ROOT / 'Cargo.toml'
_s = _cargo.read_text(encoding='utf-8')
if '[profile.release.package.vectorcraft-ui-egui]' not in _s:
    _s += ''.join(f'\n[profile.release.package.vectorcraft-{c}]\nopt-level = "s"\n' for c in ('ui-egui', 'engine', 'tools', 'mcp', 'plugins', 'js', 'eps', 'pdf', 'svg', 'cad', 'metafile'))
    _cargo.write_text(_s, encoding='utf-8')
    done.append('+ сборка на размер')
else:
    done.append('= сборка на размер')

# 5. Название программы в русском интерфейсе.
ru = ROOT / 'crates/ui-egui/src/i18n/ru.tsv'
lines = ru.read_text(encoding='utf-8').split('\n')
changed = 0
for i, line in enumerate(lines):
    if line.startswith('#') or line.count('\t') < 2:
        continue
    ctx, src, tr = line.split('\t', 2)
    new_tr = tr.replace('VectorCraft', NAME)
    if new_tr != tr:
        lines[i] = '\t'.join([ctx, src, new_tr])
        changed += 1
have = {tuple(l.split('\t', 2)[:2]) for l in lines if l.count('\t') >= 2 and not l.startswith('#')}
extra = [('', 'VectorCraft', NAME), ('', 'Loading VectorCraft…', f'Загрузка {NAME}…')]
extra += [(c, e, r.replace('VectorCraft', NAME)) for c, e, r in _ours]
# Слова общих элементов (выбор цвета, списки, окна): studio/i18n/ru-common.tsv, одна таблица на все наши программы.
_mine = {(c, e) for c, e, _ in extra}
extra += [tuple(l.split('\t')) for l in (ROOT / 'studio/i18n/ru-common.tsv').read_text(encoding='utf-8').split('\n')
          if l.count('\t') == 2 and not l.startswith('#') and tuple(l.split('\t')[:2]) not in _mine]
add = ['\t'.join(e) for e in extra if (e[0], e[1]) not in have]
if add:
    while lines and lines[-1] == '':
        lines.pop()
    lines += add + ['']
ru.write_text('\n'.join(lines), encoding='utf-8')
done.append(f'+ название в ru.tsv: {changed} строк, наших строк: {len(add)}')

# === Фирменная тема внутри редактора ===

# Фирменная тема внутри редактора (studio/bridge/dwr_theme.rs, один на все наши программы): тёмная тема получает
# графитовые поверхности и приглушённый фиолетовый акцент, пока на странице выбрана «Фирменная».
U = 'crates/ui-egui/src/'
shutil.copyfile(ROOT / 'studio/bridge/dwr_theme.rs', ROOT / U / 'dwr_theme.rs')
edit(U + 'lib.rs', 'pub mod theme;\n', 'pub mod theme;\npub mod dwr_theme;\n', 'фирменная тема: модуль')
PAGE_BRAND = 'eframe::web_sys::window().and_then(|w| w.document()).and_then(|d| d.document_element()).is_some_and(|e| e.class_name().split_whitespace().any(|c| c == "studio-brand"))'


def brand_tokens(path, keep=(), **kinds):
    """Метод Tokens::brand(): каждое поле-цвет перекрашивается само (auto), кроме перечисленных."""
    s = (ROOT / path).read_text(encoding='utf-8')
    body = s.split('pub struct Tokens {', 1)[1].split('\n}', 1)[0]
    fields = [l.split(':')[0].replace('pub', '').strip() for l in body.splitlines() if l.strip().startswith('pub ') and l.strip().endswith(': Color32,')]
    how = {f: k for k, fs in kinds.items() for f in fs}
    lost = [f for f in list(how) + list(keep) if f not in fields]
    if lost or len(fields) < 15:
        stop(path, 'фирменная тема: цвета', f'нет полей: {lost}, всего {len(fields)}')
    fixed = {'solid': 'crate::dwr_theme::VIOLET', 'hover': 'crate::dwr_theme::VIOLET_HOVER', 'white': 'Color32::WHITE', 'ink': 'Color32::from_rgb(0x16, 0x12, 0x28)'}
    rows = ''.join(f'            {f}: ' + (fixed.get(how.get(f)) or f'crate::dwr_theme::{how.get(f, "auto")}(self.{f})') + ',\n' for f in fields if f not in keep)
    (ROOT / path).write_text(s + f"""
impl Tokens {{
    /// Эти же цвета в фирменной теме (crate::dwr_theme).
    pub(crate) fn brand(self) -> Self {{
        Tokens {{
{rows}            ..self
        }}
    }}
}}
""", encoding='utf-8')
    done.append(f'+ фирменная тема: {len(fields)} цветов')


edit(U + 'app.rs', '    // Painted tool cursors grow with UI Scaling only when Scale Cursor Proportional to UI is on.\n', """    // Фирменная тема (crate::dwr_theme): своя палитра вместо выбранной, акцент из неё же.
    if crate::dwr_theme::on()
        && let Some(def) = crate::dwr_theme::theme(theme::root_theme(prefs).0.as_str())
    {
        root = root.library_theme(def).accent(None);
    }
    // Painted tool cursors grow with UI Scaling only when Scale Cursor Proportional to UI is on.
""", 'фирменная тема: корень')
edit('apps/vectorcraft-web/src/web.rs', '        self.dropped.capture(raw);\n', '        self.dropped.capture(raw);\n        if vectorcraft_ui_egui::dwr_theme::set(' + PAGE_BRAND + ') {\n            ctx.request_repaint();\n        }\n', 'фирменная тема: со страницы')
edit(U + 'i18n/ru.tsv', 'Векторная иллюстрация — быстрая, открытая, программируемая.', 'Логотипы, иллюстрации и макеты для печати.', 'стартовый экран: своя подпись')

print('prepare.py:', NAME)
for d in done:
    print('  ', d)
