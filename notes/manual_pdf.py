# DRUM_MANUAL.md -> BlastTracker_Manual.pdf, next to it.   ~/dev/pdf-venv/bin/python notes/manual_pdf.py [light] [manual.md] [out.pdf]      (run it again after every change to the manual; light: black on white, for printing)
# Taken over from the cello's manual (GuitarPIG/notes/pitchlab/gamba3/manual_pdf.py).
# Knows only the Markdown the manual uses: headings, paragraphs, lists, tables, code, bold, italic.
import sys, os, re, html, fitz
HERE = os.path.dirname(os.path.abspath(__file__)); A = [a for a in sys.argv[1:] if a != 'light']; LIGHT = 'light' in sys.argv[1:]; SRC = A[0] if A else HERE + '/DRUM_MANUAL.md'; L = open(SRC).read().split('\n'); H = []; i = 0
def inline(s):
    keep = []; s = re.sub(r'`([^`]+)`', lambda m: keep.append(m[1]) or '\0%d\0' % (len(keep) - 1), s); s = html.escape(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s); s = re.sub(r'(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])', r'<i>\1</i>', s); return re.sub('\0(\\d+)\0', lambda m: '<code>%s</code>' % html.escape(keep[int(m[1])], quote=False), s)
def cells(r): return [c.strip() for c in r.strip().strip('|').split('|')]
item = re.compile(r'(- \[ \] |- |\d+\. )')
while i < len(L):
    s = L[i]
    if not s.strip() or s.strip() == '---': i += 1
    elif s.startswith('```'):
        j = i + 1
        while not L[j].startswith('```'): j += 1
        H.append('<pre>%s</pre>' % html.escape('\n'.join(L[i + 1:j]))); i = j + 1
    elif s.startswith('#'): n = len(s) - len(s.lstrip('#')); H.append('<h%d>%s</h%d>' % (n, inline(s[n:].strip()), n)); i += 1
    elif s.startswith('|'):
        R = []
        while i < len(L) and L[i].startswith('|'): R.append(cells(L[i])); i += 1
        W = [min(60, max(len(r[c]) for r in R if c < len(r))) for c in range(len(R[0]))]; W = [max(w, 7) for w in W]; row = lambda r, t: '<tr>%s</tr>' % ''.join('<%s width="%d%%">%s</%s>' % (t, 100 * W[c] / sum(W), inline(v), t) for c, v in enumerate(r)); H.append('<table>%s%s</table>' % (row(R[0], 'th'), ''.join(row(r, 'td') for r in R[2:])))
    elif item.match(s):
        while i < len(L) and item.match(L[i]):
            m = item.match(L[i])[0]; v = [L[i][len(m):]]; i += 1
            while i < len(L) and L[i].strip() and not item.match(L[i]) and L[i][0] not in '|#`': v.append(L[i].strip()); i += 1
            H.append('<p class="li">%s %s</p>' % ('[&nbsp;&nbsp;]' if '[' in m else '&#8226;' if m[0] == '-' else m.strip(), inline(' '.join(v))))
    else:
        v = []
        while i < len(L) and L[i].strip() and L[i][0] not in '|#' and not L[i].startswith('```') and not item.match(L[i]): v.append(L[i].strip()); i += 1
        H.append('<p>%s</p>' % inline(' '.join(v)))
CSS = '''@page{margin:0} body{margin:0;padding:0;font-family:sans-serif;font-size:10pt;line-height:1.35;color:INK} h1{font-size:21pt} h2{font-size:15pt;margin-top:0;color:HEAD} h3{font-size:11.5pt;margin-top:0;color:HEAD}
p{margin:0} p.li{margin:0 0 0 14pt;text-indent:-10pt} table{margin:4pt 0 4pt 0} td,th{font-size:8.5pt;padding:3pt 5pt;border:0.5px solid LINE;text-align:left;vertical-align:top} th{background-color:TOP} code,pre{font-family:monospace;font-size:8.5pt} pre{background-color:BOX;margin:2pt 0 2pt 0}'''
for a, b in zip(('HEAD', 'INK', 'LINE', 'TOP', 'BOX'), ('#1f4e79', '#000000', '#aaaaaa', '#e4ecf4', '#f2f2f2') if LIGHT else ('#8fc1ef', '#dddddd', '#555555', '#2b3440', '#26282b')): CSS = CSS.replace(a, b)
G = []; hold = ''   # blocks that stay together: a heading or a lone bold line goes with what follows
for h in H:
    if h.startswith('<h') or re.fullmatch(r'<p><b>[^<]*</b></p>', h): hold += h
    else: G.append(hold + h); hold = ''
if hold: G.append(hold)
out = A[1] if len(A) > 1 else HERE + '/BlastTracker_Manual.pdf'; tmp = out + '.part'; w = fitz.DocumentWriter(tmp); page = fitz.paper_rect('letter'); X0, X1, TOP, END = 50, page.width - 50, 48, page.height - 54; d = w.begin_page(page); y = TOP
for g in G:   # each block by itself: on the next page if it doesn't fit here, split only if it is longer than a page
    gap = 14 if '<h2' in g else 7 if '<h3' in g else 0; y += gap if y > TOP else 0; s = fitz.Story('<body>%s</body>' % g, user_css=CSS); more, r = s.place(fitz.Rect(X0, y, X1, END))
    if more and y > TOP: w.end_page(); d = w.begin_page(page); y = TOP; s = fitz.Story('<body>%s</body>' % g, user_css=CSS); more, r = s.place(fitz.Rect(X0, y, X1, END))
    s.draw(d)
    while more: w.end_page(); d = w.begin_page(page); more, r = s.place(fitz.Rect(X0, TOP, X1, END)); s.draw(d)
    y = fitz.Rect(r).y1 + (3 if g.endswith('</p>') and 'class="li"' in g else 6)
w.end_page()
w.close(); D = fitz.open(tmp)
for n, p in enumerate(D):
    if not LIGHT: p.draw_rect(p.rect, color=None, fill=(.09, .095, .10), overlay=False)          # the user's pages are dark, always
    p.insert_text((page.width / 2 - 30, page.height - 28), 'page %d of %d' % (n + 1, len(D)), fontsize=8, color=(.45, .45, .45))
D.set_metadata(dict(title=L[0].lstrip('# '))); D.save(out, garbage=3, deflate=True); D.close(); os.remove(tmp); print(out, n + 1, 'pages')
