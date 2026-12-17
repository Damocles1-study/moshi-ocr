"""Small, dependency-free WordprocessingML writer for plain text manuscripts."""
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile
import re

def document(text):
    if not isinstance(text,str) or len(text)>200000:
        raise ValueError('文稿需在 20 万字符以内')
    text=re.sub('[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]','',text)
    lines=text.replace('\r\n','\n').replace('\r','\n').split('\n')
    parts=[]
    for i,line in enumerate(lines):
        title=(i==0 and len(lines)>2 and lines[1]=='' and 0<len(line.strip())<=28
               and not line.startswith(('　',' ')) and not re.search('[。！？.!?]$',line))
        align='<w:jc w:val="center"/>' if title else ''
        size=36 if title else 24
        parts.append(f"""<w:p><w:pPr><w:spacing w:after="0" w:line="360" w:lineRule="auto"/>{align}</w:pPr>
<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="宋体"/>
<w:sz w:val="{size}"/></w:rPr><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>""")
    output=BytesIO()
    with ZipFile(output,'w',ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>''')
        z.writestr('_rels/.rels','''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>''')
        z.writestr('word/document.xml','''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'''+''.join(parts)+'''
<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr></w:body></w:document>''')
    return output.getvalue()
