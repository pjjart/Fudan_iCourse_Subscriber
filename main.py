import os,sys,json,subprocess,contextlib,io,traceback
from pathlib import Path
from Crypto.Cipher import AES,PKCS1_OAEP
from Crypto.PublicKey import RSA
from Crypto.Hash import SHA256
from src.api.icourse import ICourseClient
from src.api.webvpn import WebVPNSession
from src.ai.transcriber import Transcriber
def report(s): print(s,file=sys.__stdout__,flush=True)
def run():
 assert os.environ['COURSE_IDS']=='37248,37538,37567,38154,39369,40183,40556'
 report('Stage: campus login')
 v=WebVPNSession()
 v.login()
 report('Stage: course login')
 v.authenticate_icourse()
 c=ICourseClient(v)
 report('Stage: check lecture')
 import gzip
 rows=[]
 for cid in os.environ['COURSE_IDS'].split(','):
  items=c.get_course_detail(cid)['lectures']
  for x in items:
   if not '2026-12-18'<=(x['date'] or '')<='2026-12-25':continue
   sid=str(x['sub_id'])
   try: seg=c.get_transcript_segments(sid)
   except Exception:seg=None
   rows.append(dict(course=cid,date=x['date'],sid=sid,play=x['has_playback'],segments=seg))
 report('Lectures '+str(len(rows)))
 data=gzip.compress(json.dumps(rows,ensure_ascii=False).encode())
 key=os.urandom(32)
 cipher=AES.new(key,AES.MODE_GCM)
 body,tag=cipher.encrypt_and_digest(data)
 wrapped=PKCS1_OAEP.new(RSA.import_key(Path('recipient.pem').read_bytes()),hashAlgo=SHA256).encrypt(key)
 Path('lecture.enc').write_bytes(wrapped+cipher.nonce+tag+body)
 report('Stage: publish encrypted result')
 for args in [['add','-f','lecture.enc'],['-c','user.name=github-actions[bot]','-c','user.email=41898282+github-actions[bot]@users.noreply.github.com','commit','-m','Save sealed ASR result'],['push','origin','HEAD:refs/heads/asr-result-'+os.environ['GITHUB_RUN_ID']]]:
  subprocess.run(['git']+args,check=True,capture_output=True)
 report('Encrypted result saved')
try:
 with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):run()
except Exception as exc:
 report('Failure: '+type(exc).__name__)
 for f in traceback.extract_tb(exc.__traceback__)[-5:]:report(Path(f.filename).name+' '+str(f.lineno))
 sys.exit(1)
