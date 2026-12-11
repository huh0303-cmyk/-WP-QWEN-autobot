// Bookmarklet logic: with a saved draft open in https://<blog>.tistory.com/manage/newpost/,
// set 공개 + 예약 + the planned date/time for that title. It never presses the publish button.
(async () => {
  const URL_ = window.__scheduleUrl ||
    'https://raw.githubusercontent.com/huh0303-cmyk/-WP-QWEN-autobot/main/data/tistory-week/SCHEDULE.json';
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const need = sel => { const e = document.querySelector(sel); if (!e) throw new Error('화면에서 못 찾음: ' + sel); return e; };
  const setValue = (el, v) => {
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set.call(el, v);
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
  };
  const done = (msg, alertUser) => { window.__tistoryResult = msg; if (alertUser && !window.__quiet) alert(msg); return msg; };
  try {
    const blog = location.hostname.split('.')[0];
    const title = need('#post-title-inp').value.trim();
    const rows = await (await fetch(URL_, { cache: 'no-store' })).json();
    const row = rows.find(r => r.blog === blog && r.title.trim() === title);
    if (!row) throw new Error('예약표에 없는 제목입니다: ' + title);
    const [day, time] = row.scheduled_at_kst.split(' ');
    if (new Date(`${day}T${time}:00+09:00`) < new Date(Date.now() + 10 * 60000))
      throw new Error('예정 시각이 지났습니다. 시간을 직접 고르세요: ' + row.scheduled_at_kst);

    need('#publish-layer-btn').click();
    await sleep(900);
    need('#open20').click();
    [...document.querySelectorAll('button.btn_date')].find(b => b.textContent.trim() === '예약').click();
    await sleep(500);
    const [y, m, d] = day.split('-').map(Number);
    need('button.btn_reserve').click();
    await sleep(400);
    for (let i = 0; i < 3 && !need('.box_calendar .txt_calendar').textContent.includes(`${y}년 ${m}월`); i++) {
      need('.box_calendar .btn_next').click();
      await sleep(300);
    }
    if (!need('.box_calendar .txt_calendar').textContent.includes(`${y}년 ${m}월`)) throw new Error('예약 월 선택 실패');
    const dayButton = [...document.querySelectorAll('.box_calendar button.btn_day')]
      .find(b => !b.disabled && Number(b.textContent.trim()) === d);
    if (!dayButton) throw new Error('예약 날짜 선택 실패: ' + day);
    dayButton.click();
    await sleep(300);
    const [hh, mm] = time.split(':');
    setValue(need('#dateHour'), hh);
    setValue(need('#dateMinute'), mm);
    await sleep(300);
    const shown = need('button.btn_reserve').textContent.trim();
    if (shown !== day || Number(need('#dateHour').value) !== Number(hh) || Number(need('#dateMinute').value) !== Number(mm))
      throw new Error(`예약 시각 불일치: ${shown} ${need('#dateHour').value}:${need('#dateMinute').value}`);
    return done(`예약 설정 완료: ${row.scheduled_at_kst}. 발행 버튼만 누르세요.`, false);
  } catch (error) {
    return done('중단: ' + error.message, true);
  }
})();
