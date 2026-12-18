from zipfile import ZipFile
from pathlib import Path
import re
with ZipFile(Path('src/lexicon.zip')) as z:
    def term(word):
        data=z.read(word[:2]).decode().splitlines()
        return next(item.split('\t') for item in data if item.startswith(word+'\t'))
    assert 'tele-' in term('telephone')[2] and 'tɛ' in term('telephone')[1]
    assert 'Old English' in term('cat')[2] and 'kæt' in term('cat')[1]
    assert 'Serendip' in term('serendipity')[2]
    assert 'metaphor' in term('break the ice')[2]
    for word, detail in [('clue','Theseus'),('salary','no evidence'),('serendipity','1754'),('pixel','1880s'),('robot','Josef')]:
        assert detail in term(word)[2], word+' is missing the rest of the story'
    for key in z.namelist():
        assert not re.search(rb'[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}|[?&](?:sig|token|auth|key)=',z.read(key),re.I),key
    print('PASS offline IPA and Wiktionary entries without contact addresses or signed query parameters')
with ZipFile(Path('src/wordnet.zip')) as z:
    assert z.read('LICENSE.txt').decode()==Path('src/wordnet-license.txt').read_text(encoding='utf8')
    for word,fact in [('cypress','scalelike leaves'),('coffee','seed'),('school','group of fish'),('moon','29.531'),('flower','prosperity')]:
        row=next(s for s in z.read(word[:2]).decode().splitlines() if s.startswith(word+'\t'))
        assert fact in row,word
    assert 'religious leader' not in next(s for s in z.read('mo').decode().splitlines() if s.startswith('moon\t'))
    for word,facts in [('icebreaker',['ship','atmosphere']),('window',['time period']),('nice',['delicacy and skill']),
                       ('let the cat out of the bag',['secrets']),('so long',['farewell']),('small beer',['small importance'])]:
        row=next(s for s in z.read(word[:2]).decode().splitlines() if s.startswith(word+'\t'))
        assert all(fact in row for fact in facts),word
    print('PASS separate WordNet senses, proper-name filtering and license')
