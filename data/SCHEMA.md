# Lesson JSON schema (one JSON array of lesson objects per file)
{
  "id": 6,
  "title_zh": "我学习汉语", "title_py": "Wǒ xuéxí Hànyǔ", "title_vi": "Tôi học tiếng Hán",
  "dialogs": [
    { "title": "(一) 我学习汉语", "context": "optional scene note in Vietnamese or \"\"",
      "lines": [ {"s": "麦克", "zh": "请问，你贵姓？", "py": "Qǐngwèn, nǐ guìxìng?", "vi": "Xin hỏi, anh họ gì ạ?"} ] }
  ],
  "vocab": [ {"zh": "请问", "py": "qǐngwèn", "pos": "động từ", "hv": "thỉnh vấn", "vi": "xin hỏi"} ],
  "proper": [ {"zh": "麦克", "py": "Màikè", "vi": "Mike (tên người)"} ],
  "patterns": [ {"zh": "你叫什么名字？", "py": "Nǐ jiào shénme míngzi?", "vi": "Bạn tên là gì?"} ],
  "grammar": [
    { "title": "Câu hỏi với 吗", "explain": "Vietnamese explanation, 2-5 sentences, may contain formula like 'Câu trần thuật + 吗？'",
      "examples": [ {"zh": "你是中国人吗？", "py": "Nǐ shì Zhōngguórén ma?", "vi": "Bạn là người Trung Quốc à?"} ] }
  ]
}
Rules:
- Text exactly as in the book (characters, pinyin with tone marks). Speaker "s" as written in book (A/B or name in Chinese).
- "vi" translations: natural Vietnamese. "pos" in Vietnamese: danh từ, động từ, tính từ, đại từ, phó từ, số từ, lượng từ, trợ từ, liên từ, giới từ, thán từ, cụm từ...
- vocab: ALL words in the book's 生词 list, including sub-entries (e.g. 星期一..星期天, 中文/英文...). hv = Hán Việt shown in book.
- patterns: 5-10 key sentences from the lesson worth memorizing.
- grammar: all items in the lesson's 注释 (Notes) + 语法 (Grammar) sections, and for phonetic lessons (1-5) include the main 语音 points (thanh điệu, biến điệu...) briefly. Examples from the book.
- UTF-8, valid JSON (validate with python3 -c "import json;json.load(open(...))").
