"""English for the mission strings in ref/ui_manual.json (fixed patterns: "300万円かせぐ" ->
"Earn 3,000,000 yen", "10日以内にクリアする" -> "Clear within 10 days" ...), same wording as the
reviewed lines in ui.tsv -> work/tl/out/uim.missions.tsv. usage: python3 -X utf8 tools/mkuimission.py"""
import json, re
man =json.load(open('ref/ui_manual.json', encoding='utf-8'))


def yen(s):
    m = re.fullmatch(r'(\d+)(億|万)円', s)
    v = int(m.group(1)) * (100000000 if m.group(2) == '億' else 10000)
    return f'{v:,} yen'


lines = []
for x in man:
    ja = x['ja']
    if not x['note'].startswith('mission'):
        continue
    if m := re.fullmatch(r'(\d+(?:億|万)円)かせぐ', ja):
        en = 'Earn ' + yen(m.group(1))
    elif re.fullmatch(r'\d+(?:億|万)円', ja):
        en = yen(ja)
    elif m := re.fullmatch(r'(\d+)日以内にクリアする', ja):
        en = f'Clear within {m.group(1)} days'
    elif m := re.fullmatch(r'(\d+)日でより多くかせぐ', ja):
        en = f'Earn more in {m.group(1)} days'
    elif m := re.fullmatch(r'(\d+)日で', ja):
        en = f'In {m.group(1)} days'
    elif m := re.fullmatch(r'(\d+)人', ja):
        en = f'{int(m.group(1)):,} customers'
    else:
        raise SystemExit(ja)
    lines.append(f"{x['id']}\t{en}")
open('work/tl/out/uim.missions.tsv', 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print(len(lines))
