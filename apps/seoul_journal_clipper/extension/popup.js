const $ = id => document.getElementById(id);
let tab, mark = {};

async function current() {
  const [r] = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    func: () => document.querySelector("video")?.currentTime ?? null,
  });
  return r.result;
}
const show = () => $("msg").textContent = `시작 ${mark.in?.toFixed(1) ?? "-"}초 · 끝 ${mark.out?.toFixed(1) ?? "-"}초`;

(async () => {
  [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!/^https:\/\/(www\.|m\.)?youtube\.com\/(watch|shorts|live)/.test(tab.url || "")) {
    $("msg").textContent = "YouTube 영상 화면에서 눌러 주세요.";
    document.querySelectorAll("button").forEach(b => b.disabled = true);
    return;
  }
  mark = (await chrome.storage.local.get(tab.url))[tab.url] || {};
  show();
})();

for (const key of ["in", "out"]) {
  $(key).onclick = async () => {
    mark[key] = await current();
    await chrome.storage.local.set({ [tab.url]: mark });
    show();
  };
}

$("send").onclick = async () => {
  try {
    const r = await fetch("http://127.0.0.1:8765/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-SJ": "1" },
      body: JSON.stringify({ url: tab.url, slot: $("slot").value, in: mark.in, out: mark.out }),
    });
    const d = await r.json();
    $("msg").textContent = r.ok ? "담았습니다. 제작실에서 이어서 하세요." : d.error;
  } catch {
    $("msg").textContent = "제작실이 꺼져 있습니다. '제작실 열기.bat'을 실행하세요.";
  }
};
