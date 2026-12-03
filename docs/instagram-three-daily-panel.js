/* Dated, exact-account readiness; a schedule or identity check is not publication. */
(async function () {
  const anchor=document.getElementById('social-meta-instagram');
  if(!anchor)return;
  const panel=document.createElement('div');
  panel.style.cssText='margin:10px 0;padding:12px;background:#fff;border:1px solid #d8b4fe;border-radius:8px';
  anchor.after(panel);
  try {
    const response=await fetch('instagram_three_daily_status.json?'+Date.now(),{cache:'no-store'});
    if(!response.ok)throw new Error('status unavailable');
    const data=await response.json();
    const title=document.createElement('strong');title.textContent='영어 · 일본어 · 중국어 매일 1강 발행';panel.append(title);
    const meta=document.createElement('p');
    const stale=!data.checked_at_kst || Date.now()-Date.parse(data.checked_at_kst)>36*3600000;
    meta.textContent=(stale?'점검 기록이 오래되었습니다. ':'')+'최근 점검: '+(data.checked_at_kst||'미확인')+' · 주말 포함 · 인증 확인과 실제 게시를 구분합니다.';
    panel.append(meta);
    const labels={AUTH_REJECTED:'인증 재연결 필요',MISSING_CREDENTIALS:'계정 연결 필요',IDENTITY_VERIFIED:'계정 인증 확인',IDENTITY_OR_API_ERROR:'계정/API 확인 필요',CHECK_FAILED:'점검 실패'};
    const publication={PUBLISHED:'게시 URL 확인',NO_PUBLICATION_RECEIPT:'오늘 게시 영수증 없음',ATTEMPT_RESERVED:'발행 확인 대기',NEEDS_RECONCILIATION:'발행 결과 재확인 필요',SCHEDULED:'예약됨 · 게시 전'};
    for(const row of data.accounts||[]){
      const line=document.createElement('p');
      line.textContent='@'+row.expected_handle+' · '+(labels[row.status]||'상태 확인 필요')+' · 오늘 '+row.slot_kst+' KST · '+(publication[row.publication_status]||row.publication_status);
      line.style.color=row.identity_verified?'#334155':'#b91c1c';
      if(row.publication_status==='PUBLISHED' && row.public_url){
        const url=new URL(row.public_url);
        if(url.protocol==='https:' && ['instagram.com','www.instagram.com'].includes(url.hostname)){
          const link=document.createElement('a');link.href=url.href;link.textContent=' 게시물 열기';link.target='_blank';link.rel='noopener noreferrer';line.append(link);
        }
      }
      panel.append(line);
    }
  }catch(error){panel.textContent='영어·일본어·중국어 매일 발행 상태를 확인할 수 없습니다.';}
})();
