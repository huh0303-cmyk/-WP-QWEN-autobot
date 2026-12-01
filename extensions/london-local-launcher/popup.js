const button=document.getElementById('open');
button.addEventListener('click',()=>{
 button.disabled=true;
 document.getElementById('status').textContent='실행기를 시작하고 있습니다…';
 chrome.runtime.sendNativeMessage('org.korea365.london_publisher',{action:'open'},reply=>{
  const error=chrome.runtime.lastError;
  document.getElementById('status').textContent=error ? '연결되지 않았습니다. 압축을 푼 설치 폴더에서 INSTALL.bat을 실행하고 다시 시도하세요.' : reply?.ok ? '콘솔을 열었습니다. 열린 브라우저에서 진행하세요.' : '실행 실패: '+(reply?.error||'실행기를 다시 설치하세요.');
  button.disabled=false;
 });
});
