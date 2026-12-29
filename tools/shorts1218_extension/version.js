// 검수 화면 버전은 설치된 확장 프로그램 manifest에서 읽습니다.
(function(){const el=document.getElementById('ver');if(el)el.textContent='v'+chrome.runtime.getManifest().version;})();
