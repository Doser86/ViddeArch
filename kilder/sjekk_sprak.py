# Sjekker at alle tekster i skjermbildet (t("…")) finnes på engelsk, tysk og polsk.
import re, glob, sys
o = open("src/i18n.ts", encoding="utf-8").read()
nokler = set(re.findall(r'^\s*("(?:[^"\\]|\\.)*")\s*:\s*\[', o, re.M))
import json
nokler = {json.loads(k) for k in nokler}
mangler = {}
for f in glob.glob("src/*.tsx") + glob.glob("src/*.ts"):
    if f.endswith("i18n.ts"):
        continue
    s = open(f, encoding="utf-8").read()
    for m in re.finditer(r'\bt\("((?:[^"\\]|\\.)+)"', s):
        k = json.loads('"' + m.group(1) + '"')
        if k not in nokler:
            mangler.setdefault(k, f)
for k, f in sorted(mangler.items()):
    print(f"{f}: {k}")
print(f"{len(mangler)} tekster mangler oversettelse")
sys.exit(1 if mangler else 0)
