'use strict';
const BASE = 'https://control.korea365.org';
const $ = id => document.getElementById(id);
const labels = {queued:'접수 완료',dispatching:'접수 중',dispatch_uncertain:'접수 확인 필요',running:'진행 중',
  published_verified:'공개 발행 확인',draft_verified:'초안 저장 확인',review_required:'출처 검토 필요',
  failed:'작업 중단',verification_required:'결과 확인 필요'};
const terminal = new Set(['published_verified','draft_verified','review_required','failed','verification_required']);
let token = '', sites = [], activeJob = '', timer, busy = false, requestKey = '', submitted = '';
const storage = typeof chrome !== 'undefined' && chrome.storage ? chrome.storage : null;
async function api(path, options = {}) {
  const response = await fetch(`${BASE}/api/wp-click${path}`, {credentials:'omit', redirect:'error', ...options,
    headers:{'Authorization':`Bearer ${token}`, ...options.headers}, signal:AbortSignal.timeout(35000)});
  let data; try {data = await response.json();} catch {throw new Error('발행 서버가 준비되지 않았습니다. 관리자에게 연결 상태를 확인해 주세요.');}
  if (!response.ok) throw new Error(data.error || '요청을 처리할 수 없습니다.');
  return data;
}
function notice(text = '') {$('notice').textContent = text;}
function updateDestination() {
  const site = sites.find(s => s.site_id === $('site').value);
  $('destination').textContent = site ? `${site.label} · ${$('category').value || '카테고리 선택'} · ${$('mode').value === 'publish' ? '공개 발행' : '초안 저장'}` : '발행할 사이트를 선택해 주세요.';
  $('submit').firstChild.textContent = $('mode').value === 'publish' ? '딸깍 · 지금 발행하기 ' : '딸깍 · 초안 만들기 ';
}
function chooseSite() {
  const site = sites.find(s => s.site_id === $('site').value);
  $('category').replaceChildren(new Option('카테고리를 선택하세요',''), ...(site?.categories || []).map(c=>new Option(c,c)));
  updateDestination();
}
async function connect() {
  notice();
  token = $('access-code').value.trim() || token;
  $('connect').disabled = true;
  try {
    const data = await api('/bootstrap'); sites = data.sites;
    $('staff-name').textContent = data.staff.name;
    $('site').replaceChildren(new Option('사이트를 선택하세요',''), ...sites.map(s=>new Option(s.label,s.site_id)));
    $('public-option').disabled = !data.staff.can_publish;
    if (!data.staff.can_publish) $('mode').value = 'draft';
    $('fields').disabled = busy; $('settings').open = false;
    if(submitted){
      try {const saved=JSON.parse(submitted); $('site').value=saved.site_id; chooseSite();
        $('category').value=saved.category; $('keyword').value=saved.keyword;
        $('image-count').value=String(saved.image_count); $('mode').value=saved.publish_mode;
        if(!data.staff.can_publish)$('mode').value='draft'; updateDestination();
      } catch {notice('이전 입력 복원에 실패했습니다. 최근 작업을 확인해 주세요.');}
    }
    if (storage) {
      await storage.local.remove('accessCode'); await storage.session.remove('accessCode');
      await ($('remember').checked ? storage.local : storage.session).set({accessCode:token});
    }
    $('access-code').value = '';
    await loadHistory();
    if (activeJob) await poll();
  } catch (e) {$('fields').disabled = true; $('settings').open = true; notice(e.message);}
  finally {$('connect').disabled = false;}
}
async function loadHistory() {
  const data = await api('/jobs'); $('history-list').replaceChildren();
  for (const job of data.jobs) {
    const button = document.createElement('button'); button.className = 'history-item'; button.type='button';
    const when = document.createElement('span'); when.textContent = new Date(job.created_at).toLocaleString('ko-KR',{timeZone:'Asia/Seoul'});
    const status = document.createElement('small'); status.textContent = labels[job.status] || job.status;
    button.append(when,status); button.addEventListener('click',async()=>{activeJob=job.job_id; busy=true; $('fields').disabled=true; await saveJob(); await poll();});
    $('history-list').append(button);
  }
  if (!data.jobs.length) $('history-list').textContent = '아직 발행 작업이 없습니다.';
}
async function saveJob(){if(storage) await storage.local.set({activeJob,requestKey,submitted});}
async function poll() {
  clearTimeout(timer); if (!activeJob || !token) return;
  try {
    const result = await api(`/jobs/${encodeURIComponent(activeJob)}`);
    $('progress').hidden=false; $('job-state').textContent=labels[result.status] || result.status;
    $('job-message').textContent=result.message || (terminal.has(result.status) ? '처리 결과를 확인해 주세요.' : '창을 닫아도 서버에서 작업을 계속합니다.');
    const complete = ['published_verified','draft_verified'].includes(result.status);
    [...$('stages').children].forEach((el,i)=>{el.className=complete?'done':result.stages?.[['research','write','image','upload','verify'][i]]==='ok'?'done':result.stages?.[['research','write','image','upload','verify'][i]]==='running'?'active':'';});
    const url = result.receipt?.url;
    $('result-link').hidden=true;
    if (complete && url) {
      const parsed=new URL(url);
      if (parsed.protocol==='https:' && sites.some(s=>new URL(s.url).origin===parsed.origin)) {
        $('result-link').href=url; $('result-link').hidden=false;
        $('result-link').textContent= result.status==='draft_verified' ? '워드프레스에서 초안 확인 ↗' : '게시된 글 확인 ↗';
        if(result.status==='draft_verified') $('result-link').href=`${parsed.origin}/wp-admin/post.php?post=${Number(result.receipt.post_id)}&action=edit`;
      }
    }
    $('new-job').hidden=!terminal.has(result.status);
    if (!terminal.has(result.status)) timer=setTimeout(poll,12000);
    else await loadHistory();
  } catch(e){notice(e.message); timer=setTimeout(poll,20000);}
}
$('publish-form').addEventListener('submit',async event=>{
  event.preventDefault(); if(busy) return;
  const payload={site_id:$('site').value,category:$('category').value,keyword:$('keyword').value.trim(),
    image_count:Number($('image-count').value),publish_mode:$('mode').value};
  const encoded=JSON.stringify(payload);
  // Preserve the same key across a network timeout and panel reopen.
  if(submitted && submitted!==encoded){notice('이전 접수 결과가 불확실합니다. 최근 작업을 확인한 뒤 새 글을 시작해 주세요.');return;}
  requestKey ||= crypto.randomUUID(); submitted=encoded; busy=true; $('fields').disabled=true; notice();
  await saveJob();
  try {
    const result=await api('/jobs',{method:'POST',headers:{'Content-Type':'application/json','Idempotency-Key':requestKey},body:encoded});
    activeJob=result.job_id; await saveJob(); await poll();
  } catch(e){busy=false; $('fields').disabled=false; notice(`${e.message}\n다시 누르면 같은 요청을 확인하며 새 작업을 중복 생성하지 않습니다.`);}
});
$('new-job').addEventListener('click',async()=>{clearTimeout(timer);activeJob='';requestKey='';submitted='';busy=false;await saveJob();$('fields').disabled=false;$('progress').hidden=true;notice();});
$('connect').addEventListener('click',connect);
$('site').addEventListener('change',chooseSite);
$('category').addEventListener('change',updateDestination);
$('mode').addEventListener('change',updateDestination);
$('refresh').addEventListener('click',()=>loadHistory().catch(e=>notice(e.message)));
$('logout').addEventListener('click',async()=>{clearTimeout(timer);token='';sites=[];activeJob='';requestKey='';submitted='';busy=false;await saveJob();$('progress').hidden=true;$('fields').disabled=true;$('settings').open=true;$('staff-name').textContent='연결 필요';if(storage){await storage.local.remove('accessCode');await storage.session.remove('accessCode');}notice('이 PC의 연결을 해제했습니다. 접수된 서버 작업은 계속됩니다.');});
(async()=>{
  if(!storage){$('settings').open=true;notice('크롬 확장프로그램으로 설치한 뒤 직원 접속 코드를 연결해 주세요.');return;}
  const local=await storage.local.get(['accessCode','activeJob','requestKey','submitted']);
  const session=await storage.session.get('accessCode'); token=session.accessCode||local.accessCode||'';
  activeJob=local.activeJob||'';requestKey=local.requestKey||'';submitted=local.submitted||'';busy=Boolean(activeJob);
  $('remember').checked=Boolean(local.accessCode);
  if(token)await connect();else $('settings').open=true;
})().catch(e=>notice(e.message));
