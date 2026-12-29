import os,sys,unittest,tempfile,hashlib,json,subprocess
from pathlib import Path
from unittest.mock import patch
from scripts import youtube_brand_batch as b
class R:
 def __init__(self,j=None,ok=True,headers=None):self.j=j or {};self.ok=ok;self.headers=headers or {}
 def json(self):return self.j
class Fake:
 def __init__(self,uid,duplicate=False):self.uid=uid;self.calls=[];self.duplicate=duplicate
 def post(self,url,**kw):
  self.calls.append(('post',url))
  if url==b.TOKEN:return R({'access_token':'FAKE','scope':'https://www.googleapis.com/auth/youtube.upload'})
  assert url==b.UPLOAD;assert kw['json']['status']['privacyStatus']=='private'
  return R(headers={'Location':'https://www.googleapis.com/upload/youtube/v3/videos?upload_id=fake'})
 def get(self,url,**kw):
  self.calls.append(('get',url))
  if url.endswith('/channels'):return R({'items':[{'id':self.uid,'contentDetails':{'relatedPlaylists':{'uploads':'UU_TEST'}}}]})
  if url.endswith('/playlistItems'):return R({'items':[{'snippet':{'description':'[LONDON-BATCH:'+self.uid+':'+self.duplicate+']'}}]} if self.duplicate else {'items':[]})
  return R({'items':[{'id':'ABCDE123456','snippet':{'channelId':self.uid},'status':{'privacyStatus':'private'},'processingDetails':{'processingStatus':'succeeded'}}]})
 def put(self,url,**kw):self.calls.append(('put',url));return R({'id':'ABCDE123456'})
class TestBatch(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name);self.media=self.p/'x.mp4';self.media.write_bytes(b'test media')
  self.row={'brand':'english','channel_id':b.REGISTRY['english'][0],'media_path':'x.mp4','sha256':b.sha_file(self.media),'title':'title','description':'desc','rights_confirmed':True,'rights_evidence':'owner source','legacy_duplicate_checked':True,'made_for_kids':False}
  self.m=self.p/'m.json';self.m.write_text(json.dumps({'version':1,'items':[self.row]}))
 def tearDown(self):self.t.cleanup()
 def row_obj(self):
  with patch.object(b,'inspect_video'):return b.plan(self.m)[1][0]
 def credentials(self):return patch.dict(os.environ,{f'YOUTUBE_OAUTH_{k}_LANGUAGE_EN':'test' for k in ['CLIENT_ID','CLIENT_SECRET','REFRESH_TOKEN']})
 def test_plan_default(self):
  self.assertEqual(self.row_obj()['channel_id'],self.row['channel_id'])
 def test_wrong_brand(self):
  self.row['channel_id']='wrong';self.m.write_text(json.dumps({'version':1,'items':[self.row]}))
  with self.assertRaisesRegex(b.Blocked,'wrong_channel_id'):self.row_obj()
 def test_bad_hash(self):
  self.media.write_bytes(b'changed')
  with self.assertRaisesRegex(b.Blocked,'hash_mismatch'):self.row_obj()
 def test_wrong_identity(self):
  f=Fake('wrong')
  with self.credentials(),self.assertRaisesRegex(b.Blocked,'channel_identity_mismatch'):b.execute_one(self.row_obj(),self.p/'state',f)
  self.assertFalse(any(url==b.UPLOAD for _,url in f.calls))
 def test_remote_duplicate(self):
  f=Fake(self.row['channel_id'],self.row['sha256'])
  with self.credentials(),self.assertRaisesRegex(b.Blocked,'remote_duplicate'):b.execute_one(self.row_obj(),self.p/'state',f)
  self.assertFalse(any(url==b.UPLOAD for _,url in f.calls))
 def test_success_and_repeat(self):
  f=Fake(self.row['channel_id'])
  with self.credentials():
   v=b.execute_one(self.row_obj(),self.p/'state',f)
   self.assertEqual(v['status'],'private_verified')
   with self.assertRaisesRegex(b.Blocked,'local_duplicate'):b.execute_one(self.row_obj(),self.p/'state',f)
  self.assertEqual(sum(url==b.UPLOAD for _,url in f.calls),1)
 def test_wrong_privacy(self):
  self.row['privacy']='public';self.m.write_text(json.dumps({'version':1,'items':[self.row]}))
  with self.assertRaisesRegex(b.Blocked,'privacy_not_private'):self.row_obj()
 def test_execution_requires_approval(self):
  with patch.object(b,'inspect_video'),patch.object(sys,'argv',['x','--manifest',str(self.m),'--state-dir',str(self.p/'state'),'--execute-private']),patch.object(b,'execute_one') as live:
   self.assertEqual(b.main(),2);live.assert_not_called()
if __name__=='__main__':unittest.main()
