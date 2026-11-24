"""Check an existing production build and optionally compare to the original DOCX."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import fitz

ROOT = Path(__file__).resolve().parents[1]
JOB = ROOT / "planet_nine_psj_twocol"


def validate_word(docx):
    from build_source import WordSource, write_project
    source = WordSource(docx)
    with TemporaryDirectory() as temp:
        temporary = Path(temp)
        write_project(source, temporary)
        files = [*temporary.glob('sections/*.tex'), *temporary.glob('tables/*.tex'),
                 temporary/'qa/tables.json', temporary/'WORD_COUNT_REPORT.md']
        assert len(files) == 20
        for file in files:
            path = file.relative_to(temporary)
            assert file.read_bytes() == (ROOT/path).read_bytes(), f'DOCX reconstruction mismatch: {path}'
    print('Word source verified: 10 section files, 8 tables, 281 source cells, 44 hyperlinks, 5 images.')


def validate_build():
    pdf = fitz.open(JOB.with_suffix('.pdf'))
    auxiliary = JOB.with_suffix('.aux').read_text()
    labels = re.findall(r'\\newlabel\{([^}]+)\}\{\{((?:\\hbox\s*\{A\d+\})|[^{}]*)\}\{(\d+)\}', auxiliary)
    assert len(labels) == len({label for label, _, _ in labels})
    label_map = {label:(num, int(page)) for label,num,page in labels}
    table_summary = json.loads((ROOT/'qa/tables.json').read_text())
    assert len(table_summary) == 8 and sum(len(t['cells']) for t in table_summary)==281
    for table in table_summary:
        n = table['number']
        assert label_map['tab:'+n][0]==n
        assert sha256((ROOT/f'tables/{n}.tex').read_bytes()).hexdigest()==table['table_source_sha256']
    for n in ('1','2','3','4','B1'):
        assert label_map['fig:'+n][0]==n
    for n in ('1','2','3','4','5','6','A','B','C'):
        assert label_map['sec:'+n][0]==n
    for i in range(1,24):
        assert label_map[f'eq:A{i}'][0].endswith('{A'+str(i)+'}')
    assert label_map['prop:rank'][0]=='1'
    assert len(re.findall(r'^\\bibcite\{', auxiliary,flags=re.M)) == 24
    for n,label in (('sct25','2025{a}'),('meanplane','2025{b}')):
        line = next(line for line in auxiliary.splitlines() if line.startswith(r'\bibcite{'+n+'}'))
        assert re.sub(r'\s','',label) in re.sub(r'\s','',line), line
    assert re.search(r'^\\bibcite\{merritt\}\{\{\d+\}\{2025\}', auxiliary,flags=re.M)
    assert abs(label_map['fig:B1'][1] - label_map['sec:B.3'][1]) <= 2
    texfiles = [*ROOT.glob('sections/*.tex'), *ROOT.glob('tables/*.tex')]
    # A1–A5 in the assumption hierarchy are labels, not equation references.
    assert r'\eqref{eq:' not in (ROOT/'tables/2.tex').read_text()
    for file in texfiles:
        for label in re.findall(r'\\(?:eq)?ref\{([^}]+)\}', file.read_text()):
            assert label in label_map, (file.name,label)

    actual_uri_counts = {}
    records = []
    for idx, page in enumerate(pdf,1):
        assert tuple(page.rect) == (0,0,612,792)
        bounds = []
        for block in page.get_text('dict',flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks']:
            for line in block.get('lines',[]):
                for span in line['spans']:
                    if span['text'].strip():
                        bounds.append(span['bbox'])
        assert bounds, f'Page {idx}: blank'
        left, top, right, bottom = [func(b[j] for b in bounds) for j,func in enumerate((min,min,max,max))]
        assert left >= 24 and right <= 588 and top >= 19 and bottom <= 774, (idx,(left,top,right,bottom))
        anchors = [ls for ls,(_,pg) in label_map.items() if pg==idx and not ls.startswith('eq:')]
        records.append((idx,len(bounds),len(page.get_xobjects()), ' '.join(anchors),
                        *(round(x,2) for x in (left,top,right,bottom))))
        for link in page.get_links():
            if link.get('uri'):
                uri = link['uri']
                actual_uri_counts[uri] = actual_uri_counts.get(uri, 0) + 1

    source_links = json.loads((ROOT/'qa/source-links.json').read_text())
    assert len(source_links)==44 and all(link['ok'] for link in source_links)
    assert all(link['url'] in actual_uri_counts for link in source_links)
    assert sum(actual_uri_counts[x['url']] for x in source_links) >= 44
    full = '\n'.join(page.get_text() for page in pdf)
    for target in ('Liu Xinrui','21149330','Figure B1.',str('11.60%'),'221/4,997','1,239/1,999','5.03%','SCT25','SCT26'):
        assert target in full, target
    log = (ROOT/'qa/PDFLATEX_FINAL.txt').read_text()
    assert not re.search(r'Overfull|Underfull|Missing character|Undefined control sequence|undefined on input'
                         r'|There were undefined references|destination with the same identifier|'
                         r'Warning:.*(?:Font shape|changed|Reference|Citation)', log,re.I)
    assert 'Output written on planet_nine_psj_twocol.pdf' in log
    with (ROOT/'qa/page-inventory.csv').open('w',newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['page','text_spans','form_xobjects','resolved_anchors','left_pt','top_pt','right_pt','bottom_pt'])
        writer.writerows(records)
    print(f'{len(pdf)} pages checked. All 5 figure numbers, 8 table numbers, 23 Appendix A equations, '
          '24 bibliography entries and 44 DOCX hyperlinks verified.')


if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--docx',type=Path)
    args=parser.parse_args()
    if args.docx:
        validate_word(args.docx)
    validate_build()
