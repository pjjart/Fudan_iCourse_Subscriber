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
 assert os.environ['COURSE_IDS']=='38931'
 report('Stage: campus login')
 v=WebVPNSession()
 v.login()
 report('Stage: course login')
 v.authenticate_icourse()
 c=ICourseClient(v)
 report('Stage: check lecture')
 items=c.get_course_detail('38931')['lectures']
 matches=[x for x in items if x['date']=='2026-12-23' and x['has_playback']]
 report('Eligible lectures: '+str(len(matches)))
 assert len(matches)==1
 sid=str(matches[0]['sub_id'])
 url=c.get_video_url('38931',sid)
 assert url
 report('Stage: audio stream')
 url,headers=c.get_stream_params(url)
 model=Transcriber()
 report('Stage: full audio ASR')
 text,segments=model.transcribe_url(url,http_headers=headers)
 assert segments and text
 report('ASR duration %.1f last speech %.1f chars %d'%(model._last_duration,segments[-1]['end_ms']/1000,len(text)))
 data=json.dumps(dict(date='2026-12-23',course='38931',sub_id=sid,duration=model._last_duration,segments=segments),ensure_ascii=False).encode()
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
