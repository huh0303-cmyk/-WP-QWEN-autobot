// accounts.js 의 66칸을 콘솔에 반영하고, matrix.html 에서는 표를 그립니다.
(() => {
  if (typeof BRANDS !== "undefined") {
    for (const b of BRANDS) {
      const m = MATRIX.find(r => r.id === b.id);
      if (m) Object.assign(b.a, m.a);
    }
    render();
    const open = document.createElement("button");
    open.className = "btn ghost";
    open.style.cssText = "width:100%;margin-top:10px";
    open.textContent = "66칸 전체 계정표 보기";
    open.onclick = () => chrome.tabs.create({ url: chrome.runtime.getURL("matrix.html") });
    document.getElementById("accounts").after(open);
    return;
  }
  const table = document.getElementById("matrix");
  const cell = (tag, text, cls) => {
    const e = document.createElement(tag);
    e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  const head = table.insertRow();
  head.append(cell("th", "브랜드"));
  for (const [, label] of MATRIX_PLATFORMS) head.append(cell("th", label));
  const count = {};
  for (const r of MATRIX) {
    const tr = table.insertRow();
    tr.append(cell("th", r.name));
    for (const [key] of MATRIX_PLATFORMS) {
      const [handle, state] = r.a[key];
      count[state] = (count[state] || 0) + 1;
      const connected = Boolean(PUBLISHING_SNAPSHOT.accounts[r.id]?.[key]);
      const td = cell("td", handle, connected ? "ok" : { "확인": "rec", "기록": "rec", "중복확인": "dup", "미개설": "none" }[state]);
      td.append(cell("small", connected ? "발행 연결 확인 (" + PUBLISHING_SNAPSHOT.checked + ")" : (state === "확인" ? "주소 확인" : state) + " · 발행 미확인"));
      tr.append(td);
    }
  }
  document.getElementById("total").textContent =
    "총 " + MATRIX.length * MATRIX_PLATFORMS.length + "칸 · " + Object.entries(count).map(([k, v]) => (k === "확인" ? "주소 확인" : k) + " " + v).join(" · ") + " · 발행 연결 스냅샷 " + Object.values(PUBLISHING_SNAPSHOT.accounts).reduce((n, a) => n + Object.keys(a).length, 0);
})();

// 상단 연결 표시: 현재 탭 종류와 상관없이 PC 상태를 보여준다.
(() => {
  const live = document.getElementById('live');
  if (!live) return;
  const check = async () => {
    try {
      const r = await fetch('http://127.0.0.1:12180/ping', { signal: AbortSignal.timeout(3000) });
      if (!r.ok) throw 0;
      live.textContent = '\uD83D\uDFE2 PC \uC5F0\uACB0\uB428';
      live.style.color = '#21c58b';
    } catch (e) {
      live.textContent = '\uD83D\uDD34 PC \uD504\uB85C\uADF8\uB7A8 \uAEBC\uC9D0';
      live.style.color = '#ff6b7a';
    }
  };
  check();
  setInterval(check, 5000);
})();
