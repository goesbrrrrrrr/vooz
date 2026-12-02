"""Общие функции для отчётов и расчётов по ТМО."""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def fmt(x, digits=6):
    return f'{x:.{digits}f}'.replace('.', ',')


def csv_table(path, headers, rows):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(headers)
        w.writerows(rows)


def generator(birth, death):
    """Строки Q: интенсивности переходов ИЗ состояния i В состояние j."""
    n = len(birth) + 1
    q = np.zeros((n, n))
    for i, b in enumerate(birth): q[i, i+1] = b
    for i, d in enumerate(death): q[i+1, i] = d
    q -= np.diag(q.sum(axis=1))
    return q


def stationary(q):
    a = q.T.copy()
    a[-1] = 1
    b = np.zeros(len(q)); b[-1] = 1
    p = np.linalg.solve(a, b)
    assert np.all(p >= -1e-12) and np.isclose(p.sum(), 1)
    assert np.max(np.abs(p @ q)) < 1e-9
    return p


def rk4(q, p, h, steps):
    """Интегрирование p' = Qᵀ p; p — вектор-столбец."""
    p = np.asarray(p, dtype=float)
    a = q.T
    history = [p.copy()]
    for _ in range(steps):
        k1 = a @ p
        k2 = a @ (p + h*k1/2)
        k3 = a @ (p + h*k2/2)
        k4 = a @ (p + h*k3)
        p = p + h*(k1 + 2*k2 + 2*k3 + k4)/6
        history.append(p.copy())
    return np.arange(steps+1)*h, np.array(history)


def check_history(history):
    assert np.min(history) >= -1e-9, 'Отрицательная вероятность'
    assert np.allclose(history.sum(axis=1), 1, atol=1e-9), 'Нарушена нормировка'


def plot_probs(path, t, p, prefix='p', title='Вероятности состояний', first_index=0):
    fig, ax = plt.subplots(figsize=(8, 4.1), layout='constrained')
    for i in range(p.shape[1]):
        ax.plot(t, p[:, i], label=f'{prefix}{i+first_index}', linewidth=1.6)
    ax.set(xlabel='Время t', ylabel='Вероятность', title=title, ylim=(-.015, 1.025))
    ax.grid(alpha=.25); ax.legend(ncol=min(5, p.shape[1]), fontsize=9)
    fig.savefig(path, dpi=180); plt.close(fig)


def plot_graph(path, q, labels=None, linear=False, rate_labels=None):
    n = len(q)
    labels = labels or [f'S{i}' for i in range(n)]
    fig, ax = plt.subplots(figsize=(8, 2.6 if linear else 4.2), layout='constrained')
    if linear:
        pos = np.column_stack((np.arange(n)*1.6, np.zeros(n)))
    elif n==4:
        pos = np.array([[-2,1.25],[2,1.25],[-2,-1.25],[2,-1.25]])
    else:
        theta = np.linspace(np.pi/4, np.pi/4+2*np.pi, n, endpoint=False)
        pos = np.column_stack((2*np.cos(theta), 1.35*np.sin(theta)))
    ax.scatter(*pos.T, s=1550, facecolor='white', edgecolor='#20374d', linewidth=1.6, zorder=3)
    for i, label in enumerate(labels): ax.text(*pos[i], label, ha='center', va='center', fontsize=12, zorder=4)
    for i in range(n):
        for j in range(n):
            if i==j or q[i,j] <= 0: continue
            v=pos[j]-pos[i]; midpoint=(pos[j]+pos[i])/2
            perp=np.array([-v[1],v[0]])/np.linalg.norm(v)
            rad=-.18 if q[j,i]>0 else 0
            ax.annotate('', xy=pos[j], xytext=pos[i], arrowprops=dict(arrowstyle='-|>', shrinkA=23, shrinkB=23, color='#20374d', connectionstyle=f'arc3,rad={rad}', lw=1.4))
            label=(rate_labels or {}).get((i,j),fmt(q[i,j],2))
            ax.text(*(midpoint+perp*(.27 if q[j,i]>0 else .13)), label, ha='center', va='center', fontsize=9, bbox=dict(facecolor='white', edgecolor='none', pad=1))
    ax.set_xlim(pos[:,0].min()-.7,pos[:,0].max()+.7); ax.set_ylim(pos[:,1].min()-.65,pos[:,1].max()+.65); ax.axis('off')
    fig.savefig(path,dpi=180); plt.close(fig)


class Report:
    def __init__(self, number, title, variant, compact=False):
        self.compact=compact
        self.d = d = Document()
        sec=d.sections[0]; sec.page_width=Cm(21); sec.page_height=Cm(29.7)
        sec.left_margin=Cm(2.5); sec.right_margin=Cm(2); sec.top_margin=Cm(2); sec.bottom_margin=Cm(2)
        for style in ('Normal','Title','Heading 1','Heading 2','Caption'):
            s=d.styles[style]; s.font.name='Times New Roman'; s.font.color.rgb=RGBColor(0,0,0)
            s.font.size=Pt({'Title':18,'Heading 1':14,'Heading 2':12,'Caption':10}.get(style,12))
            fonts=s.element.rPr.rFonts
            for attr in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
                fonts.attrib.pop(qn('w:'+attr),None)
            s.paragraph_format.space_before=Pt(10 if style.startswith('Heading') else 0)
            s.paragraph_format.space_after=Pt(4 if style.startswith('Heading') else 6)
        s=d.styles['Normal']; s.paragraph_format.line_spacing=1.1; s.paragraph_format.space_after=Pt(6)
        for b in d.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'): b.set(qn('w:val'),'nil')
        p=d.add_paragraph('Воронежский государственный университет\nФакультет прикладной математики, информатики и механики'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p=d.add_paragraph(f'Лабораторная работа №{number}', style='Title'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p=d.add_paragraph(title); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.runs[0].bold=True
        p=d.add_paragraph(f'Дисциплина: Теория массового обслуживания\nВыполнил: Юрканов Артём (№26 в списке)\nВариант: {variant}'); p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
        footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
        field=OxmlElement('w:fldSimple'); field.set(qn('w:instr'),'PAGE'); footer._p.append(field)

    def h(self, text): self.d.add_heading(text, level=1)
    def sub(self, text): self.d.add_heading(text, level=2)
    def p(self, text): self.d.add_paragraph(text)
    def eq(self, text):
        """Редактируемое уравнение Word с нативными индексами и степенями."""
        p=self.d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after=Pt(3)
        math=OxmlElement('m:oMath')
        sub=dict(zip('₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ','0123456789+-=()aehijklmnop rstuvx'.replace(' ','')))
        sup=dict(zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁱⁿᵏᵖᵀ','0123456789+-=()inkpT'))
        def mr(s):
            r=OxmlElement('m:r'); t=OxmlElement('m:t'); t.text=s
            if s.startswith(' ') or s.endswith(' '): t.set(qn('xml:space'),'preserve')
            r.append(t); return r
        def component(tag,s):
            el=OxmlElement('m:'+tag); el.append(mr(s)); return el
        i=0; plain=''
        while i<len(text):
            c=text[i]
            if i+1<len(text) and text[i+1]=='′':
                c+='′'; i+=1
            j=i+1
            lower=''; upper=''
            while j<len(text) and (text[j] in sub or text[j] in sup):
                if text[j] in sub: lower+=sub[text[j]]
                else: upper+=sup[text[j]]
                j+=1
            if lower or upper:
                if plain: math.append(mr(plain)); plain=''
                el=OxmlElement('m:sSubSup' if lower and upper else 'm:sSub' if lower else 'm:sSup')
                el.append(component('e',c))
                if lower: el.append(component('sub',lower))
                if upper: el.append(component('sup',upper))
                math.append(el)
            else: plain+=c
            i=j
        if plain: math.append(mr(plain))
        p._p.append(math)

    def table(self, headers, rows, digits=6):
        t=self.d.add_table(rows=1, cols=len(headers)); t.style='Table Grid'; t.autofit=True
        for i, v in enumerate(headers):
            c=t.rows[0].cells[i]; c.text=str(v)
            shade=OxmlElement('w:shd'); shade.set(qn('w:fill'),'E9EDF2'); c._tc.get_or_add_tcPr().append(shade)
            for r in c.paragraphs[0].runs: r.bold=True
        trpr=t.rows[0]._tr.get_or_add_trPr(); trpr.append(OxmlElement('w:tblHeader'))
        for row in rows:
            cells=t.add_row().cells
            for i,v in enumerate(row):
                cells[i].text=fmt(v,digits) if isinstance(v,(float,np.floating)) else str(v)
        for row in t.rows:
            trpr=row._tr.get_or_add_trPr(); trpr.append(OxmlElement('w:cantSplit'))
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.space_after=Pt(1 if self.compact else 2); p.paragraph_format.space_before=Pt(1 if self.compact else 2)
                    for r in p.runs: r.font.size=Pt(10)
        p=self.d.add_paragraph(); p.paragraph_format.space_after=Pt(0); p.paragraph_format.space_before=Pt(0)
        p.paragraph_format.line_spacing=Pt(3); p.add_run(' ').font.size=Pt(3)

    def image(self, path, caption):
        p=self.d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next=True
        p.add_run().add_picture(str(path),width=Cm(12.8 if self.compact else 14.8))
        p=self.d.add_paragraph(caption,style='Caption'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER

    def finish(self, path, source):
        p=self.d.add_paragraph(); p.paragraph_format.space_before=Pt(6)
        p.add_run('Источник задания: ').bold=True
        p.add_run(source)
        self.d.save(path)
