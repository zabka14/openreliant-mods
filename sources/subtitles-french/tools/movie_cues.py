"""movie_cues.py <out.txt> <file.json:ext>...: the cues of movies (.bik) and Enriquez's scenes (.box)
as subtitles.txt entries. Whisper's usual hallucinations over music are left out, and a segment too
long to show at once is cut at its sentences, each piece's time its share of the letters."""
import json, re, sys
import os, runpy
FIXES = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "names_fr.py"))["FIXES"]

def fixed(text):
    for pattern, by in FIXES: text = re.sub(pattern, by, text)
    return text
junk = re.compile(r"sous-titr|radio-canada|\bamara\b|merci d'avoir|^[gt]rompé\.?$", re.I)
LONGEST = 110

def pieces(text):
    """text cut at sentence ends, then at commas, into pieces of at most LONGEST letters."""
    if len(text) <= LONGEST: return [text]
    out = []
    for sentence in re.split(r'(?<=[.?!…])\s+', text):
        parts = [sentence] if len(sentence) <= LONGEST else re.split(r'(?<=[,;:])\s+', sentence)
        for p in parts:
            if out and len(out[-1]) + 1 + len(p) <= LONGEST: out[-1] += ' ' + p
            else: out.append(p)
    return out

out = ["# Vidéos et scènes d'Enriquez : briefings, news, chapitres, cérémonies et hangars, minutés en secondes"]
for arg in sys.argv[2:]:
    path, ext = arg.rsplit(':', 1)
    d = json.load(open(path, encoding='utf-8'))
    for name in sorted(d, key=str.lower):
        cues = [c for c in d[name] if not junk.search(c['text'])]
        if not cues: continue
        out.append(f'\n# {name}{ext}')
        for c in cues:
            end = max(c['end'], c['start'] + 1.5)
            parts = pieces(fixed(c['text']))
            total = sum(len(p) for p in parts)
            at = c['start']
            for p in parts:
                to = at + (end - c['start']) * len(p) / total
                out.append(f"{name.lower()}{ext}@{at:.2f}-{to:.2f} = {p}")
                at = to
open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print(sum(1 for l in out if '@' in l), 'cues')
