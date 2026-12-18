"""Run from the repository root with uv run --with duckdb tools/lexicon.py."""
import duckdb, hashlib, re, urllib.request, zipfile, collections, pathlib
P=pathlib.Path
sources=[('out/entries.parquet','https://huggingface.co/datasets/jake-anto/wiktionary/resolve/4952b37aa5e8259eccd4b06a60c45a4d316efcaa/entries/part=en/data_0.parquet','cd06482660d994af2da0ec04b59ec6a18e66e68a1e93c531d7fd255e1e90166a'),('src/en_US.txt','https://raw.githubusercontent.com/open-dict-data/ipa-dict/972cd67dd5f96bc5660e28070cde26e3928abcd7/data/en_US.txt','2af6f154a5c363275f052d1f85acedef38ed185ca9745aa4314be77f6b70de67')]
for file,url,sha in sources:
    path=P(file);path.parent.mkdir(exist_ok=True)
    if not path.exists():urllib.request.urlretrieve(url,path)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError(file)
ipa={}
for line in P('src/en_US.txt').read_text('utf8').splitlines():
    word,sep,value=line.partition('\t')
    if sep:ipa[word.lower()]=value.split(',')[0].strip(' /')
origins={}
rows=duckdb.connect().execute("""select word,etymology_text from 'out/entries.parquet' where etymology_text is not null and lang_code='en' and word=lower(word) qualify row_number() over(partition by word order by n_senses desc,entry_id)=1""")
while batch:=rows.fetchmany(3000):
    for word,value in batch:
        if not re.fullmatch("[a-z][a-z '-]{1,64}",word):continue
        if value.startswith('Etymology tree'):
            value=value.partition('\nEnglish '+word+'\n')[2] or value.splitlines()[-1]
        # Stories and qualifications often follow the first sentence.
        value=' '.join(value.partition('\nCognates\n')[0].split())
        # Keep the citation, not the mailing-list address or URL signature.
        if '@' in value:
            value=re.sub(r'[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}', '[address omitted]',value)
        if '?' in value:
            value=re.sub(r'&(?:sig|token|auth|key)=[a-zA-Z0-9_%+~-]+','',value,flags=re.I)
        if len(value)>1600:value=value[:1598].rsplit(' ',1)[0]+'…'
        if value:origins[word]=value
buckets=collections.defaultdict(list)
for word in sorted(origins.keys()|ipa.keys()):
    if re.match('^[a-z]{2}',word):buckets[word[:2]].append(f'{word}\t{ipa.get(word,"")}\t{origins.get(word,"")}\n')
with zipfile.ZipFile('src/lexicon.zip','w') as z:
    for key,lines in buckets.items():z.writestr(zipfile.ZipInfo(key),''.join(lines),compress_type=zipfile.ZIP_DEFLATED)
print(len(ipa),len(origins),P('src/lexicon.zip').stat().st_size)
