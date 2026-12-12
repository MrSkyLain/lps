"""Build the iPhone web app from the same signed APK delivered to Android."""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
import re
import subprocess

release = json.loads(Path('release.json').read_text())
origin = 'https://lps-checklist-gnz.majesticlapwing32.chatgpt.site'
if 'base_version' in release:
    origin = 'https://github.com/MrSkyLain/lps/releases/download/v' + release['base_version']
apk = Path('LPS.apk')
subprocess.run(['curl', '-fsSL', '--retry', '3', '--max-time', '360',
                origin + '/LPS.apk', '-o', str(apk)], check=True)
if 'base_version' in release:
    from patch_apk import apply_delta
    previous = apk.read_bytes()
    if hashlib.sha256(previous).hexdigest() != release['base_sha256']:
        raise ValueError('Base APK checksum mismatch')
    apk.write_bytes(apply_delta(previous, release['version'] + '.delta.xz'))
if hashlib.sha256(apk.read_bytes()).hexdigest() != release['sha256']:
    raise ValueError('APK checksum mismatch')

web = Path('web')
web.mkdir(exist_ok=True)
(web / 'release.json').write_text(json.dumps(dict(version=release['version'],code=release['code'])))
(web / 'photos').mkdir(parents=True, exist_ok=True)
with ZipFile(apk) as archive:
    for name in archive.namelist():
        if re.fullmatch(r'assets/photos/[A-Za-z0-9._-]+', name):
            (web / 'photos' / Path(name).name).write_bytes(archive.read(name))
    (web / 'icon.png').write_bytes(archive.read('res/drawable/icon.png'))
    (web / 'collection-ui.js').write_bytes(archive.read('assets/collection-ui.js'))
    html = archive.read('assets/index.html').decode()
html = html.replace('</title>', '''</title>
<link rel="manifest" href="./manifest.webmanifest">
<link rel="apple-touch-icon" href="./icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#7955ac">
<style>@supports (-webkit-touch-callout:none){body input,body textarea,body select{font-size:16px!important}}</style>''')
html = html.replace("location.assign(service+'/LPS.apk')",
                    "location.assign('https://github.com/MrSkyLain/lps/releases/latest/download/LPS.apk')")
html = html.replace('Добавленные снимки остаются в коллекции офлайн.',
                    'Для загрузки фотографий нужен интернет.')
html = html.replace('async function automaticCheckpoint(force=false){',
                    'async function automaticCheckpoint(force=false){return false;')
(web / 'index.html').write_text(html)
(web / 'manifest.webmanifest').write_text(json.dumps({
    'name':'LPS Чек-лист', 'short_name':'LPS', 'start_url':'./',
    'display':'standalone', 'theme_color':'#7955ac', 'background_color':'#faf7fc',
    'icons':[{'src':'./icon.png','type':'image/png','sizes':'any'}]
}))

