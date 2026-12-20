"""Run after marka.py on the Android and screenshot build checkouts."""
from pathlib import Path
import xml.etree.ElementTree as ET

NAME = "SpaceCode Remote"
root = Path(__file__).resolve().parents[1]
android = root / 'flutter/android/app/src/main'
manifest = android / 'AndroidManifest.xml'
ffi = root / 'src/flutter_ffi.rs'
files = {manifest: manifest.read_text().replace('android:label="SpaceDesk"', f'android:label="{NAME}"')}
for file in (android / 'res').glob('values*/strings.xml'):
    files[file] = file.read_text().replace('SpaceDesk', NAME)
    ET.fromstring(files[file])
label = '{http://schemas.android.com/apk/res/android}label'
if ET.fromstring(files[manifest]).find('application').get(label) != NAME:
    raise ValueError('Unexpected launcher label')
if ET.fromstring(files[android/'res/values/strings.xml']).find("string[@name='app_name']").text != NAME:
    raise ValueError('Unexpected Android app name')

# Keep APP_NAME for existing settings, file paths and URI handlers.
source = ffi.read_text()
for expression in ('get_app_name()', 'crate::client::translate_locale(name, &locale)',
                   'crate::client::translate_locale(input, &locale)'):
    before = expression
    after = expression + f'.replace("SpaceDesk", "{NAME}")'
    if expression == 'get_app_name()':
        before = '    get_app_name()\n'
        after = '    ' + after + '\n'
    if after not in source:
        if source.count(before) != 1:
            raise ValueError(before)
        source = source.replace(before, after)
source = source.replace('SyncReturn(get_app_name())', f'SyncReturn(get_app_name().replace("SpaceDesk", "{NAME}"))')
if source.count(f'.replace("SpaceDesk", "{NAME}")') != 4:
    raise ValueError('Missing display name or translation binding')
files[ffi] = source
for path, text in files.items():
    if path.read_text() != text:
        path.write_text(text)
print('Verified Android labels, Flutter names and both translation paths')
