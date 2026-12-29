const $=id=>document.getElementById(id);
let man=null,mp4=null,videoURL=null,verified=false,videoReady=false,token=0,manifestToken=0,writing=false,queue=[];
function show(view){$("queueView").hidden=view!=="queue";$("reviewView").hidden=view!=="review";$("queueTab").classList.toggle("active",view==="queue");$("reviewTab").classList.toggle("active",view==="review");}
$("queueTab").onclick=()=>show("queue");$("reviewTab").onclick=()=>show("review");
function status(text,kind=""){ $("status").textContent=text;$("status").className="status"+(kind?" "+kind:"");}
const politicsRoute=m=>m?.format==="politics"||m?.category==="politics";
const privateRouteOK=m=>!politicsRoute(m)||(m.channel_alias==="seouljournal"&&m.channel_id==="UChRUdHZlXSjftAqBtdDNEWA"&&m.visibility==="private"&&m.original_audio===true);
function controls(){ $("ok").disabled=writing||!verified||!videoReady||Boolean(man?.test_tts)||man?.status!=="draft-private-only"||!privateRouteOK(man);$("no").disabled=writing||!man||!verified; }
function renderMetadata(){
 $("meta").replaceChildren();$("raw").hidden=!man;$("info").textContent=man?JSON.stringify(man,null,2):"";
 if(!man)return;const rows=[["제목",man.title||"제목 없음"],["포맷",man.format||"-"],["길이",(man.dur??man.out_seconds??"-")+"초"],["해상도",man.size?.join?.(" × ")||((man.w&&man.h)?man.w+" × "+man.h:"-")],["음성",man.test_tts?"시험용 음성 (승인 불가)":Array.isArray(man.tts)?man.tts.join(", "):man.original_audio?"원음":"-"],["상태",String(man.status||"-")],["발행 대상",politicsRoute(man)?"서울저널 (@seouljournal) · 비공개 전용":man.channel||"-"]];
 for(const [key,value] of rows){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=key;dd.textContent=value;$("meta").append(dt,dd);}
}
async function verify(){
 const id=++token;verified=false;controls();$("decision").textContent="";
 if(!mp4||!man){status("MP4와 manifest를 모두 선택하세요.");return;}
 if(!/^[a-fA-F0-9]{64}$/.test(String(man.sha256||""))){status("manifest의 SHA-256 값이 올바르지 않습니다.","bad");return;}
 try{status("영상 파일과 manifest 일치 여부 확인 중…");
 const digest=await crypto.subtle.digest("SHA-256",await mp4.arrayBuffer());if(id!==token)return;
 const hex=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,"0")).join("");
 if(hex!==man.sha256.toLowerCase()){status("선택한 MP4가 manifest와 일치하지 않습니다.","bad");return;}
 verified=true;
 if(man.test_tts)status("파일 일치 · 시험용 음성은 승인할 수 없습니다.","bad");
 else if(man.status!=="draft-private-only")status("파일 일치 · 비공개 초안 상태가 아닙니다.","bad");
 else if(!privateRouteOK(man))status("서울저널 비공개·원음 대상 불일치.","bad");
 else status("파일 일치 확인 · 재생 검수 후 승인할 수 있습니다.","good");
 }catch(e){if(id===token)status("영상 확인 실패: "+e.message,"bad");}finally{if(id===token)controls();}
}
$("mp4").onchange=()=>{mp4=$("mp4").files[0]||null;videoReady=false;verified=false;if(videoURL)URL.revokeObjectURL(videoURL);videoURL=null;$("v").removeAttribute("src");$("v").load();$("v").hidden=!mp4;$("previewEmpty").hidden=Boolean(mp4);$("videoInfo").textContent=mp4?mp4.name+" · "+(mp4.size/1024/1024).toFixed(1)+" MB":"";if(mp4){videoURL=URL.createObjectURL(mp4);$("v").src=videoURL;}verify();};
$("v").onloadeddata=()=>{videoReady=true;controls();};$("v").onerror=()=>{videoReady=false;controls();if(mp4)$("decision").textContent="영상을 재생할 수 없어 승인하지 못합니다.";};
$("man").onchange=async()=>{man=null;verified=false;const id=++manifestToken;++token;controls();renderMetadata();try{const f=$("man").files[0];if(f){const parsed=JSON.parse(await f.text());if(id!==manifestToken)return;if(!parsed||typeof parsed!=="object"||Array.isArray(parsed))throw Error("manifest 객체가 아닙니다.");man=parsed;}renderMetadata();verify();}catch(e){if(id===manifestToken){status("manifest 읽기 실패: "+e.message,"bad");controls();}}};
async function decide(s){
 if(writing||!verified||!man||(s==="approved"&&(!videoReady||man.test_tts||man.status!=="draft-private-only"||!privateRouteOK(man))))return;
 writing=true;controls();const reviewed=man;try{const {reviews=[]}=await chrome.storage.local.get({reviews:[]});const previous=reviews.filter(r=>r.sha256===reviewed.sha256).at(-1);const note=$("note").value.trim();if(previous&&previous.status===s&&(previous.note||"")===note){$("decision").textContent="이미 같은 내용으로 기록되었습니다.";return;}reviews.push({sha256:reviewed.sha256,title:reviewed.title,channel:reviewed.channel||"",channel_alias:reviewed.channel_alias||"",channel_id:reviewed.channel_id||"",visibility:"private",status:s,at:new Date().toISOString(),note});await chrome.storage.local.set({reviews});$("decision").textContent=s==="approved"?"비공개 업로드 승인 기록 완료. 정확한 채널 발행 요청 확인 중.":"반려 기록 완료.";
 if(s==="approved"&&politicsRoute(reviewed)){
  const r=await fetch("http://127.0.0.1:12180/politics/approve",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({sha256:reviewed.sha256})});const task=await r.json();if(!r.ok)throw Error(task.error||r.status);
  $("decision").textContent="승인 기록 · 비공개 발행 확인 요청 "+task.id+" (완료 아님).";
 }
 }catch(e){$("decision").textContent="기록 실패: "+e.message;}finally{writing=false;controls();}
}
$("ok").onclick=()=>decide("approved");$("no").onclick=()=>decide("rejected");
async function download(data,filename){let u;try{u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));await chrome.downloads.download({url:u,filename,saveAs:true});}catch(e){alert("내보내기 실패: "+e.message);}finally{if(u)setTimeout(()=>URL.revokeObjectURL(u),60000);}}
$("exp").onclick=async()=>download(await chrome.storage.local.get({reviews:[],queue:[]}),"shorts1218_reviews.json");$("queueExport").onclick=async()=>download((await chrome.storage.local.get({queue:[]})).queue,"shorts1218_queue.json");
const hasRights=x=>Boolean(x.kind&&x.kind!=="auto"&&x.evidence);
function renderQueue(){
 $("queueCount").textContent=queue.length;$("queueExport").disabled=!queue.length;$("q").replaceChildren();const term=$("search").value.trim().toLowerCase(),filter=$("filter").value;
 const filtered=queue.filter(x=>[x.title,x.topic,x.channel,x.url].join(" ").toLowerCase().includes(term)&&(filter==="all"||(filter==="recorded"?hasRights(x):!hasRights(x))));
 if(!filtered.length){const p=document.createElement("div");p.className="empty";p.textContent=queue.length?"조건에 맞는 항목이 없습니다.":"아직 대기열이 비어 있습니다. 확장 팝업에서 소재를 추가하세요."; $("q").append(p);return;}
 for(const x of filtered){const item=document.createElement("article"),content=document.createElement("div"),name=document.createElement("strong"),badge=document.createElement("span"),meta=document.createElement("div"),link=document.createElement("a"),remove=document.createElement("button");item.className="queue-item";name.textContent=x.topic||x.title||"제목 없음";badge.className="badge"+(hasRights(x)?" good":"");badge.textContent=hasRights(x)?"허락 근거 입력됨":"허락 확인 필요";meta.className="meta";meta.textContent=[x.channel||x.format,x.who,x.added?new Date(x.added).toLocaleString("ko-KR"):""].filter(Boolean).join(" · ");link.textContent=x.url||"";try{const u=new URL(x.url);if(["http:","https:"].includes(u.protocol)){link.href=u.href;link.target="_blank";link.rel="noopener noreferrer";}}catch{};content.append(name,badge,meta,link);remove.textContent="삭제";remove.className="danger";remove.onclick=async()=>{if(!confirm("이 소재를 대기열에서 삭제하시겠습니까?"))return;const {queue:latest=[]}=await chrome.storage.local.get({queue:[]});await chrome.storage.local.set({queue:latest.filter(y=>!(y.url===x.url&&y.added===x.added))});};item.append(content,remove);$("q").append(item);}
}
async function loadQueue(){queue=(await chrome.storage.local.get({queue:[]})).queue;renderQueue();}
$("search").oninput=renderQueue;$("filter").onchange=renderQueue;chrome.storage.onChanged.addListener((changes,area)=>{if(area==="local"&&changes.queue)loadQueue();});loadQueue();