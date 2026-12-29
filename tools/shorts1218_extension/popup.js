const BRANDS=[
{id:'seoultopik',name:'Seoul TOPIK',purpose:'한국어',a:{tiktok:['@seoultopik','확인'],facebook:['@englishexpress365','기록'],instagram:['@seoultopik1','중복확인'],threads:['@seoultopik365','기록'],x:['@seoultopik','기록'],youtube:['@SEOULTOPIK','확인']}},
{id:'english',name:'English Express',purpose:'영어',a:{tiktok:['@english_express3','중복확인'],facebook:['@englishexpress365','기록'],instagram:['@english_express3','기록'],threads:['@english_sos1','기록'],x:['@english_xpress3','중복확인'],youtube:['@english_express3','확인']}},
{id:'japanese',name:'Japanese Express',purpose:'일본어',a:{tiktok:['@japanese_express1','확인'],facebook:['@japaneseexpress365','기록'],instagram:['@japanese_express365','기록'],threads:['@japanese_express1','기록'],x:['@japanese_xpress','기록'],youtube:['@Japanese_Express','확인']}},
{id:'chinese',name:'Chinese Express',purpose:'중국어',a:{tiktok:['@chinese_express1','확인'],facebook:['@chineseexpress365','기록'],instagram:['@chinese_express1','중복확인'],threads:['@chinese_express1','중복확인'],x:['@chinese_xpress2','기록'],youtube:['@CHINESE_EXPRESS1','확인']}},
{id:'khealth365',name:'K-Health 365',purpose:'건강기능식품',a:{tiktok:['@khealth365','확인'],facebook:['@khealth365','기록'],instagram:['@khealth_365','기록'],threads:['@k_health365','기록'],x:['@khealth365','기록'],youtube:['@khealth365','확인']}},
{id:'kbeauty365',name:'K-Beauty 365',purpose:'뷰티·화장품',a:{tiktok:['@k_beauty365','중복확인'],facebook:['@kbeauty365','기록'],instagram:['@kbeauty365','기록'],threads:['@kbeauty365','기록'],x:['@KBeauty365','기록'],youtube:['@Kbeauty365','확인']}},
{id:'klife365',name:'K-Life 365',purpose:'생활 핫아이템',a:{tiktok:['@klife365','확인'],facebook:['@klife3651','기록'],instagram:['@klife365_kr','기록'],threads:['@chinese_express1','중복확인'],x:['@k_life365','기록'],youtube:['@korealife365','확인']}},
{id:'ktrip365',name:'K-Trip 365',purpose:'호텔·여행 판매',a:{tiktok:['@ktrip365','확인'],facebook:['@ktrip365','기록'],instagram:['@ktrip365','기록'],threads:['@ktrip365','확인'],x:['@KTrip365','기록'],youtube:['@Ktrip365','확인']}},
{id:'kdrama365',name:'K-Drama 365',purpose:'한국 드라마 소개',a:{tiktok:['@koreadrama365','확인'],facebook:['@koreadrama365','기록'],instagram:['@koreadrama365','기록'],threads:['@koreadrama365','기록'],x:['@kdrama_365','기록'],youtube:['@koreadrama365','확인']}},
{id:'globalpick365',name:'Global Pick 365',purpose:'외국인 반응',a:{tiktok:['@globalpick365','확인'],facebook:['@globalpick365','기록'],instagram:['@globalpick365','기록'],threads:['@globalpick365','기록'],x:['@globalpick365','기록'],youtube:['@globalpick365','확인']}},
{id:'seouljournal',name:'서울저널',purpose:'정치 쇼츠·시사',a:{tiktok:['@seouljournal2','중복확인'],facebook:['서울저널','기록'],instagram:['@seouljournal2','기록'],threads:['@seouljournal2','기록'],x:['@seouljournal2','기록'],youtube:['@seouljournal1','확인']}}
];const PS=[['youtube','YouTube'],['tiktok','TikTok'],['instagram','Instagram'],['threads','Threads'],['facebook','Facebook'],['x','X']],$=id=>document.getElementById(id);let queue=[];
const current=()=>BRANDS[+$('brand').value]||BRANDS[0];
function render(){
 const b=current(),snapshot=typeof PUBLISHING_SNAPSHOT==='undefined'?null:PUBLISHING_SNAPSHOT;
 $('accounts').replaceChildren();
 for(const [k,n] of PS){
  const [h,s]=b.a[k],connected=Boolean(snapshot?.accounts?.[b.id]?.[k]);
  const box=document.createElement('div'),name=document.createElement('b'),handle=document.createElement('span'),state=document.createElement('span');
  box.className='acct';name.textContent=n;handle.textContent=h;
  state.className=connected?'ok':s==='중복확인'?'dup':s==='미개설'?'bad':'hold';
  state.textContent=connected?`● 발행 연결 확인 (${snapshot.checked})`:`● ${s==='확인'?'주소 확인':s} · 발행 미확인`;
  box.append(name,handle,state);$('accounts').append(box);
 }
 const counts={확인:0,기록:0,중복확인:0,미개설:0};
 if(typeof MATRIX!=='undefined')for(const row of MATRIX)for(const [key] of MATRIX_PLATFORMS)counts[row.a[key][1]]++;
 $('matrixState').textContent=`${b.name} · ${b.purpose} | 주소 확인 ${counts.확인} · 기록 ${counts.기록} · 중복 ${counts.중복확인} · 미개설 ${counts.미개설}`;
}
function msg(t,c=''){ $('msg').textContent=t;$('msg').className='status '+c }
function paintQ(){
 $('count').textContent=`${queue.length}건`;
 const box=$('queue');box.replaceChildren();
 if(!queue.length){const empty=document.createElement('div');empty.className='hint';empty.textContent='아직 저장된 소재가 없습니다.';box.append(empty);return}
 for(const q of queue.slice().reverse().slice(0,12)){
  const item=document.createElement('div'),title=document.createElement('strong'),meta=document.createElement('small'),breakLine=document.createElement('br');
  item.className='qitem';title.textContent=`${q.brand||''} · ${q.title||'제목 없음'}`;
  meta.textContent=`${Array.isArray(q.platforms)?q.platforms.length:0}개 플랫폼 · ${new Date(q.added).toLocaleString('ko-KR')}`;
  meta.append(breakLine,document.createTextNode(q.url||''));item.append(title,meta);box.append(item);
 }
}
function command(type){const b=current(),url=$('source').value.trim(),topic=$('topic').value.trim()||'제목 미정';const handles=PS.map(([k,n])=>`${n}:${b.a[k][0]}`).join(' | ');return type==='make'?`[쇼츠1218 제작] 브랜드=${b.name} / 주제=${topic} / 원본=${url} / 계정=${handles} / 권한 미확인 계정 공개 금지 / MP4 검수본 생성`:`[쇼츠1218 발행 준비] 브랜드=${b.name} / 주제=${topic} / 원본=${url} / 6플랫폼=${handles} / 검수 완료·승인된 플랫폼만 발행`}
async function copy(t,label){try{await navigator.clipboard.writeText(t);msg(`${label}을 복사했습니다.`,'good')}catch{msg('복사 권한이 없습니다.','warn')}}
$('brand').innerHTML=BRANDS.map((b,i)=>`<option value="${i}">${i+1}. ${b.name} — ${b.purpose}</option>`).join('');
$('brand').onchange=async()=>{await chrome.storage.local.set({brand:+$('brand').value});render()};
$('add').onclick=async()=>{const url=$('source').value.trim();if(!/^https?:\/\//i.test(url)){msg('http 또는 https 원본 링크를 입력하세요.','warn');return}const b=current(),now=new Date().toISOString();if(queue.some(q=>q.brand_id===b.id&&q.url===url)){msg('같은 브랜드와 링크가 이미 있습니다.','warn');return}queue.push({id:'q'+Date.now(),brand:b.name,brand_id:b.id,title:$('topic').value.trim()||b.name,topic:$('topic').value.trim(),channel:b.name,kind:'auto',evidence:'',credit:'',url,platforms:PS.map(x=>x[0]),accounts:b.a,created_at:now,added:now,status:'pending_review'});await chrome.storage.local.set({queue});paintQ();msg('대기열에 저장했습니다. 공개 발행은 하지 않았습니다.','good')};
$('copyMake').onclick=()=>copy(command('make'),'제작 명령문');$('copyPublish').onclick=()=>copy(command('publish'),'발행 준비 명령문');$('review').onclick=()=>chrome.runtime.openOptionsPage();
$('export').onclick=async()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(queue,null,2)],{type:'application/json'}));await chrome.downloads.download({url:u,filename:'shorts1218_queue.json',saveAs:true});msg('대기열 JSON 내보내기를 요청했습니다.','good');setTimeout(()=>URL.revokeObjectURL(u),30000)};
$('clear').onclick=async()=>{if(!queue.length||!confirm('대기열을 모두 비울까요?'))return;queue=[];await chrome.storage.local.set({queue});paintQ();msg('대기열을 비웠습니다.','good')};
(async()=>{const v=await chrome.storage.local.get({queue:[],brand:0});queue=v.queue;$('brand').value=v.brand;render();paintQ();try{const [tab]=await chrome.tabs.query({active:true,currentWindow:true});if(tab?.url?.startsWith('http')){$('source').value=tab.url;$('live').textContent='현재 페이지 연결됨'}}catch{$('live').textContent='링크 직접 입력'}})();

// 0.5.0 PC 즉시 제작: 뷰티·건강·핫아이템만 지원
const PC_ENDPOINT='http://127.0.0.1:12180';
const PC_CATEGORIES={kbeauty365:'beauty',khealth365:'health',klife365:'hotitem'};
let pcSupported=[],pcBusy=false;
async function pcCall(path,options){const r=await fetch(PC_ENDPOINT+path,options);const d=await r.json();if(!r.ok)throw new Error(d.error||r.status);return d}
function pcLabel(s){return ({waiting:'대기 중',making:'제작 중',done:'완성',failed:'실패'})[s]||s||'상태 없음'}
async function refreshPC(){
 const btn=$('pcMake'),out=$('pcStatus');
 try{
  const ping=await pcCall('/ping'); pcSupported=Array.isArray(ping.supported)?ping.supported:[];
  const b=current(),cat=PC_CATEGORIES[b.id],ok=Boolean(cat&&pcSupported.includes(cat));
  btn.disabled=!ok||pcBusy;
  if(!ok){out.textContent=cat?'PC가 이 카테고리를 아직 지원하지 않습니다.':'뷰티·건강·핫아이템에서만 사용 가능';return}
  const jobs=await pcCall('/jobs');const j=jobs.filter(x=>x.category===cat||x.result?.category===cat).at(-1);
  out.textContent=j?`${b.name} · ${pcLabel(j.state)}${j.state==='failed'?' · '+j.error:j.state==='done'?' · 완성본 준비':''}`:'PC 연결됨 · 제작 버튼을 누르세요';
 }catch(e){pcSupported=[];btn.disabled=true;out.textContent='PC 제작 프로그램 꺼짐 · start_oneclick.bat 실행'}
}
$('pcMake').onclick=async()=>{
 if(pcBusy)return;const b=current(),cat=PC_CATEGORIES[b.id],topic=$('topic').value.trim();
 if(!cat){msg('PC 즉시 제작은 뷰티·건강·핫아이템만 지원합니다.','warn');return}
 if(!topic){msg('상품명이나 주제를 먼저 입력하세요.','warn');$('topic').focus();return}
 pcBusy=true;$('pcMake').disabled=true;$('pcStatus').textContent='제작 요청 전송 중…';
 try{const url=$('source').value.trim();await pcCall('/make',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({category:cat,topic,link:/^https:\/\/(link\.)?coupang\.com\//i.test(url)?url:''})});msg(`${b.name} PC 제작을 시작했습니다. 업로드는 하지 않습니다.`,'good');$('pcStatus').textContent='제작 요청 완료 · 진행 상태 확인 중'}catch(e){msg('PC 제작 시작 실패: '+e.message,'warn');$('pcStatus').textContent='PC 제작 요청 실패'}finally{pcBusy=false;await refreshPC()}
};
refreshPC();setInterval(refreshPC,3000);
