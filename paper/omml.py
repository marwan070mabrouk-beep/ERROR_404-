# Tiny helpers to write Word XML (runs, OMML math, paragraphs, tables).
def esc(s): return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
def r(t, plain=False):
    return "<m:r>"+('<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else "")+'<m:t xml:space="preserve">'+esc(t)+"</m:t></m:r>"
def o(t): return r(t, True)
def sub(b, s): return f"<m:sSub><m:e>{b}</m:e><m:sub>{s}</m:sub></m:sSub>"
def sup(b, s): return f"<m:sSup><m:e>{b}</m:e><m:sup>{s}</m:sup></m:sSup>"
def fr(n, d): return f'<m:f><m:fPr><m:type m:val="bar"/></m:fPr><m:num>{n}</m:num><m:den>{d}</m:den></m:f>'
def bar(e): return f'<m:bar><m:barPr><m:pos m:val="top"/></m:barPr><m:e>{e}</m:e></m:bar>'
def par(e, a="(", b=")"): return f'<m:d><m:dPr><m:begChr m:val="{a}"/><m:sepChr m:val=""/><m:endChr m:val="{b}"/><m:grow/></m:dPr><m:e>{e}</m:e></m:d>'
def M(*xs): return "<m:oMath>"+"".join(xs)+"</m:oMath>"
def T(s): return '<w:r><w:t xml:space="preserve">'+esc(s)+"</w:t></w:r>"
def B(s): return '<w:r><w:rPr><w:bCs/><w:b/></w:rPr><w:t xml:space="preserve">'+esc(s)+"</w:t></w:r>"
def P(*items, style="MMBody", extra=""): return f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{extra}</w:pPr>'+"".join(items)+"</w:p>"
def EQ(num, *xs):
    return ('<w:p><w:pPr><w:pStyle w:val="MMEq"/><w:tabs><w:tab w:pos="4153" w:val="center"/><w:tab w:pos="8306" w:val="right"/></w:tabs>'
            '<w:spacing w:before="80" w:after="80"/></w:pPr><w:r><w:tab/></w:r>'+M(*xs)+
            f'<w:r><w:t xml:space="preserve"> </w:t></w:r><w:r><w:tab/></w:r><w:r><w:t>({num})</w:t></w:r></w:p>')
def cell(items, head=False, left=False):
    tcpr = ('<w:tcPr><w:tcBorders><w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/></w:tcBorders><w:vAlign w:val="bottom"/></w:tcPr>'
            if head else "<w:tcPr/>")
    jc = "left" if left else "center"
    return f'<w:tc>{tcpr}<w:p><w:pPr><w:pStyle w:val="MMTabCell"/><w:keepNext/><w:jc w:val="{jc}"/></w:pPr>{"".join(items)}</w:p></w:tc>'
def row(cells, head=False):
    trpr = '<w:trPr><w:cantSplit/><w:tblHeader w:val="true"/></w:trPr>' if head else "<w:trPr><w:cantSplit/></w:trPr>"
    return "<w:tr>"+trpr+"".join(cells)+"</w:tr>"
def table(widths, rows):
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    return ('<w:tbl><w:tblPr><w:tblW w:type="pct" w:w="5000"/><w:jc w:val="left"/><w:tblBorders>'
            '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/><w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/></w:tblBorders>'
            '<w:tblLook w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="0" w:val="0020"/></w:tblPr>'
            f"<w:tblGrid>{grid}</w:tblGrid>"+"".join(rows)+"</w:tbl>")
