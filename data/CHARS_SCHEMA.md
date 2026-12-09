# Character analysis JSON (one JSON object keyed by character)
{
  "好": {
    "py": "hǎo", "hv": "hảo", "strokes": 6,
    "radical": {"p": "女", "name": "nữ", "vi": "phụ nữ"},          // dictionary radical (Kangxi radical, simplified form)
    "parts": [ {"p": "女", "name": "bộ nữ", "vi": "người phụ nữ"},
               {"p": "子", "name": "bộ tử", "vi": "đứa con"} ],      // visible components, left→right / top→bottom
    "type": "Hội ý",            // pictograph | ideograph | compound ideograph | phono-semantic | simplified convention (values in Vietnamese)
    "origin": "Hình người mẹ bế con – mẹ có con là điều tốt đẹp.",   // REAL origin per common etymology; leave "" if unsure
    "phonetic": "",              // phono-semantic characters: the phonetic part, e.g. 妈: "马 (mǎ) gợi âm ma"
    "meo": "Có NỮ (mẹ) và TỬ (con) bên nhau là HẢO – tốt.",          // short 1-2 sentence mnemonic, in Vietnamese
    "story": "..."    // 2-4 sentence fun story in Vietnamese linking the components to the shape and meaning
  }
}
Rules:
- Natural Vietnamese. Radical names use the standard Sino-Vietnamese names (bộ nhân đứng 亻, bộ khẩu 口, bộ thủy 氵, bộ ngôn 讠, bộ thảo 艹, bộ kim 钅, bộ thực 饣, bộ mịch 纟, bộ bối 贝...).
- parts must match the SIMPLIFIED form. When a simplified component is a conventional substitute (e.g. 又 in 汉 and 鸡, 文 in 这), say it is a simplification and give the traditional form (漢, 雞, 這) in "origin".
- "origin" holds only etymologically grounded facts; "meo"/"story" are memory aids and may be creative, but must not be presented as history.
- strokes = stroke count of the simplified form (double-check).
- Particles / function words (的, 了, 吗, 呢, 吧...) still get a shape analysis, plus a short usage note in "meo".
- UTF-8, valid JSON (check with python3 json.load).
