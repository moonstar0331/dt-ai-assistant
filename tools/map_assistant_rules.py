"""Reviewed vocabulary for the frozen, text-only map assistant baseline.

Catalog aliases are a snapshot of the allowed fixture keys below. The
baseline uses these names to identify spans, without applying catalog
permissions, session state, or gold labels. Cue patterns use normalized
lowercase text; returned spans always come from the original text.
"""

CATALOG_ALIASES = {
    "layer": {
        "L001": [
            "Madinah Buildings",
            "메디나 빌딩",
            "مباني المدينة المنورة"
        ],
        "L002": [
            "Makkah Buildings",
            "마카 빌딩",
            "مباني مكة"
        ],
        "L003": [
            "Jeddah Buildings",
            "제다 빌딩",
            "مباني جدة"
        ],
        "L004": [
            "Road Network",
            "도로망",
            "شبكة الطرق"
        ],
        "L005": [
            "Contour Lines",
            "등고선",
            "خطوط الكنتور"
        ],
        "L101": [
            "Taif Orthophoto",
            "타이프 정사영상",
            "صورة جوية للطائف"
        ],
        "L102": [
            "Dammam Parcels",
            "담맘 필지",
            "قطع أراضي الدمام"
        ],
        "L103": [
            "Abha Terrain Shading",
            "아브하 지형 음영",
            "تظليل تضاريس أبها"
        ],
        "L104": [
            "Tabuk Utility Lines",
            "타부크 공공시설 관로",
            "خطوط المرافق في تبوك"
        ],
        "L201": [
            "Riyadh Buildings",
            "리야드 빌딩",
            "مباني الرياض"
        ],
        "L202": [
            "Riyadh Buildings",
            "리야드 빌딩",
            "مباني الرياض"
        ]
    },
    "basemap": {
        "B1": [
            "Aerial",
            "Satellite Imagery",
            "위성영상",
            "صور الأقمار الصناعية"
        ],
        "B2": [
            "Streets",
            "Street Map",
            "일반 지도",
            "خريطة الشوارع"
        ],
        "B3": [
            "Light Gray",
            "Light Map",
            "밝은 지도",
            "연한 회색 지도",
            "خريطة رمادية فاتحة"
        ],
        "B4": [
            "Terrain",
            "지형도",
            "خريطة التضاريس"
        ]
    },
    "service": {
        "S1": [
            "Asset Analysis",
            "Asset Monitoring Analysis",
            "자산 분석",
            "에셋 분석",
            "تحليل الأصول"
        ],
        "S2": [
            "Sunlight Analysis",
            "일조 분석",
            "تحليل أشعة الشمس"
        ],
        "S3": [
            "Flood Analysis",
            "홍수 분석",
            "تحليل الفيضانات"
        ],
        "S4": [
            "Terrain Analysis",
            "지형 분석",
            "تحليل التضاريس"
        ]
    },
    "asset": {
        "park": [
            "Park",
            "parks",
            "공원",
            "حديقة",
            "حدائق"
        ],
        "school": [
            "School",
            "schools",
            "학교",
            "مدرسة",
            "مدارس"
        ],
        "hospital": [
            "Hospital",
            "hospitals",
            "병원",
            "مستشفى",
            "مستشفيات"
        ],
        "mosque": [
            "Mosque",
            "mosques",
            "모스크",
            "사원",
            "مسجد",
            "مساجد"
        ],
        "all": [
            "All facility types",
            "all",
            "전체",
            "모든 시설 유형",
            "جميع أنواع المرافق"
        ]
    }
}

INTENT_KINDS = {
    "SHOW_LAYER": "layer",
    "HIDE_LAYER": "layer",
    "FLY_TO_LAYER": "layer",
    "SELECT_BASEMAP": "basemap",
    "OPEN_SERVICE": "service",
    "SET_ASSET_TYPE": "asset",
}

# Layer type descriptions can be a valid ambiguous target even without a name.
LAYER_TYPES = ("건물 레이어", "빌딩 레이어", "건물", "빌딩", "정사영상", "building layer",
               "buildings layer", "building layers", "buildings", "orthophoto", "طبقة المباني", "مباني")

ACTIONS = {
    "ko": {
        "SHOW_LAYER": r"보여|보이게|표시(?:해|하|할|만)|띄(?:워|우|울)|올려|켜",
        "HIDE_LAYER": r"꺼|끄|숨겨|숨기|가려|안\s*보이게|내려|빼\s*(?:줘|줘요|$)",
        "FLY_TO_LAYER": r"이동|옮겨|옮기|가\s*줘|보내\s*줘|화면.+중심|시점.+맞춰|카메라.+맞춰",
        "OPEN_SERVICE": r"열(?:어|고|$)|들어가|실행|접속",
        "SELECT_BASEMAP": r"바꾸|바꿔|바꾼|변경|선택|골라|돌려|바탕.+깔|배경.+깔|부탁해|[ㄱᄀ]{1,2}\s*$",
        "SET_ASSET_TYPE": r"필터|골라|제한|남겨|만\s*(?:나오|표시|보고|보여|보이)",
    },
    "en": {
        "SHOW_LAYER": r"\b(?:show|display|overlay|enable|turn on|switch on|bring up|put)\b|\bon\s*(?:pls|please)?\s*$",
        "HIDE_LAYER": r"\b(?:hide|disable|turn off|switch off|make .+ invisible)\b|\boff\s*(?:pls|please)?\s*$",
        "FLY_TO_LAYER": r"\b(?:fly|go|jump|move|recenter|center|shift|zoom|take me)\b",
        "OPEN_SERVICE": r"\b(?:open|launch|enter|load|bring up|take me into)\b",
        "SELECT_BASEMAP": r"\b(?:switch|change|select|choose|use|set|make|put|pls|please)\b",
        "SET_ASSET_TYPE": r"\b(?:filter|limit|restrict|only|just|set)\b",
    },
    "ar": {
        "SHOW_LAYER": r"اظهر|اظهار|اعرض|شغل|اضف|طلع|خل.+(?:تبان|تظهر)",
        "HIDE_LAYER": r"اخف|اخفاء|اطفئ|اطف|طف|اوقف|ايقاف عرض",
        "FLY_TO_LAYER": r"انتقل|انقل|\bنقل\b|اذهب|حرك|وجه|توجيه|ودني",
        "OPEN_SERVICE": r"افتح|فتح|شغل|ادخل",
        "SELECT_BASEMAP": r"بدل|غير|تغيير|اختر|اجعل|اعد تعيين|خل|اضبط|ضبط",
        "SET_ASSET_TYPE": r"رشح|مرشح|تصفية|تقييد|قصر|فقط|بس|اضبط|ضبط",
    },
}

# Negative commands and informational questions must not become actions.
DECLINE = {
    "ko": r"지\s*마|지\s*말|하지\s*않|몇\s*개|몇\s*곳|뭐(?:야|예요)|무엇|어떤\s*차이|반영되나요|삭제|권한을\s*줘|녹음|내보내",
    "en": r"\b(?:don['’]t|do not|never|must not|should not|how many|what is|what are|why|delete|export|record|recording)\b|^if\b.+\?",
    "ar": r"لا\s+(?:تظهر|تعرض|تشغل|توقف|تخف|تفتح|تغير|تحرك)|كم\s|ما الفرق|ما هو|لماذا|حذف|احذف|تصدير|سجل ملاحظة|ملاحظة صوتية|^اذا .+؟",
}

CONTEXT = {
    "ko": {"layer": r"레이어|레이야", "basemap": r"배경|바탕|베이스맵",
           "service": r"서비스|분석", "asset": r"시설|자산\s*분석"},
    "en": {"layer": r"\blayers?\b", "basemap": r"\b(?:basemap|background|base map|bg)\b",
           "service": r"\b(?:service|analysis|panel)\b", "asset": r"\b(?:asset analysis|facility|facilities)\b"},
    "ar": {"layer": r"طبقة|الطبقات", "basemap": r"خريطة الاساس|الخلفية",
           "service": r"خدمة|تحليل", "asset": r"نوع المرفق|المرافق|تحليل الاصول"},
}

CLAUSE_BREAKS = {
    "ko": r"[.!?;]+|고\s+나서\s*|(?<=[가-힣])고\s+(?!싶)|\s+(?:그다음|그 다음|이어서)\s+",
    "en": r"[.!?;]+|\b(?:and(?: then)?|then|after that)\b",
    "ar": r"[.!?؟؛]+|\bثم\b|\s+و(?=[اأإ](?:ظهر|خف|عرض|فتح|وقف)|بدل|حرك)",
}

# A follow-up that only explains a fully specified action is not a second command.
EXPLANATION = {
    "ko": r"(?:하고|보고|맞추고)\s*싶",
    "en": r"^\s*(?:i want to|so (?:i|we) can|because)\b",
    "ar": r"^\s*(?:اريد|ابي|حتى|لكي)\b",
}

REFERENCE = {
    "ko": r"(?:그|해당)\s*(?:레이어|서비스|지도)|거기",
    "en": r"\b(?:it|there|that (?:layer|service|map))\b",
    "ar": r"\b(?:هناك|تلك الطبقة|تلك الخدمة|ذلك المنظور)\b",
}

PREVIOUS = {
    "ko": r"(?:방금|아까|직전에)\s*(?:챗봇으로\s*)?(?:켠|띄운|보여\s*준|열었던)\s*(?:레이어|거|것)",
    "en": r"(?:the\s+)?layer\s+(?:that\s+)?you\s+(?:just\s+)?(?:turned\s+on|showed|enabled)"
          r"(?:\s+through\s+the\s+assistant)?(?:\s+(?:earlier|a\s+moment\s+ago))?",
    "ar": r"(?:الطبقة التي|طبقة)\s+(?:اظهرتها|عرضتها|شغلتها)(?:\s+عبر المساعد)?(?:\s+قبل قليل)?",
}

# Common written particles, articles, and interchangeable vocabulary are used
# only when recovering an unmatched name after an action has been identified.
KOREAN_PARTICLE = r"(?:으로|에서|이랑|하고|으로만|을|를|만|로|에|은|는|도)$"
MATCH_TERMS = {
    "en": {"lite": "light", "util": "utility", "utils": "utility", "utilities": "utility"},
    "ar": {"رمادي": "رمادية"},
}
OPTIONAL_NAME_TERMS = {"ko": {"지도"}, "en": {"map", "lines"}, "ar": {"خريطة"}}
