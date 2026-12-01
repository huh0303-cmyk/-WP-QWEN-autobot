/* Status is produced by the credential audit; static Pages never holds tokens. */
(function () {
  const section = document.getElementById('social-section-youtube');
  if (!section) return;
  const panel = document.createElement('div');
  panel.id = 'youtube-workflow-panel';
  panel.style.cssText = 'padding:14px;margin:12px 0;background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px';
  const title = document.createElement('strong');
  title.textContent = '유튜브 인증·비공개 업로드 점검';
  panel.append(title);
  const note = document.createElement('p');
  note.textContent = '등록 23채널과 별도 SEOUL JOURNAL의 인증 결과를 표시합니다. 아직 점검하지 않은 채널은 성공으로 계산하지 않습니다. 비공개 시험은 원본 색상표·무음 4초 영상이며, 실제 콘텐츠 제작 검증과 구분합니다.';
  panel.append(note);
  const base = 'https://github.com/huh0303-cmyk/-WP-QWEN-autobot/actions/workflows/';
  for (const [text, file] of [['전체 인증 감시·비공개 배치 ↗', 'youtube-fleet-watchdog.yml'], ['핵심 인증·개별 시험 ↗', 'youtube-ten-auth-preflight.yml'], ['실제 콘텐츠 제작·비공개 업로드 열기 ↗', 'youtube-github-worker.yml']]) {
    const link = document.createElement('a');
    link.className = 'publish-link'; link.href = base + file;
    link.target = '_blank'; link.rel = 'noopener noreferrer';
    link.textContent = text; link.style.marginRight = '8px';
    panel.append(link);
  }
  const help = document.createElement('p');
  help.textContent = 'GitHub 로그인 후 Run workflow에서 실행합니다. 시험은 mode=private_canary와 비공개 업로드 확인을 선택하세요. 실제 제작은 upload_privacy=private를 유지하세요. 공개 발행은 콘텐츠별 기존 승인이 필요합니다.';
  panel.append(help);
  const summary = document.createElement('p');
  summary.id = 'youtube-workflow-summary'; summary.textContent = '점검 결과를 불러오는 중…';
  panel.append(summary);
  const list = document.createElement('ul'); panel.append(list);
  section.insertBefore(panel, section.querySelector('.table-wrap'));
  const statuses = {verified: '검증 완료', blocked: '차단', reconciliation_required: '확인 후 재개 필요', running: '진행 중'};
  const stages = {oauth: 'OAuth 인증', identity_verified: '채널·업로드 권한 확인', render: '시험 영상 제작', upload_attempted: '업로드 시도 기록', uploaded_private: '비공개 업로드 후 확인 중', post_upload_verified: '비공개·채널·처리 완료 확인', production_running: '콘텐츠 제작 진행 중', production_finished: '콘텐츠 작업 종료'};
  const errors = {invalid_grant: '토큰 만료·취소 또는 클라이언트 불일치: 해당 채널 재인증 필요', invalid_client: 'OAuth 클라이언트 설정 확인 필요', unauthorized_client: '토큰과 OAuth 클라이언트 조합 확인 필요', missing_credentials: '기존 자격증명 설정 누락', channel_identity_mismatch: '대상 채널 불일치', identity_scope_or_api_rejected: '채널 조회 권한 또는 API 접근 확인 필요', upload_scope_unverified: '업로드 권한 확인 필요'};
  function add(row, kind) {
    const li = document.createElement('li');
    let text = (row.display_name || row.channel_key) + (row.handle ? ' (' + row.handle + ')' : '') + ' · ' + kind + ' · ' + (statuses[row.status] || '확인 필요') + ' · ' + (stages[row.stage] || '단계 확인 필요');
    if (row.error_code) text += ' · ' + (errors[row.error_code] || '오류 격리됨: 실행 기록에서 확인');
    li.textContent = text + ' · ' + new Date(row.checked_at).toLocaleString('ko-KR', {timeZone: 'Asia/Seoul'}) + ' KST';
    if (/^https:\/\/github\.com\/huh0303-cmyk\/-WP-QWEN-autobot\/actions\/runs\/\d+$/.test(row.run_url || '')) {
      const a = document.createElement('a'); a.href = row.run_url; a.textContent = ' 실행 증거 ↗';
      a.target = '_blank'; a.rel = 'noopener noreferrer'; li.append(a);
    }
    li.style.color = row.status === 'verified' ? '#166534' : (row.status === 'blocked' || row.status === 'reconciliation_required' ? '#b91c1c' : '#854d0e');
    if (/^[A-Za-z0-9_-]{11}$/.test(row.video_id || '')) {
      const v = document.createElement('a'); v.href = 'https://www.youtube.com/watch?v=' + row.video_id;
      v.textContent = ' 비공개 영상 ' + row.video_id + ' ↗'; v.target = '_blank'; v.rel = 'noopener noreferrer'; li.append(v);
    }
    list.append(li);
  }
  async function refresh() {
    try {
      const response = await fetch('youtube_workflow_status.json?' + Date.now(), {cache: 'no-store'});
      if (!response.ok) throw new Error('unavailable');
      const data = await response.json();
      let additional = [];
      try {
        const extra = await fetch('youtube_additional_auth_status.json?' + Date.now(), {cache: 'no-store'});
        if (extra.ok) additional = (await extra.json()).channels || [];
      } catch (_) { /* Missing supplementary evidence never implies success. */ }
      const channels = Object.values(data.channels || {}), checks = Object.values(data.private_checks || {});
      const overrides = Object.values(data.additional_channels || {});
      additional = Array.from(new Map([...additional, ...overrides, ...Object.values(data.language_channels || {})].map(row => [row.channel_id, row])).values());
      list.replaceChildren();
      summary.textContent = '핵심 인증 ' + channels.filter(r => r.status === 'verified').length + '/' + channels.length + '채널 · 추가 인증 ' + additional.filter(r => r.status === 'verified').length + '/' + additional.length + '채널 · 미점검 ' + Math.max(0, 24 - channels.length - additional.length) + '채널 · 비공개 시험 검증 ' + checks.filter(r => r.status === 'verified' && r.privacy_status === 'private').length + '건 · 기록 갱신 ' + new Date(data.updated_at).toLocaleString('ko-KR', {timeZone: 'Asia/Seoul'}) + ' KST';
      channels.forEach(r => add(r, '인증')); checks.forEach(r => add(r, '비공개 시험'));
      additional.forEach(r => add(r, '별도 인증'));
      Object.values(data.production || {}).forEach(r => add(r, r.privacy_status === 'public' ? '공개 콘텐츠' : (r.privacy_status === 'private' ? '비공개 콘텐츠' : '콘텐츠 제작')));
    } catch (_) { summary.textContent = '점검 기록을 읽지 못했습니다. GitHub 실행 증거를 확인하세요. 인증·업로드 성공으로 간주하지 않습니다.'; }
  }
  refresh(); setInterval(refresh, 60000);
})();
