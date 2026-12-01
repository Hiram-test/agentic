from zipfile import ZipFile
from lxml import etree as E
z=ZipFile('input/manuscript.docx')
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
def q(n,s):return n.xpath(s,namespaces=ns)
def w(k):return '{'+ns['w']+'}'+k
def txt(n):return ''.join(q(n,'.//w:t/text()'))
d=E.fromstring(z.read('word/document.xml')); c=E.fromstring(z.read('word/comments.xml'))
ps=q(d,'//w:body//w:p')
if __name__=='__main__':
 for n in c:print(int(n.get(w('id')))+1,txt(n))
 for i,p in enumerate(ps):
  print(i,''.join(n.text or '' if n.tag==w('t') else ('{'+str(n.text)+'}' if n.tag==w('instrText') else f'[{E.QName(n).localname}:{int(n.get(w("id")))+1}]') for n in p.iter() if n.tag in [w(k) for k in ('t','instrText','commentRangeStart','commentRangeEnd')]))
