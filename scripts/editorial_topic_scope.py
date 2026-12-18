"""Strict topical boundaries and authentic visual curation for all Korea365 network properties.

Guarantees 100% micro-niche purity, bans cross-domain keyword contamination
(e.g., stock market funds on real estate blogs), and enforces authentic Korean
architectural, institutional, and cultural imagery.
"""
from __future__ import annotations
import re
from urllib.parse import urlparse

# Strict domain-to-keyword topical locks (AdSense pillar enforcement)
DOMAIN_TOPIC_RULES = {
    'krealestate365.com': {
        'required': r'real\s*estate|housing|apartment|jeonse|wolse|rent|tenant|landlord|deposit|mortgage|property|homebuyer|부동산|아파트|전세|월세|임대차|보증금|청약|매매|분양|주택|등기|공동주택|재건축|공시지가',
        'banned': r'증안펀드|코인|가상자산|비트코인|암호화폐|아이돌|k-pop|케이팝|방탄소년단|연예인|화장품|스킨케어',
        'default_query': 'Seoul modern residential architecture apartment building',
    },
    'kskin365.com': {
        'required': r'skincare|cosmetic|serum|sunscreen|moisturizer|k-beauty|retinol|cica|cleanser|toner|ampoule|sheet\s*mask|dermatology|skin\s*barrier|스킨케어|화장품|선크림|보습|세럼|앰플|토너|피부|마스크팩|각질|미백',
        'banned': r'부동산|아파트|전세|월세|비트코인|증안펀드|비자|출입국|군대|해병대',
        'default_query': 'aesthetic cosmetic serum dropper bottle minimalist clean',
    },
    'oliveyoungkorea.com': {
        'required': r'olive\s*young|k-beauty|cosmetic|skincare|makeup|cleanser|serum|sunscreen|oliveyoung|올리브영|케이뷰티|화장품|스킨케어|메이크업|세럼|선크림',
        'banned': r'부동산|아파트|전세|월세|비트코인|증안펀드|비자|출입국',
        'default_query': 'korean beauty cosmetic products aesthetic store display',
    },
    'kfinance365.com': {
        'required': r'finance|bank|banking|interest\s*rate|deposit|savings|loan|credit|mortgage|financial|monetary|fsc|fss|금융|은행|금리|예금|적금|대출|신용|금융위|금감원|기준금리',
        'banned': r'화장품|스킨케어|아이돌|k-pop|케이팝|연예인|패션|웨딩드레스',
        'default_query': 'Seoul Yeouido financial business district architecture',
    },
    'koreainvest365.com': {
        'required': r'invest|investment|fund|stock|equity|venture|etf|bond|dividend|portfolio|capital\s*market|kospi|kosdaq|증권|주식|투자|펀드|채권|배당|증시|코스피|코스닥|자본시장',
        'banned': r'화장품|스킨케어|아이돌|웨딩드레스|피부과|성형외과',
        'default_query': 'stock exchange trading financial charts business meeting',
    },
    'koreacrypto365.com': {
        'required': r'crypto|cryptocurrency|bitcoin|ethereum|blockchain|digital\s*asset|token|wallet|web3|fiu|upbit|bithumb|가상자산|암호화폐|비트코인|이더리움|블록체인|코인|디지털자산|업비트|빗썸',
        'banned': r'화장품|스킨케어|웨딩드레스|부동산매매|아파트청약',
        'default_query': 'blockchain digital technology security network data',
    },
    'koreataxnlaw.com': {
        'required': r'tax|taxation|vat|income\s*tax|inheritance\s*tax|corporate\s*tax|nts|law|legal|attorney|court|statute|compliance|세무|세금|소득세|부가세|상속세|법인세|국세청|법률|변호사|법원|법령',
        'banned': r'화장품|스킨케어|아이돌|k-pop|케이팝|연예인|맛집',
        'default_query': 'legal document contract signing business official desk',
    },
    'koreainsurance365.com': {
        'required': r'insurance|nhis|health\s*insurance|life\s*insurance|indemnity|coverage|claim|premium|four\s*major\s*insurances|보험|건강보험|실손|국민건강보험|생명보험|보장|보험료|4대보험|산재보험|고용보험',
        'banned': r'비트코인|가상자산|아이돌|k-pop|케이팝|연예인',
        'default_query': 'insurance healthcare consultation medical policy contract',
    },
    'k-visa365.com': {
        'required': r'visa|immigration|hikorea|residence|arc|alien\s*registration|f-2|f-5|e-7|d-8|d-10|kiip|points-based|permanent\s*residency|비자|출입국|외국인등록|체류자격|영주권|거주비자|점수제',
        'banned': r'증안펀드|주식|비트코인|화장품|올리브영',
        'default_query': 'official passport travel stamps international document',
    },
    'korea365.org': {
        'required': r'arc|alien\s*registration|expat|living\s*in\s*korea|settlement|gov\.kr|utility|relocation|public\s*service|외국인등록|한국생활|정착|공공서비스|주거|외국인지원',
        'banned': r'증안펀드|비트코인|가상자산|주식단타',
        'default_query': 'Seoul city modern lifestyle infrastructure public transport',
    },
    'koreawedding365.com': {
        'required': r'wedding|marriage|f-6|multicultural|spouse|ceremony|bride|groom|international\s*marriage|family\s*center|결혼|혼인|국제결혼|다문화|배우자|결혼비자|웨딩',
        'banned': r'증안펀드|비트코인|가상자산|주식|코스피|코스닥',
        'default_query': 'elegant wedding ceremony bouquet rings flowers celebration',
    },
    'k-health365.com': {
        # 2026-12-18: disease/prevention/vaccine/care words added. Before this, half of
        # data/keywords/keywords_khealth.txt (질환·백신·치매·노쇠 …) was judged off-topic, so
        # every rejected trend fell back to the first pool line and the same gut-health
        # topic was written again and again.
        'required': r'health|medical|clinic|doctor|hospital|diet|nutrition|wellness|supplement|checkup|senior|red\s*ginseng|vitamin|disease|vaccine|infection|symptom|prevention|probiotic|omega|건강|의료|병원|의사|진료|치료|식단|영양|건강검진|홍삼|비타민|영양제|시니어|질환|질병|예방|증상|감염|바이러스|식중독|백신|예방접종|면역|혈압|혈당|당뇨|콜레스테롤|치매|노쇠|돌봄|수면|정신|심리|유산균|프로바이오틱스|오메가|콜라겐|루테인|아르기닌|비오틴|폐렴|천식|아토피|콩팥|보건|웰니스|노화',
        'banned': r'증안펀드|비트코인|가상자산|주식단타|부동산청약',
        'default_query': 'healthy lifestyle organic nutrition tea wellness clinic',
    },
    'koreamedicaltour.com': {
        'required': r'medical\s*tour|medical\s*tourism|hospital|clinic|treatment|surgery|dermatology|plastic\s*surgery|dental|checkup|gangnam\s*clinic|의료관광|병원|클리닉|검진|치과|피부과|성형외과|강남병원',
        'banned': r'증안펀드|비트코인|가상자산|주식|부동산청약',
        'default_query': 'modern high tech medical clinic hospital consultation',
    },
    'kstudy365.com': {
        'required': r'study|university|college|student|admission|scholarship|tuition|kiip|topik|campus|gks|international\s*student|유학|대학|학생|입학|장학금|등록금|토픽|캠퍼스|어학연수',
        'banned': r'증안펀드|비트코인|가상자산|주식단타|부동산매매',
        'default_query': 'korean university campus modern library students study',
    },
    'studyinkorea365.com': {
        'required': r'study|university|student|dormitory|course\s*registration|tuition|degree|academic|exchange\s*student|유학|대학|기숙사|수강신청|등록금|학위|교환학생|대학원',
        'banned': r'증안펀드|비트코인|가상자산|주식|부동산매매',
        'default_query': 'international students seminar college campus study group',
    },
    'kieca-korea.org': {
        'required': r'education|international\s*school|admission|curriculum|ib|ap|accreditation|academic|foreign\s*school|국제학교|외국인학교|입학|커리큘럼|학사',
        'banned': r'증안펀드|비트코인|가상자산|주식|성인물',
        'default_query': 'international school modern classroom library education',
    },
    'k-trip365.com': {
        'required': r'travel|trip|tour|hotel|train|flight|festival|destination|itinerary|seoul|busan|jeju|gangwon|korean\s*food|culture|여행|관광|호텔|기차|축제|명소|일정|서울여행|부산여행|제주여행',
        'banned': r'증안펀드|비트코인|가상자산|주식|세무신고|법인세',
        'default_query': 'Seoul Gyeongbokgung palace traditional architecture travel',
    },
    'kworld365.com': {
        'required': r'k-pop|k-drama|culture|food|cuisine|fashion|lifestyle|korean\s*wave|hallyu|concert|exhibition|한류|드라마|케이팝|문화|음식|패션|라이프스타일|콘서트|전시',
        'banned': r'증안펀드|비트코인|가상자산|주식단타|법인세|부동산등기',
        'default_query': 'vibrant Seoul urban night city life neon culture',
    },
    'jobkorea365.com': {
        'required': r'job|employment|recruit|hiring|career|worker|salary|contract|interview|workplace|labor|e-9|h-2|취업|채용|고용|근로|임금|면접|구직|일자리|노동법|근로계약',
        'banned': r'증안펀드|비트코인|가상자산|화장품|스킨케어|해병대|주방위군',
        'default_query': 'modern corporate business office interview professional',
    },
    'jobinkorea365.com': {
        'required': r'job|work|career|internship|part-time|d-10|e-7|resume|cv|hiring|foreign\s*worker|취업|인턴|아르바이트|이력서|외국인채용|구직',
        'banned': r'증안펀드|비트코인|가상자산|화장품|스킨케어|해병대|주방위군',
        'default_query': 'young professionals business meeting creative office',
    },
    'jobkoreaglobal.com': {
        'required': r'global\s*talent|international\s*recruitment|multinational|expatriate\s*job|foreign\s*talent|english\s*teaching|해외인재|외국인채용|글로벌기업|영어진행',
        'banned': r'증안펀드|비트코인|가상자산|화장품|스킨케어|해병대|주방위군',
        'default_query': 'multinational corporate business boardroom presentation',
    },
    'koreanews365.com': {
        'required': r'korea|seoul|policy|government|society|economy|diplomacy|culture|한국|정책|정부|사회|경제|외교',
        'banned': r'성인물|도박|불법',
        'default_query': 'Seoul government press conference media news desk',
    },
}


def foreign_jurisdiction_conflict(site_url: str, text: str) -> bool:
    """Foreign-only work/residency subjects do not fit Korea-specific desks."""
    host = (urlparse(site_url).hostname or "").lower().removeprefix("www.")
    korea_only = {'jobinkorea365.com', 'jobkorea365.com', 'k-visa365.com',
                  'kstudy365.com', 'studyinkorea365.com', 'korea365.org'}
    foreign = r'\b(?:uk|united kingdom|british|us|united states|canada|canadian|australia|australian|new zealand)\b|영국|미국|캐나다|호주|뉴질랜드'
    korean = r'\bkorea(?:n)?\b|\bseoul\b|\bbusan\b|한국|대한민국|서울|부산'
    return (host in korea_only and bool(re.search(foreign, text, re.I))
            and not re.search(korean, text, re.I))


def topic_fits(site_url: str, keyword: str) -> bool:
    """Enforce strict topical boundary and reject off-topic trend contamination."""
    host = urlparse(site_url).hostname or ""
    host_clean = host.lower().removeprefix("www.")
    text = str(keyword).casefold()

    if foreign_jurisdiction_conflict(site_url, text):
        return False

    rule = DOMAIN_TOPIC_RULES.get(host_clean)
    if rule:
        # 1. Reject if keyword matches any banned term for this vertical
        if re.search(rule['banned'], text, re.IGNORECASE):
            return False
        # 2. Must match the vertical's required topic keywords
        if not re.search(rule['required'], text, re.IGNORECASE):
            return False
        return True

    # General fallback for unlisted domains: must relate to Korea
    return bool(re.search(r'korea|한국|국내|서울|seoul', text, re.IGNORECASE))


def stock_query(subject: str, theme: str = "") -> str:
    """Map known instructional subjects to high-relevance concrete photography queries."""
    text = (str(subject) + ' ' + str(theme)).casefold()

    # Domain specific matching
    for domain, rule in DOMAIN_TOPIC_RULES.items():
        domain_key = domain.split('.')[0].replace('-', '').replace('365', '')
        if domain_key in text or re.search(rule['required'], text, re.IGNORECASE):
            return rule['default_query']

    # Concrete topical defaults
    if re.search(r'apartment|housing|jeonse|real\s*estate|부동산|아파트|전세', text):
        return 'Seoul modern residential architecture apartment building'
    if re.search(r'skincare|cosmetic|serum|화장품|스킨케어', text):
        return 'aesthetic cosmetic serum dropper bottle minimalist clean'
    if re.search(r'finance|bank|investment|financial|금융|은행|투자', text):
        return 'Seoul Yeouido financial business district architecture'
    if re.search(r'visa|passport|immigration|비자|출입국', text):
        return 'official passport travel stamps international document'
    if re.search(r'travel|tourism|tour|palace|여행|관광', text):
        return 'Seoul Gyeongbokgung palace traditional architecture travel'
    if re.search(r'study|university|campus|대학|유학', text):
        return 'korean university campus modern library students study'

    return 'Seoul South Korea modern architectural cityscape aesthetic'


def choose_scoped_keyword(site_url: str, proposed: str, candidates: list[str]) -> str:
    """Reject off-topic trends before authoring and select a verified in-scope keyword."""
    proposed = str(proposed).split("\t", 1)[0].strip()
    if topic_fits(site_url, proposed):
        return proposed
    for candidate in candidates:
        candidate = str(candidate).split("\t", 1)[0].strip()
        if candidate and not candidate.startswith('#') and topic_fits(site_url, candidate):
            print(f'Off-topic trend [{proposed}] replaced with in-scope keyword [{candidate}]')
            return candidate

    host = urlparse(site_url).hostname or ""
    host_clean = host.lower().removeprefix("www.")
    evergreens = {
        'krealestate365.com': 'Foreigner real estate acquisition registration and acquisition tax procedures in Korea',
        'kskin365.com': 'Centella asiatica and cica barrier repair formulation guide in K-Beauty',
        'oliveyoungkorea.com': 'Olive Young top sunscreens and physical UV blocker ingredient analysis',
        'kfinance365.com': 'Expat bank account opening and international funds wire transfer limits in Korea',
        'koreainvest365.com': 'Foreign investor registration certificate (IRC) and Korean stock market access',
        'koreacrypto365.com': 'South Korea virtual asset user protection act and exchange compliance standards',
        'koreataxnlaw.com': 'Year-end tax settlement guide and flat 19 percent tax rate for foreign workers',
        'koreainsurance365.com': 'Mandatory National Health Insurance (NHIS) enrollment and coverage for foreign residents',
        'k-visa365.com': 'Complete F-2-7 points-based residency visa scoring calculator and extension guide',
        'korea365.org': 'Alien Registration Card (ARC) issuance procedures and change of residence reporting',
        'koreawedding365.com': 'F-6 marriage immigrant visa required documents and income verification standards',
        'k-health365.com': 'Korean red ginseng saponin benefits and safe daily intake guidelines for seniors',
        'koreamedicaltour.com': 'Medical visa (C-3-3 / G-1-10) invitation and health checkup clinic standards in Korea',
        'kstudy365.com': 'D-2 degree student visa financial guarantee proof and bank balance certificate rules',
        'studyinkorea365.com': 'Korean university course registration procedures and academic calendar navigation',
        'kieca-korea.org': 'Accredited international schools in Korea curriculum standards and admissions criteria',
        'k-trip365.com': 'Seoul public transportation pass Climate Card vs T-money complete tourist guide',
        'kworld365.com': 'Traditional Korean royal palace night tours and cultural heritage ticket booking',
        'jobkorea365.com': 'Foreign worker standard labor contract verification and minimum wage regulations',
        'jobinkorea365.com': 'D-10 job seeking visa points calculation and part-time work permit (S-3) rules',
        'jobkoreaglobal.com': 'Professional E-7 visa sponsorship requirements and high-tech company quotas',
        'koreanews365.com': 'South Korea immigration and economic policy updates for foreign residents',
    }
    if host_clean in evergreens:
        fallback = evergreens[host_clean]
        print(f'Using curated evergreen in-scope topic for {host_clean}: [{fallback}]')
        return fallback

    raise ValueError(f'No in-scope keyword available for {host_clean}; preserving editorial purity')


def teacher_intent(title):
    text=title.casefold()
    if not re.search(r'teacher|teaching',text):return None
    if re.search(r'first.week|induction|handover|classroom access',text):return 'induction'
    if re.search(r'document|credential|qualification',text):return 'documents'
    if re.search(r'recruit|sponsor|hiring',text):return 'recruitment-and-sponsorship'
    return None
