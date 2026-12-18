"""Build a separate offline sense dictionary. Never derive trivia from the etymology field."""
from pathlib import Path
import io, hashlib, tarfile, urllib.request, re, zipfile, collections

archive=Path('out/wn3.1.dict.tar.gz')
archive.parent.mkdir(exist_ok=True)
if not archive.exists():
    urllib.request.urlretrieve('https://wordnetcode.princeton.edu/wn3.1.dict.tar.gz',archive)
if hashlib.sha256(archive.read_bytes()).hexdigest()!='3f7d8be8ef6ecc7167d39b10d66954ec734280b5bdcd57f7d9eafe429d11c22a':
    raise ValueError('unexpected WordNet dictionary')
terms=collections.defaultdict(list)
with tarfile.open(fileobj=io.BytesIO(archive.read_bytes())) as tar:
    def file(name):
        stream=tar.extractfile('dict/'+name)
        assert stream
        return stream.read()
    for pos in ['noun','verb','adj','adv']:
        data=file('data.'+pos)
        header=data.splitlines()[:29]
        if pos=='noun':
            license_text='\n'.join(re.sub(r'^\s*\d+ ', '', s.decode()).rstrip() for s in header)+'\n'
            assert 'WordNet 3.1 Copyright 2011' in license_text and 'preserve same' in license_text
        for row in file('index.'+pos).decode().splitlines():
            if not row or row[0]==' ': continue
            fields=row.split(); term=fields[0].replace('_',' ')
            if not re.fullmatch("[a-z]{2}[a-z '-]{0,63}",term):continue
            for offset in fields[-int(fields[2]):][:8]:
                start=int(offset); line=data[start:data.index(b'\n',start)].decode().strip()
                meta,gloss=line.split(' | ',1);parts=meta.split();assert parts[0]==offset
                # Omit proper-name-only matches (Moon the person vs moon the satellite).
                lemmas=[re.sub(r'\((a|p|ip)\)$','',s) for s in parts[4:4+2*int(parts[3],16):2]]
                if fields[0] not in lemmas:continue
                gloss=gloss.partition('; "')[0].strip()
                if not 5<=len(gloss)<=420 or '\t' in gloss:continue
                pair=(parts[1],gloss)
                if pair not in terms[term]:terms[term].append(pair)

buckets=collections.defaultdict(list)
for word,entries in sorted(terms.items()):
    # Prefer contrasts between semantic fields over two near-identical definitions.
    first=entries[0]
    rest=sorted(entries[1:],key=lambda s:(s[0]==first[0],s[0]=='18'))
    glosses=[s[1] for s in [first,*rest][:8]]
    buckets[word[:2]].append('\t'.join([word]+glosses)+'\n')
with zipfile.ZipFile('src/wordnet.zip','w') as z:
    z.writestr(zipfile.ZipInfo('LICENSE.txt'),license_text,compress_type=zipfile.ZIP_DEFLATED)
    for name,lines in buckets.items():z.writestr(zipfile.ZipInfo(name),''.join(lines),compress_type=zipfile.ZIP_DEFLATED)
Path('src/wordnet-license.txt').write_text(license_text,encoding='utf8')
print('WordNet entries',len(terms),'multiple senses',sum(len(v)>1 for v in terms.values()))
