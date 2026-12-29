import sys,unittest,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import private_drive_brand_worker as w
class WorkerTests(unittest.TestCase):
 def test_permission_owner_only(self):
  x={'ownedByMe':True,'shared':False,'trashed':False,'parents':['p'],'permissions':[{'type':'user','role':'owner'}]}
  self.assertTrue(w.private(x,'p'))
  x["permissions"].append({'type':'anyone','role':'reader'})
  self.assertFalse(w.private(x,'p'))
 def test_parent_mismatch(self):
  x={'ownedByMe':True,'shared':False,'trashed':False,'parents':['wrong'],'permissions':[{'type':'user','role':'owner'}]}
  self.assertFalse(w.private(x,'p'))
 def test_approval_exact(self):
  j="a"*24;h="b"*64
  raw=json.dumps({'version':1,'job_id':j,'manifest_sha256':h,'authorization':'private_upload_approved','approved_brands':['english']}).encode()
  w.approval(raw,j,'english',h)
  with self.assertRaises(w.Blocked):w.approval(raw,j,'english','c'*64)
  with self.assertRaises(w.Blocked):w.approval(raw,j,'japanese',h)
 def test_no_stage_only_as_approval(self):
  j="a"*24;h="b"*64
  with self.assertRaises(w.Blocked):w.approval(json.dumps({'version':1,'job_id':j,'manifest_sha256':h,'authorization':'private_stage_only_no_social_write','approved_brands':['english']}).encode(),j,'english',h)
 def test_job_uuid_deny_path(self):
  self.assertFalse(w.job_ok('../private'))
if __name__=="__main__":unittest.main()
