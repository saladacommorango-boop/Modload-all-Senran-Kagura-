"""V028 release-candidate packaging checks; no Windows execution."""
from pathlib import Path
from configparser import ConfigParser
import hashlib
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: python3 test_v028_profiles.py /path/to/extracted-installation")
root = Path(sys.argv[1]).resolve()

def config(path):
    c = ConfigParser(interpolation=None, strict=True)
    c.optionxform = str
    c.read(path, encoding='utf-8-sig')
    return {(s,k): int(v) for s in c.sections() for k,v in c.items(s)}

def changes(a,b):
    return {k:(a[k],b[k]) for k in a if a[k]!=b[k]}

profiles = {p.stem:config(p) for p in (root/'Perfis').glob('*.ini')}
light = profiles['02_LEVE_MSAA2']
assert len(profiles)==11
for name, cfg in profiles.items():
    assert len(cfg)==46 and set(cfg)==set(light), name
    assert cfg['Diagnostic','SceneSamples'] in (0,2,4,8), name
    assert cfg['Geometry','RenderScale'] in (100,125,150,200), name
    assert cfg['PostAA','Mode'] in range(5), name
    assert cfg['PostAA','SMAAQuality'] in range(4), name
    assert cfg['Textures','Anisotropy']==0, name
    assert cfg['Geometry','ModelTrace']==0, name
    assert not (cfg['Shadows','VSMResolution'] and cfg['Shadows','VSMFilter']), name
    assert cfg['Shadows','VSMFilter'] in (0,1,2), name
    assert cfg['Shadows','VSMResolution'] in (0,5120,6144,8192), name
    keys=[cfg['Diagnostic','CompareHotkey'],cfg['Diagnostic','MSAAHotkey'],cfg['Clarity','Hotkey'],cfg['PostAA','Hotkey']]
    assert all(x not in (119,120) for x in keys) and len(set(keys))==len(keys), name
assert config(root/'GkarielGraphics.ini')==light
for section,key,val in [('Diagnostic','SceneSamples',2),('Diagnostic','PreviewAutoStart',1),('PostAA','Mode',0),('Clarity','Enabled',0),('Textures','MaterialAF',0),('Textures','MaterialDetail',0),('Textures','MaterialUnlockLOD',0),('Shadows','VSMResolution',0),('Shadows','VSMFilter',0),('Geometry','RenderScale',100),('Geometry','AlphaToCoverage',0)]:
    assert light[section,key]==val
print('PASS 11 presets + shipped default, 46 matching keys, light baseline and compatibility invariants')
maxprev=profiles['05_MAXIMO_EXPERIMENTAL']; soft=profiles['10_INTEGRADO_SUAVE']; hd=profiles['11_INTEGRADO_HD']
assert changes(maxprev,soft)=={('Geometry','RenderScale'):(100,125),('Shadows','VSMFilter'):(0,1)}
assert changes(soft,hd)=={('Shadows','VSMResolution'):(0,5120),('Shadows','VSMFilter'):(1,0)}
for k,v in {('Diagnostic','SceneSamples'):8,('Diagnostic','PerformanceTrace'):1,('Diagnostic','PreviewCommit'):1,('PostAA','Mode'):2,('PostAA','SMAAQuality'):3,('Textures','MaterialAF'):16,('Textures','MaterialDetail'):25,('Textures','MaterialUnlockLOD'):1,('Geometry','AlphaToCoverage'):1,('Clarity','Enabled'):1,('Clarity','Sharpness'):15,('Diagnostic','DumpPixelShaders'):0}.items():
    assert soft[k]==hd[k]==v
print('PASS integrated profiles: all compatible options; HD vs soft differ only in shadow configuration')
cmd=(root/'ESCOLHER_QUALIDADE.cmd').read_text(encoding='utf-8-sig')
assert 'choice /C 123456789HQ /N' in cmd
routing=re.findall(r'^if errorlevel (\d+) goto :(\w+)$',cmd,re.M)[:12]
assert routing==[('255','fail'),('11','done'),('10','ph')]+[(str(i),f'p{i}') for i in range(9,0,-1)],routing
labels=re.findall(r'^:(\w+)\s*\nset "PROFILE=([\w]+)"',cmd,re.M)
expected=['01_MUITO_LEVE_FXAA','02_LEVE_MSAA2','03_EQUILIBRADO_MSAA4','04_QUALIDADE_MSAA8','05_MAXIMO_EXPERIMENTAL','07_SOMBRAS_VSM5120','08_SSAA150_MSAA2','09_SOMBRAS_SUAVES','10_INTEGRADO_SUAVE','11_INTEGRADO_HD']
assert dict(labels)==dict(zip([f'p{i}' for i in range(1,10)]+['ph'],expected)),labels
assert all((root/'Perfis'/f'{s}.ini').is_file() for s in expected)
assert 'copy /B /Y "GkarielGraphics.ini" "GkarielGraphics.ini.backup.%N%"' in cmd
print('PASS static selector routing, existing destinations and numbered INI backup')
assert hashlib.sha256((root/'d3d11.dll').read_bytes()).hexdigest()=='d12d42ecdcfde9d84e7631171a506faaac5df054a98c986ff632f61b8de9ecfa'
print('PASS unchanged V027 engine SHA-256')
x=(1440*125+50)//100; y=(900*125+50)//100
m=x*y*4*(3*8+1)+1440*900*4
assert 197 < m/1048576 < 199 and m<384*1048576
print('PASS integrated scale estimate: %.2f MiB + 128 MiB VSM copy (not total VRAM)'%(m/1048576))
ps=(root/'Salvar_Teste.ps1').read_text()
assert '-LiteralPath @($log,$ini)' in ps and 'Get-Process -Name \'SKPeachBall\'' in ps
assert 'Invoke-WebRequest' not in ps and 'Remove-Item' not in ps
print('PASS static collector scope: current log and INI only; no network or deletion')
