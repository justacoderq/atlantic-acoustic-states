"""Convert the maintained report and appendix into one self-contained LaTeX source.

This deliberately supports the subset of Markdown used by this report, including
inline math, bold/italic/code spans, numbered/bulleted lists, URLs, and figure markers.
The resulting file resolves figures from reports/final_figures/ or ./.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'reports' / 'FINAL_REPORT_GOOGLE_DOCS.md'
APPENDIX = ROOT / 'reports' / 'PROJECT_APPENDIX.tex'
OUTPUT = ROOT / 'reports' / 'FULL_FINAL_REPORT.tex'

PREAMBLE = r'''\documentclass[11pt]{article}
\usepackage[margin=1in]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{amsmath,amssymb,graphicx,booktabs,array,longtable,float,xurl,hyperref,enumitem}
\hypersetup{hidelinks}
\setlength{\emergencystretch}{3em}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.38em}
\graphicspath{{final_figures/}{./}}
\newcommand{\reportfigure}[2]{\begin{figure}[H]\centering\IfFileExists{#1}{\includegraphics[width=.94\linewidth,height=.23\textheight,keepaspectratio]{#1}}{\IfFileExists{final_figures/#1}{\includegraphics[width=.94\linewidth,height=.23\textheight,keepaspectratio]{#1}}{\fbox{\parbox{.85\linewidth}{Missing image: \texttt{\detokenize{#1}}}}}}\caption{#2}\end{figure}}
\begin{document}
\begin{center}
{\Large\bfseries The Secret Rhythm of the Ocean: Finding Recurring Patterns in Atlantic Soundscapes}\\[6pt]
Prachi Aswani, Jacob Erard, and Parker Suzuki\\
CS 6/5140 / DS 4140: Data Mining\\
University of Utah, Fall 2026
\end{center}
'''

FILES = {
    1: 'five_way_neighbor_agreement.png',
    2: 'equal_volume_opposites_and_twins.png',
    3: 'ocean_shift_change_clock.png',
    4: 'covid_spring_paradox.png',
    5: 'four_anomaly_archetypes.png',
    6: 'forward_rank_agreement.png',
}


def escape_plain(s):
    replacements = {
        '\\': r'\textbackslash{}',
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
    }
    s = ''.join(replacements.get(c, c) for c in s)
    for old, new in [
        ('×', r'\ensuremath{\times}'),
        ('µ', r'\ensuremath{\mu}'),
        ('≥', r'\ensuremath{\ge}'),
        ('≤', r'\ensuremath{\le}'),
        ('≠', r'\ensuremath{\ne}'),
        ('−', '-'),
        ('–', '--'),
        ('—', '---'),
        ('“', '"'),
        ('”', '"'),
        ('’', "'"),
        ('₀', '0'),
        ('₁', '1'),
        ('₄', '4'),
        ('₈', '8'),
        ('ᵢ', 'i'),
    ]:
        s = s.replace(old, new)
    s = re.sub(r'\*\*(.+?)\*\*', lambda m: r'\textbf{' + m.group(1) + '}', s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', lambda m: r'\emph{' + m.group(1) + '}', s)
    s = re.sub(r'`([^`]+)`', lambda m: r'\texttt{' + m.group(1) + '}', s)
    return s


def escape(s):
    # Preserve inline $...$ math segments verbatim (replacing unicode en-dash inside math)
    tokens = re.split(r'(\$[^$]+\$)', s)
    out = []
    for tok in tokens:
        if len(tok) >= 2 and tok.startswith('$') and tok.endswith('$'):
            out.append(tok.replace('–', '--').replace('−', '-'))
        else:
            out.append(escape_plain(tok))
    return ''.join(out)


def render(s):
    parts = re.split(r'(https?://[^\s;]+)', s)
    return ''.join(
        r'\url{' + p.rstrip('.') + '}' + ('.' if p.endswith('.') else '')
        if p.startswith(('https://', 'http://'))
        else escape(p)
        for p in parts
    )


def main():
    lines = REPORT.read_text(encoding='utf-8').splitlines()
    start = next(i for i, x in enumerate(lines) if x == '## Abstract')
    end = next(i for i, x in enumerate(lines) if x == '## Appendix A. Team Contributions')
    lines = lines[start:end]
    out = [PREAMBLE]
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            out.append('')
            i += 1
            continue
        if s.startswith('**[INSERT FIGURE '):
            number = int(re.search(r'FIGURE (\d+)', s).group(1))
            i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            caption = re.sub(r'^Figure \d+\.\s*', '', lines[i].strip())
            out.append(r'\reportfigure{' + FILES[number] + '}{' + render(caption) + '}')
        elif s == '## References':
            out.append(r'\label{lastmainpage}' + '\n' + r'\clearpage' + '\n' + r'\section*{References}')
        elif s == '## Abstract':
            out.append(r'\section*{Abstract}')
        elif s.startswith('### '):
            out.append(r'\subsection{' + render(re.sub(r'^\d+\.\d+\s*', '', s[4:])) + '}')
        elif s.startswith('## '):
            out.append(r'\section{' + render(re.sub(r'^\d+\.\s*', '', s[3:])) + '}')
        elif s.startswith('d(u, v) ='):
            out.append(r'\[d(u,v)=\sqrt{\frac{1}{792}\sum_{i=1}^{792}(u_i-v_i)^2}.\]')
        elif re.match(r'^\d+\.\s+', s):
            out.append(r'\begin{enumerate}[leftmargin=*,itemsep=2pt]')
            while i < len(lines) and re.match(r'^\d+\.\s+', lines[i].strip()):
                item = re.sub(r'^\d+\.\s+', '', lines[i].strip())
                out.append(r'\item ' + render(item))
                i += 1
            out.append(r'\end{enumerate}')
            continue
        elif re.match(r'^\*\s+', s):
            out.append(r'\begin{itemize}[leftmargin=*,itemsep=2pt]')
            while i < len(lines) and re.match(r'^\*\s+', lines[i].strip()):
                item = re.sub(r'^\*\s+', '', lines[i].strip())
                out.append(r'\item ' + render(item))
                i += 1
            out.append(r'\end{itemize}')
            continue
        else:
            out.append(render(s))
        i += 1

    a = APPENDIX.read_text(encoding='utf-8')
    appendix = a[a.index('\\appendix'):a.rindex('\\end{document}')]
    out += [r'\clearpage', appendix, r'\end{document}']
    OUTPUT.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(f'Wrote {OUTPUT}; includes {len(FILES)} figure placements and full appendix.')


if __name__ == '__main__':
    main()
