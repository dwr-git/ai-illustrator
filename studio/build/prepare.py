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
add = ['\t'.join(e) for e in extra if (e[0], e[1]) not in have]
if add:
    while lines and lines[-1] == '':
        lines.pop()
    lines += add + ['']
ru.write_text('\n'.join(lines), encoding='utf-8')
done.append(f'+ название в ru.tsv: {changed} строк')

print('prepare.py:', NAME)
for d in done:
    print('  ', d)
