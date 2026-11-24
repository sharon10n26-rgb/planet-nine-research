"""Typeset the immutable Word source, retaining its body and table-cell ordering."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
import unicodedata
from zipfile import ZipFile

from lxml import etree

from display import DISPLAYS

DOCX_SHA = 'bc4f36aad82eeda761d38bd27d9b4eaf7f3713be8881d368c0079413737814e4'
FIGURES = {
    36: ('1', ('figure1.pdf',)),
    89: ('2', ('figure2.pdf',)),
    100: ('3', ('figure3ab.pdf', 'figure3cd.pdf')),
    121: ('4', ('figure4.pdf',)),
    253: ('B1', ('figure_b1.pdf',)),
}
EARLY_FIGURE_PLACEMENT = {83: 89, 249: 253}
EARLY_TABLE_PLACEMENT = {278: 294}
TABLES = {
    14: ('1', 'Prior Work Comparison', (.161,.222,.149,.168,.184)),
    58: ('2', 'Assumption Hierarchy', (.086,.197,.186,.205,.211)),
    133: ('3', 'Real-TNO Catalog Feasibility', (.151,.181,.156,.202,.196)),
    148: ('4', 'Conditional Decision Guide', (.179,.226,.225,.269)),
    232: ('B1', 230, (.142,.226,.154,.183,.184)),
    244: ('B2', 242, (.199,.322,.380)),
    270: ('B3', 268, (.180,.492,.233)),
    294: ('C1', 292, (.146,.178,.211,.182,.168)),
}

TEXT_ESCAPES = {
    '\\': r'\textbackslash{}', '&':r'\&','%':r'\%','$':r'\$','#':r'\#',
    '_':r'\_', '{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}',
    '–':'--','—':'---','’':"'", '…':r'\ldots{}', '§':r'\S', '<':r'\textless{}','>':r'\textgreater{}',
}
MATH = dict(zip(
    'αβγδεηθκλμνπρστωφψχΩΔΠϖℓℝΣ∏∇×·−±∓≥≤≠≈∈⊆↦→⇒∝⊕≳∀√☉°′',
    r'\alpha \beta \gamma \delta \epsilon \eta \theta \kappa \lambda \mu \nu \pi \rho \sigma \tau \omega \phi \psi \chi \Omega \Delta \Pi \varpi \ell \mathbb{R} \sum \prod \nabla \times \cdot - \pm \mp \ge \le \ne \approx \in \subseteq \mapsto \to \Rightarrow \propto \oplus \gtrsim \forall \surd \odot {}^\circ \prime'.split(),
    strict=True,
))
SCRIPT = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ᵀᵈ⁽ᴮ⁾₀₁₂₃₄₅₆₇₈₉₊₋','0123456789+-Td(B)0123456789+-')
SUPER = r'[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ᵀᵈ⁽ᴮ⁾]'
SUB = r'[₀₁₂₃₄₅₆₇₈₉₊₋]'
MATH_BASE = r'[a-zA-ZαβγδεηθκλμνπρστωφψχΩΔΠϖℓℝΣ∏∇ê]+̂?'
ATOM_TAIL = rf"(?:_(?:\{{[^{{}}]+\}}|(?:min|max|MC|eff|apo|onset|elig|sel|sep|flip|obs|true|train|cp7|iz|2D|[0-9]+|[A-Za-zθ±−+☉]))|\^\([^()]+\)|\^[0-9dB]|{SUPER}+|{SUB}+|[′*])*"
ATOM = rf'(?:{MATH_BASE}{ATOM_TAIL}|\d+(?:\.\d+)?(?:{SUPER}+|{SUB}+|[°σ])?)'

# Only structurally mathematical spans are rewritten. Repository paths and IDs take priority.
PATH_PATTERN = (
    r'(?<![\w-])(?:cp\d+[a-z]?|paper|diagnostics)/[\w.*-]+(?:/[\w.*-]*)*(?<!\.)'
    r'|(?<![\w-])[\w*.-]+\.(?:csv|json|md|py|txt|npz|log)\b'
    r'|(?<![\w-])[AB]-(?:conditional|scaling)-[^\s;,]+'
)
SECTION_REF = r'\b(?P<topic>Sections?|Sect\.|Appendix|Figure|Table|Proposition) (?P<number>(?:[ABC]\.\d+|[ABC][123]|[1-6](?:\.\d+)?|[ABC]))(?P<panel>(?<=\d)[A-D](?:/[A-D])?)?(?![\w.]\w)'
CITATIONS = {
    'Batygin & Brown': {'2016':'bb16'}, 'Bernardinelli et al.': {'2020':'ber20','2022':'desy6'},
    'Brown & Batygin': {'2019':'bb19','2021':'bb21'}, 'Brown, Holman, & Batygin': {'2024':'pan24'},
    'Davies':{'1987':'davies'}, 'Gross & Vitells':{'2010':'gross'}, 'Hemerik & Goeman':{'2018':'hemerik'},
    'Holman et al.':{'2025':'holman'}, 'Madigan & McCourt':{'2016':'mm16'}, 'Merritt et al.':{'2025':'merritt'},
    'Napier et al.':{'2021':'napier'}, 'Phipson & Smyth':{'2010':'phipson'},
    'Pichierri & Batygin':{'2025':'pb25'}, 'Romano & Wolf':{'2005':'rw05'},
    'Rosenbaum & Silber':{'2009':'rosen'}, 'Shankman et al.':{'2017':'shankman'},
    'Siraj, Chyba, & Tremaine':{'2025a':'sct25','2025b':'meanplane','2026':'sct26'},
    'Trujillo & Sheppard':{'2014':'trujillo'}, 'Zderic et al.':{'2020':'zderic20'},
    'Zderic & Madigan':{'2020':'zm20'},
}
CITE_RE = re.compile(
    r'(?P<authors>'+'|'.join(re.escape(s) for s in sorted(CITATIONS,key=len,reverse=True))
    + r')(?P<space> \(?)(?P<years>(?:19|20)\d{2}[ab]?(?:, (?:19|20)\d{2}[ab]?)*)'
)
MATH_RE = re.compile(
    rf'(?P<expr>(?<![\w])(?:[+−±]?{ATOM})'
    rf'(?:\s*(?:[=<>≤≥∈∼≠≈±∝≳×→·]|:=)\s*(?:[+−±]?{ATOM}))+)'
    rf'|(?P<notation>(?<![A-Za-z0-9])(?:'
    rf'{MATH_BASE}(?:_(?:\{{[^{{}}]+\}}|(?:min|max|MC|eff|apo|onset|elig|sel|sep|flip|obs|true|train|cp7|iz|2D|[0-9]+|[A-Za-zθ±−+☉]))|\^\([^()]+\)|\^[0-9dB]|{SUPER}+|{SUB}+|[′*]){ATOM_TAIL}'
    rf'|\([^()]*\){SUPER}+|{SUPER}+|{SUB}+|[A-Za-zαβγδεηθκλμνπρστωφψχΩΔΠϖ]̂|[êĴẑĜ]|[αβγδεηθκλμνπρστωφψχΩΔΠϖℓℝΣ∏∇×·−±∓≥≤≠≈∈⊆↦→⇒∝⊕≳∀√☉°′]'
    rf'|\d+(?:\.\d+)?(?:{SUPER}+|[°σ])|[−±]\d+(?:\.\d+)?))'
    r'|(?P<symbol>[αβγδεηθκλμνπρστωφψχΩΔΠϖℓℝΣ∏∇×·−±∓≥≤≠≈∈⊆↦→⇒∝⊕≳∀√☉°′])'
)
INLINE_MATH = {
    'exp(θᵀê)/[2π I₀(|Π_J θ|)]':r'\exp(\theta^{\mathsf T}\hat e)/[2\pi I_0(\lvert\Pi_J\theta\rvert)]',
    'Π_J = I − ĴĴᵀ':r'\Pi_J=I-\hat J\hat J^{\mathsf T}',
    'G_i = (r̂_i, r_i, a_i, e_i, Ĵ_i)':r'G_i=(\hat r_i,r_i,a_i,e_i,\hat J_i)',
    'F(E, J, ê, Ĵ) = g(E, J, Ĵ) f(ê | Ĵ)':r'F(E,J,\hat e,\hat J)=g(E,J,\hat J)\,f(\hat e\mid\hat J)',
    'ê_{i,s_i} = m_i + s_i x_i':r'\hat e_{i,s_i}=m_i+s_i x_i',
    'θ = κ k̂ ∈ ℝ³':r'\theta=\kappa\hat k\in\mathbb{R}^3',
    'Z_i = 2 exp(θ · m_i) cosh(z_i)':r'Z_i=2\exp(\theta\cdot m_i)\cosh(z_i)',
    'H_0: θ = 0':r'H_0:\theta=0',
    'H² = 2er':r'H^2=2er',
    '|m|² + |x|² = 1':r'\lvert m\rvert^2+\lvert x\rvert^2=1',
    'sin(φ/2) = A/H':r'\sin(\phi/2)=A/H',
    'cos(φ/2) = D/H':r'\cos(\phi/2)=D/H',
    'χ²_{rank(V_{a*})}':r'\chi^2_{\operatorname{rank}(V_{a^*})}',
    'r_eff = rank(V) ∈ {0, 1, 2, 3}':r'r_{\mathrm{eff}}=\operatorname{rank}(V)\in\{0,1,2,3\}',
    'max_i x_iᵀ V⁺ x_i → 0':r'\max_i x_i^{\mathsf T}V^+x_i\to0',
    'max_i x_iᵀV⁺x_i → 0':r'\max_i x_i^{\mathsf T}V^+x_i\to0',
    'Cov(U | G) = XᵀI_nX = V':r'\operatorname{Cov}(U\mid G)=X^{\mathsf T}I_n X=V',
    'Cov(U | G) = V':r'\operatorname{Cov}(U\mid G)=V',
    'XᵀΣ_sX':r'X^{\mathsf T}\Sigma_s X',
    'hᵀVh = |Xh|²':r'h^{\mathsf T} Vh=\lvert Xh\rvert^2',
    'ker(V) = ker(X)':r'\ker(V)=\ker(X)',
    'X = LDRᵀ':r'X=LDR^{\mathsf T}',
    'U = RD Lᵀs':r'U=RD L^{\mathsf T}s',
    'r̂ = r/|r|':r'\hat r=r/\lvert r\rvert',
    'A = {a_min^(1), ..., a_min^(M)}':r'A=\{a_{\min}^{(1)},\ldots,a_{\min}^{(M)}\}',
    'A_elig(G) ⊆ A':r'A_{\mathrm{elig}}(G)\subseteq A',
    'K = |A_elig(G)|':r'K=\lvert A_{\mathrm{elig}}(G)\rvert',
    'G_flip = {−1, +1}^d':r'G_{\mathrm{flip}}=\{-1,+1\}^d',
    'G_flip = {−1,+1}^d':r'G_{\mathrm{flip}}=\{-1,+1\}^d',
    'S ∈ {−1,+1}^d':r'S\in\{-1,+1\}^d',
    'S^(b) = g^(b) · S':r'S^{(b)}=g^{(b)}\cdot S',
    'w(g · s, G, Z) = w(s, G, Z)':r'w(g\cdot s,G,Z)=w(s,G,Z)',
    '1 + Σ_b 1(T_b ≥ T₀)':r'1+\sum_b 1(T_b\ge T_0)',
    'floor[(B + 1)α]/(B + 1)':r'\lfloor(B+1)\alpha\rfloor/(B+1)',
    's_i | C':r's_i\mid C',
    'I_sel':r'I_{\mathrm{sel}}',
    'W = 2[ℓ(β̂) − ℓ(β_true)]':r'W=2[\ell(\hat\beta)-\ell(\beta_{\mathrm{true}})]',
    's_i = H h_i Z_i':r's_i=Hh_i Z_i',
    'S_i = H h_i Z_i':r'S_i=Hh_i Z_i',
    'S_i=Hh_iZ_i':r'S_i=Hh_i Z_i',
    'S_i = Hh_iZ_i':r'S_i=Hh_i Z_i',
    'E(S_iS_j | G)=ρ²h_ih_j':r'E(S_i S_j\mid G)=\rho^2 h_i h_j',
    'Pr(Z_i=+1)=(1+ρ)/2':r'\Pr(Z_i=+1)=(1+\rho)/2',
    'V = Σ_i x_i x_iᵀ':r'V=\sum_i x_i x_i^{\mathsf T}',
    '8ε₆₄':r'8\epsilon_{64}',
    '128ε₆₄':r'128\epsilon_{64}',
    'a* = argmax_{a_min ∈ A_elig} Q_{a_min}':r'a^*=\operatorname*{arg\,max}_{a_{\min}\in A_{\mathrm{elig}}}Q_{a_{\min}}',
    'Pr(S_i = +1 | G_i, retained) = logit⁻¹(η h_i)':r'\Pr(S_i=+1\mid G_i,\mathrm{retained})=\operatorname{logit}^{-1}(\eta h_i)',
    '√(2 Δ log L)':r'\sqrt{2\Delta\log L}',
    '√(μ_☉/p)(1 + e cos ν)':r'\sqrt{\mu_\odot/p}(1+e\cos\nu)',
    '√[(1 + e)(r − q)]':r'\sqrt{(1+e)(r-q)}',
    '√[(1 − e)(r_apo − r)]':r'\sqrt{(1-e)(r-r_{\mathrm{apo}})}',
    '√(A² + D²)':r'\sqrt{A^2+D^2}',
    '2 exp(θ · m_i) cosh(z_i)':r'2\exp(\theta\cdot m_i)\cosh(z_i)',
    'exp(κ k̂ · ê) δ(ê · Ĵ)':r'\exp(\kappa\hat k\cdot\hat e)\,\delta(\hat e\cdot\hat J)',
    'exp[(s_i η h_i − |η h_i|)/2]':r'\exp[(s_i\eta h_i-\lvert\eta h_i\rvert)/2]',
    'a* = argmax Q_{a_min}':r'a^*=\operatorname*{arg\,max} Q_{a_{\min}}',
    'T_b = T_max(G, S^(b))':r'T_b=T_{\max}(G,S^{(b)})',
    's_i ∈ {−1, +1}':r's_i\in\{-1,+1\}',
    's ∈ {−1,+1}':r's\in\{-1,+1\}',
}
MATH_MISC = {'<':'<','>':'>','≤':r'\le','≥':r'\ge','∼':r'\sim','|':r'\mid','∶':':','{':r'\{','}':r'\}','%':r'\%','…':r'\ldots'}


def math(value):
    """Translate Word's literal math characters and simple scripts, retaining symbol order."""
    if value in INLINE_MATH and INLINE_MATH[value]:
        return INLINE_MATH[value]
    value = unicodedata.normalize('NFC', value)
    value = value.replace('Ĵ', 'Ĵ').replace('ẑ', 'ẑ').replace('Ĝ', 'Ĝ')
    tokens = re.compile(rf'({SUPER}+|{SUB}+|_\{{[^{{}}]*\}}|_(?:min|max|MC|eff|apo|onset|elig|sel|sep|flip|obs|true|train|cp7|iz|2D|[0-9]+|[A-Za-zθ±−+☉])|\^\([^()]+\)|\^[0-9dB]|[A-Za-zαβγδεηθκλμνπρστωφψχΩΔΠϖ]̂|ê|cosh|sinh|tanh|sech|exp|argmax|ln|cos|sin|(?<=\d)°|.)',re.S)
    parts = []
    for token in tokens.findall(value):
        if re.fullmatch(SUPER+r'+',token):
            exponent = token.translate(SCRIPT).replace('T',r'\mathsf{T}')
            parts.append('^{'+exponent+'}')
        elif re.fullmatch(SUB+r'+',token):
            parts.append('_{'+token.translate(SCRIPT)+'}')
        elif token.startswith('_') and len(token) > 1:
            sub = token[2:-1] if token.startswith('_{') else token[1:]
            if sub in ('min','max','MC','eff','apo','onset','elig','sel','sep','flip','obs','true','train','cp7'):
                parts.append(r'_{\mathrm{'+sub+'}}')
            else:
                parts.append('_{'+math(sub)+'}')
        elif token.startswith('^') and len(token) > 1:
            parts.append('^{'+token[1:]+'}')
        elif token.endswith('̂'):
            parts.append(r'\hat{'+MATH.get(token[0],token[0])+'}')
        elif token == 'ê':
            parts.append(r'\hat{e}')
        elif token in ('ln','exp','cos','sin','tanh','cosh','sinh'):
            parts.append('\\'+token+' ')
        elif token in ('sech','argmax'):
            parts.append(r'\operatorname{'+token+'}')
        elif token == '*':
            parts.append('^*')
        elif token in MATH or token in MATH_MISC:
            parts.append((MATH | MATH_MISC)[token]+' ')
        else:
            parts.append(token)
    return ''.join(parts).strip()


def escape(text):
    return ''.join(TEXT_ESCAPES.get(char,char) for char in text)


def render_plain(text):
    tokens = []
    def hold(code):
        tokens.append(code)
        return '\x01'+str(len(tokens)-1)+'\x02'
    text = text.replace('Ĵ','Ĵ').replace('ẑ','ẑ').replace('Ĝ','Ĝ')
    if 'B-scaling-N{25,50,100}-k2-a250' in text:
        text = text.replace('B-scaling-N{25,50,100}-k2-a250',
                            hold(r'\texttt{B-scaling-N\char123 25,50,100\char125-k2-a250}'))
    text = re.sub(r'\b(?:OPENBLAS_NUM_THREADS=1|OMP_NUM_THREADS=1|PYTHONDONTWRITEBYTECODE=1|cp10\.tools\.audit_archive)\b',
                  lambda m:hold(r'\nolinkurl{'+m[0]+'}'),text)
    text = text.replace('DES/OSSOS/ST/etc.', hold(r'DES/\allowbreak OSSOS/\allowbreak ST/\allowbreak etc.'))
    text = re.sub(PATH_PATTERN, lambda m:hold(r'\nolinkurl{'+m[0]+'}'), text)
    for term, tex in sorted(INLINE_MATH.items(), key=lambda item:-len(item[0])):
        if tex:
            text = text.replace(term, hold('$'+tex+'$')) if term in text else text
    def encode_citation(match):
        authors, space, year_string = match.group('authors','space','years')
        years = year_string.split(', ')
        if not set(years) <= set(CITATIONS[authors]):
            return match[0]
        visible_first_year = authors+space+years[0] if space == ' ' else years[0]
        formatted = [(f'cite.{CITATIONS[authors][year]}',visible_first_year if i==0 else year)
                     for i,year in enumerate(years)]
        linked = ', '.join(r'\hyperlink{'+label+'}{'+escape(word)+'}' for label,word in formatted)
        return hold((escape(authors+space) if space != ' ' else '')+linked)
    text = CITE_RE.sub(encode_citation,text)
    text = re.sub(r'\bEquation \(A(\d+)\)',lambda m:hold(r'Equation~\eqref{eq:A'+m[1]+'}'),text)
    text = re.sub(r'\bEquations \(A(\d+)\)–\(A(\d+)\)', lambda m:hold(
        r'Equations~\eqref{eq:A'+m[1]+r'}--\eqref{eq:A'+m[2]+'}'),text)
    def xref(match):
        topic,num,panel = match.group('topic','number','panel')
        if topic == 'Figure' and num in ('1','2','3','4','B1'):
            label = 'fig:'+num
        elif topic == 'Table' and num in ('1','2','3','4','B1','B2','B3','C1'):
            if num == '1' and re.search(r'SCT25(?: \([^()]*,\s*|\s+)$',text[:match.start()]):
                return match[0]
            label = 'tab:'+num
        elif topic == 'Proposition' and num == '1':
            label = 'prop:rank'
        elif topic in ('Section','Appendix') and (re.fullmatch(r'[1-6](?:\.\d+)?',num) or re.fullmatch(r'[ABC](?:\.\d+)?',num)):
            label = 'sec:'+num
        else:
            return match[0]
        return hold(topic+r'~\ref{'+label+'}'+(panel or ''))
    text = re.sub(SECTION_REF,xref,text)
    text = re.sub(r'\bEq\. (\d+)',lambda m:hold('Eq.~'+m[1]),text)
    text = re.sub(r'(?<![\w/])([ABC]\.\d+)(?![\d/])',lambda m:hold(r'\ref{sec:'+m[1]+'}'),text)
    text = re.sub(r'\bmap \(A18\)',lambda _:hold(r'map~\eqref{eq:A18}'),text)
    text = re.sub(r'\b(SCT25|SCT26)\b',lambda m:hold(r'\hyperlink{cite.'+m[1].lower()+'}{'+m[1]+'}'),text)
    text = MATH_RE.sub(lambda m:hold('$'+math(m[0])+'$'),text)
    # Escape the remaining prose without changing punctuation or capitalization.
    rendered = escape(text)
    return re.sub('\x01(\\d+)\x02', lambda m:tokens[int(m[1])], rendered)


class WordSource:
    def __init__(self, path:Path):
        archive = path.read_bytes()
        assert sha256(archive).hexdigest() == DOCX_SHA, "Authoritative DOCX hash mismatch"
        with ZipFile(path) as word:
            root = etree.fromstring(word.read('word/document.xml'))
            self.ns = {k:v for k,v in root.nsmap.items() if k}
            self.body = root.find('w:body',self.ns)
            self.links = {x.get('Id'):x.get('Target') for x in
                          etree.fromstring(word.read('word/_rels/document.xml.rels'))}
        self.count = Counter(etree.QName(node).localname for node in self.body.iter())
        assert (self.count['tbl'],self.count['drawing'],self.count['oMath'],self.count['hyperlink']) == (8,5,0,44)
        assert self.count['vMerge']==self.count['gridSpan']==0

    def xpath(self,node,path):
        return node.xpath(path,namespaces=self.ns)

    def raw(self,node):
        return ''.join(self.xpath(node,'.//w:t/text()'))

    def text(self,paragraph,*,trim_prefix=''):
        rendered = []
        segments = []
        for child in paragraph:
            kind = etree.QName(child).localname
            if kind == 'hyperlink':
                rid = child.get('{'+self.ns['r']+'}id')
                segments.append((self.raw(child),False,False,self.links[rid]))
            elif kind == 'r':
                text = self.raw(child)
                bold = bool(self.xpath(child,'w:rPr/w:b[not(@w:val="0")]'))
                italic = bool(self.xpath(child,'w:rPr/w:i[not(@w:val="0")]'))
                if not text:
                    continue
                if segments and segments[-1][1:] == (bold,italic,None):
                    previous, *_ = segments.pop()
                    text = previous+text
                segments.append((text,bold,italic,None))
        for text,bold,italic,link in segments:
            if trim_prefix:
                cut=min(len(trim_prefix),len(text))
                assert trim_prefix[:cut] == text[:cut]
                text,trim_prefix=text[cut:],trim_prefix[cut:]
            if not text:
                continue
            match = re.match(r'^( +)?(.*?)( +)?$',text,re.S)
            leading,body,trailing = match.groups()
            if not body:
                rendered.append(text)
                continue
            code=render_plain(body)
            if italic:
                code=r'\emph{'+code+'}'
            if bold:
                code=r'\textbf{'+code+'}'
            if link:
                assert link.startswith('https://') and not re.search(r'[{}%\\]',link)
                code=r'\href{'+link+'}{'+code+'}'
            rendered.append((leading or '')+code+(trailing or ''))
        result = ''.join(rendered)
        # Word bolds only the ASCII base characters of these math expressions.
        result = result.replace(r'w(\textbf{r}\_i)', r'$w(\mathbf r_i)$')
        result = result.replace(r'$\hat{r}$ = \textbf{r}/|\textbf{r}|',
                                r'$\hat r=\mathbf r/\lvert\mathbf r\rvert$')
        assert not trim_prefix
        return result


def table_source(word,index):
    number,title,widths=TABLES[index]
    node=word.body[index]
    rows=word.xpath(node,'./w:tr')
    specs = ''.join(r'>{\raggedright\arraybackslash}p{'+str(width)+r'\textwidth}' for width in widths)
    title_tex = escape(title) if isinstance(title,str) else word.text(word.body[title],trim_prefix=f'Table {number}. ')
    matrix = []
    for row in rows:
        cells = word.xpath(row,'./w:tc')
        assert len(cells) == len(widths)
        matrix.append(['\n'.join(word.text(p) for p in word.xpath(cell,'./w:p')) for cell in cells])
    lines = [r'\FloatBarrier',r'\startlongtable'] if number == 'B3' else []
    options = '' if number == 'B3' else '[!t]'
    lines += [r'\begin{deluxetable*}{'+specs+'}'+options,
              r'\tablecaption{'+title_tex+r'\label{tab:'+number+'}}',
              r'\tabletypesize{\small}',r'\tablewidth{0pt}',
              r'\tablehead{'+' & '.join(r'\colhead{\parbox[t]{'+str(width)+r'\textwidth}{\raggedright '+cell+'}}'
                                        for width,cell in zip(widths,matrix[0],strict=True))+'}',
              r'\startdata']
    lines += [' & '.join(row)+r' \\' for row in matrix[1:]]
    lines += [r'\enddata',r'\end{deluxetable*}']
    return '\n'.join(lines)+'\n',matrix


def figure_source(word,index):
    number,filenames=FIGURES[index]
    caption=word.text(word.body[index+1],trim_prefix=f'Figure {number}. ')
    lines=[r'\begin{figure*}[!t]',r'\centering']
    for asset in filenames:
        lines.append(r'\includegraphics[width=\textwidth]{figures/'+asset+'}')
        if len(filenames)>1 and asset==filenames[0]:
            lines.append(r'\par\smallskip')
    lines += [r'\caption{'+caption+r'\label{fig:'+number+'}}',r'\end{figure*}']
    return '\n'.join(lines)


def write_project(word,out):
    for child in ('sections','tables','qa'):
        (out/child).mkdir(parents=True, exist_ok=True)
    table_integrity=[]
    for idx,(number,_,_) in TABLES.items():
        source,matrix=table_source(word,idx)
        (out/f'tables/{number}.tex').write_text(source)
        table_integrity.append({'number':number,'word_index':idx,'rows':len(matrix),'columns':len(matrix[0]),
               'table_source_sha256':sha256(source.encode()).hexdigest(),
               'cells':[
                   {'row':r+1,'column':c+1,
                    'docx_text_sha256':sha256(word.raw(cell).encode()).hexdigest(),
                    'tex_cell_sha256':sha256(matrix[r][c].encode()).hexdigest()}
                   for r,row in enumerate(word.xpath(word.body[idx],'./w:tr'))
                   for c,cell in enumerate(word.xpath(row,'./w:tc'))
               ]})
    (out/'qa/tables.json').write_text(json.dumps(table_integrity,indent=2)+'\n')
    equation_numbers=[]
    sections={}
    current=None
    listing=False
    emitted=[]
    skip = (
        {p+1 for p in FIGURES} |
        {title for _,title,_ in TABLES.values() if isinstance(title,int)} |
        set(EARLY_FIGURE_PLACEMENT.values()) | set(EARLY_TABLE_PLACEMENT.values())
    )
    for index,node in enumerate(word.body):
        if index in skip:
            continue
        if index<6 or index>=296:
            continue
        text=word.raw(node)
        list_item=bool(word.xpath(node,'w:pPr/w:numPr/w:numId/@w:val'))
        if listing and not list_item:
            sections[current].append(r'\end{itemize}')
            listing=False
        if index in FIGURES:
            sections[current].append(figure_source(word,index))
        elif index in TABLES:
            sections[current].append(r'\input{tables/'+TABLES[index][0]+'}')
        elif index in DISPLAYS:
            tag=re.search(r'\((A\d+)\)\s*$',text)
            if tag:
                label=tag[1]
                equation_numbers.append(label)
                sections[current].append('\\begin{equation}\n'+DISPLAYS[index]+r'\label{eq:'+label+'}\n\\end{equation}')
            else:
                sections[current].append('\\[\n'+DISPLAYS[index]+'\n\\]')
        elif text.strip():
            style=word.xpath(node,'w:pPr/w:pStyle/@w:val')
            if style==['Heading1']:
                if index==6:
                    current='abstract'
                    sections[current]=[]
                    continue
                tag,title = re.fullmatch(r'(?:Appendix )?([1-6ABC])\. (.+)',text,re.I).groups()
                if index==160:
                    assert title == 'MATHEMATICAL PROOFS AND EDGE CASES'
                    title='Mathematical Proofs and Edge Cases'
                current = tag
                sections[current] = [r'\section{'+render_plain(title)+r'}\label{sec:'+tag+'}']
            elif style==['Heading2']:
                match=re.fullmatch(r'([1-6ABC]\.\d+)\.? (.+)',text)
                assert match
                tag,title=match.groups()
                sections[current].append(r'\subsection{'+render_plain(title)+r'}\label{sec:'+tag+'}')
                if index in EARLY_FIGURE_PLACEMENT:
                    sections[current].append(figure_source(word, EARLY_FIGURE_PLACEMENT[index]))
                if index in EARLY_TABLE_PLACEMENT:
                    number = TABLES[EARLY_TABLE_PLACEMENT[index]][0]
                    sections[current].append(r'\input{tables/'+number+'}')
            elif style==['Heading3']:
                sections[current].append(r'\subsubsection*{'+render_plain(text)+'}')
            elif list_item:
                if not listing:
                    sections[current].append(r'\begin{itemize}')
                    listing=True
                sections[current].append(r'\item '+word.text(node))
            elif index==63:
                # Preserve the exact bold proposition wording and author punctuation.
                anchor=r'\refstepcounter{proposition}\label{prop:rank}'
                segments=word.text(node,trim_prefix='Proposition 1')
                sections[current].append(anchor+r'\textbf{Proposition \theproposition}'+segments)
            else:
                sections[current].append(word.text(node))
            emitted.append(index)
    assert equation_numbers == [f'A{i}' for i in range(1,24)]
    assert list(sections) == ['abstract','1','2','3','4','5','6','A','B','C']
    for identifier,lines in sections.items():
        (out/f'sections/{identifier}.tex').write_text('\n\n'.join(lines)+'\n')
    # Keep the Word-only comparison text outside of the generated PDF; emit counts, not source copies.
    categories={}
    a=word.body
    categories['Abstract']=word.raw(a[7])
    categories['Main-text prose']=' '.join(word.raw(a[i]) for i in emitted if 8<=i<160)
    categories['Appendices']=' '.join(word.raw(a[i]) for i in emitted if 160<=i<296)
    categories['Figure captions']=' '.join(word.raw(a[i+1]) for i in FIGURES)
    categories['Table text']=' '.join(word.raw(c) for i,(_,title,_) in TABLES.items()
         for c in (([a[title]] if isinstance(title,int) else [])+word.xpath(a[i],'.//w:tc')))
    categories['References']=' '.join(word.raw(a[i]) for i in range(298,322))
    categories['Displayed equations']=' '.join(word.raw(a[i]) for i in DISPLAYS)
    counts={category:len(text.split()) for category,text in categories.items()}
    lines=['# Manuscript word-count report','','Counts are from the authoritative Word document before TeX formatting.',
           'Tokens are separated by whitespace. Inline formulas, numeric tokens, heading words within a',
           'category and displayed numbering tokens count as written. A caption or cell is counted once.',
           'The title, author/course metadata, blank lines and Word drafting notes are excluded.',
           'Reference titles and other metadata added during bibliography formatting are excluded.',
           'The displayed-equation row is listed separately so prose totals remain unambiguous.',
           '', '| Category | Whitespace tokens |','| --- | ---: |']
    lines += [f'| {category} | {count:,} |' for category,count in counts.items()]
    lines += [f"| Total under the above rules | {sum(counts.values()):,} |",
              '', f"The frozen abstract is {counts['Abstract']} whitespace tokens by this rule. "
              "PSJ's 250-word guideline is flagged separately. The course build preserves the abstract."]
    (out/'WORD_COUNT_REPORT.md').write_text('\n'.join(lines)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('docx',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    write_project(WordSource(args.docx),args.output)


if __name__ == '__main__':
    main()
