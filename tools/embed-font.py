"""Subset Chiron GoRound TC to the characters index.html uses and inline it.

  npm pack @fontsource-variable/chiron-goround-tc && tar xzf *.tgz
  pip install fonttools brotli
  python tools/embed-font.py <path to package/>
"""
import base64, io, pathlib, re, sys
from fontTools import subset
from fontTools.ttLib import TTFont

pkg = pathlib.Path(sys.argv[1])
page = pathlib.Path(__file__).resolve().parent.parent / "index.html"
html = page.read_text("utf-8")
slot = re.compile(r'(<style id="font">).*?(</style>)', re.S)
want = {ord(c) for c in slot.sub("", html) if c.isprintable()}
faces = []
for url, ranges in re.findall(r"url\(\./(files/[^)]+)\).*?unicode-range:\s*([^;]+);", (pkg / "index.css").read_text(), re.S):
    have = set()
    for part in ranges.replace("U+", "").split(","):
        a, _, b = part.strip().partition("-")
        have |= set(range(int(a, 16), int(b or a, 16) + 1))
    use = sorted(want & have)
    want -= have
    if not use:
        continue
    font = TTFont(pkg / url)
    opt = subset.Options(flavor="woff2", layout_features=["kern", "tnum"])
    s = subset.Subsetter(opt)
    s.populate(unicodes=use)
    s.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    faces.append('@font-face{font-family:"Chiron GoRound TC";font-weight:200 900;font-display:swap;'
                 f'src:url(data:font/woff2;base64,{base64.b64encode(buf.getvalue()).decode()}) format("woff2");'
                 f'unicode-range:{",".join(f"U+{u:X}" for u in use)}}}')
page.write_text(slot.sub(lambda m: m[1] + "\n".join(faces) + m[2], html), "utf-8")
print(len(faces), "slices,", sum(map(len, faces)) // 1024, "KB; not in font:", "".join(map(chr, sorted(want))))
