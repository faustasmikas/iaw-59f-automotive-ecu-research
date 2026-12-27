"""Reproduce the 1812 study in a temporary directory, then compare the results."""
from pathlib import Path
import tempfile, hashlib, subprocess, sys, shutil, os, zipfile
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
EXPECTED='f5048650dfd7da95bc83d9b1b81431d764a47cebd2cacb7dd44f6b241ffec61e'
def digest(p):
 return hashlib.sha256(p.read_bytes()).hexdigest()
def check(tmp):
 env=dict(os.environ, IAW_REFERENCE_ROOT=str(tmp), PYTHONUTF8='1', PYTHONHASHSEED='0')
 def run(*cmd):
  subprocess.run([sys.executable,'-B',*map(str,cmd)],env=env,cwd=HERE,check=True)
 inputs=HERE/'Inputs.zip'
 if digest(inputs)!=EXPECTED:raise SystemExit('Study input archive has changed.')
 with zipfile.ZipFile(inputs) as z:
  for member in z.infolist():
   dst=(tmp/member.filename).resolve()
   if tmp not in dst.parents:raise SystemExit('Unexpected input path.')
   dst.parent.mkdir(parents=True,exist_ok=True)
   dst.write_bytes(z.read(member))
 group=tmp/'IAW_Flash_BIN/59F/304KiB'
 ref=PROJECT/'Reference/IAW59F_M3_HW303_1812-0MZ_71736339.bin'
 shutil.copyfile(ref,group/ref.name)
 out=tmp/'HW303_1812'
 (out/'Evidence').mkdir(parents=True)
 for name in ['make_xdf.py','verify.py']:
  shutil.copyfile(PROJECT/name,out/name)
 for script in ('catalog.py','evidence.py',out/'make_xdf.py','explorer.py'):
  run(script)
 run(out/'verify.py',*sorted(group.glob('*HW303*.bin')))
 outputs=sorted([p for p in out.rglob('*') if p.is_file() and p.suffix in ('.csv','.html','.xdf')])
 expected=sorted([p.relative_to(PROJECT)for p in PROJECT.rglob('*') if p.is_file() and p.suffix in ('.csv','.html','.xdf') and HERE not in p.parents])
 mismatch=[str(p.relative_to(out))for p in outputs if not (PROJECT/p.relative_to(out)).exists() or digest(p)!=digest(PROJECT/p.relative_to(out))]
 if mismatch or [p.relative_to(out)for p in outputs]!=expected:raise SystemExit('Output set or file mismatch. Check '+str(mismatch))
 print('Rebuild passed. All',len(outputs),'generated files match byte for byte.')
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as work:check(Path(work).resolve())
