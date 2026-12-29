// 툴바 아이콘을 누르면 콘솔 창(작은 독립 창)을 연다. 이미 열려 있으면 그 창을 앞으로 가져온다.
const CONSOLE_URL = chrome.runtime.getURL("popup.html");

chrome.action.onClicked.addListener(async () => {
  const wins = await chrome.windows.getAll({ populate: true });
  for (const w of wins) {
    if ((w.tabs || []).some((t) => t.url === CONSOLE_URL)) {
      await chrome.windows.update(w.id, { focused: true });
      return;
    }
  }
  // 콘솔은 주소창·탭 없이 떠 있는 독립 창으로 연다(420x590 팝업 본문에 맞춘 크기)
  await chrome.windows.create({ url: CONSOLE_URL, type: "popup", width: 460, height: 680 });
});
