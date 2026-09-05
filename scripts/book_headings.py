#!/usr/bin/env python3
"""Sentence-case the heading lines inside Book `text`.

ROADMAP pass 6, the text-side companion of pass 4 (DECISIONS 26 and 30,
scripts/sentence_case.py). Pass 4 converted the Book `name` fields; the title
block printed inside the book itself was left in the upstream's English Title
Case ("El Misterio de la Princesa Talara", "Las Treinta y Seis Lecciones de
Vivec: Sermon Dos"). This converts those heading lines to standard Spanish
sentence case, leaving prose and ALL-CAPS headings alone.

Usage:
    scripts/book_headings.py [--apply]

Without --apply nothing is written; a TSV of
    plugin <TAB> id <TAB> before <TAB> after <TAB> flag
goes to stdout and a summary to stderr. `flag` is HAND for a record listed in
spell-nofix.txt or variety-keep.txt: those are never written by this script
(GUIDELINES, "What never changes") and are edited by hand instead.

What counts as a heading line:
  * a line of the leading <DIV ALIGN="CENTER"> block (at most the first six
    non-empty lines), or
  * a "Parte / Capitulo / Sermon / Tomo / Libro / Acto / ..." line anywhere,
and in both cases the line must be short, have no sentence punctuation, no
quotation marks, and at least one capitalized non-initial word. Byline and
dateline openers ("por ...", "de ...", "Dia ...") are skipped: the byline is
already lower case and a dateline is not a title.

Which words keep their capital:
  * the first word of the line, ALL-CAPS tokens and tokens with an internal
    capital;
  * scratch/20260904-proper-nouns.tsv, its multiword phrases, and the extra
    words and phrases below (book prose names people and places the name-field
    tables never saw);
  * the capitalized *non-initial* words of the book's own `name`, which pass 4
    already sentence-cased, so a capital left there is a proper noun;
  * any word the whole corpus never writes in lower case -- the same
    proper-noun test sentence_case.py used for its `unknown:` flag, here used
    as protection. FORCE_LOWER lists the handful of common words that test
    protects by accident.
"""
import json,glob,os,re,sys

SMALL={"de","del","la","las","el","los","y","e","en","con","a","al","para","por",
       "o","u","un","una","unos","unas","que","se","su","sus","lo","le","les",
       "sin","sobre","ante","tras","desde","hasta","entre"}
WORD=re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*",re.UNICODE)

NUMBERS=set("""uno una dos tres cuatro cinco seis siete ocho nueve diez once doce
trece catorce quince dieciseis dieciséis diecisiete dieciocho diecinueve veinte
veintiuno veintiuna veintidos veintidós veintitres veintitrés veinticuatro
veinticinco veintiseis veintiséis veintisiete veintiocho veintinueve treinta
treintaiuno cuarenta primera primero segunda segundo tercera tercero cuarta
cuarto quinta quinto sexta sexto septima séptima octava octavo novena noveno
decima décima""".split())
# words the never-lowercased-in-prose test protects by accident
FORCE_LOWER=NUMBERS|{"ocaso","ilustrados","compensaciones","sinopsis","tapiceros","aclaraciones","parafraseado"}

EXTRA_WORDS={'Cyrodiil','Amaya','Summerset','Anuad','Nirn','Tamriel','Akavir',
 'Morrowind','Vvardenfell','Sentinel','Firsthold','Orsinium','Hallgerd',
 'Zoaraym','Talara','Akrash','Camlorn','Nchuleft','Nchunak','Benitah','Baranat',
 'Zarek','Pelagius','Boethiah','Almalexia','Wulfharth','Barenziah','Vivec',
 'Redoran','Hlaalu','Telvanni','Ashland','Demnevanni','Xyr','Abernanit',
 'Jornibret','Aryon','Ajira','Bero','Saryoni','Ahnissi','Rithari','Galur',
 'Armiger','Kemel','Ze','Coridale','Wasten','Artaeum','Ehlnofey','Feyfolken',
 'Guylaine','Charwich','Koniinge','Gwylim','Lorkhan','Dagoth','Ur','Nerevarine',
 'Skaal','Sovngarde','Thirsk','Solstheim','Beauchamp','Jodoin','Seyda','Neen',
 'Apthorne','Tribunal','Templo','Imperio','Azura'}
EXTRA_PHRASES=['Roca Alta','Isla Summerset','Lago Amaya','Ciudad Imperial',
 'Universidad Imperial','Escuela Imperial','Provincia Imperial','Segundo Imperio',
 'Consejo Anciano','Primera Era','Segunda Era','Tercera Era','Cuarta Era',
 'Gran Casa Hlaalu','Gran Casa Redoran','Gran Casa Telvanni','Montaña Roja',
 'Primer Consejo','Culto Imperial']

def read_proper(path):
    words,phrases=set(),[]
    for line in open(path,encoding='utf-8'):
        line=line.rstrip('\n')
        if not line or line.startswith('#'): continue
        row=line.split('\t')
        if row[0]=='word' or len(row)<2: continue
        t,c=row[0],row[1]
        if ' ' in t: phrases.append(t)
        elif c!='demonym': words.add(t)
    return words,phrases

HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
PROPER,PHRASES=read_proper('scratch/20260904-proper-nouns.tsv')
PROPER|=EXTRA_WORDS
KEPT_BY_ATTESTATION=set()
PHRASES=sorted(set(PHRASES)|set(EXTRA_PHRASES),key=len,reverse=True)

def build_lower_attested():
    seen=set()
    for p in sorted(glob.glob('src/*/*.json')+glob.glob('src/*/*/*.json')):
        try: d=json.load(open(p,encoding='utf-8'))
        except Exception: continue
        if not isinstance(d,list): continue
        for rec in d:
            if not isinstance(rec,dict): continue
            for f in ('text','description','response','name'):
                v=rec.get(f)
                vs=[v] if isinstance(v,str) else (v if isinstance(v,list) else [])
                for x in vs:
                    if isinstance(x,str):
                        for w in WORD.findall(x):
                            if w[:1].islower(): seen.add(w.lower())
    return seen

def segments(t):
    align='LEFT'; out=[]; cur=''; pos=0
    for m in re.finditer(r'<[^>]*>|\r\n|\n',t):
        cur+=t[pos:m.start()]; pos=m.end(); tok=m.group(0)
        if tok.startswith('<'):
            a=re.match(r'<DIV\s+ALIGN\s*=\s*"?(\w+)"?',tok,re.I)
            if a:
                out.append((align,cur,m.start())); cur=''; align=a.group(1).upper()
            elif re.match(r'<BR\s*/?>',tok,re.I):
                out.append((align,cur,m.start())); cur=''
        else:
            out.append((align,cur,m.start())); cur=''
    cur+=t[pos:]; out.append((align,cur,len(t)))
    return out

def is_allcaps(line):
    ws=[w for w in WORD.findall(line) if len(w)>1]
    return bool(ws) and all(w.isupper() for w in ws)

CHAPTER=re.compile(r'^\s*(Parte|Capítulo|Capitulo|Sermón|Sermon|Tomo|Volumen|'
                   r'Libro|Acto|Escena|Prólogo|Prologo|Epílogo|Epilogo|Sección|'
                   r'Seccion)\b[^.!?]*$',re.I)
SKIPLINE=re.compile(r'^\s*(por|de|del|Día)\b',re.I)

def heading_like(s):
    if not s or len(s)>110: return False
    if is_allcaps(s): return False
    ws=WORD.findall(s)
    if len(ws)<2: return False
    if not [w for w in ws[1:] if w[:1].isupper() and w.lower() not in SMALL]:
        return False
    if re.search(r'[.!?;]\s',s): return False
    if s.rstrip().endswith(('.','!','?',';',',')): return False
    if any(q in s for q in '"“”'): return False
    return True

def candidate_indices(segs):
    out=set(); n=0
    for i,(a,s,_) in enumerate(segs):
        if not s.strip(): continue
        if a!='CENTER': break
        out.add(i); n+=1
        if n>=6: break
    for i,(a,s,_) in enumerate(segs):
        st=s.strip()
        if st and len(st)<=80 and CHAPTER.match(st) and not is_allcaps(st):
            out.add(i)
    return out

def name_protect(name):
    """Capitalized words of the name, excluding its first word."""
    ms=list(WORD.finditer(name))
    return {m.group(0) for m in ms[1:] if m.group(0)[:1].isupper()}

def convert(line,protect,attested,extra_spans=()):
    """Sentence-case one heading line.

    `extra_spans` are (start,end) ranges of `line` that must not be touched,
    which lets a caller pass a raw segment with its inline tags marked."""
    spans=list(extra_spans)
    for p in PHRASES:
        st=0
        while True:
            i=line.find(p,st)
            if i<0: break
            spans.append((i,i+len(p))); st=i+1
    out=[];last=0;first=True
    for m in WORD.finditer(line):
        if any(s<=m.start() and m.end()<=e for s,e in extra_spans):
            continue                       # inside a tag: not text at all
        out.append(line[last:m.start()]); last=m.end(); w=m.group(0); lw=w.lower()
        inphrase=any(s<=m.start() and m.end()<=e for s,e in spans)
        if first or w.isupper() or any(c.isupper() for c in w[1:]) or inphrase:
            keep=True
        elif lw in SMALL or lw in FORCE_LOWER:
            keep=False
        elif w in PROPER or w in protect:
            keep=True
        elif lw not in attested:
            keep=True          # never written lowercase anywhere: a proper noun
            KEPT_BY_ATTESTATION.add(w)
        else:
            keep=not w[:1].isupper() and True or False
            keep=False
        first=False
        out.append(w if keep else lw)
    out.append(line[last:])
    return ''.join(out)

def main(apply=False):
    attested=build_lower_attested()
    rows=[]
    files=sorted(glob.glob('src/*/*_Book.json'))
    nofix=set()
    for f in ('spell-nofix.txt','variety-keep.txt'):
        for l in open(f,encoding='utf-8'):
            l=l.split('#')[0].strip()
            if l.startswith('Book:'): nofix.add(l[5:].strip())
    total=0; changed_records=0
    for path in files:
        d=json.load(open(path,encoding='utf-8'))
        dirty=False
        for r in d:
            if r.get('type')!='Book': continue
            t=r.get('text') or ''
            if not t.strip(): continue
            skip = r['id'] in nofix
            protect=name_protect(r.get('name') or '')
            segs=segments(t)
            idxs=candidate_indices(segs)
            new_t=t; hits=[]
            for i in sorted(idxs):
                line=segs[i][1].strip()
                if not heading_like(line) or SKIPLINE.match(line): continue
                new=convert(line,protect,attested)
                if new!=line: hits.append((line,new))
            if not hits: continue
            for old,new in hits:
                # replace the exact stripped line occurrence(s)
                if new_t.count(old)==0: raise SystemExit('miss %s %r'%(r['id'],old))
                new_t=new_t.replace(old,new)
            if not skip:
                r['text']=new_t
                dirty=True; changed_records+=1; total+=len(hits)
            for old,new in hits:
                rows.append((path.split('/')[1],r['id'],old,new,'HAND' if skip else ''))
        if dirty and apply:
            with open(path,'w',encoding='utf-8') as f:
                json.dump(d,f,ensure_ascii=False,indent=2)
                f.write('\n')
    for row in rows: print('\t'.join(row))
    print('records=%d lines=%d'%(changed_records,total),file=sys.stderr)
    print('kept-by-attestation: '+' '.join(sorted(KEPT_BY_ATTESTATION)),file=sys.stderr)

if __name__=='__main__':
    main(apply='--apply' in sys.argv)
