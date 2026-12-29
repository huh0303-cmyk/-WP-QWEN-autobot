// 11 브랜드 × 6 플랫폼 = 66칸. 계정은 이 파일 한 곳만 고칩니다. (2026-12-29)
// 상태: 확인=오늘 공개 주소 확인 / 기록=총장님 기록(실사이트 미확인) / 중복확인=후보가 둘 / 미개설
const MATRIX_PLATFORMS = [["tiktok","틱톡"],["facebook","페이스북"],["instagram","인스타"],["threads","스레드"],["x","X"],["youtube","유튜브"]];
const Y = "확인", R = "기록", D = "중복확인", N = ["없음","미개설"];
const row = (id, name, tt, fb, ig, th, x, yt) => ({ id, name, a: { tiktok: tt, facebook: fb, instagram: ig, threads: th, x, youtube: yt } });
const MATRIX = [
  row("seoultopik","Seoul TOPIK",["@seoultopik",Y],["서울국제대학 SIS - TOPIK Center",R],["@seoultopik1",D],["@seoultopik365",R],["@seoultopik",R],["@SEOULTOPIK",Y]),
  row("english","English Express",["@english_express3",D],["@englishexpress365",R],["@english_express3",R],["@english_sos1",R],["@english_xpress3",D],["@english_express3",Y]),
  row("japanese","Japanese Express",["@japanese_express1",Y],["@japaneseexpress365",R],["@japanese_express365",R],["@japanese_express1",R],["@japanese_xpress",R],["@Japanese_Express",Y]),
  row("chinese","Chinese Express",["@chinese_express1",Y],["@chineseexpress365",R],["@chinese_express1",R],["@chinese_express1",D],["@chinese_xpress2",R],["@CHINESE_EXPRESS1",Y]),
  row("khealth365","K-Health 365",["@khealth365",Y],["@khealth365",R],["@khealth_365",R],["@k_health365",R],["@khealth365",R],["@khealth365",Y]),
  row("kbeauty365","K-Beauty 365",["@k_beauty365",D],["@kbeauty365",R],["@kbeauty365",R],["@kbeauty365",R],["@KBeauty365",R],["@Kbeauty365",Y]),
  row("klife365","K-Life 365",["@klife365",Y],["@klife3651",R],["@klife365_kr",R],N,["@k_life365",R],["@korealife365",Y]),
  row("ktrip365","K-Trip 365",["@ktrip365",Y],["@ktrip365",R],["@ktrip365",R],N,["@KTrip365",R],["@Ktrip365",Y]),
  row("kdrama365","K-Drama 365",["@koreadrama365",Y],["@koreadrama365",R],["@koreadrama365",R],["@koreadrama365",R],["@kdrama_365",R],["@koreadrama365",Y]),
  row("globalpick365","Global Pick 365",["@globalpick365",Y],["@globalpick365",R],["@globalpick365",R],["@globalpick365",R],["@globalpick365",R],["@globalpick365",Y]),
  row("seouljournal","서울저널",["@seouljournal2",D],["서울저널",R],["@seouljournal2",R],["@seouljournal2",R],["@seouljournal2",R],["@seouljournal1",Y])
];

// vidIQ 계정 목록의 connectionActive && canPublish 결과를 확인한 날짜별 스냅샷.
// 실제 발행 직전에는 연결 상태와 대상 계정을 다시 조회해야 합니다.
const PUBLISHING_SNAPSHOT = {
  checked: "2026-12-29",
  accounts: {
    seoultopik: { youtube: "UCdA24IuR-JE7qButWv5jLqA", tiktok: "_000rUqZzB_c17KHq59rXRQs18VO19I_TzZU", x: "4837548674" },
    seouljournal: { facebook: "1427883437085721" }
  }
};
