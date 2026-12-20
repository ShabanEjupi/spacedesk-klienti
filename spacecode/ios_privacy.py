"""Prepare the iOS checkout or check the exported IPA before upload."""
import plistlib
import re
import sys
import zipfile
from pathlib import Path

plugins = {'device_info_plus':'10.1.2', 'package_info_plus':'8.1.3',
           'file_picker':'8.1.7', 'sqflite':'2.3.3+1'}


def prepare(root):
    spec = root / 'pubspec.yaml'
    text = spec.read_text()
    for name, version in plugins.items():
        text, count = re.subn(rf'^  {name}: [^\n]+$', f'  {name}: {version}', text, flags=re.M)
        if count != 1:
            raise ValueError(name)
    pod = root / 'ios/Podfile'
    config = pod.read_text()
    # Mobile saveFile uses documents only. Media brings in three unused SDKs.
    if 'Pod::PICKER_MEDIA = false' not in config:
        config = 'Pod::PICKER_MEDIA = false\n' + config
    spec.write_text(text)
    pod.write_text(config)


def verify(ipa):
    with zipfile.ZipFile(ipa) as archive:
        files = archive.namelist()
        for name in ('DKImagePickerController', 'DKPhotoGallery', 'SwiftyGif'):
            if any('/'+name+'.framework/' in f for f in files):
                raise ValueError('Unexpected media dependency ' + name)
        for name in plugins:
            matches = [f for f in files if f.startswith('Payload/') and
                       f.endswith('/PrivacyInfo.xcprivacy') and
                       any(part.startswith(name+'_') and part.endswith('.bundle') for part in f.split('/'))]
            if not matches or not all(isinstance(plistlib.loads(archive.read(f)), dict) for f in matches):
                raise ValueError('Missing or invalid privacy manifest for ' + name)
            print(name, 'manifest verified')


if __name__ == '__main__':
    if len(sys.argv) == 1:
        prepare(Path('flutter'))
    else:
        verify(sys.argv[1])
