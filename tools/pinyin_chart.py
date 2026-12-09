"""Build the pinyin chart data: syllables (initial x final) and one unambiguous common character per syllable+tone."""
import json, re
from pypinyin.pinyin_dict import pinyin_dict
from wordfreq import get_frequency_dict

SYL = """a ai an ang ao ba bai ban bang bao bei ben beng bi bian biao bie bin bing bo bu ca cai can cang cao ce cen ceng cha chai chan chang chao che chen cheng chi chong chou chu chua chuai chuan chuang chui chun chuo ci cong cou cu cuan cui cun cuo da dai dan dang dao de dei den deng di dia dian diao die ding diu dong dou du duan dui dun duo e ei en eng er fa fan fang fei fen feng fo fou fu ga gai gan gang gao ge gei gen geng gong gou gu gua guai guan guang gui gun guo ha hai han hang hao he hei hen heng hong hou hu hua huai huan huang hui hun huo ji jia jian jiang jiao jie jin jing jiong jiu ju juan jue jun ka kai kan kang kao ke kei ken keng kong kou ku kua kuai kuan kuang kui kun kuo la lai lan lang lao le lei leng li lia lian liang liao lie lin ling liu lo long lou lu luan lun luo lü lüe ma mai man mang mao me mei men meng mi mian miao mie min ming miu mo mou mu na nai nan nang nao ne nei nen neng ni nian niang niao nie nin ning niu nong nou nu nuan nuo nü nüe o ou pa pai pan pang pao pei pen peng pi pian piao pie pin ping po pou pu qi qia qian qiang qiao qie qin qing qiong qiu qu quan que qun ran rang rao re ren reng ri rong rou ru rua ruan rui run ruo sa sai san sang sao se sen seng sha shai shan shang shao she shei shen sheng shi shou shu shua shuai shuan shuang shui shun shuo si song sou su suan sui sun suo ta tai tan tang tao te teng ti tian tiao tie ting tong tou tu tuan tui tun tuo wa wai wan wang wei wen weng wo wu xi xia xian xiang xiao xie xin xing xiong xiu xu xuan xue xun ya yan yang yao ye yi yin ying yo yong you yu yuan yue yun za zai zan zang zao ze zei zen zeng zha zhai zhan zhang zhao zhe zhen zheng zhi zhong zhou zhu zhua zhuai zhuan zhuang zhui zhun zhuo zi zong zou zu zuan zui zun zuo""".split()
S = set(SYL)
INI = ['', 'b', 'p', 'm', 'f', 'd', 't', 'n', 'l', 'g', 'k', 'h', 'j', 'q', 'x', 'zh', 'ch', 'sh', 'r', 'z', 'c', 's']
FIN = [('a', 'a'), ('o', 'o'), ('e', 'e'), ('-i', '-i'), ('er', 'er'), ('ai', 'ai'), ('ei', 'ei'), ('ao', 'ao'), ('ou', 'ou'),
       ('an', 'an'), ('en', 'en'), ('ang', 'ang'), ('eng', 'eng'), ('ong', 'ong'),
       ('i', 'i'), ('ia', 'ia'), ('ie', 'ie'), ('iao', 'iao'), ('iu', 'iou'), ('ian', 'ian'), ('in', 'in'), ('iang', 'iang'), ('ing', 'ing'), ('iong', 'iong'),
       ('u', 'u'), ('ua', 'ua'), ('uo', 'uo'), ('uai', 'uai'), ('ui', 'uei'), ('uan', 'uan'), ('un', 'uen'), ('uang', 'uang'), ('ueng', 'ueng'),
       ('ü', 'ü'), ('üe', 'üe'), ('üan', 'üan'), ('ün', 'ün')]
ZERO = {'i': 'yi', 'ia': 'ya', 'ie': 'ye', 'iao': 'yao', 'iu': 'you', 'ian': 'yan', 'in': 'yin', 'iang': 'yang', 'ing': 'ying', 'iong': 'yong',
        'u': 'wu', 'ua': 'wa', 'uo': 'wo', 'uai': 'wai', 'ui': 'wei', 'uan': 'wan', 'un': 'wen', 'uang': 'wang', 'ueng': 'weng',
        'ü': 'yu', 'üe': 'yue', 'üan': 'yuan', 'ün': 'yun'}
def spell(i, f):
    if f == '-i': return i + 'i' if i in ('zh', 'ch', 'sh', 'r', 'z', 'c', 's') else None
    if i == '': return ZERO.get(f, f)
    if i in ('j', 'q', 'x') and f.startswith('ü'): f = 'u' + f[1:]
    if f == 'o' and i not in ('b', 'p', 'm', 'f', 'l'): return None
    return i + f
grid = {}
for fk, _ in FIN:
    for i in INI:
        s = spell(i, fk)
        if s and s in S: grid[f'{i}|{fk}'] = s

# tone-marked readings -> (toneless, tone)
MARK = {'ā':('a',1),'á':('a',2),'ǎ':('a',3),'à':('a',4),'ē':('e',1),'é':('e',2),'ě':('e',3),'è':('e',4),'ī':('i',1),'í':('i',2),'ǐ':('i',3),'ì':('i',4),
        'ō':('o',1),'ó':('o',2),'ǒ':('o',3),'ò':('o',4),'ū':('u',1),'ú':('u',2),'ǔ':('u',3),'ù':('u',4),'ǖ':('ü',1),'ǘ':('ü',2),'ǚ':('ü',3),'ǜ':('ü',4)}
def split(r):
    t = 5; out = ''
    for ch in r:
        if ch in MARK: out += MARK[ch][0]; t = MARK[ch][1]
        else: out += ch
    return out, t
freq = get_frequency_dict('zh')
best = {}
for cp, rs in pinyin_dict.items():
    c = chr(cp); rs = rs.split(',')
    try: c.encode('gb2312')            # common simplified characters only
    except UnicodeEncodeError: continue
    base, t = split(rs[0])             # first reading = main reading
    if t == 5 or base not in S: continue
    f = freq.get(c, 0) * (1 if len(rs) == 1 else 0.3)  # prefer unambiguous characters
    if f > 3e-7 and f > best.get((base, t), ('', 0))[1]: best[(base, t)] = (c, f)
chars = {f'{s}{t}': best[(s, t)][0] for s in S for t in range(1, 5) if (s, t) in best}
json.dump({'initials': INI, 'finals': FIN, 'grid': grid, 'chars': chars}, open('web/pinyin.json', 'w'), ensure_ascii=False)
print(len(grid), 'cells,', len(chars), 'syllable-tones with a character;', sum(1 for s in S for t in range(1,5)) - len(chars), 'missing')
print({k: chars.get(k) for k in ['ma1', 'ma2', 'ma3', 'ma4', 'lü4', 'zhi1', 'er2', 'shei2', 'nüe4']})
print('not in grid:', sorted(S - set(grid.values())))
