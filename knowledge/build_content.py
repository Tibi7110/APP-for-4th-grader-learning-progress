"""Generate the versioned, original learning bank from manually reviewed content."""
import json
from pathlib import Path

ROOT = Path(__file__).parent
math_source = 'OMEN 5003/2014, anexa 2 — Matematică'
romanian_source = 'OMEN 5003/2014, anexa 2 — Limba și literatura română'
subjects = [{'id': 'math', 'name': 'Matematică', 'chapters': []}, {'id': 'romanian', 'name': 'Limba și literatura română', 'chapters': []}]
chapters = {}
topics = {}
competencies = {}
exercises = []

def chapter(subject, id_, title):
    subject_record = next(s for s in subjects if s['id'] == subject)
    record = {'id': id_, 'title': title, 'topics': []}
    subject_record['chapters'].append(record)
    chapters[id_] = record

def topic(chapter_id, id_, title):
    record = {'id': id_, 'title': title, 'competencies': []}
    chapters[chapter_id]['topics'].append(record)
    topics[id_] = record

def q(question, answer, solution, hint, *, kind='number', options=None, alternatives=(), difficulty=2, misconceptions=(), visual=None, rubric=None, explanation=None):
    return dict(question=question, answer=answer, solution=solution.split('|'), hints=hint.split('|'), answer_type=kind, options=options, accepted_alternatives=list(alternatives), difficulty=difficulty, misconceptions=list(misconceptions), visual=visual, rubric=rubric, explanation=explanation)

def mc(question, answer, options, solution, hint, **kwargs):
    return q(question, answer, solution, hint, kind='multiple_choice', options=options, **kwargs)

def short(question, answer, solution, hint, **kwargs):
    return q(question, answer, solution, hint, kind='short_text', **kwargs)

def add(id_, title, prerequisites, grade, official, explanation, definitions, mistakes, strategies, items, *, visuals=(), extension=False):
    subject = id_.split('.')[0]
    topic_id = id_.rsplit('.', 1)[0]
    source = math_source if subject == 'math' else romanian_source
    if extension:
        source = 'Extindere pentru admitere și concursuri; exerciții originale'
    lesson_id = f'{id_}.lesson'
    lesson = {'id': lesson_id, 'title': title, 'explanation': explanation,
              'definitions': definitions, 'visuals': list(visuals),
              'worked_examples': [{'question': item['question'], 'steps': item['solution'], 'answer': item['answer']} for item in items[:1]],
              'common_mistakes': mistakes, 'strategies': strategies,
              'comprehension': [item['question'] for item in items[1:2]],
              'challenges': [item['question'] for item in items[2:]],
              'prerequisites': prerequisites, 'practice_competency': id_, 'grade': grade, 'source': source}
    record = {'id': id_, 'title': title, 'prerequisites': prerequisites, 'lessons': [lesson], 'grade': grade, 'curriculum_codes': official, 'extension': extension}
    competencies[id_] = record
    topics[topic_id]['competencies'].append(record)
    # The worked example is intentionally not an unseen mastery exercise. The remaining items are independent.
    for i, item in enumerate(items[1:], 1):
        exercise = {k: v for k, v in item.items() if v is not None}
        exercise.update(id=f'{id_}.{i:02}', subject=subject, topic=topic_id, competency=id_, prerequisites=prerequisites,
                        source=source, validation_status='verified', provenance='original_local',
                        explanation=item.get('explanation') or item['solution'][-1],
                        misconceptions=item['misconceptions'] or ['conceptual_error', 'incomplete_reasoning'],
                        grade=grade)
        exercises.append(exercise)

chapter('math', 'math.number_chapter', 'Numere și operații')
topic('math.number_chapter','math.numbers','Numere naturale')
add('math.numbers.place_value','Citirea, scrierea și descompunerea numerelor',[], 'III–IV',['2.1'],
    'Folosim zece cifre, de la 0 la 9. Locul unei cifre îi arată valoarea. În clasa a III-a lucrăm până la 10 000, iar în clasa a IV-a până la 1 000 000. Citim numerele de la stânga la dreapta, pe clase de câte trei ordine (milioane, mii, unități). Cifra 0 poate arăta că un ordin lipsește.',
    ['Ordine: unități, zeci, sute, unități de mii, zeci de mii, sute de mii.','O mie = 10 sute. Un milion = 1 000 de mii.'],
    ['Confundarea cifrei cu valoarea sa; în 352, cifra 5 are valoarea 50.','Omiterea zerourilor la ordinele care lipsesc.'],
    ['Scrie cifrele într-un tabel pe ordine.','Adună valorile cifrelor pentru verificare.'],[
    q('Ce valoare are cifra 4 în numărul 245 781?',40000,'Cifra 4 se află la ordinul zecilor de mii.|4 × 10 000 = 40 000.','Caută ordinul cifrei 4.'),
    q('Câte unități valorează cifra 7 din 372 051?',70000,'7 este cifra zecilor de mii.|7 × 10 000 = 70 000.','Numără ordinele de la dreapta.'),
    q('Scrie numărul format din 5 sute de mii, 2 mii și 8 unități.',502008,'500 000 + 2 000 + 8 = 502 008.','Ordinele care lipsesc primesc cifra 0.',difficulty=3),
    q('Scrie cu cifre: patru sute treizeci și două de mii o sută șapte.',432107,'432 de mii înseamnă 432 000.|432 000 + 107 = 432 107.','Desparte clasa miilor de cea a unităților.'),
    q('Câte zeci întregi are numărul 3 478?',347,'3 478 = 347 × 10 + 8.|Are 347 de zeci întregi.','Împarte numărul la 10 și păstrează câtul.',difficulty=4)
    ],visuals=[{'type':'table','headers':['Sute de mii','Zeci de mii','Mii','Sute','Zeci','Unități'],'rows':[['2','4','5','7','8','1']]}])
add('math.numbers.compare','Compararea și ordonarea numerelor',['math.numbers.place_value'],'III–IV',['2.2','2.3'],
    'Un număr natural cu mai multe cifre este mai mare dacă este scris fără zerouri inutile la început. Dacă două numere au același număr de cifre, le comparăm de la stânga, până la prima cifră diferită. Pe axa numerelor, valorile cresc spre dreapta.',
    ['< înseamnă mai mic decât; > mai mare decât; = egal cu.','Crescător înseamnă de la mic la mare; descrescător invers.'],['Compararea numai după ultima cifră.','Inversarea sensului semnului <.'],['Privește mai întâi ordinul cel mai mare.','Scrie numerele pe o axă.'],[
    mc('Care este mai mare: 105 092 sau 105 902?','105 902',['105 092','105 902','Sunt egale'],'Primele trei cifre sunt egale.|La sute, 9 > 0, deci 105 902 este mai mare.','Compară cifra sutelor.'),
    mc('Alege numărul cel mai mic.','68 090',['68 900','68 090','69 000','68 909'],'Toate au cinci cifre.|68 090 are 0 sute și este mai mic decât 68 900 și 68 909; 69 000 are mai multe mii.','Compară mai întâi miile, apoi sutele.'),
    q('Ordonează crescător numerele 470, 407, 740, 704.',['407','470','704','740'],'Grupul cu 4 sute vine înaintea grupului cu 7 sute.|În fiecare grup comparăm zecile.','Începe cu numărul cel mai mic.',kind='ordering',options=['470','407','740','704']),
    mc('Alege semnul potrivit: 200 010 … 200 001.','>',['<','=','>'],'La zeci, 1 este mai mare decât 0.|200 010 > 200 001.','Găsește prima cifră diferită.')
    ],visuals=[{'type':'number_line','start':0,'end':10,'step':1,'marked':[3,7]}])
add('math.numbers.rounding','Rotunjirea numerelor naturale',['math.numbers.place_value','math.numbers.compare'],'III–IV',['2.1','2.3'],
    'Rotunjirea ne dă o valoare apropiată de numărul inițial. La zeci, privim cifra unităților; la sute, cifra zecilor; la mii, cifra sutelor. Dacă cifra examinată este 0–4, păstrăm cifra ordinului la care rotunjim. Dacă este 5–9, mărim cu o unitate cifra acelui ordin. Cifrele din dreapta devin 0.',
    ['Rotunjirea la cel mai apropiat multiplu de 10, 100, 1 000.','La distanțe egale alegem multiplul mai mare.'],['Rotunjirea după o cifră de ordin nepotrivit.','Uitarea trecerii la ordinul următor, de exemplu 9 980 → 10 000 la mii.'],['Găsește vecinii multipli și compară distanțele.','Folosește estimarea pentru a verifica un calcul.'],[
    q('Rotunjește 1 768 la sute.',1800,'Numărul este între 1 700 și 1 800.|Cifra zecilor este 6, deci rotunjim la 1 800.','Privește cifra zecilor.'),
    q('Rotunjește 23 499 la mii.',23000,'Cifra sutelor este 4.|Păstrăm 23 000.','Caută cifra sutelor.'),
    q('Rotunjește 69 501 la mii.',70000,'Cifra sutelor este 5.|Rotunjim la 70 000.','Cifra 5 ne trimite la mia următoare.'),
    q('Rotunjește 8 995 la zeci.',9000,'Cifra unităților este 5.|Cel mai apropiat multiplu ales este 9 000.','Privește cum trec zecile și sutele la ordinul următor.',difficulty=3)
    ],visuals=[{'type':'number_line','start':1700,'end':1800,'step':10,'marked':[1768]}])
add('math.numbers.roman','Numere scrise cu cifre romane', ['math.numbers.place_value'],'III–IV',['2.1'],
    'Romanii foloseau litere pentru a scrie numere. În clasa a III-a folosim I, V și X, apoi adăugăm L, C, D și M. În scrierea obișnuită, simbolurile descrescătoare se adună. Perechile IV, IX, XL, XC, CD, CM reprezintă scăderi. Simbolurile V, L și D nu se repetă.',
    ['I = 1, V = 5, X = 10, L = 50, C = 100, D = 500, M = 1 000.','IX = 10 − 1; XI = 10 + 1.'],['Citirea IV ca 6.','Scrierea lui 49 ca IL; forma uzuală este XLIX.'],['Descompune întâi numărul în mii, sute, zeci și unități.','Caută perechile de scădere.'],[
    short('Scrie 24 cu cifre romane.','XXIV','24 = 20 + 4.|20 se scrie XX și 4 se scrie IV, deci XXIV.','Desparte zecile și unitățile.'),
    q('Ce număr reprezintă XLVI?',46,'XL = 40, VI = 6.|40 + 6 = 46.','XL reprezintă diferența dintre 50 și 10.'),
    short('Scrie 99 cu cifre romane.','XCIX','90 = XC și 9 = IX.|99 se scrie XCIX.','Descompune în 90 și 9.',difficulty=3),
    q('Ce număr reprezintă MCDXXI?',1421,'M = 1 000, CD = 400, XX = 20, I = 1.|Totalul este 1 421.','Caută perechea CD.',difficulty=4)
    ])
topic('math.number_chapter','math.operations','Operații cu numere naturale')
add('math.operations.add_subtract','Adunarea și scăderea',['math.numbers.place_value'],'III–IV',['2.4','5.1'],
    'Adunarea ne ajută să aflăm un total. Scăderea ne arată diferența sau cât a rămas. Scriem numerele unul sub altul, cu ordinele aliniate. La adunare transformăm 10 unități într-o zece. La scădere, dacă nu avem unități suficiente în acel ordin, desfacem o unitate de ordin superior.',
    ['Termen + termen = sumă.','Descăzut − scăzător = diferență.','Proba: diferență + scăzător = descăzut.','Putem schimba și grupa termenii adunării.'],['Alinierea greșită a ordinelor.','Uitarea unității transportate sau a împrumutului.'],['Estimează prin rotunjire înainte de calcul.','Verifică scăderea prin adunare.'],[
    q('Calculează 4 867 + 2 945.',7812,'7 + 5 = 12: scriem 2 și transportăm 1.|6 + 4 + 1 = 11; 8 + 9 + 1 = 18.|4 + 2 + 1 = 7.|Suma este 7 812.','Începe cu unitățile.'),
    q('Calculează 6 342 + 2 789.',9131,'6 342 + 2 000 = 8 342.|8 342 + 789 = 9 131.','Descompune al doilea termen.'),
    q('Calculează 70 000 − 28 736.',41264,'70 000 − 28 000 = 42 000.|42 000 − 736 = 41 264.','Scade în două etape.',difficulty=3),
    q('Calculează 24 875 + 36 420 − 15 300.',45995,'24 875 + 36 420 = 61 295.|61 295 − 15 300 = 45 995.','Află mai întâi suma.',difficulty=3),
    q('Cu cât este mai mare 503 112 decât 397 958?',105154,'503 112 − 397 958 = 105 154.|Verificare: 397 958 + 105 154 = 503 112.','Cu cât mai mare înseamnă diferența.',difficulty=4)
    ])
add('math.operations.multiply','Înmulțirea și proprietățile ei',['math.operations.add_subtract'],'III–IV',['2.5'],
    'Înmulțirea înlocuiește adunarea repetată a aceluiași număr. Când înmulțim în scris, putem descompune unul dintre factori în sute, zeci și unități, apoi adunăm produsele parțiale. La clasa a III-a consolidăm tabla înmulțirii, iar în clasa a IV-a folosim factori de până la trei cifre în calculele prevăzute de programă.',
    ['Factor × factor = produs.','a × b = b × a; (a × b) × c = a × (b × c).','a × (b + c) = a × b + a × c.','Înmulțirea cu 10, 100 sau 1 000 deplasează ordinele; produsul cu 0 este 0.'],['Uitarea zeroului la produsul zecilor.','Confundarea dublului cu adunarea lui 2.'],['Descompune un factor.','Verifică mărimea produsului prin estimare.'],[
    q('Calculează 24 × 13.',312,'24 × 10 = 240.|24 × 3 = 72.|240 + 72 = 312.','Descompune 13 în 10 și 3.'),
    q('Calculează 8 × 7.',56,'8 grupe a câte 7 au 56 de elemente.','Poți folosi 7 × 4 și apoi dublul.',difficulty=1),
    q('Calculează 237 × 24.',5688,'237 × 20 = 4 740.|237 × 4 = 948.|4 740 + 948 = 5 688.','Descompune 24 în 20 și 4.',difficulty=3),
    q('Calculează 405 × 120.',48600,'405 × 12 = 4 860.|405 × 120 = 4 860 × 10 = 48 600.','Înmulțește cu 12, apoi cu 10.',difficulty=4),
    q('Calculează rapid 4 × 37 × 25.',3700,'4 × 25 = 100.|100 × 37 = 3 700.','Grupează factorii care dau 100.',difficulty=3)
    ],visuals=[{'type':'table','headers':['×','10','3'],'rows':[['24','240','72']]}])
add('math.operations.divide','Împărțirea exactă și cu rest',['math.operations.multiply'],'III–IV',['2.5'],
    'Împărțirea înseamnă să formăm grupe egale sau să distribuim în grupe egale. Împărțirea exactă are restul zero. În celelalte cazuri, restul este întotdeauna mai mic decât împărțitorul. În scris, alegem pe rând cifra câtului, înmulțim, scădem și coborâm cifra următoare.',
    ['Deîmpărțit : împărțitor = cât (și rest).','Deîmpărțit = împărțitor × cât + rest.','Împărțirea la 0 nu este definită.'],['Restul mai mare sau egal cu împărțitorul.','Uitarea unei cifre 0 din cât.'],['Folosește tabla înmulțirii și estimarea.','Verifică folosind proba împărțirii.'],[
    q('Calculează 157 : 12. Cât este restul?',1,'12 × 13 = 156.|157 − 156 = 1, mai mic decât 12.','Găsește cel mai mare multiplu al lui 12 care nu depășește 157.'),
    q('Calculează 72 : 8.',9,'8 × 9 = 72, deci câtul este 9.','Caută produsul cu 8.',difficulty=1),
    q('Calculează 7 392 : 24.',308,'24 × 300 = 7 200.|7 392 − 7 200 = 192.|192 : 24 = 8.|Câtul este 308.','Caută câte sute de grupe de 24 intră.',difficulty=3),
    q('Ce rest obții la 2 503 : 17?',4,'17 × 147 = 2 499.|2 503 − 2 499 = 4.','Restul trebuie să fie sub 17.',difficulty=4),
    q('Calculează 85 000 : 100.',850,'85 000 = 850 × 100.|Câtul este 850.','Verifică prin înmulțirea cu 100.')
    ],visuals=[{'type':'bar_model','total':12,'parts':3}])
add('math.operations.order','Ordinea operațiilor și parantezele',['math.operations.add_subtract','math.operations.multiply','math.operations.divide'],'III–IV',['5.1','2.5'],
    'Când într-un calcul apar mai multe operații, efectuăm mai întâi parantezele, pornind de la cele din interior. În absența parantezelor, înmulțirile și împărțirile preced adunările și scăderile. Operațiile de același rang se efectuează în ordinea scrierii, de la stânga la dreapta.',
    ['Operații de ordinul I: adunarea și scăderea.','Operații de ordinul II: înmulțirea și împărțirea.','Parantezele pătrate pot conține alte paranteze.'],['Calcularea mecanică de la stânga la dreapta în orice expresie.','Înmulțirea făcută înaintea unei împărțiri aflate la stânga.'],['Subliniază operația care trebuie făcută prima.','Rescrie expresia după fiecare pas.'],[
    q('Calculează 18 + 6 × 4.',42,'6 × 4 = 24.|18 + 24 = 42.','Înmulțirea are prioritate.'),
    q('Calculează 36 − 4 × 7.',8,'4 × 7 = 28.|36 − 28 = 8.','Încercuiește produsul.'),
    q('Calculează 84 : 7 × 2 + 5.',29,'84 : 7 = 12.|12 × 2 = 24.|24 + 5 = 29.','Împărțirea este la stânga înmulțirii.'),
    q('Calculează [72 − (8 + 4) × 3] : 6.',6,'8 + 4 = 12.|12 × 3 = 36.|72 − 36 = 36.|36 : 6 = 6.','Începe din paranteza rotundă.',difficulty=4),
    q('Calculează 96 : (4 + 8) × 3 − 7.',17,'4 + 8 = 12.|96 : 12 = 8.|8 × 3 = 24.|24 − 7 = 17.','Rezolvă întâi paranteza.',difficulty=3)
    ])
add('math.operations.unknown','Aflarea numărului necunoscut',['math.operations.order'],'III–IV',['2.4','2.5','5.1'],
    'Un număr ascuns într-un calcul poate fi găsit cu operația inversă. Imaginează-ți o balanță: ambele părți exprimă aceeași valoare. Pentru mai multe operații, desfacem treptat calculele în ordinea inversă. Când găsim numărul, îl punem în relația inițială pentru verificare.',
    ['Adunarea are ca inversă scăderea; înmulțirea are ca inversă împărțirea.','Dacă 30 − ◻ = 12, atunci ◻ = 30 − 12.','Dacă 42 : ◻ = 7, atunci ◻ = 42 : 7.'],['Folosirea aceleiași operații în locul celei inverse.','Aflarea scăzătorului ca și cum ar fi descăzutul.'],['Întreabă-te ce lipsește: termen, factor, deîmpărțit sau împărțitor.','Verifică prin înlocuire.'],[
    q('Află numărul ascuns: (◻ + 18) × 3 = 90.',12,'90 : 3 = 30.|30 − 18 = 12.|Verificare: (12 + 18) × 3 = 90.','Desfă mai întâi înmulțirea cu 3.'),
    q('Află numărul: ◻ + 247 = 600.',353,'600 − 247 = 353.|353 + 247 = 600.','Află termenul lipsă prin scădere.'),
    q('Află numărul: 160 : ◻ = 8.',20,'160 : 8 = 20.|160 : 20 = 8.','Câte elemente sunt într-o grupă?'),
    q('Află numărul: [(◻ − 12) : 5 + 6] × 4 = 48.',42,'48 : 4 = 12.|12 − 6 = 6.|6 × 5 = 30.|30 + 12 = 42.','Parcurge operațiile în sens invers.',difficulty=4)
    ])

topic('math.number_chapter','math.fractions','Fracții și părți din întreg')
add('math.fractions.representation','Citirea și reprezentarea fracțiilor',[], 'III–IV',['2.1','5.1'],
    'O fracție descrie câte părți egale luăm dintr-un întreg împărțit în părți egale. Numitorul se scrie sub linie și arată în câte părți este împărțit întregul. Numărătorul se scrie deasupra și arată câte părți luăm. O fracție poate fi mai mică, egală sau mai mare decât un întreg.',
    ['Numărător / numitor.','Fracție subunitară: numărător < numitor; echiunitară: egale; supraunitară: numărător > numitor.','Jumătate = 1/2, sfert = 1/4.'],['Părțile inegale tratate ca fracții egale.','Inversarea numărătorului cu numitorul.'],['Desenează întâi întregul, împarte-l egal, apoi colorează.','Folosește fracții cu numitori până la 10 și cu numitor 100.'],[
    q('Din 8 părți egale sunt colorate 3. Scrie fracția.','3/8','Numitorul este 8.|Numărătorul este 3.|Fracția este 3/8.','Câte părți are întregul?',kind='fraction'),
    q('Un dreptunghi are 5 pătrate egale, dintre care 2 colorate. Scrie fracția colorată.','2/5','Întregul are 5 părți.|Colorăm 2: 2/5.','Numără întâi toate părțile.',kind='fraction'),
    mc('Alege fracția supraunitară.','7/5',['2/5','3/3','7/5','4/9'],'7 este mai mare decât 5.|Fracția 7/5 depășește un întreg.','Compară numărătorul cu numitorul.'),
    q('Scrie fracția corespunzătoare pentru 37 pătrate colorate din 100.','37/100','Întregul are 100 de pătrate egale.|37 sunt colorate, deci 37/100.','Numitorul este 100.',kind='fraction')
    ],visuals=[{'type':'fraction','numerator':3,'denominator':8}])
add('math.fractions.compare','Compararea fracțiilor',['math.fractions.representation'],'III–IV',['2.2','2.3'],
    'Dacă fracțiile au același numitor, comparăm numărătorii: mai multe părți egale înseamnă o fracție mai mare. Dacă au același numărător, fracția cu numitorul mai mic este mai mare: sferturile sunt mai mari decât optimele din același întreg.',
    ['Pentru același numitor: 2/7 < 5/7.','Pentru același numărător pozitiv: 1/3 > 1/6.'],['Considerarea numitorului mai mare ca semn al unei fracții mai mari.','Compararea fracțiilor din întreguri de dimensiuni diferite ca și cum întregurile ar fi egale.'],['Desenează benzi de aceeași lungime.','Compară fiecare fracție cu jumătatea sau întregul când este util.'],[
    mc('Care este mai mare, 3/7 sau 5/7?','5/7',['3/7','5/7','Sunt egale'],'Părțile sunt egale ca mărime.|5 părți depășesc 3 părți.','Numitorii sunt la fel.'),
    mc('Alege fracția cea mai mare.','2/3',['2/3','2/5','2/9'],'Treimile sunt mai mari decât cincimile și nouimile.|Cu același numărător, 2/3 este cea mai mare.','Împarte același întreg în 3, 5 și 9 părți.'),
    q('Ordonează crescător fracțiile 3/8, 1/8, 7/8.',['1/8','3/8','7/8'],'Numitorii sunt egali.|Ordonăm numărătorii 1, 3, 7.','Toate părțile au aceeași mărime.',kind='ordering',options=['3/8','1/8','7/8']),
    mc('Alege semnul potrivit: 25/100 … 1/4.','=',['<','=','>'],'25 din 100 reprezintă un sfert.|Cele două fracții sunt egale.','Împarte 100 în patru părți egale.',difficulty=3)
    ],visuals=[{'type':'fraction','numerator':3,'denominator':7},{'type':'fraction','numerator':5,'denominator':7}])
add('math.fractions.add_subtract','Adunarea și scăderea fracțiilor cu același numitor',['math.fractions.representation','math.operations.add_subtract'],'IV',['2.4'],
    'Când adunăm fracții cu același numitor, adunăm numărul părților luate. Mărimea părților rămâne aceeași. La scădere, înlăturăm părți de aceeași mărime. De aceea numitorul rămâne neschimbat.',
    ['a/n + b/n = (a + b)/n.','a/n − b/n = (a − b)/n (când a ≥ b).'],['Adunarea numitorilor.','Schimbarea mărimii părților pe parcurs.'],['Imaginează-ți o tabletă împărțită în pătrățele egale.','Verifică dacă rezultatul este rezonabil față de întreg.'],[
    q('Calculează 2/8 + 5/8.','7/8','2 + 5 = 7 părți.|Numitorul rămâne 8.','Adună numai numărătorii.',kind='fraction'),
    q('Calculează 3/9 + 4/9.','7/9','3 + 4 = 7.|Rezultatul este 7/9.','Sunt nouimi, atât înainte cât și după adunare.',kind='fraction'),
    q('Calculează 9/10 − 3/10.','6/10','9 − 3 = 6 zecimi.|Rezultatul este 6/10.','Scade numărul părților.',kind='fraction',alternatives=['3/5']),
    q('Calculează 4/7 + 5/7 − 2/7.','7/7','4 + 5 − 2 = 7.|Rezultatul este 7/7, adică 1.','Numitorul nu se schimbă.',kind='fraction',alternatives=['1','1/1'],difficulty=3)
    ],visuals=[{'type':'fraction','numerator':7,'denominator':8}])
add('math.fractions.fraction_of_quantity','Aflarea unei fracții dintr-o cantitate',['math.fractions.representation','math.operations.divide'],'III–IV',['5.1','5.3'],
    'Pentru a afla o fracție dintr-o mulțime, împărțim cantitatea în atâtea grupe egale câte arată numitorul, apoi luăm atâtea grupe câte arată numărătorul. De exemplu, trei sferturi înseamnă trei dintre cele patru părți egale.',
    ['Un sfert din N = N : 4.','a/b din N = (N : b) × a, când împărțirea este exactă.','25% înseamnă 1/4, 50% înseamnă 1/2, iar 75% înseamnă 3/4.'],['Înmulțirea cu numitorul.','Scăderea numitorului din cantitate.','Aflarea unei fracții din cantitatea inițială când problema se referă la restul ei.'],['Desenează o bară cu părți egale.','Scrie ce reprezintă o singură parte, apoi află părțile cerute.'],[
    q('Cât reprezintă trei sferturi din 120?',90,'120 : 4 = 30 (un sfert).|30 × 3 = 90 (trei sferturi).','Împarte întregul în patru părți.',visual={'type':'bar_model','total':120,'parts':4}),
    q('Cât reprezintă un sfert din 240?',60,'240 : 4 = 60.|O parte dintre cele patru înseamnă 60.','Ce operație împarte 240 în patru părți egale?|Calculează jumătatea de două ori.',misconceptions=['incorrect_operation','subtract_denominator','fraction_confusion'],visual={'type':'bar_model','total':240,'parts':4}),
    q('Cât reprezintă 3/5 din 150?',90,'150 : 5 = 30 (o cincime).|30 × 3 = 90 (trei cincimi).','Află mai întâi o cincime.',difficulty=3),
    q('O cutie are 84 de creioane. 75% sunt albastre. Câte creioane albastre sunt?',63,'75% = 3/4.|84 : 4 = 21.|21 × 3 = 63.','Transformă 75% în trei sferturi.',difficulty=3),
    q('Din 180 de pagini citim 1/3 luni și 1/4 din rest marți. Câte pagini citim marți?',30,'180 : 3 = 60 (luni).|180 − 60 = 120 (rest).|120 : 4 = 30 (marți).','Află restul după luni înainte de a calcula sfertul.',difficulty=4)
    ],visuals=[{'type':'bar_model','total':120,'parts':4}])
chapter('math','math.problems_chapter','Probleme și raționament')
topic('math.problems_chapter','math.problems','Metode de rezolvare')
add('math.problems.direct','Probleme cu una sau mai multe operații',['math.operations.order'],'III–IV',['5.1','5.3'],
    'Citește problema în întregime. Identifică datele și întrebarea, apoi stabilește ce poți afla mai întâi. Expresiile «cu 5 mai mult» și «de 5 ori mai mult» descriu relații diferite. Decide operația după legătura dintre date, nu după un singur cuvânt.',
    ['Cu n mai mult: adunare cu n.','De n ori mai mult: înmulțire cu n.','Restul = total − partea folosită.'],['Folosirea tuturor numerelor fără a verifica ce înseamnă.','Confundarea prețului unei bucăți cu prețul tuturor.'],['Notează semnificația fiecărui rezultat.','Verifică dacă răspunsul rezolvă întrebarea.'],[
    q('Sunt 5 cutii cu câte 12 caiete și încă 7 caiete. Câte sunt în total?',67,'5 × 12 = 60 (caiete în cutii).|60 + 7 = 67 (caiete).','Află mai întâi caietele din cutii.'),
    q('O bibliotecă a primit 6 pachete a câte 24 de cărți și a dat 37. Câte cărți rămân din cele primite?',107,'6 × 24 = 144.|144 − 37 = 107.','Află totalul inițial.'),
    q('Trei saci cu câte 16 kg și doi cu câte 12 kg sunt împărțiți egal în 8 lăzi. Câte kg intră într-o ladă?',9,'3 × 16 = 48.|2 × 12 = 24.|48 + 24 = 72.|72 : 8 = 9 kg.','Adună masele celor două grupuri înainte de împărțire.',difficulty=3),
    q('Într-o sală sunt 120 de locuri. 8 rânduri cu câte 11 locuri sunt ocupate. Câte locuri libere mai sunt?',32,'8 × 11 = 88 (ocupate).|120 − 88 = 32 (libere).','Ce reprezintă produsul 8 × 11?',difficulty=2)
    ])
add('math.problems.bar_model','Metoda figurativă: sumă, diferență, raport',['math.problems.direct','math.operations.divide'],'III–IV',['5.3'],
    'Desenăm segmente pentru cantități, păstrând părțile egale cu aceeași lungime. Dacă două cantități au o diferență cunoscută, marcăm porțiunea în plus. Dacă una este de mai multe ori cealaltă, repetăm segmentul mic. Îndepărtăm diferențele pentru a obține părți egale.',
    ['Sumă și diferență: scădem diferența din sumă, apoi împărțim la 2.','Sumă și raport de k ori: suma conține k + 1 părți egale.'],['Împărțirea sumei fără eliminarea diferenței.','Alegerea numărului mai mare ca unitate de desen.'],['Desenează barele una sub alta.','Află valoarea unei părți și reconstruiește numerele.'],[
    q('Două numere însumează 84, iar unul este cu 12 mai mare. Care este numărul mai mic?',36,'84 − 12 = 72 (două părți egale).|72 : 2 = 36 (numărul mic).|36 + 12 = 48 (numărul mare).','Înlătură cei 12 în plus.'),
    q('Două pungi au 76 de bile. Prima are cu 18 mai multe decât a doua. Câte bile are prima?',47,'76 − 18 = 58.|58 : 2 = 29 (a doua).|29 + 18 = 47 (prima).','Desenează două porțiuni egale și una de 18.'),
    q('Suma a două numere este 96, iar unul este de trei ori celălalt. Află numărul mare.',72,'Un număr are o parte, celălalt trei.|96 : 4 = 24.|24 × 3 = 72.','Câte părți egale sunt în total?',difficulty=3),
    q('Trei copii au împreună 108 jetoane. Al doilea are de două ori primul, iar al treilea de trei ori primul. Câte are al treilea?',54,'1 + 2 + 3 = 6 părți.|108 : 6 = 18.|18 × 3 = 54.','Desenează o bară, două și trei.',difficulty=4)
    ],visuals=[{'type':'bar_model','total':96,'parts':4}])
add('math.problems.comparison','Metoda comparației și reducerea la unitate',['math.problems.bar_model'],'IV',['5.3'],
    'Comparăm două situații în care apar obiecte de același preț sau grupe de aceeași mărime. Putem elimina cantitățile identice prin scădere. Dacă aflăm valoarea unei singure unități, calculăm prețul sau cantitatea pentru orice număr de unități.',
    ['Preț total = număr de obiecte × preț unitar.','Diferența dintre totaluri corespunde obiectelor suplimentare, dacă restul condițiilor sunt identice.'],['Scăderea prețurilor când se schimbă mai multe tipuri de obiecte.','Confundarea prețului unei unități cu diferența totală.'],['Așază datele în două rânduri.','Anulează obiectele identice.'],[
    q('Trei cărți și două pixuri costă 46 lei. Trei cărți și cinci pixuri costă 64 lei. Cât costă un pix?',6,'64 − 46 = 18 lei pentru 3 pixuri.|18 : 3 = 6 lei.','Cărțile sunt aceleași în ambele cumpărături.'),
    q('4 caiete costă 28 lei. Cât costă 9 caiete identice?',63,'28 : 4 = 7 lei pentru un caiet.|9 × 7 = 63 lei.','Află prețul unuia.'),
    q('2 cutii mari și 3 mici au 51 de bile. 2 cutii mari și 5 mici au 65. Câte bile are o cutie mică?',7,'65 − 51 = 14 bile în două cutii mici.|14 : 2 = 7 bile.','Elimină cele două cutii mari.',difficulty=3),
    q('4 pachete de mere și 2 de pere cântăresc 18 kg; 2 pachete de mere și 2 de pere cântăresc 12 kg. Cât cântărește un pachet de pere?',3,'18 − 12 = 6 kg pentru 2 pachete de mere.|6 : 2 = 3 kg (un pachet de mere).|12 − 2 × 3 = 6 kg (două pachete de pere).|6 : 2 = 3 kg.','Află mai întâi masa unui pachet de mere.',difficulty=4)
    ],visuals=[{'type':'table','headers':['Cărți','Pixuri','Lei'],'rows':[['3','2','46'],['3','5','64']]}])
add('math.problems.reverse','Metoda mersului invers',['math.operations.unknown','math.fractions.fraction_of_quantity'],'IV',['5.3'],
    'Dacă știm rezultatul unor transformări succesive, putem porni de la sfârșit. Refacem drumul cu operații inverse: ceea ce s-a adunat scădem, ceea ce s-a înmulțit împărțim. La fracții, dacă o parte a fost luată, restul reprezintă celelalte părți egale.',
    ['Parcurgem etapele de la ultima la prima.','Dacă rămân 3/4, o pătrime se află împărțind restul la 3.'],['Aplicarea operațiilor inverse în aceeași ordine cu enunțul.','Înmulțirea restului cu numitorul fără aflarea unei părți.'],['Desenează o săgeată pentru fiecare transformare.','Verifică povestea de la început.'],[
    q('Mă gândesc la un număr, îl dublez și adun 10. Obțin 64. La ce număr m-am gândit?',27,'64 − 10 = 54.|54 : 2 = 27.','Începe cu operația care a fost făcută ultima.'),
    q('Un număr a fost scăzut cu 8, apoi înmulțit cu 4. Rezultatul este 72. Află numărul.',26,'72 : 4 = 18.|18 + 8 = 26.','Desfă înmulțirea înainte de scădere.'),
    q('După ce cheltuiește un sfert din banii săi, un copil mai are 45 lei. Câți lei a avut?',60,'45 lei reprezintă 3 părți egale.|45 : 3 = 15 (o parte).|15 × 4 = 60.','Ce fracție din total a rămas?',difficulty=3),
    q('O bibliotecă împrumută o treime din cărți, apoi 12 cărți. Rămân 36. Câte cărți erau inițial?',72,'36 + 12 = 48 cărți (două treimi).|48 : 2 = 24.|24 × 3 = 72.','Întoarce-te întâi înaintea ultimului împrumut.',difficulty=4)
    ])
add('math.problems.false_assumption','Metoda falsei ipoteze',['math.problems.comparison','math.operations.divide'],'IV — extindere',['5.3'],
    'Uneori știm numărul total de obiecte din două categorii, dar fiecare categorie contribuie diferit la un alt total. Presupunem că toate sunt din aceeași categorie și calculăm un total ipotetic. Apoi măsurăm cu cât se schimbă totalul când înlocuim un obiect cu unul din cealaltă categorie.',
    ['Numărul înlocuirilor = diferența totalurilor : diferența contribuțiilor unui obiect.','Verificăm atât numărul total, cât și contribuția totală.'],['Împărțirea diferenței totale la valoarea categoriei, nu la diferența dintre categorii.'],['Începe cu categoria care dă totalul mai mic.','Testează rezultatul în ambele condiții.'],[
    q('În curte sunt 8 găini și iepuri la un loc, cu 22 de picioare. Câți iepuri sunt?',3,'Dacă erau doar găini: 8 × 2 = 16 picioare.|22 − 16 = 6 picioare în plus.|Un iepure aduce 2 picioare în plus.|6 : 2 = 3 iepuri.','Presupune că toate animalele sunt găini.',difficulty=4),
    q('Sunt 10 biciclete și triciclete, cu 24 de roți. Câte triciclete sunt?',4,'10 × 2 = 20 roți dacă toate erau biciclete.|24 − 20 = 4 roți în plus.|O tricicletă aduce o roată în plus, deci sunt 4 triciclete.','Află câte roți ar fi dacă toate erau biciclete.',difficulty=4),
    q('Sunt 12 monede de 10 și 50 bani, total 360 bani. Câte monede de 50 bani sunt?',6,'12 × 10 = 120 bani.|360 − 120 = 240 bani.|O înlocuire adaugă 40 bani.|240 : 40 = 6.','Compară totalul real cu 12 monede de 10 bani.',difficulty=5),
    q('La 15 mese de câte 2 sau 4 locuri sunt 42 de locuri. Câte mese sunt de 4 locuri?',6,'15 × 2 = 30.|42 − 30 = 12.|4 − 2 = 2.|12 : 2 = 6.','Calculează totalul ipotetic pentru mesele mici.',difficulty=4)
    ],extension=True)
topic('math.problems_chapter','math.patterns','Regularități și logică')
add('math.patterns.sequences','Șiruri și modele',[], 'III–IV',['1.1','1.2'],
    'Un șir poate fi construit după o regulă. Caută dacă numerele cresc mereu cu aceeași valoare, se înmulțesc, alternează sau urmează altă regularitate. Dacă sunt prea puține date, pot exista mai multe reguli; o cerință clară precizează regula sau oferă suficiente exemple.',
    ['Pasul unui șir de adunare este diferența dintre doi termeni consecutivi.','Termenii consecutivi naturali diferă cu 1. Numerele pare consecutive diferă cu 2.'],['Continuarea unui șir după o singură pereche.','Confundarea numărului termenilor cu numărul salturilor.'],['Scrie diferențele dintre termeni.','Verifică regula pentru toate perechile date.'],[
    q('Continuă șirul în care adăugăm de fiecare dată 7: 4, 11, 18, 25, …',32,'25 + 7 = 32.','Aplică aceeași regulă.'),
    q('Continuă șirul cu pas constant: 13, 19, 25, 31, …',37,'19 − 13 = 6.|31 + 6 = 37.','Află diferența dintre doi termeni.'),
    q('Continuă șirul în care fiecare termen este dublul precedentului: 3, 6, 12, 24, …',48,'24 × 2 = 48.','Calculează dublul.'),
    q('Câte numere pare sunt în șirul 8, 10, 12, …, 40?',17,'40 − 8 = 32.|32 : 2 = 16 salturi.|16 + 1 = 17 numere.','Numără și primul termen.',difficulty=4),
    q('Suma a trei numere naturale consecutive este 165. Care este cel din mijloc?',55,'Numărul mic și mare se echilibrează în jurul celui din mijloc.|165 : 3 = 55.','Desenează trei segmente aproape egale.',difficulty=3)
    ])
add('math.patterns.combinatorics','Numărare sistematică și principiul cutiei',['math.patterns.sequences'],'IV — extindere',['1.2','5.3'],
    'Numărăm posibilitățile sistematic, ca să nu omitem sau să repetăm variante. Un tabel sau un arbore arată alegerile pentru fiecare poziție. În problemele cu obiecte repartizate în grupe, dacă există mai multe obiecte decât grupe, cel puțin o grupă conține mai mult de un obiect.',
    ['Dacă fiecare dintre m alegeri se poate combina cu n alegeri, avem m × n combinații.','Pentru o garanție de două obiecte de aceeași categorie, în caz nefavorabil alegem câte unul din fiecare categorie, apoi încă unul.'],['Numărarea unei configurații de două ori.','Confundarea unui rezultat posibil cu unul garantat.'],['Enumeră într-o ordine fixă.','Gândește-te la situația cea mai nefavorabilă.'],[
    q('Ai 3 tricouri și 2 perechi de pantaloni. Câte ținute diferite, cu un tricou și o pereche, poți forma?',6,'Fiecare tricou se combină cu 2 perechi.|3 × 2 = 6.','Imaginează-ți un tabel cu 3 rânduri și 2 coloane.',difficulty=3),
    q('Câte numere de două cifre distincte poți forma cu 2, 4, 6?',6,'Pentru zeci aleg 3 cifre.|Pentru unități rămân 2.|3 × 2 = 6.','Fă o listă pentru fiecare cifră a zecilor.',difficulty=3),
    q('Într-un săculeț sunt multe bile din 5 culori. Câte scoți fără să privești pentru a fi sigur că ai două de aceeași culoare?',6,'În cazul nefavorabil primele 5 au toate culori diferite.|A șasea repetă o culoare.','Imaginează-ți că primești întâi câte una din fiecare culoare.',difficulty=4),
    q('Câte numere de trei cifre distincte se pot forma din 0, 1, 2, 3?',18,'Prima cifră are 3 posibilități (nu poate fi 0).|A doua are 3 posibilități.|A treia are 2.|3 × 3 × 2 = 18.','Nu permite 0 la sute.',difficulty=5)
    ],extension=True)

chapter('math','math.space_chapter','Geometrie și măsurare')
topic('math.space_chapter','math.geometry','Figuri și corpuri geometrice')
add('math.geometry.position','Orientarea în plan și tipurile de linii',[], 'III–IV',['3.1'],
    'Un punct arată o poziție. Segmentul este porțiunea dreaptă dintre două puncte. Dreapta se prelungește în ambele sensuri, iar semidreapta pornește dintr-un punct și se prelungește într-un sens. Pe o rețea folosim coordonate sau indicații de deplasare. Dreptele paralele nu se întâlnesc; cele perpendiculare se întâlnesc în unghi drept.',
    ['Unghi drept: colțul unui pătrat.','Unghi ascuțit: mai mic decât un unghi drept; obtuz: mai mare decât un drept și mai mic decât un unghi alungit.'],['Confundarea paralelelor cu perpendicularele.','Confundarea rândului cu coloana pe o hartă.'],['Folosește colțul unei foi ca reper.','Urmărește traseul pas cu pas.'],[
    mc('Cum sunt două laturi alăturate ale unui pătrat?','Perpendiculare',['Paralele','Perpendiculare','Curbe'],'Laturile se întâlnesc într-un unghi drept.','Privește colțul unui pătrat.'),
    mc('Cum sunt două laturi opuse ale unui dreptunghi?','Paralele',['Paralele','Perpendiculare','Semidrepte'],'Sunt pe drepte care nu se intersectează.','Imaginează-ți laturile prelungite.'),
    mc('Un unghi este mai mic decât colțul unei foi dreptunghiulare. Ce fel de unghi este?','Ascuțit',['Drept','Obtuz','Ascuțit'],'Unghiul mai mic decât unul drept este ascuțit.','Compară deschiderea cu unghiul drept.'),
    short('Pe o rețea, pornești din B2, mergi două coloane spre dreapta (A, B, C, D) și un rând în jos (rândurile cresc de sus în jos). La ce celulă ajungi?','D3','Din B la D sunt două coloane.|Din rândul 2 la 3 este un pas.|Celula este D3.','Schimbă litera, apoi numărul.',difficulty=3)
    ],visuals=[{'type':'table','headers':['','A','B','C','D'],'rows':[['1','','','',''],['2','','Start','',''],['3','','','','Sosire']]}])
add('math.geometry.figures','Poligoane și axe de simetrie',['math.geometry.position'],'III–IV',['3.2'],
    'Un poligon este o figură plană închisă, formată din segmente. Triunghiul are trei laturi; patrulaterele au patru. Pătratul are patru laturi egale și patru unghiuri drepte. Dreptunghiul are patru unghiuri drepte și laturi opuse egale. Rombul are patru laturi egale, paralelogramul are laturile opuse paralele. O axă de simetrie împarte figura în două părți care se suprapun prin pliere.',
    ['Cercul are contur curb; nu este poligon.','Axa de simetrie poate fi găsită prin pliere.'],['Numărarea vârfurilor ca laturi fără a urmări conturul.','Credința că orice diagonală este axă de simetrie.'],['Construiește figuri pe rețea și pliază hârtia.','Compară laturile și unghiurile.'],[
    q('Câte axe de simetrie are un pătrat?',4,'Două axe trec prin mijloacele laturilor opuse.|Două axe sunt diagonalele.|În total sunt 4.','Gândește-te la plieri.'),
    q('Câte laturi are un triunghi?',3,'Triunghiul are 3 laturi.','Numără segmentele conturului.',difficulty=1),
    q('Câte axe de simetrie are un dreptunghi care nu este pătrat?',2,'Axele trec prin mijloacele laturilor opuse.|Diagonalele nu sunt axe pentru acest dreptunghi.','Imaginează-ți plierea pe mijloc.'),
    q('Selectează toate figurile care sunt poligoane.',['Pătrat','Triunghi','Romb'],'Pătratul, triunghiul și rombul au contur făcut din segmente.|Cercul are contur curb.','Caută contururile fără linii curbe.',kind='multiple_select',options=['Pătrat','Cerc','Triunghi','Romb'])
    ])
add('math.geometry.perimeter','Perimetrul figurilor geometrice',['math.geometry.figures','math.operations.add_subtract'],'III–IV',['3.2','5.3'],
    'Perimetrul este lungimea întregului contur. Adunăm lungimile tuturor laturilor, exprimate în aceeași unitate. La dreptunghi, laturile opuse sunt egale, astfel putem dubla suma unei lungimi și a unei lățimi. La pătrat toate cele patru laturi sunt egale.',
    ['Pătrat: P = 4 × l.','Dreptunghi: P = 2 × (L + l).','Triunghi: P = a + b + c.'],['Calcularea ariei în loc de perimetru.','Adunarea numai a două laturi ale dreptunghiului.'],['Imaginează-ți un gard în jurul figurii.','Notează unitatea de lungime.'],[
    q('Un dreptunghi are 8 cm lungime și 5 cm lățime. Câți cm are perimetrul?',26,'8 + 5 = 13 cm.|13 × 2 = 26 cm.','Adună toate cele patru laturi.'),
    q('Care este perimetrul în cm al unui pătrat cu latura de 9 cm?',36,'4 × 9 = 36 cm.','Are patru laturi egale.'),
    q('Un dreptunghi are perimetrul de 58 m și lățimea 11 m. Cât este lungimea în metri?',18,'58 : 2 = 29 m (lungime plus lățime).|29 − 11 = 18 m.','Află semiperimetrul.',difficulty=3),
    q('Un triunghi are laturile de 7 cm, 9 cm și 12 cm. Care este perimetrul în cm?',28,'7 + 9 + 12 = 28 cm.','Parcurge întregul contur.')
    ],visuals=[{'type':'rectangle','width':8,'height':5,'unit':'cm'}])
add('math.geometry.area','Aria unei suprafețe',['math.geometry.figures','math.operations.multiply'],'IV',['3.2'],
    'Aria măsoară cât de mare este suprafața acoperită de o figură. Folosim un pătrățel de 1 cm pe 1 cm drept unitate, numită centimetru pătrat. Numărăm pătrățelele întregi și putem aproxima porțiunile incomplete. La un dreptunghi desenat pe rețea, înmulțim numărul de rânduri cu pătrățelele din fiecare rând.',
    ['1 cm² este aria unui pătrat cu latura de 1 cm.','Un dreptunghi format din m rânduri, fiecare cu n pătrățele de 1 cm², are m × n cm².'],['Folosirea unității cm în loc de cm².','Confundarea conturului cu suprafața.'],['Desenează o rețea sau folosește hârtie cu pătrățele.','Numără pe rânduri egale.'],[
    q('O figură acoperă 4 rânduri a câte 6 pătrățele de 1 cm². Care este aria în cm²?',24,'4 × 6 = 24 pătrățele.|Aria este 24 cm².','Numără pătrățelele, nu laturile.'),
    q('Un pătrat acoperă 7 rânduri a câte 7 pătrățele de 1 cm². Ce arie are în cm²?',49,'7 × 7 = 49 cm².','Fiecare rând conține 7 pătrățele.'),
    q('Un desen de 5 × 8 pătrățele de 1 cm² are 6 pătrățele necolorate. Câți cm² sunt colorați?',34,'5 × 8 = 40 cm².|40 − 6 = 34 cm².','Află suprafața totală înainte de scădere.',difficulty=3),
    q('Un dreptunghi acoperă 36 pătrățele de 1 cm², a câte 9 în fiecare rând. Câte rânduri are?',4,'36 : 9 = 4 rânduri.','Împarte pătrățelele în rânduri egale.')
    ],visuals=[{'type':'rectangle','width':6,'height':4,'unit':'cm','grid':True}])
add('math.geometry.solids','Corpurile geometrice și volumul',['math.geometry.figures'],'III–IV',['3.2'],
    'Corpurile geometrice ocupă spațiu. Cubul are șase fețe pătrate, paralelipipedul dreptunghic are șase fețe dreptunghiulare. Piramida are o bază și fețe laterale triunghiulare; cilindrul are două baze circulare, conul are o bază circulară și un vârf, sfera este rotundă. Volumul poate fi explorat numărând cuburi-unitate puse în straturi.',
    ['Cubul are 6 fețe, 12 muchii și 8 vârfuri.','Un cub-unitate de latură 1 cm are volum 1 cm³.'],['Confundarea unui cerc desenat cu o sferă.','Numărarea numai a cuburilor vizibile.'],['Privește cutii și ambalaje din mai multe direcții.','Desfă o cutie sau construiește un corp din cuburi.'],[
    q('Câte vârfuri are un cub?',8,'Patru vârfuri sunt sus și patru jos.|4 + 4 = 8.','Gândește-te la colțurile unei cutii.'),
    mc('Care corp are două baze circulare?','Cilindru',['Con','Cilindru','Cub','Sferă'],'Cilindrul are două baze circulare.','Gândește-te la o conservă.'),
    q('Câte muchii are un cub?',12,'4 muchii sus, 4 jos și 4 verticale.|4 + 4 + 4 = 12.','Numără muchiile pe grupe.'),
    q('O cutie este plină cu 3 straturi, fiecare cu 4 rânduri de câte 2 cuburi de 1 cm³. Ce volum are în cm³?',24,'4 × 2 = 8 cuburi pe strat.|3 × 8 = 24 cuburi.|Volumul este 24 cm³.','Numără cuburile dintr-un strat mai întâi.',difficulty=3)
    ])
topic('math.space_chapter','math.measurement','Mărimi și măsurare')
add('math.measurement.conversions','Lungime, capacitate și masă',['math.operations.multiply','math.operations.divide'],'III–IV',['4.1','4.2'],
    'Alegem unitatea după obiect: metri pentru lungime, litri pentru capacitate, kilograme pentru masă. În clasa a III-a măsurăm și calculăm în aceeași unitate, apoi în clasa a IV-a transformăm. La unitățile metrice apropiate, fiecare treaptă este de 10 ori mai mare sau mai mică. Trecerea de la o unitate mare la una mică mărește numărul de unități.',
    ['1 km = 1 000 m; 1 m = 10 dm = 100 cm = 1 000 mm.','1 l = 10 dl = 100 cl = 1 000 ml.','1 kg = 1 000 g; 1 t = 1 000 kg; 1 q = 100 kg.'],['Adunarea unor mărimi exprimate în unități diferite.','Alegerea sensului greșit de transformare.'],['Transformă toate datele în aceeași unitate înainte de calcul.','Alege un reper real: o riglă, o sticlă de un litru, un kilogram de făină.'],[
    q('Câți centimetri sunt în 4 m și 7 cm?',407,'4 m = 400 cm.|400 + 7 = 407 cm.','Un metru are 100 cm.'),
    q('Câți mililitri sunt în 3 litri?',3000,'3 × 1 000 = 3 000 ml.','Un litru are 1 000 ml.'),
    q('Câte grame cântăresc 2 kg și 350 g?',2350,'2 kg = 2 000 g.|2 000 + 350 = 2 350 g.','Transformă întâi kilogramele.'),
    q('O sfoară de 5 m este tăiată cu 85 cm. Câți cm rămân?',415,'5 m = 500 cm.|500 − 85 = 415 cm.','Adu ambele date în cm.',difficulty=3),
    q('Câte kg sunt 2 tone și 3 chintale?',2300,'2 t = 2 000 kg.|3 q = 300 kg.|2 000 + 300 = 2 300 kg.','O tonă are 1 000 kg și un chintal 100 kg.',difficulty=4)
    ],visuals=[{'type':'table','headers':['Unitate','Echivalență'],'rows':[['1 km','1 000 m'],['1 m','100 cm'],['1 l','1 000 ml'],['1 kg','1 000 g']]}])
add('math.measurement.time_money','Timp, calendar și bani',['math.operations.add_subtract','math.operations.divide'],'III–IV',['4.1','4.2'],
    'Ceasul și calendarul măsoară durata. O oră nu are 100, ci 60 de minute. Calculăm intervalele pornind de la început și mergând până la sfârșit. Pentru bani, 1 leu are 100 de bani, iar un euro are 100 de eurocenți. Calculăm totalul cumpărăturilor și restul din suma plătită.',
    ['1 oră = 60 min; 1 min = 60 s; 1 zi = 24 h; 1 săptămână = 7 zile.','1 leu = 100 bani. 1 euro = 100 eurocenți.','Un an are 12 luni și 365 zile, sau 366 dacă este bisect.'],['Tratarea timpului ca unități zecimale.','Scăderea sumei plătite din preț, în loc de invers.'],['Pentru intervale, parcurge întâi până la ora completă.','Transformă lei și bani în bani când este convenabil.'],[
    q('De la 9:40 până la 11:10 câte minute trec?',90,'9:40 → 10:00: 20 min.|10:00 → 11:00: 60 min.|11:00 → 11:10: 10 min.|20 + 60 + 10 = 90 min.','Treci mai întâi la ora întreagă.'),
    q('Câte minute sunt în 2 ore și 15 minute?',135,'2 × 60 = 120.|120 + 15 = 135 min.','O oră are 60 de minute.'),
    q('Un produs costă 14 lei și 75 bani. Plătești 20 lei. Ce rest primești, în bani?',525,'20 lei = 2 000 bani.|14 lei și 75 bani = 1 475 bani.|2 000 − 1 475 = 525 bani.','Transformă toate sumele în bani.',difficulty=3),
    q('Câte zile sunt în 5 săptămâni și 3 zile?',38,'5 × 7 = 35.|35 + 3 = 38 zile.','O săptămână are șapte zile.'),
    q('Un film începe la 16:45 și durează 95 minute. La ce oră se termină?','18:20','După 15 minute este 17:00.|Mai rămân 80 minute, adică 1 oră și 20 minute.|Filmul se termină la 18:20.','Treci întâi la 17:00.',kind='short_text',alternatives=['18.20','18 și 20'],difficulty=4)
    ],visuals=[{'type':'number_line','start':0,'end':60,'step':15,'marked':[0,15,30,45,60]}])
chapter('math','math.data_chapter','Date și reprezentări')
topic('math.data_chapter','math.data','Tabele, grafice și diagrame')
add('math.data.interpret','Citirea și reprezentarea datelor',['math.numbers.compare','math.operations.add_subtract'],'III–IV',['5.2'],
    'Un tabel pune informațiile în rânduri și coloane. Un grafic cu bare arată valorile prin lungimi, iar un grafic liniar poate arăta schimbarea în timp. Citește titlul, etichetele și scara înainte de a compara. Putem ordona, grupa, aduna și scădea valori dintr-un tabel.',
    ['Scara arată cât reprezintă o gradație.','Un grafic are etichete și unități care trebuie citite.'],['Citirea unei bare fără a observa scara.','Confundarea unei valori cu totalul.'],['Transformă graficul într-un tabel când ai mai multe calcule.','Compară valorile doar în aceeași unitate.'],[
    q('Cărți citite: luni 4, marți 7, miercuri 5. Câte în total?',16,'4 + 7 + 5 = 16.','Adună cele trei valori.'),
    q('Într-un grafic o gradație înseamnă 5 elevi. Bara de fotbal are 4 gradații. Câți elevi aleg fotbalul?',20,'4 × 5 = 20 elevi.','Valoarea unei gradații este 5.'),
    q('Tabel: mere 45 kg, pere 30 kg, prune 25 kg. Cu câte kg depășesc merele perele?',15,'45 − 30 = 15 kg.','Folosește diferența.'),
    q('Temperaturile la 8, 12 și 16 sunt 12, 19, 17 grade. Cu câte grade a crescut temperatura de la 8 la 12?',7,'19 − 12 = 7 grade.','Alege doar orele cerute.',difficulty=3)
    ],visuals=[{'type':'table','headers':['Zi','Cărți'],'rows':[['Luni',4],['Marți',7],['Miercuri',5]]}])

chapter('romanian','romanian.words_chapter','Cuvinte și vocabular')
topic('romanian.words_chapter','romanian.vocabulary','Sensurile cuvintelor')
add('romanian.vocabulary.synonyms','Sinonime și antonime',[], 'III–IV',['1.3','3.1'],
    'Sensul unui cuvânt depinde de propoziția în care apare. Sinonimele au sens asemănător, iar antonimele au sens opus. Le alegem astfel încât propoziția să rămână firească și să păstreze mesajul. Uneori mai multe sinonime sunt potrivite.',
    ['Sinonime: vesel – bucuros.','Antonime: aproape – departe.'],['Alegerea unui cuvânt asemănător ca sunet, dar cu alt sens.','Folosirea unui sinonim potrivit într-un context, dar nepotrivit în altul.'],['Citește propoziția completă.','Înlocuiește cuvântul și verifică dacă ideea rămâne aceeași.'],[
    short('În „Copilul privea uimit ninsoarea”, dă un sinonim pentru „uimit”.','mirat','Copilul este surprins de ninsoare.|„Mirat” păstrează sensul în acest context.','Ce simți când vezi ceva neașteptat?',alternatives=['surprins','uluit','nedumerit']),
    short('Scrie un antonim pentru „curajos” în enunțul „Cavalerul curajos a pornit la drum”.','fricos','Curajos înseamnă că își înfruntă teama.|Fricos arată sensul opus.','Cum numești pe cineva căruia îi este teamă?',alternatives=['temător','laș']),
    mc('Alege sinonimul potrivit pentru „domol” în „Vântul sufla domol”.','lin',['lin','aspru','zgomot','furtună'],'În acest context, vântul sufla ușor și lin.','Imaginează-ți o adiere calmă.'),
    q('Potrivește fiecare cuvânt cu un antonim: vesel, harnic, larg.',['trist','leneș','îngust'],'Vesel este opus lui trist.|Harnic este opus lui leneș.|Larg este opus lui îngust.','Caută înțelesul contrar.',kind='matching',options=['trist','leneș','îngust'])
    ])
# Matching payload uses a mapping of the left labels to the right labels.
exercises[-1].update(answer={'vesel':'trist','harnic':'leneș','larg':'îngust'}, matching_left=['vesel','harnic','larg'], matching_right=['îngust','trist','leneș'])
add('romanian.vocabulary.polysemy','Sensuri diferite ale aceluiași cuvânt',['romanian.vocabulary.synonyms'],'III–IV',['1.3','3.1','4.4'],
    'Unele cuvinte au mai multe sensuri, iar altele pot avea aceeași formă, dar sensuri fără legătură. Contextul ne ajută să înțelegem la ce se referă cuvântul. De exemplu, „broască” poate însemna animal sau mecanismul unei uși. Expresiile pot avea sens figurat: „a fi cu ochii în patru” înseamnă a fi foarte atent.',
    ['Sensul unui cuvânt se lămurește din context.','O expresie figurată transmite o idee diferită de sensul literal.'],['Interpretarea unei expresii cu înțeles literal.','Alegerea primului sens cunoscut fără a citi propoziția.'],['Caută indicii în cuvintele vecine.','Alcătuiește două propoziții în care același cuvânt are sensuri diferite.'],[
    mc('Ce înseamnă „lac” în „Bunicul a dat masa cu lac”?','Substanță pentru protejarea lemnului',['Apă stătătoare','Substanță pentru protejarea lemnului','Ploaie'],'Contextul este îngrijirea lemnului, deci lacul este substanța aplicată pe masă.','Ce a făcut bunicul cu masa?'),
    mc('Ce înseamnă „mare” în „Copilul privește marea”?','Întindere de apă',['De dimensiuni mari','Întindere de apă','Culoare'],'„Marea” denumește aici locul spre care privește copilul.','Ce poate privi cineva aflat pe plajă?'),
    mc('Ce înseamnă expresia „a pune umărul la treabă”?','A ajuta',['A ridica umărul','A dormi','A ajuta'],'Expresia înseamnă a contribui cu efort la o activitate.','Gândește-te la sensul întregii expresii.'),
    mc('Alege propoziția în care „pui” este o acțiune.','Pui cartea pe masă.',['Pui cartea pe masă.','Găina are pui.','Puiul doarme.'],'În „Pui cartea pe masă”, cuvântul arată acțiunea de a pune.','În ce propoziție răspunde la „Ce faci?”?',difficulty=3)
    ])
add('romanian.vocabulary.word_family','Familia de cuvinte și câmpul lexical',['romanian.vocabulary.synonyms'],'IV — extindere',['4.4'],
    'Cuvintele din aceeași familie sunt înrudite prin formă și sens, pornind de la o bază comună. De exemplu, „floare”, „florar”, „florărie” au legătură prin formă și sens. Câmpul lexical grupează cuvinte legate de aceeași temă, chiar dacă nu au o bază comună: floare, frunză, tulpină.',
    ['Familia de cuvinte: înrudire prin formă și sens.','Câmpul lexical: legătură prin temă.','Formele de plural sau de gen ale aceluiași cuvânt nu sunt automat cuvinte noi ale familiei.'],['Alegerea cuvintelor asemănătoare numai prin înțeles.','Confundarea cuvintelor înrudite cu formele flexionare.'],['Caută partea comună a cuvintelor.','Verifică dacă există și o legătură de sens.'],[
    mc('Care este un cuvânt din familia lui „pădure”?','pădurar',['copac','pădurar','verde','frunză'],'„Pădurar” este înrudit și ca formă, și ca sens cu „pădure”.','Caută partea comună.'),
    mc('Alege cuvântul înrudit cu „a citi”.','cititor',['scriitor','cititor','carte','poveste'],'„Cititor” se formează de la „a citi” și desemnează pe cel care citește.','Caută cuvântul format de la „cit-”.'),
    q('Selectează cuvintele din familia lui „floare”.',['florar','florărie','înflorit'],'Florar, florărie și înflorit sunt înrudite cu floare.|Frunză are doar legătură tematică.','Caută și sens apropiat, și formă înrudită.',kind='multiple_select',options=['florar','frunză','florărie','înflorit']),
    mc('Care cuvânt aparține câmpului lexical „școală”, fără a fi din familia lui „școală”?','caiet',['școlar','școlăresc','caiet','școlăriță'],'Caietul ține de tema școală, dar nu este înrudit prin formă.','Alege cuvântul cu altă bază.',difficulty=3)
    ],extension=True)
chapter('romanian','romanian.grammar_chapter','Gramatică')
topic('romanian.grammar_chapter','romanian.grammar','Părți de vorbire')
add('romanian.grammar.noun','Substantivul: gen, număr, fel',[], 'III–IV',['4.4'],
    'Substantivul denumește ființe, lucruri, fenomene ale naturii sau alte realități, de exemplu copil, carte, ploaie, bucurie. Substantivele comune denumesc categorii, iar cele proprii individualizează. Pentru gen putem folosi „un/doi”, „o/două” și „un/două”. Numărul arată unul sau mai multe obiecte.',
    ['Masculin: un copac – doi copaci.','Feminin: o carte – două cărți.','Neutru: un creion – două creioane.','Substantivele proprii se scriu cu inițială mare.'],['Identificarea genului după ultima literă.','Confundarea substantivului cu adjectivul care îl descrie.'],['Pune cuvântul la singular și plural.','Folosește testul un/doi, o/două, un/două.'],[
    short('Ce gen are substantivul „caiet”?','neutru','Spunem un caiet, două caiete.|Genul este neutru.','Testează cu un și două.'),
    q('În enunțul „Pe lac înoată lebede albe”, scrie substantivul care denumește ființe.','lebede','Lebede denumește animale.|„Albe” arată însușirea lor.','Caută numele unei ființe.',kind='grammar'),
    mc('Alege genul substantivului „stea”.','feminin',['masculin','feminin','neutru'],'O stea, două stele: feminin.','Spune forma la singular și la plural.'),
    q('Selectează substantivele din „Pădurea liniștită ascunde poieni și izvoare”.',['Pădurea','poieni','izvoare'],'Pădurea, poieni și izvoare denumesc lucruri sau locuri.|Liniștită este adjectiv; ascunde este verb.','Caută cuvintele care denumesc ceva.',kind='multiple_select',options=['Pădurea','liniștită','ascunde','poieni','izvoare'],difficulty=3)
    ])
add('romanian.grammar.adjective','Adjectivul și acordul',['romanian.grammar.noun'],'III–IV',['4.4'],
    'Adjectivul arată o însușire a unui substantiv. El se acordă cu substantivul în gen și număr: copil harnic, fată harnică, copii harnici, fete harnice. Adjectivul poate fi înainte sau după substantiv.',
    ['Adjectivul calificativ răspunde adesea la întrebarea „cum este?”.','Acordul în gen și număr păstrează legătura dintre adjectiv și substantiv.'],['Acordarea adjectivului cu un substantiv vecin greșit.','Confundarea cuvintelor care numesc obiecte cu cele care exprimă însușiri.'],['Identifică substantivul descris.','Schimbă numărul și urmărește forma adjectivului.'],[
    short('Completează: „fete …” cu adjectivul „curajos”, în forma potrivită.','curajoase','Fete este feminin plural.|Forma adjectivului este curajoase.','Întreabă „Cum sunt fetele?”.'),
    q('Identifică adjectivul din „Sub stejarul bătrân se odihnea o pisică”.','bătrân','Bătrân arată însușirea stejarului.','Ce cuvânt spune cum este stejarul?',kind='grammar'),
    q('Completează „copaci …” cu forma corectă a adjectivului „înalt”.','înalți','Copaci este masculin plural.|Adjectivul se acordă: înalți.','Un copac înalt, doi copaci …',kind='fill_blank'),
    mc('În care grup acordul este corect?','rochiile verzi',['rochiile verde','rochii verzii','rochiile verzi','rochia verzi'],'Rochiile este feminin plural.|Adjectivul are forma verzi.','Rostește perechea: o rochie verde, două rochii …',difficulty=3)
    ])
add('romanian.grammar.pronoun','Pronumele personal',['romanian.grammar.noun'],'III–IV',['4.4'],
    'Pronumele personal arată persoanele care vorbesc, cele cărora li se vorbește sau cele despre care se vorbește. Înlocuiește deseori un substantiv, ca să evităm repetarea: „Mara citește. Ea povestește”. Persoana I este cea care vorbește, a II-a cea căreia i se vorbește, a III-a cea despre care se vorbește.',
    ['Singular: eu, tu, el, ea.','Plural: noi, voi, ei, ele.','Pronumele personal poate avea și forme scurte, precum îl, o, i, le.'],['Confundarea pronumelui personal cu un nume propriu.','Alegerea unui pronume fără acord de persoană.'],['Înlocuiește numele fără a schimba ideea.','Caută persoana și numărul.'],[
    short('Înlocuiește „Ana și Irina” cu un pronume personal.','ele','Sunt două persoane de gen feminin.|Pronumele este ele.','Este vorba despre una sau mai multe persoane?'),
    mc('Ce persoană are pronumele „noi”?','I',['I','II','III'],'„Noi” îi cuprinde pe cei care vorbesc.|Este persoana I, plural.','Vorbești despre tine și încă cineva.'),
    q('Identifică pronumele personal în „Ei au adus flori”.','Ei','Ei ține locul numelui mai multor persoane.','Cine a adus flori?',kind='grammar'),
    q('Completează: „Radu și Dan cântă. … pregătesc un concert.”','Ei','Radu și Dan sunt două persoane despre care se vorbește.|Folosim ei.','Pronumele trebuie să fie la plural.',kind='fill_blank')
    ])
add('romanian.grammar.verb','Verbul: persoană, număr, timp',['romanian.grammar.pronoun'],'III–IV',['4.4'],
    'Verbul exprimă o acțiune, o stare sau existența. Prin schimbarea formei, ne arată cine realizează acțiunea și când se petrece. Spunem „ieri am citit”, „acum citesc”, „mâine voi citi”. Persoana și numărul verbului se potrivesc de obicei cu persoana care face acțiunea.',
    ['Trecut: acțiunea a avut loc înaintea momentului vorbirii.','Prezent: acțiunea are loc acum.','Viitor: acțiunea va avea loc ulterior.'],['Confundarea verbului cu un cuvânt care numește o acțiune, ca „alergare”.','Alegerea timpului după un singur cuvânt fără context.'],['Întreabă ce face, ce a făcut sau ce va face.','Schimbă propoziția de la singular la plural.'],[
    mc('Ce timp are verbul „au lucrat” din „Ieri au lucrat în grădină”?','trecut',['trecut','prezent','viitor'],'Acțiunea este încheiată înaintea momentului vorbirii.','Când s-a petrecut acțiunea?'),
    q('Identifică verbul complet din „Mâine vom vizita muzeul”.','vom vizita','Acțiunea se va întâmpla mâine.|Forma verbală completă este vom vizita.','Include și cuvântul care arată viitorul.',kind='grammar'),
    mc('Ce persoană și număr are verbul „scrieți” în „Voi scrieți atent”?','persoana a II-a, plural',['persoana I, singular','persoana a II-a, plural','persoana a III-a, plural'],'Pronumele voi indică persoana a II-a, plural.|Verbul se acordă.','Cine face acțiunea?'),
    q('Completează enunțul la trecut: „Acum citesc. Ieri … .”','am citit','Forma trecutului pentru eu este am citit.|Sunt posibile și alte timpuri ale trecutului în contexte potrivite.','Gândește-te la o acțiune încheiată ieri.',kind='fill_blank',alternatives=['citeam','citisem'])
    ])
topic('romanian.grammar_chapter','romanian.syntax','Propoziția și părțile de propoziție')
add('romanian.syntax.subject_predicate','Subiectul și predicatul',['romanian.grammar.noun','romanian.grammar.verb'],'IV',['4.4'],
    'Predicatul spune ce face sau ce se spune despre subiect. În propoziții simple cu predicat verbal, identificăm verbul. Subiectul arată despre cine sau despre ce este vorba. Poate apărea înainte sau după predicat. Verbul și subiectul se acordă în persoană și număr.',
    ['Subiectul poate răspunde la „Cine?” sau „Ce?” raportat la predicat.','Predicatul verbal poate fi exprimat printr-o formă verbală alcătuită din mai multe cuvinte.'],['Identificarea locului acțiunii drept subiect.','Alegerea automată a primului cuvânt ca subiect.','Omiterea unei componente a formei verbale.'],['Identifică mai întâi verbul.','Întreabă cine realizează acțiunea.'],[
    q('Identifică subiectul în „În grădină au înflorit trandafirii”.','trandafirii','Predicatul este au înflorit.|Cine sau ce a înflorit? Trandafirii.','Grădina arată unde. Întreabă ce a înflorit.',kind='grammar'),
    q('Identifică subiectul în „Peste câmp zboară rândunelele”.','rândunelele','Cine zboară? Rândunelele.|„Peste câmp” arată locul.','Caută cine face acțiunea.',kind='grammar'),
    q('Identifică predicatul în „Copiii au găsit o hartă”.','au găsit','Predicatul verbal este au găsit.','Ce au făcut copiii? Include forma verbală completă.',kind='grammar'),
    q('Completează cu verbul „a cânta” la prezent: „Păsările … dimineața”.','cântă','Subiectul păsările este la plural.|Forma corectă este cântă.','Ce fac păsările?',kind='fill_blank')
    ])
add('romanian.syntax.sentence','Propoziții enunțiative, interogative și exclamative',['romanian.syntax.subject_predicate'],'III–IV',['2.4','4.1'],
    'O propoziție transmite o idee și are, în mod obișnuit, un predicat. În vorbire folosim intonația, iar în scris semne de punctuație. O propoziție enunțiativă transmite o informație, cea interogativă întreabă, iar o propoziție exclamativă exprimă o emoție puternică sau o exclamare.',
    ['Punctul încheie de regulă un enunț afirmativ sau negativ.','Semnul întrebării marchează o întrebare directă.','Semnul exclamării poate încheia o exclamație sau un îndemn rostit apăsat.'],['Folosirea semnului întrebării în enunțuri care doar relatează o întrebare indirectă.'],['Citește cu voce tare și identifică intenția comunicării.','Verifică predicatul și semnul final.'],[
    mc('Ce fel de propoziție este „Când pleacă trenul?”','interogativă',['enunțiativă','interogativă','exclamativă'],'Cere o informație și se încheie cu semnul întrebării.','Ce intenție are vorbitorul?'),
    mc('Alege enunțul exclamativ.','Ce priveliște frumoasă avem!',['Ce priveliște frumoasă avem!','Unde mergem?','Privesc munții.'],'Primul enunț exprimă admirație și se termină cu semnul exclamării.','Caută exprimarea unei emoții.'),
    q('Ce semn final trebuie scris în „Ai terminat desenul…”?','?','Enunțul solicită un răspuns.|Folosim semnul întrebării.','Este o întrebare directă.',kind='fill_blank'),
    mc('Care propoziție este enunțiativă, negativă?','Nu am uitat cartea.',['Ai uitat cartea?','Nu am uitat cartea.','Ce carte minunată!'],'Transmite o informație negată cu „nu”.','Caută un enunț care neagă ceva.',difficulty=3)
    ])

chapter('romanian','romanian.correct_chapter','Scriere corectă și punctuație')
topic('romanian.correct_chapter','romanian.orthography','Ortografie și punctuație')
add('romanian.orthography.hyphen','Ortograma și cratima',[], 'III–IV',['4.1','4.4'],
    'Cratima poate lega cuvinte rostite împreună: s-a, l-a, i-a, m-ai, ne-am. Alegerea între forme asemănătoare se face după sens și după cuvintele din jur. În „Maria s-a întors”, s-a participă la forma verbului. În „cartea sa”, sa arată posesia. În „El ia cartea”, ia este verbul a lua, iar în „El i-a dat cartea”, i-a leagă două cuvinte.',
    ['sa: poate fi înlocuit cu „lui” sau „ei” în expresii de posesie; s-a apare în forme precum s-a oprit.','sau = ori; s-au apare în forme ca s-au oprit.','la indică adesea locul/direcția; l-a apare în forme ca l-a văzut.'],['Alegerea ortogramei după sunet.','Scrierea lui „s-a” în „cartea sa”.'],['Citește tot enunțul.','Testează sensul alternativ sau schimbă timpul verbului.'],[
    mc('Alege forma corectă: „Maria sa/s-a întors acasă”.','s-a',['sa','s-a'],'Este o acțiune exprimată prin s-a întors.|Sa arată posesia în „cartea sa”.','Vorbește propoziția despre o acțiune sau despre posesie?'),
    mc('Completează „Ei … pregătit de excursie”.','s-au',['sau','s-au'],'„S-au pregătit” exprimă acțiunea.|„Sau” înseamnă „ori”.','Înlocuirea cu „ori” ar avea sens?'),
    q('Scrie forma potrivită: „Am fost … bibliotecă”.','la','La indică locul/direcția.|Nu există aici o formă verbală „l-a”.','Unde am fost?',kind='fill_blank'),
    mc('Alege varianta corectă.','I-a oferit un măr.',['Ia oferit un măr.','I-a oferit un măr.','I a oferit un măr.'],'Cratima leagă pronumele i și auxiliarul a din forma verbală.','Acțiunea este oferirea unui măr.',difficulty=3),
    mc('Completează „Am ales un caiet … un creion”.','sau',['s-au','sau'],'Sau înseamnă ori, indicând o alternativă.','Înlocuiește cu „ori”.')
    ])
add('romanian.orthography.spelling','Sunete, silabe, litere și scriere corectă',[], 'III–IV',['4.1','4.4'],
    'Literele sunt semnele scrise ale sunetelor. O silabă se rostește cu o singură deschidere a gurii și conține un nucleu vocalic. Diacriticele schimbă forma corectă și uneori sensul cuvântului. Scriem de regulă â în interiorul cuvântului și î la început și la sfârșit; î se păstrează în unele cuvinte derivate ori compuse, precum neînțeles. Înainte de p și b scriem de obicei m, ca în câmp și umbrelă.',
    ['Vocalele pot forma singure silabe.','Grupurile ce, ci, ge, gi, che, chi, ghe, ghi cer atenție la rostire și scriere.','Inițiala mare apare la început de enunț și la nume proprii.'],['Omiterea diacriticelor în cuvinte precum „câine”.','Scrierea „înpreună” în loc de „împreună”.','Confundarea numărului de litere cu numărul de silabe.'],['Rostește rar cuvântul și desparte-l în silabe.','Recitește textul după ce l-ai scris.'],[
    q('Desparte cuvântul „fereastră” în silabe.','fe-reas-tră','Cuvântul se desparte fe-reas-tră.','Rostește rar cuvântul, urmărind cele trei silabe.',kind='short_text',alternatives=['fe reas tră']),
    mc('Alege cuvântul scris corect.','împreună',['înpreună','împreună','âmpreună'],'Scriem î la început și m înaintea lui p.','Privește sunetul dinaintea lui p.'),
    q('Câte silabe are „bibliotecă”?',5,'bi-bli-o-te-că are 5 silabe.','Rostește cuvântul pe porțiuni.',difficulty=2),
    q('Completează cu diacritice forma „caine”.','câine','În interiorul cuvântului se scrie â.|Forma corectă este câine.','Ce literă redă sunetul „î” în interior?',kind='fill_blank'),
    mc('Alege forma scrisă corect.','neînțeles',['neânțeles','neînțeles','neinteles'],'Prefixul ne- se adaugă la înțeles, păstrând î și ț.','Pornește de la forma „înțeles”.',difficulty=3)
    ])
add('romanian.orthography.punctuation','Semne de punctuație și dialog',['romanian.syntax.sentence'],'III–IV',['4.1','4.4'],
    'Punctuația face scrisul clar. Virgula poate despărți elementele unei enumerări și marchează adresarea directă. Două puncte pot introduce o enumerare sau vorbirea directă, iar linia de dialog marchează începutul replicii. Întrebările directe se încheie cu semnul întrebării.',
    ['Virgulă în enumerare: mere, pere și prune.','Virgulă în adresare: „Mara, vino aici!”.','Linia de dialog introduce replica.','Nu despărțim cu virgulă subiectul de predicat în propoziția obișnuită.'],['Lipsa virgulei când ne adresăm cuiva.','Adăugarea virgulei între subiect și predicat.'],['Caută enumerări și numele persoanei căreia i te adresezi.','Citește cu intonația potrivită.'],[
    mc('Alege enunțul punctuat corect.','Radu, vino acasă!',['Radu vino acasă!','Radu, vino acasă!','Radu vino, acasă!'],'Virgula se pune după numele persoanei căreia ne adresăm.','Cui i se spune să vină?'),
    mc('Alege scrierea corectă.','Am cumpărat mere, pere și prune.',['Am cumpărat mere pere și prune.','Am cumpărat, mere, pere și prune.','Am cumpărat mere, pere și prune.'],'Virgula separă elementele enumerării.','Ce lucruri sunt enumerate?'),
    mc('Alege enunțul corect punctuat.','Copiii aleargă în parc.',['Copiii, aleargă în parc.','Copiii aleargă în parc.','Copiii aleargă, în parc.'],'Subiectul copiii nu se separă de predicatul aleargă cu virgulă.','Identifică subiectul și predicatul.'),
    q('Completează cu semnul potrivit: „În penar am trei obiecte… pix, creion și radieră.”',':','Două puncte introduc enumerarea obiectelor.','Urmează o listă de obiecte.',kind='fill_blank')
    ])
chapter('romanian','romanian.reading_chapter','Lectură și înțelegerea textului')
topic('romanian.reading_chapter','romanian.reading','Citirea activă')
add('romanian.reading.details','Informații explicite și ordinea întâmplărilor',[], 'III–IV',['3.1','3.3'],
    'Când citești, urmărești cine participă, ce se întâmplă, unde și când. Răspunsurile explicite se găsesc direct în text. Pentru a ordona întâmplările, caută indicii temporale precum dimineața, apoi, după aceea și la sfârșit. Recitește pasajul înainte de a răspunde.',
    ['Personaje: ființele care participă la întâmplări.','Timp și loc: reperele când și unde.','Informație explicită: spusă direct în text.'],['Răspunsul din memorie fără recitire.','Confundarea a două personaje.'],['Subliniază propoziția care dovedește răspunsul.','Notează succesiunea faptelor.'],[
    q('Text: „Dimineața, Daria plecă la lac. În rucsac avea un măr și o sticlă cu apă. După o oră, se întoarse.” Unde a plecat Daria?','la lac','Prima propoziție precizează că Daria plecă la lac.','Recitește prima propoziție.',kind='reading',alternatives=['lac','Daria a plecat la lac.']),
    q('Text: „Vlad a plantat un stejar lângă fântână, miercuri. Sâmbătă a udat copăcelul.” În ce zi a plantat Vlad stejarul?','miercuri','Textul spune că a plantat miercuri.','Nu confunda plantarea cu udarea.',kind='reading',alternatives=['Miercuri.','în ziua de miercuri']),
    q('Text: „Mai întâi am pregătit ghiveciul. Am pus pământ și semințe. La urmă am udat.” Ordonează acțiunile.',['Pregătirea ghiveciului','Punerea pământului și a semințelor','Udarea'],'Prima acțiune este pregătirea.|Urmează pământul și semințele.|La final, udarea.','Caută „mai întâi” și „la urmă”.',kind='ordering',options=['Udarea','Pregătirea ghiveciului','Punerea pământului și a semințelor']),
    q('Text: „La atelier, Mara a ales hârtie verde, iar Teo hârtie albastră. Au decupat stele pentru afiș.” Ce culoare a ales Teo?','albastră','Textul precizează hârtie albastră pentru Teo.','Urmărește doar personajul cerut.',kind='reading',alternatives=['albastru','hârtie albastră'])
    ])
add('romanian.reading.inference','Deducții, trăsături și argumentarea unui răspuns',['romanian.reading.details'],'III–IV',['3.2','3.3','3.4'],
    'Uneori textul nu spune direct ce simte sau de ce acționează un personaj. Deducem folosind indicii din fapte și vorbe. O interpretare bună se bazează pe text și poate fi formulată în moduri diferite. Pentru a susține o părere, oferă un motiv legat de o întâmplare precisă.',
    ['Deducție: concluzie obținută din indicii.','Argument: explicație care susține o idee cu dovezi.'],['Inventarea unui detaliu care nu apare și nu este sugerat de text.','Alegerea unei trăsături fără exemplu.'],['Caută gestul, replica sau decizia personajului.','Folosește „Cred că…, deoarece…”.'],[
    mc('Text: „Când a văzut puiul căzut, Irina s-a oprit, l-a ferit de pisică și a chemat un adult.” Ce trăsătură sugerează gestul?','Grijulie',['Grijulie','Nepăsătoare','Grăbită'],'Irina se preocupă de siguranța puiului și cere ajutor.','Cui i-a oferit ajutor?'),
    mc('Text: „Când a greșit modelul, Radu a desfăcut construcția și a încercat din nou, de trei ori.” Ce trăsătură sugerează?','Perseverență',['Nepăsare','Perseverență','Gelozie'],'Copilul continuă să încerce după greșeli, deci este perseverent.','Ce face după prima greșeală?'),
    mc('Text: „Norii s-au adunat, iar oamenii și-au grăbit pasul și au scos umbrele.” Ce este probabil să urmeze?','Ploaia',['Ploaia','Răsăritul','O ninsoare deja începută'],'Norii și umbrelele sugerează că oamenii se așteaptă la ploaie.','Ce indicii arată schimbarea vremii?'),
    q('Text: „La final, Ilinca a împărțit toate materialele rămase colegilor care nu aveau.” Numește o trăsătură a Ilincăi și justific-o.','Ilinca este generoasă, pentru că împarte materiale colegilor.','O trăsătură posibilă este generozitatea.|Dovada este că împarte materialele celor care nu au.','Leagă trăsătura de fapta din text.',kind='reading',alternatives=['Este generoasă, deoarece împarte materialele.'],rubric=[{'id':'trait','description':'Trăsătură plauzibilă, de exemplu generoasă sau săritoare','points':1},{'id':'evidence','description':'Explică gestul de împărțire a materialelor','points':1}],difficulty=3)
    ])
add('romanian.reading.main_idea','Ideea principală, planul și rezumatul',['romanian.reading.details'],'III–IV',['3.1','3.3','4.4'],
    'Ideea principală spune pe scurt despre ce este vorba într-un fragment. Detaliile explică sau dezvoltă ideea. Împărțim textul în fragmente logice, formulăm câte o idee principală și alcătuim planul simplu de idei. În rezumat păstrăm numai întâmplările importante, în ordinea lor, cu propriile cuvinte.',
    ['Plan simplu: lista ideilor principale în succesiunea textului.','Titlul trebuie să aibă legătură cu tema centrală.','Rezumatul păstrează esențialul.'],['Copierea tuturor detaliilor în rezumat.','Confundarea unui titlu posibil cu o informație minoră.'],['Întreabă „Despre ce este fragmentul?” și „Ce se întâmplă important?”.','Recitește pentru a elimina repetările.'],[
    mc('Text: „Elevii au strâns hârtie veche, au sortat-o și au dus-o la reciclare.” Alege ideea principală.','Elevii au organizat reciclarea hârtiei.',['Elevii au avut hârtie.','Elevii au organizat reciclarea hârtiei.','Elevii s-au jucat.'],'Colectarea, sortarea și transportul sunt pași ai reciclării.','Alege ideea care le cuprinde pe toate.'),
    mc('Text: „O veveriță aduna nuci. Una căzu între rădăcini. Veverița săpă atent și o găsi.” Alege titlul potrivit.','Nuca regăsită',['Vremea de iarnă','Nuca regăsită','Copacul înalt'],'Întâmplarea centrală este căutarea și găsirea nucii.','Ce problemă rezolvă personajul?'),
    mc('Ce este important să păstrezi într-un rezumat?','Întâmplările principale în ordine',['Toate adjectivele','Toate replicile, cuvânt cu cuvânt','Întâmplările principale în ordine'],'Rezumatul redă esențialul, folosind propriile cuvinte.','Alege informațiile fără de care povestea nu s-ar înțelege.'),
    q('Text: „Un copil a găsit o floare ofilită. A udat-o zilnic. După câteva zile, floarea și-a ridicat frunzele.” Formulează ideea principală într-o propoziție.','Copilul a îngrijit floarea ofilită până când aceasta și-a revenit.','Ideea cuprinde problema inițială, îngrijirea și schimbarea.','Ce a făcut copilul și ce rezultat a obținut?',kind='reading',rubric=[{'id':'main','description':'Exprimă îngrijirea florii și revenirea ei, în propriile cuvinte','points':2}],difficulty=3)
    ])
add('romanian.reading.functional','Textul informativ, afișul, tabelul și harta',['romanian.reading.details'],'III–IV',['3.1','3.4'],
    'Un text informativ transmite cunoștințe despre un subiect. Afișul și invitația oferă informații utile pentru o activitate: ce, când, unde și pentru cine. Un tabel sau o hartă permit găsirea rapidă a datelor. Citește titlul, subtitlurile, legenda și unitățile, apoi caută informația exactă.',
    ['Text informativ: explică sau prezintă fapte.','Text funcțional: ajută cititorul să facă ceva practic.','Afișul are date esențiale și mesaj vizibil.'],['Citirea numai a titlului.','Confundarea orei de început cu ora de încheiere.'],['Transformă întrebarea într-un cuvânt-cheie.','Citește toate etichetele înainte de a răspunde.'],[
    q('Afiș: „Atelier de ceramică, sâmbătă, ora 11, sala 3. Participarea este gratuită.” Unde are loc atelierul?','sala 3','Afișul precizează sala 3.','Caută informația despre loc.',kind='reading',alternatives=['în sala 3','în sala numărul 3']),
    q('Invitație: „Expoziție de desene, 12 aprilie, ora 10, biblioteca școlii.” În ce zi are loc evenimentul?','12 aprilie','Data de pe invitație este 12 aprilie.','Caută ziua și luna.',kind='reading',alternatives=['pe 12 aprilie']),
    mc('Text: „În toamnă, multe păsări migratoare pleacă spre regiuni mai calde pentru a găsi hrană.” Ce tip de text este?','informativ',['informativ','invitație','dialog imaginar'],'Textul explică un fenomen din natură.','Autorul oferă informații sau te invită la un eveniment?'),
    mc('Pe un plan, legenda arată că un triunghi verde înseamnă parc. Ce găsești în locul marcat astfel?','Un parc',['O bibliotecă','Un parc','O gară'],'Legenda precizează semnificația simbolului.','Citește legenda.')
    ])
add('romanian.reading.literary','Textul narativ, descrierea și poezia',['romanian.reading.main_idea','romanian.reading.inference'],'III–IV',['3.2','3.3','3.4'],
    'Textul narativ prezintă întâmplări desfășurate în timp și spațiu. Textul descriptiv surprinde trăsături ale unei persoane, ființe, obiect sau loc, folosind adjective și imagini sugerate de cuvinte. Poezia este organizată adesea în versuri și strofe; rima poate apărea la sfârșitul unor versuri. Un text literar îmbină adesea povestirea, descrierea și dialogul.',
    ['Vers: un rând al poeziei.','Strofă: grup de versuri.','Descriere de tip portret: trăsături fizice și/sau sufletești ale unei persoane.'],['Confundarea numărului de versuri cu numărul de strofe.','Considerarea oricărui text literar ca fiind numai narativ.'],['Observă verbele de acțiune și adjectivele descriptive.','Recitește cu atenție semnele dialogului.'],[
    mc('Text: „Pârâul sclipitor curgea printre pietre rotunde, sub ramuri verzi.” Ce predomină?','Descrierea',['Dialogul','Descrierea','Un anunț'],'Textul creează imaginea pârâului prin însușiri.','Ce culori și forme apar?'),
    mc('Text: „Am pornit spre vârf. Am traversat podul și apoi am ajuns la cabană.” Ce predomină?','Povestirea',['Povestirea','Descrierea unui portret','Invitația'],'Textul prezintă o succesiune de acțiuni.','Caută acțiunile.'),
    q('Câte versuri are poezia: „Peste dealuri, dimineața,\nSoarele trezește ceața.\nUn izvor sclipind apare,\nDuce vestea către zare.”?',4,'Fiecare rând este un vers.|Sunt patru versuri.','Numără rândurile poeziei.'),
    mc('Care pereche de cuvinte rimează în versurile „Pe alee stă o floare / Lângă ea se-arată soare”?','floare – soare',['alee – ea','floare – soare','stă – lângă'],'Floare și soare au finaluri sonore asemănătoare.','Ascultă finalurile versurilor.')
    ])

chapter('romanian','romanian.writing_chapter','Redactare și comunicare')
topic('romanian.writing_chapter','romanian.writing','Redactarea textelor')
composition_rubric = [
    {'id':'topic','description':'Respectarea temei și a tuturor cerințelor de conținut','points':3},
    {'id':'structure','description':'Introducere, cuprins și încheiere, cu idei legate logic','points':3},
    {'id':'language','description':'Vocabular potrivit, enunțuri clare și originalitate','points':2},
    {'id':'correctness','description':'Scriere și punctuație corecte','points':2},
]
add('romanian.writing.narrative','Compunerea: povestire, descriere și dialog',['romanian.reading.literary','romanian.orthography.punctuation'],'III–IV',['4.2','4.4','4.5'],
    'O compunere narativă poate avea introducere (cine, unde, când), cuprins (ce se întâmplă, ce dificultate apare) și încheiere (cum se rezolvă și ce se schimbă). Folosește detalii potrivite, dialog scurt și expresii firești. Un text descriptiv prezintă un loc sau un portret de la impresia generală spre detalii. Înainte de predare, recitește și corectează.',
    ['Alineatul marchează o idee nouă.','Planul de idei ajută organizarea.','Legături utile: la început, între timp, în cele din urmă.'],['O succesiune de acțiuni fără legătură.','Dialog introdus fără să contribuie la poveste.','Uitarea unei cerințe precum titlu sau număr de enunțuri.'],['Scrie planul în 3 idei.','Bifează cerințele și corectează acordurile la final.'],[
    q('Scrie o povestire scurtă în 4–5 enunțuri, despre o călătorie în care ajuți pe cineva.','Într-o dimineață am pornit cu autobuzul spre munte. O fetiță nu își găsea mănușa. Am căutat împreună sub scaune, până am găsit-o. Mi-a mulțumit, iar călătoria a continuat cu zâmbete.','Introducerea stabilește locul și timpul.|Cuprinsul prezintă problema și gestul de ajutor.|Încheierea arată rezultatul.','Cine are nevoie de ajutor și ce faci pentru el?',kind='composition',rubric=composition_rubric),
    q('Scrie 6–8 enunțuri cu titlul „Podul de hârtie”. Include un obstacol, o încercare nouă și o replică de dialog.','Exemplu: La atelier am încercat să fac un pod dintr-o foaie. Podul s-a prăbușit. — Dacă îndoim hârtia? a întrebat colega mea. Am realizat împreună o formă ondulată. Podul a rezistat unei jucării. Ne-am bucurat că ideea a funcționat.','Titlul corespunde întâmplării.|Există obstacol, replică și o soluție nouă.|Povestea are un final coerent.','Ce nu merge la început? Cum schimbi metoda?|Include o replică firească.',kind='composition',rubric=composition_rubric,difficulty=3),
    q('Descrie în 5–7 enunțuri un parc imaginar, folosind cel puțin trei adjective și două detalii legate de simțuri.','Parcul imaginar avea alei înguste și flori galbene. Aerul mirosea a tei. Un izvor rece susura printre pietre. Băncile vechi erau așezate la umbră. Locul părea liniștit și primitor.','Prezintă cadrul general.|Adaugă însușiri și detalii auditive, olfactive sau vizuale.|Menține legătura dintre enunțuri.','Imaginează-ți ce vezi, ce auzi și ce miroase.',kind='composition',rubric=composition_rubric,difficulty=3),
    q('Continuă în 7–9 enunțuri: „În cutia din pod, fetița găsi o cheie ruginită.” Include un dialog și o încheiere surprinzătoare.','Exemplu: Cheia avea un mic semn în formă de frunză. Fetița chemă bunicul. — Știi ce deschide această cheie? îl întrebă. Bunicul privi atent și îi arătă o ușiță din biblioteca veche. Au încercat cheia, iar ușa se deschise ușor. Înăuntru erau scrisori legate cu panglică. Fetița descoperi că ele conțineau povestea copacului din grădină. Seara, au citit scrisorile împreună.','Continuarea păstrează elementele fragmentului.|Dialogul contribuie la acțiune.|Finalul oferă o descoperire coerentă.','Ce poate deschide cheia? Alege o idee neașteptată, dar plauzibilă.',kind='composition',rubric=composition_rubric,difficulty=4)
    ])
add('romanian.writing.functional','Mesaje practice: invitație, afiș și carte poștală',['romanian.reading.functional','romanian.orthography.punctuation'],'III–IV',['4.2','4.3'],
    'Textele funcționale au un scop clar: să inviți, să anunți, să mulțumești sau să soliciți o informație. O invitație trebuie să spună ce eveniment are loc, când și unde. Un mesaj de mulțumire are formulă de adresare și un motiv clar. O carte poștală transmite un mesaj scurt, potrivit destinatarului. Practicăm pe situații imaginare, fără date personale.',
    ['Invitație: destinatar, eveniment, dată/oră, loc, invitație clară.','Afiș: titlu, mesaj, date esențiale.','Formulele de adresare și încheiere depind de relația dintre interlocutori.'],['Lipsa locului sau a orei.','Mesaje prea lungi, în care scopul nu se mai vede.'],['Răspunde la „Cine? Ce? Când? Unde?”.','Recitește mesajul din perspectiva destinatarului.'],[
    q('Scrie o invitație imaginară pentru o expoziție de desene, 20 mai, ora 10, sala de lectură.','Dragi colegi, vă invităm la expoziția noastră de desene, pe 20 mai, la ora 10, în sala de lectură. Vă așteptăm cu drag!','Formula de adresare indică destinatarul.|Sunt prezente evenimentul, data, ora și locul.|Mesajul invită clar.','Ce trebuie să știe un coleg ca să ajungă?',kind='composition',rubric=composition_rubric),
    q('Redactează un afiș imaginar pentru un schimb de cărți: vineri, ora 12, la bibliotecă. Menționează ce să aducă participanții.','Schimb de cărți! Vineri, la ora 12, în bibliotecă. Adu o carte în stare bună și alege alta de citit!','Afișul are titlu clar și informații practice.|Precizează obiectul pe care participanții trebuie să îl aducă.','Include titlu, loc, oră și instrucțiune.',kind='composition',rubric=[{'id':'event','description':'Evenimentul este identificat clar','points':2},{'id':'details','description':'Vineri, ora 12, biblioteca','points':3},{'id':'bring','description':'Indică aducerea unei cărți','points':2},{'id':'clarity','description':'Mesaj concis și corect','points':3}],difficulty=2),
    mc('Ce informație lipsește din invitația „Te invit la teatru sâmbătă, în sala mare”?','Ora',['Evenimentul','Ziua','Ora','Locul'],'Evenimentul, ziua și locul apar.|Ora nu este precizată.','Când, mai exact, începe?'),
    q('Scrie un mesaj imaginar de mulțumire pentru colegii care te-au ajutat să termini un afiș.','Dragi colegi, vă mulțumesc pentru ajutorul oferit la afiș. Împreună am reușit să îl terminăm la timp.','Se precizează destinatarul și motivul mulțumirii.|Tonul este potrivit.','Cui îi mulțumești și pentru ce?',kind='composition',rubric=[{'id':'recipient','description':'Mesajul se adresează colegilor','points':2},{'id':'thanks','description':'Exprimarea mulțumirii pentru ajutorul la afiș','points':4},{'id':'tone','description':'Mesaj clar, politicos și potrivit situației','points':2},{'id':'correctness','description':'Scriere și punctuație corecte','points':2}],difficulty=2)
    ])
topic('romanian.writing_chapter','romanian.communication','Comunicarea orală și interacțiunea')
add('romanian.communication.dialogue','Ascultare activă, dialog și prezentare',['romanian.reading.details'],'III–IV',['1.1','1.2','1.3','1.4','1.5','2.1','2.2','2.3','2.4','2.5'],
    'Un dialog bun presupune să asculți până la capăt, să răspunzi la subiect, să ceri lămuriri când ceva nu este clar și să respecți rândul la vorbire. La o prezentare, anunți subiectul, oferi idei în ordine și închei cu o concluzie. Pentru o solicitare politicoasă folosim un ton adecvat și formule de respect. Exersează și cu voce tare, împreună cu un adult, pentru ascultare și intonație.',
    ['Interlocutor: persoana cu care comunicăm.','O întrebare de clarificare cere informația care lipsește.','Relatarea orală urmărește o succesiune logică.'],['Întreruperea interlocutorului.','Presupunerea sensului unui mesaj neclar fără a cere lămuriri.'],['Ascultă o lectură făcută de un adult și povestește ideile importante.','Exersează întrebările politicoase.'],[
    mc('Un coleg spune „Ne întâlnim după atelier”, fără a spune unde. Ce întrebare este potrivită?','Unde ne întâlnim după atelier?',['De ce nu vorbești?','Unde ne întâlnim după atelier?','Nu vreau să știu.'],'Întrebarea clarifică informația despre loc.','Ce informație lipsește?'),
    mc('Alege solicitarea potrivită către bibliotecar.','Vă rog, îmi puteți recomanda o carte?',['Dă-mi imediat cartea!','Vă rog, îmi puteți recomanda o carte?','Nu am ce să vorbesc.'],'Mesajul este politicos și clar.','Caută o formulare care respectă interlocutorul.'),
    mc('Când nu înțelegi o explicație, ce faci?','Cer o lămurire despre partea neînțeleasă.',['Schimb subiectul.','Spun că am înțeles, chiar dacă nu este așa.','Cer o lămurire despre partea neînțeleasă.'],'O întrebare precisă te ajută să înțelegi.','Alege acțiunea care îți oferă informația lipsă.'),
    q('Ordonează pașii unei prezentări de carte.',['Anunț titlul și autorul','Prezint pe scurt despre ce este cartea','Spun de ce aș recomanda-o'],'Introducerea prezintă cartea.|Urmează descrierea conținutului.|Finalul oferă recomandarea.','Ce trebuie să afle mai întâi ascultătorul?',kind='ordering',options=['Spun de ce aș recomanda-o','Prezint pe scurt despre ce este cartea','Anunț titlul și autorul'])
    ])

# Historical formats are researched; every exercise below is an original simulation item.
SOURCES = {
    'curriculum_math': {'title': 'Programa școlară Matematică, clasele III–IV, OMEN 5003/2014, anexa 2', 'url': 'https://www.ecat.ro/wp-content/uploads/2021/05/21-Matematica_clasele-a-III-a-a-IV-a.pdf', 'year': 2014, 'note': 'Copie a documentului ministerial; conținuturi și sugestii metodologice.'},
    'curriculum_romanian': {'title': 'Programa școlară Limba și literatura română, clasele III–IV, OMEN 5003/2014, anexa 2', 'url': 'https://www.ecat.ro/wp-content/uploads/2021/05/01-Limba-si-literatura-romana_clasele-a-III-a-a-IV-a.pdf','year':2014,'note':'Copie a documentului ministerial; comunicare orală/scrisă și elemente de construcție a comunicării.'},
    'curriculum_order': {'title':'Ordinul 5003/2014, copie ISJ Timiș','url':'https://www.isj.tm.edu.ro/public/data_files/specializari/fisier-8065.pdf','year':2014},
    'national_2026': {'title':'Ministerul Educației — EN II, IV, VI, calendar și metodologie 2026','url':'https://www.edu.ro/EN_II_IV_VI','year':2026},
    'national_2026_points': {'title':'EN IV 2026 Matematică și Științe ale naturii, Caietul cadrului didactic (copie)','url':'https://tribunainvatamantului.ro/wp-content/uploads/2026/05/EN_IV_2026_Matematica_si_Stiinte_ale_naturii_Caiet_cadru_didactic.pdf','year':2026},
    'zinca_2024': {'title':'Colegiul Național „Zinca Golescu” — Metodologia selecției clasei a V-a 2024','url':'https://zinca-golescu.ro/wp-content/uploads/2024/06/Metodologia-in-vederea-constituirii-clasei-a-V-.pdf','year':2024},
    'zinca_2022': {'title':'Colegiul Național „Zinca Golescu” — barem, varianta 1, 11 iunie 2022','url':'https://zinca-golescu.ro/wp-content/uploads/2022/06/barem_-admitere_cls-V_11_iunie_2022.pdf','year':2022},
    'bratianu_2023': {'title':'Colegiul Național „Ion C. Brătianu” — subiect și barem ISJ Argeș, 17 iunie 2023','url':'https://colegiulbratianu.ro/wp-content/uploads/2023/06/Admitere_V.pdf','year':2023},
    'bratianu_2024': {'title':'Colegiul Național „Ion C. Brătianu” — calendar selecție 2024','url':'https://colegiulbratianu.ro/wp-content/uploads/2024/04/Calendarul-selectiei.pdf','year':2024},
    'vianu_2026': {'title':'Colegiul Național de Informatică „Tudor Vianu” — Regulament Micii Campioni 2026','url':'https://portal.lbi.ro/wp-content/uploads/2026/04/Regulament-MICII-CAMPIONI-2026.pdf','year':2026},
    'vianu_2025_program': {'title':'Programa concursului Micii Campioni 2025','url':'https://portal.lbi.ro/wp-content/uploads/2025/04/Programa-Micii-Campioni-2025.pdf','year':2025},
    'vianu_2021_day1': {'title':'Micii Campioni 2021 — proba I, subiecte și barem','url':'https://portal.lbi.ro/wp-content/uploads/2021/07/Subiecte-si-barem-z1.pdf','year':2021},
    'vianu_2021_day2': {'title':'Micii Campioni 2021 — proba II, subiecte și barem','url':'https://portal.lbi.ro/wp-content/uploads/2021/07/Subiecte-si-barem-z2.pdf','year':2021},
    'cnva_2026': {'title':'Colegiul Național „Vasile Alecsandri” Galați — admitere în clasa a V-a, 2026','url':'https://cnva.eu/2026/06/12/clasa-a-v-a-2026-2027/','year':2026},
    'cnva_math_2026': {'title':'Colegiul Național „Vasile Alecsandri” — test de competențe matematică, sesiunea iunie 2026','url':'https://cnva.eu/wp-content/uploads/2026/06/Matematica-admitere-clasa-5-an-2026.pdf','year':2026},
    'cnva_rules_2025': {'title':'Colegiul Național „Vasile Alecsandri” — ROI 2025–2026, anexa 2','url':'https://cnva.eu/wp-content/uploads/2025/09/ROI-CNVA-2025-2026_final_1.pdf','year':2025},
    'caleidoscop_2025': {'title':'Școala Gimnazială „Nicolae Iorga” Pitești — invitație și regulament Caleidoscop Matematic 2025','url':'https://scoala5.ro/wp-content/uploads/2025/12/Invitatie-CM8.pdf','year':2025},
    'caleidoscop_barem_2025': {'title':'Caleidoscop Matematic — clasa a IV-a, variantă 1, 13 decembrie 2025','url':'https://concursuri-matematica-arges.weebly.com/uploads/1/3/7/2/13724970/cm_4_2025.pdf','year':2025},
    'dor_2023': {'title':'Concursul județean „Dor de Eminescu”, ediția 7, regulament 2022–2023','url':'https://scoalaliviurebreanumioveni.weebly.com/uploads/1/3/7/2/13724970/regulamentul_de_organizare_al_concursului_%C5%9Ecolar_de_performan%C5%A2%C4%82_dor_de_eminescu.pdf','year':2023},
    'ollr_arges_2019': {'title':'ISJ Argeș — olimpiada județeană de limba și literatura română, clasa IV, 6 aprilie 2019','url':'https://isjarges.ro/olimpiada-de-limba-si-literatura-romana-etapa-judeteana-06-04-2019/','year':2019},
    'onm_rules_2026': {'title':'Regulamentul specific ONM 2026, copie ISJ Vaslui','url':'https://isj.vs.edu.ro/download/Regulament_Olimpiada_Nationala_Matematica_2026ONM.pdf','year':2026},
    'math_local': {'title':'Școala Matei Basarab Pitești — olimpiada de matematică, etapa pe școală, clasa IV','url':'https://www.scoalamateibasarab.ro/online/images/pdf/SUBIECTE-PENTRU-OLIMPIADA-DE-MATEMATICA-clasa-a-4-a.pdf','note':'Sursa publică nu precizează anul; nu este etapa județeană.'},
    'arges_2027': {'title':'ISJ Argeș — Calendar proiecte de educație extrașcolară județene 2026–2027','url':'https://isjarges.ro/wp-content/uploads/2026/11/AG_CPEEJ_-2026-2027.pdf','year':2026},
}
for key, value in SOURCES.items():
    value.update(id=key, checked='2026-12-24')

tests = []

def item(id_, competency, item_, source_key, points=None, *, partial=False, practice=False):
    record = {k:v for k,v in item_.items() if v is not None}
    subject = competency.split('.')[0]
    record.update(id=id_, subject=subject, competency=competency, topic=competency.rsplit('.',1)[0],
                  prerequisites=competencies[competency]['prerequisites'], source='Exercițiu original; format consultat: '+SOURCES[source_key]['title'],
                  source_id=source_key, provenance='original_simulation', validation_status='verified',
                  explanation=item_.get('explanation') or item_['solution'][-1], partial_credit=partial, test_only=not practice)
    if points is not None:
        record['points'] = points
    exercises.append(record)
    return id_

def rubric_for(steps, points):
    assert len(steps) == len(points)
    return [{'id':f'pas{i}','description':step,'points':point} for i,(step,point) in enumerate(zip(steps,points),1)]

def open_item(id_, competency, question, answer, steps, points_per_step, source_key, hint, difficulty=4):
    return item(id_,competency,q(question,answer,'|'.join(steps),hint,kind='reasoning',difficulty=difficulty,rubric=rubric_for(steps,points_per_step)),source_key,sum(points_per_step),partial=True)

def test(id_, title, subject, kind, minutes, ids, source_key, scoring, base=0, **extra):
    weights = {x['id']:x.get('points',1) for x in exercises if x['id'] in ids}
    tests.append({'id':id_,'title':title,'subject':subject,'type':kind,'duration_minutes':minutes,'question_ids':ids,
                  'source':SOURCES[source_key]['title'],'source_url':SOURCES[source_key]['url'],'source_id':source_key,
                  'scoring':scoring,'scoring_method':'points','points':weights,'base_points':base,'max_points':sum(weights.values())+base,
                  'official':False,'original_simulation':True,**extra})

# Independent arithmetic problems with actual point allocations from historical examinations.
z = []
z.append(open_item('exam.zinca.math.1','math.numbers.place_value','Găsește toate numerele de trei cifre care au suma cifrelor 8, cifra sutelor 5 și cifra zecilor cu cel puțin 1 mai mare decât cifra unităților. Justifică lista.','521 și 530',['Cele două cifre rămase au suma 3.','Perechile (0,3), (1,2), (2,1), (3,0) sunt toate posibilitățile.','Cifra zecilor trebuie să o depășească pe cea a unităților.','Rezultă 521 și 530.'],[3,5,4,3],'zinca_2022','Scrie toate perechile cu suma 3.'))
z.append(open_item('exam.zinca.math.2','math.operations.order','Calculează [(528 − 24 × 16) : 6 + 8] : 4 × 3. Scrie obținerea rezultatului.','24',['24 × 16 = 384.','528 − 384 = 144.','144 : 6 = 24.','24 + 8 = 32.','32 : 4 = 8.','8 × 3 = 24.'],[2,2,2,2,2,2],'zinca_2022','Calculează produsul din paranteză.'))
z.append(open_item('exam.zinca.math.3','math.geometry.area','O podea dreptunghiulară de 120 cm pe 80 cm este acoperită cu dale pătrate de 20 cm pe o latură. Câte dale sunt? Dacă scoatem trei, ce suprafață acoperă dalele rămase, în cm²?','24 dale; 8400 cm²',['120 : 20 = 6 dale pe lungime.','80 : 20 = 4 dale pe lățime.','6 × 4 = 24 dale.','20 × 20 = 400 cm² o dală.','24 − 3 = 21 dale rămase.','21 × 400 = 8 400 cm².'],[1,1,1,1,2,2],'zinca_2022','Numără dalele pe rânduri și coloane.'))
z.append(open_item('exam.zinca.math.4','math.problems.reverse','Un copil împarte o treime din jetoane, câștigă încă 18, dă jumătate din noul total și apoi primește 9. Acum are 39 de jetoane. Câte avea la început?','63',['39 − 9 = 30 jetoane după ce a dat jumătate.','30 × 2 = 60 jetoane înainte de a da jumătate.','60 − 18 = 42 jetoane după ce a dat o treime.','42 : 2 = 21 jetoane reprezintă o treime.','21 × 3 = 63 jetoane inițial.'],[2,2,2,2,2],'zinca_2022','Reia schimburile de la ultima la prima.'))
# 45 points Romanian: content 40 + presentation 5 (adult considers the entire written paper).
zs='Într-o dimineață senină, un copil a zărit lângă iaz un pui de rață speriat. Vântul legăna trestiile mlădioase. Copilul a căutat cu atenție rațele care pluteau aproape și a făcut un semn paznicului. El a privit din depărtare, până când puiul și-a regăsit familia.'

def romanian_exam(prefix, source_key, passage, weights, bratianu=False):
    ids=[]
    def add_open(n, competency, statement, answer, rules, hint, points, kind='reasoning'):
        ids.append(item(f'{prefix}.{n}',competency,q(statement,answer,'|'.join(r['description'] for r in rules),hint,kind=kind,rubric=rules,difficulty=4),source_key,points,partial=True))
    add_open(1,'romanian.vocabulary.synonyms',passage+'\n\nScrie câte un sinonim potrivit contextului pentru „senină”, „zărit”, „mlădioase”, „aproape”.','limpede; văzut; flexibile; în apropiere',rubric_for(['Sinonim potrivit pentru senină: limpede, clară.','Sinonim potrivit pentru zărit: văzut, observat.','Sinonim potrivit pentru mlădioase: flexibile, suple.','Sinonim potrivit pentru aproape: în apropiere, în vecinătate.'],[1,1,1,1]),'Citește fiecare cuvânt în context.',weights[0])
    add_open(2,'romanian.vocabulary.polysemy','Scrie câte un enunț în care cuvintele „pui”, „lac”, „care” să aibă alte sensuri decât în „pui de rață”, „lac cu apă”, „care pluteau”.','Pui cartea pe masă. Am dat cu lac masa. Pe deal trec două care.',rubric_for(['Enunț corect cu pui = formă a verbului a pune.','Enunț cu lac = substanță pentru protejarea unui obiect.','Enunț cu care = plural al substantivului car.'],[2,2,2]),'Gândește-te la sensuri care numesc alte lucruri sau acțiuni.',weights[1])
    statements=['Un substantiv comun, feminin plural: trestiile, rațele.','Un adjectiv feminin plural: mlădioase.','Un verb la trecut: a zărit, legăna, a căutat, a făcut, a privit.','Un pronume personal: el.']
    if not bratianu:
        statements.append('Subiectul celei de-a doua propoziții: vântul.')
    add_open(3,'romanian.grammar.noun',passage+'\n\nExtrage un substantiv comun feminin plural, un adjectiv feminin plural, un verb la trecut și un pronume personal.'+(' Precizează și subiectul celei de-a doua propoziții.' if not bratianu else ''),'trestiile, mlădioase, a zărit, el'+(' , Vântul' if not bratianu else ''),rubric_for(statements,[1]*len(statements)),'Caută fiecare parte de vorbire și verifică forma.',weights[2])
    add_open(4,'romanian.vocabulary.word_family','Scrie patru cuvinte înrudite cu „floare”, altele decât formele de plural.','florar; florărie; înflorit; a înflori',rubric_for(['Un cuvânt înrudit corect.']*4,[1]*4),'Caută baza flor- și legătura de sens.',weights[3])
    if bratianu:
        add_open(5,'romanian.syntax.subject_predicate','Alcătuiește o propoziție interogativă în care „păsările” este subiect.','Păsările cântă?',rubric_for(['Propoziție coerentă în care păsările este subiect.','Propoziție interogativă, punctuată corect.'],[2,2]),'Întreabă despre o acțiune a păsărilor.',weights[4])
    else:
        add_open(5,'romanian.vocabulary.polysemy','Alcătuiește două propoziții cu sensuri diferite ale verbului „a ține”. Precizează sensul în fiecare.','Țin cartea în mână (susțin). Țin minte povestea (îmi amintesc).',rubric_for(['Primul enunț folosește un sens potrivit.','Primul sens este explicat corect.','Al doilea enunț folosește alt sens.','Al doilea sens este explicat corect.'],[1,1,1,1]),'Folosește cuvântul în două contexte diferite.',weights[4])
    if bratianu:
        bad='maria sa întors acasâ și a adus cîntece pentru colegi ei care nau ascultat încă povestea'
        correct='Maria s-a întors acasă și a adus cântece pentru colegii ei care n-au ascultat încă povestea.'
        corrections=['Inițiala Maria','s-a','acasă','cântece','colegii','n-au','Punct final','Păstrarea restului enunțului fără erori noi']
    else:
        bad='copilul sa dus înpreună cu prietenul său lîngă grădină șia ascultat păsările ciripind'
        correct='Copilul s-a dus împreună cu prietenul său lângă grădină și a ascultat păsările ciripind.'
        corrections=['Inițiala Copilul','s-a','împreună','lângă','și a','Punct final','Păstrarea restului enunțului fără erori noi']
    add_open(6,'romanian.orthography.spelling','Rescrie corect enunțul: '+bad,correct,rubric_for(corrections,[1]*len(corrections)),'Caută cratime, litere și semnul final.',weights[5])
    writing_rules=[{'id':'story','description':'Continuare coerentă care include povestirea și dialogul' if not bratianu else 'Continuare coerentă folosind corect expresiile cerute','points':6},{'id':'length','description':'Cel puțin 15 rânduri în redactarea de mână (verificare adult)','points':2},{'id':'quality','description':'Logica înlănțuirii ideilor' if not bratianu else 'Originalitate','points':2},{'id':'global_spelling','description':'Ortografie și punctuație în întreaga parte de limba română (verificare adult)','points':3},{'id':'global_layout','description':'Așezare în pagină și scris îngrijit pe întreaga lucrare (verificare pe hârtie de adult)','points':2}]
    add_open(7,'romanian.writing.narrative',passage+'\n\nContinuă povestea cu minimum 15 rânduri pe hârtie. '+('Folosește corect expresiile „a fi ochi și urechi”, „a-i trece prin minte”, „a bate pasul pe loc”.' if bratianu else 'Include povestirea și dialogul.')+' Scrie și aici textul pentru feedback. Ultimele 5 puncte se referă la prezentarea întregii lucrări și se verifică împreună cu adultul.','Continuare liberă după cerințe, cu legătură cu textul.',writing_rules,'Construiește un plan și include cerințele.',weights[6]+5,kind='composition')
    return ids
z += romanian_exam('exam.zinca.romanian','zinca_2022',zs,[4,6,5,4,4,7,10])
test('zinca-golescu','Colegiul Național „Zinca Golescu” — simulare mixtă originală','mixed','admission',120,z,'zinca_2024','45 p matematică + 45 p română (inclusiv redactarea) + 10 p din oficiu. Barem de format 2022, durată conform metodologiei 2024; punctele parțiale se verifică individual.',10,school='Zinca Golescu, Pitești',year=2024,scoring_source=SOURCES['zinca_2022']['url'],base_points_by_subject={'math':5,'romanian':5})

b=[]
b.append(open_item('exam.bratianu.math.1','math.operations.unknown','Află numărul ascuns: 9 + [84 : (a + 9)] × 3 = 30. Redactează și verifică.','3',['30 − 9 = 21.','21 : 3 = 7.','84 : 7 = 12.','12 − 9 = 3.','9 + [84 : (3 + 9)] × 3 = 30.'],[2]*5,'bratianu_2023','Desfă operațiile de la dreapta egalității.'))
b.append(open_item('exam.bratianu.math.2','math.problems.bar_model','Trei numere au suma 136. Al doilea este de două ori primul, iar al treilea este cu 16 mai mare decât primul. Determină toate numerele.','30, 60, 46',['Reprezintă prin 1, 2 și 1 părți, cu 16 în plus la ultima bară.','136 − 16 = 120.','4 părți egale, 120 : 4 = 30.','Al doilea: 30 × 2 = 60.','Al treilea: 30 + 16 = 46.'],[2,1,2,1,2],'bratianu_2023','Înlătură diferența de 16.'))
b.append(open_item('exam.bratianu.math.3','math.patterns.sequences','Numerele impare începând de la 1 sunt așezate în rânduri: 1; 3, 5; 7, 9, 11; 13, 15, 17, 19. Scrie rândul 5, câte numere sunt în primele 10 rânduri și suma numerelor de pe rândul 10.','21,23,25,27,29; 55; 1000',['Rândul 5: 21, 23, 25, 27, 29.','Primele 10 rânduri: 1+2+...+10 = 55 numere.','Primele 9 rânduri conțin 45 de numere; al 46-lea impar este 91, al 55-lea este 109.','Perechile de la capete au suma 200; sunt 5 perechi.','Suma este 1 000.'],[1,2,1,1,2],'bratianu_2023','Numără termenii înainte de rândul 10.'))
b.append(open_item('exam.bratianu.math.4','math.problems.reverse','În prima zi o drumeață parcurge un sfert din traseu și încă 6 km. A doua zi parcurge jumătate din ce rămâne și încă 3 km. În ziua a treia parcurge o treime din noul rest. În ultima zi parcurge cei 26 km rămași. Care a fost distanța totală și în ce zi a mers cel mai mult?','120 km; ziua a doua',['26 km reprezintă două treimi din restul de după a doua zi.','26 : 2 = 13 km; 13 × 3 = 39 km după ziua a doua.','39 + 3 = 42 km, jumătatea restului după prima zi.','42 × 2 = 84 km după prima zi.','84 + 6 = 90 km, trei sferturi din total.','90 : 3 = 30; 30 × 4 = 120 km total.','Ziua I: 30 + 6 = 36 km.','Ziua II: 84 : 2 + 3 = 45 km; ziua III: 13 km; ziua IV: 26 km.','Cea mai mare distanță: a doua zi, 45 km.'],[3,2,2,2,2,3,2,2,2],'bratianu_2023','Pornește de la cei 26 km rămași.',difficulty=5))
b += romanian_exam('exam.bratianu.romanian','bratianu_2023',zs,[4,6,4,4,4,8,10],bratianu=True)
test('ion-c-bratianu','Colegiul Național „Ion C. Brătianu” — simulare mixtă originală','mixed','admission',90,b,'bratianu_2023','Format 17 iunie 2023: 45 p matematică, 45 p română, 10 p din oficiu. Durata istorică 90 min; calendarul 2024 prevedea o probă de 120 min dacă era necesară.',10,school='Ion C. Brătianu, Pitești',year=2023)

v1=[]
v1.append(open_item('exam.vianu.i.1','math.numbers.place_value','Găsește numărul de patru cifre care începe cu 3 și care devine cu 198 mai mare dacă permutăm între ele cifrele sutelor și unităților. Cifra zecilor este 4, iar suma cifrelor este 17. Justifică unicitatea.','3446',['Schimbarea cifrelor sutelor și unităților cu diferența 198 înseamnă 198 : 99 = 2, deci cifra unităților inițiale este cu 2 mai mare decât a sutelor.','Cifra sutelor și cifra unităților însumează 17 − 3 − 4 = 10.','Cifra sutelor: (10 − 2) : 2 = 4, cifra unităților: 6.','Numărul 3446 devine 3644, iar 3644 − 3446 = 198.'],[5,3,4,3],'vianu_2021_day1','Reprezintă prin 100 și 1 valorile cifrelor schimbate.',difficulty=5))
v1.append(open_item('exam.vianu.i.2','math.patterns.combinatorics','Din cifrele 1, 2, 3 și 4 formezi numere de trei cifre distincte. Câte dintre aceste numere sunt pare? Arată cum știi că le-ai numărat pe toate.','12',['Ultima cifră este ori 2, ori 4.','După alegerea ultimei cifre mai sunt trei opțiuni pentru sute.','Pentru zeci rămân două opțiuni.','2 × 3 × 2 = 12 numere, fără repetări.'],[4,4,4,3],'vianu_2021_day1','Alege întâi cifra unităților.',difficulty=4))
v1.append(open_item('exam.vianu.i.3','math.problems.false_assumption','O colecție de 24 de timbre conține timbre de 2 lei și de 5 lei. Valoarea totală este 90 lei. Câte timbre sunt de fiecare tip?','10 de 2 lei și 14 de 5 lei',['Dacă toate ar fi de 2 lei, valoarea ar fi 24 × 2 = 48 lei.','90 − 48 = 42 lei suplimentari.','5 − 2 = 3 lei în plus pentru fiecare timbru de 5 lei.','42 : 3 = 14 timbre de 5 lei.','24 − 14 = 10 timbre de 2 lei; verificare: 14 × 5 + 10 × 2 = 90.'],[3]*5,'vianu_2021_day1','Calculează valoarea ipotetică a timbrelor mici.',difficulty=4))
v1.append(open_item('exam.vianu.i.4','math.patterns.sequences','Pe un traseu sunt borne cu numerele 5, 12, 19, ... până la 285, din 7 în 7. Află numărul bornelor și suma tuturor numerelor lor, fără adunare termen cu termen.','41; 5945',['285 − 5 = 280.','280 : 7 = 40 salturi, deci 41 borne.','Fiecare pereche de la capete are suma 290.','Sunt 20 perechi, iar termenul din mijloc este 145.','20 × 290 + 145 = 5 945.'],[3,3,3,3,3],'vianu_2021_day1','Grupează primul și ultimul termen.',difficulty=5))
v1.append(open_item('exam.vianu.i.5','math.patterns.combinatorics','Într-o cutie sunt cuburi din 4 culori, câte cel puțin 5 de fiecare. Câte cuburi trebuie extrase fără a privi pentru a garanta că cel puțin 4 au aceeași culoare? Justifică de ce un număr mai mic nu garantează.','13',['Putem extrage 3 cuburi din fiecare culoare fără să avem încă 4 de aceeași culoare.','4 × 3 = 12 cuburi pot respecta această situație.','La al treisprezecelea cub, una dintre cele 4 culori va apărea de cel puțin 4 ori.','12 nu garantează, 13 garantează.'],[4,3,5,3],'vianu_2021_day1','Construiește cazul cel mai nefavorabil.',difficulty=5))
test('tudor-vianu-day1','Colegiul Național de Informatică „Tudor Vianu” — proba I, simulare originală','math','admission',120,v1,'vianu_2021_day1','Modelul verificat 2021: 5 probleme × 15 p = 75 p, punctaj parțial pentru raționament. Regulamentul 2026 păstrează numărul de itemi și durata.',school='Tudor Vianu, București',year=2021,admission_day=1)

# 18 original competition multiple-choice tasks; 15 for Vianu, all 18 for Caleidoscop-style simulation.
competition_questions=[
 ('math.patterns.sequences', 'Numerele pare de la 12 la 86, inclusiv, sunt scrise în ordine. Câte sunt?',38,[36,37,38,39],'86 − 12 = 74.|74 : 2 = 37 salturi.|37 + 1 = 38 numere.','Numără ambii termeni de la capete.'),
 ('math.problems.bar_model','Două numere însumează 164, iar unul este cu 36 mai mare. Care este numărul mai mare?',100,[64,82,100,128],'164 − 36 = 128.|128 : 2 = 64.|64 + 36 = 100.','Înlătură diferența.'),
 ('math.operations.order','Care este rezultatul lui [96 − 6 × (5 + 7)] : 3?',8,[8,24,16,6],'5 + 7 = 12.|6 × 12 = 72.|96 − 72 = 24.|24 : 3 = 8.','Rezolvă parantezele în interior.'),
 ('math.fractions.fraction_of_quantity','Din 360 de mărgele, 2/5 sunt verzi. Din rest, un sfert sunt albe. Câte sunt albe?',54,[36,54,64,90],'360 : 5 × 2 = 144.|360 − 144 = 216.|216 : 4 = 54.','Sfertul se referă la rest.'),
 ('math.problems.reverse','Un număr dublat, apoi micșorat cu 12, este 38. Care este numărul?',25,[13,19,25,32],'38 + 12 = 50.|50 : 2 = 25.','Fă operațiile inverse.'),
 ('math.patterns.combinatorics','Din cifrele 2, 3, 5, 6 formăm numere de două cifre distincte. Câte sunt impare?',6,[4,6,8,12],'Ultima cifră poate fi 3 sau 5.|Pentru prima cifră rămân 3 opțiuni.|2 × 3 = 6.','Alege unitățile întâi.'),
 ('math.geometry.perimeter','Un dreptunghi are 80 m perimetru și lungimea de trei ori lățimea. Ce lățime are?',10,[8,10,20,30],'80 : 2 = 40 (lungime plus lățime).|40 : 4 = 10 m.','Semiperimetrul are 4 părți egale.'),
 ('math.problems.comparison','3 cutii mari și 2 mici conțin 49 de creioane. 3 mari și 4 mici conțin 65. Câte creioane are o cutie mică?',8,[6,8,13,16],'65 − 49 = 16.|16 : 2 = 8.','Compară situațiile.'),
 ('math.problems.false_assumption','Într-o parcare sunt 14 biciclete și triciclete, total 33 de roți. Câte sunt triciclete?',5,[4,5,9,11],'14 × 2 = 28.|33 − 28 = 5 roți suplimentare.|Fiecare tricicletă aduce una, deci 5.','Presupune că sunt doar biciclete.'),
 ('math.numbers.place_value','Care este cel mai mic număr de patru cifre distincte cu suma cifrelor 8?',1025,[1025,1034,1205,2015],'Cifra miilor minimă este 1.|Cifra sutelor minimă este 0.|Pentru zeci, minimul rămas este 2.|Unitățile trebuie să fie 5.','Minimizează fiecare cifră de la stânga.'),
 ('math.patterns.sequences','Suma a cinci numere naturale consecutive este 240. Care este cel mai mare?',50,[46,48,50,52],'Numărul din mijloc este 240 : 5 = 48.|Cel mai mare este 48 + 2 = 50.','Gândește-te la echilibrul în jurul mijlocului.'),
 ('math.operations.divide','Ce rest obținem împărțind 4 567 la 23?',13,[7,13,15,19],'23 × 198 = 4 554.|4 567 − 4 554 = 13.','Găsește cel mai mare multiplu.'),
 ('math.measurement.time_money','Două ceasuri dau un semnal la fiecare 6, respectiv 8 minute. Ambele au dat semnal la ora 10:00. După câte minute se aude primul nou semnal simultan?',24,[14,18,24,48],'Multiplii lui 6: 6,12,18,24; ai lui 8: 8,16,24.|Primul comun este 24.','Scrie momentele la care sună fiecare.'),
 ('math.geometry.area','Pe o rețea, o figură de 12 × 8 pătrățele are decupate două dreptunghiuri de 3 × 4. Câte pătrățele rămân?',72,[60,64,72,84],'12 × 8 = 96.|2 × 3 × 4 = 24.|96 − 24 = 72.','Scade suprafața celor două decupaje.'),
 ('math.patterns.combinatorics','Dintr-o cutie cu panglici de 6 culori, câte alegem fără să vedem pentru a garanta două de aceeași culoare?',7,[5,6,7,12],'Cele dintâi 6 ar putea fi diferite.|A șaptea repetă una dintre culori.','Construiește cazul cel mai nefavorabil.'),
 ('math.measurement.conversions','Un vas gradat conține 1 litru și 250 ml. Turnăm 375 ml și apoi încă 125 ml. Câți ml rămân?',750,[500,625,750,850],'1 l și 250 ml = 1 250 ml.|375 + 125 = 500 ml.|1 250 − 500 = 750 ml.','Transformă întâi în ml.'),
 ('math.data.interpret','Un observator a numărat 17 fluturi luni și de două ori mai mulți marți. Miercuri vede cu 9 mai puțini decât marți. Câți a numărat în total?',76,[59,68,76,85],'17 × 2 = 34.|34 − 9 = 25.|17 + 34 + 25 = 76.','Află cele trei valori.'),
 ('math.problems.direct','Un laborator are 4 tăvi cu 18 semințe și 3 tăvi cu 16 semințe. Din total încolțesc trei sferturi. Câte semințe încolțesc?',90,[70,80,90,120],'4 × 18 = 72.|3 × 16 = 48.|72 + 48 = 120.|120 : 4 × 3 = 90.','Află totalul semințelor.')
]
competition_ids=[]
for i,(cid,statement,answer,options,solution,hint) in enumerate(competition_questions,1):
    competition_ids.append(item(f'exam.competition.{i:02}',cid,mc(statement,str(answer),[str(n) for n in options],solution,hint,difficulty=4),'caleidoscop_barem_2025',5))
# Vianu uses five options, historical and county formats use their own verified number of items.
v2=[]
for i,(cid,statement,answer,options,solution,hint) in enumerate(competition_questions[:15],1):
    distractor=next(n for n in range(1,1000) if n not in options)
    v2.append(item(f'exam.vianu.ii.{i:02}',cid,mc(statement,str(answer),[str(n) for n in options+[distractor]],solution,hint,difficulty=4),'vianu_2021_day2',5))
test('tudor-vianu-day2','Colegiul Național de Informatică „Tudor Vianu” — proba II, simulare originală','math','admission',120,v2,'vianu_2021_day2','Formatul verificat 2021: 15 itemi grilă, 5 p fiecare, un singur răspuns corect. Total 75 p. Punctajul concursului este suma celor două probe, fără note.',school='Tudor Vianu, București',year=2021,admission_day=2)
test('caleidoscop-arges','Caleidoscop Matematic Argeș — antrenament județean original','math','olympiad',90,competition_ids,'caleidoscop_2025','18 itemi grilă × 5 p + 10 p din oficiu. Itemii pornesc de la competențe matematice; câțiva folosesc contexte din natură, fără a evalua separat științele.',10,year=2025)

# National assessment practice uses original descriptors and local points (no historical official score claimed).
# The national 2026 scoring uses both codes and points; no official code table is applied to invented items.
lookup={x['id']:x for x in exercises}

def selected_items(competency_ids, source_key, prefix, weights):
    ids=[]
    for i,(cid,weight) in enumerate(zip(competency_ids,weights),1):
        template=next(x for x in exercises if x['competency']==cid and not x.get('test_only') and x['difficulty']>=2)
        copy=dict(template, id=f'{prefix}.{i:02}', points=weight, source='Exercițiu original; '+SOURCES[source_key]['title'],source_id=source_key,test_only=True,provenance='original_simulation')
        if copy.get('rubric'):
            total=sum(x['points'] for x in copy['rubric'])
            if total != weight:
                # Preserve unaltered local assessment rubric when the format is a separate practice item.
                copy['rubric']=[{'id':'response','description':'Răspuns care îndeplinește integral cerința; verificare pe baza explicației și a criteriilor lecției','points':weight}]
        exercises.append(copy)
        ids.append(copy['id'])
    return ids

national_math=selected_items(['math.numbers.place_value','math.numbers.rounding','math.operations.add_subtract','math.operations.multiply','math.operations.divide','math.fractions.fraction_of_quantity','math.problems.direct','math.geometry.perimeter','math.geometry.area','math.measurement.conversions','math.measurement.time_money','math.data.interpret'],'national_2026','exam.en.math',[8,8,8,8,8,8,10,8,8,8,8,10])
test('en-iv-math','Evaluarea Națională clasa a IV-a — simulare matematică originală','math','national',60,national_math,'national_2026','Punctaj local de antrenament, maximum 100 p. EN IV 2026 folosește descriptori, coduri și punctaje specifice fiecărui item oficial; acestea nu sunt transferate arbitrar la itemii originali.',year=2026)

national_ro=selected_items(['romanian.reading.details','romanian.reading.inference','romanian.reading.main_idea','romanian.reading.functional','romanian.reading.literary','romanian.vocabulary.synonyms','romanian.vocabulary.polysemy','romanian.grammar.noun','romanian.syntax.subject_predicate','romanian.orthography.hyphen','romanian.orthography.punctuation','romanian.writing.narrative'],'national_2026','exam.en.ro',[8,8,8,8,8,8,8,8,8,8,8,12])
test('en-iv-romanian','Evaluarea Națională clasa a IV-a — simulare limba română originală','romanian','national',60,national_ro,'national_2026','Punctaj local de antrenament, maximum 100 p; evaluarea oficială aplică descriptorii și punctajele propriilor subiecte. Cerințele cu răspuns liber necesită apreciere după barem.',year=2026)

county_ro=selected_items(['romanian.reading.details','romanian.reading.inference','romanian.reading.main_idea','romanian.vocabulary.synonyms','romanian.vocabulary.polysemy','romanian.vocabulary.word_family','romanian.grammar.noun','romanian.grammar.adjective','romanian.grammar.verb','romanian.syntax.subject_predicate','romanian.orthography.spelling','romanian.writing.narrative'],'dor_2023','exam.county.ro',[5,8,8,6,6,6,6,6,6,6,7,20])
test('dor-de-eminescu-arges','Dor de Eminescu Argeș — antrenament județean original','romanian','olympiad',120,county_ro,'dor_2023','Regulamentul precizează scala de la 10 la 100 p și 120 min pentru clasa IV; repartizarea itemilor și punctelor este proprie simulării. Se acordă 10 p de bază în această simulare.',10,year=2023)

cnva=selected_items(['math.operations.order','math.operations.unknown','math.numbers.place_value','math.problems.reverse','math.fractions.fraction_of_quantity','math.patterns.sequences','math.patterns.sequences','math.patterns.combinatorics','math.data.interpret','math.numbers.compare','math.operations.divide'],'cnva_math_2026','exam.cnva.math',[10,10,10,10,10,10,5,5,5,10,5])
test('vasile-alecsandri-math','Colegiul Național „Vasile Alecsandri” Galați — antrenament la matematică','math','admission',60,cnva,'cnva_math_2026','Componentă originală de matematică, cu 90 p la itemi, conform totalului tipărit în subiectul 2026; timp local 60 min. Proba oficială a fost comună cu româna, 120 min. Nu se calculează media oficială de admitere.',school='Vasile Alecsandri, Galați',year=2026)

# Long original reading passage, with a coherent arc and evidence-based questions.
long_passage = '''Ceasul din grădină

În dimineața de sâmbătă, când frunzele teilor încă păstrau picăturile unei ploi scurte, Ana ieși în curtea bunicului cu un caiet sub braț. În săptămâna aceea, la școală, clasa pregătise o expoziție despre felul în care oamenii pot observa și măsura timpul. Unii copii aduseseră desene cu ceasuri, alții construiseră clepsidre din sticle, iar Ana se gândea să prezinte ceva ce putea realiza singură, cu materiale găsite în gospodărie. Bunicul îi povestise cândva despre ceasurile solare, pe care oamenii le foloseau cu mult înainte ca în fiecare casă să existe un ceas. Ana voia să afle dacă putea face unul chiar în grădină.

La marginea aleii se afla un loc neted, luminat de soare. Ana luă un băț drept, îl înfipse în pământ și așeză lângă el o foaie mare de carton, sprijinită pe câteva pietricele. Umbra bățului se întindea spre marginea cartonului. Fata lipi acolo o bucățică de hârtie și scrise ora pe care o văzuse la ceasul din casă. Apoi se așeză pe bancă și începu să deseneze modelul proiectului. Își imagina cercuri frumos colorate, litere îngrijite și chiar o săgeată roșie. Când se uită din nou la umbră, observă că aceasta se îndepărtase puțin de semnul făcut.

— Bunicule, de ce se mișcă umbra? întrebă ea, arătând cartonul.

— Privește unde vezi soarele acum și unde l-ai văzut când ai ieșit prima dată, răspunse bunicul. Poți observa schimbarea fără să te uiți direct la soare. Marchează umbra la mai multe ore, apoi compară semnele.

Ana ascultă sfatul. La fiecare oră întreagă, revenea lângă băț, desena un mic semn și nota ora. Uneori umbra era lungă, alteori mai scurtă, iar direcția ei se schimba. Fata își aminti că nu trebuie să privească soarele direct. Își așeză caietul într-un loc ferit și scrise numai ceea ce observase cu adevărat. Nu voia să completeze din imaginație măsurătorile pe care nu le făcuse.

Pe la prânz, vântul ridică o margine a cartonului. Ana alergă după o piatră mai grea, dar, până se întoarse, cartonul se deplasase câțiva centimetri. Fata încercă să-l așeze la loc. Semnele făcute dimineața păreau însă ciudate: umbra nu mai trecea prin locul în care se aștepta să o vadă.

— Trebuie să strâng totul și să încep altădată, spuse ea, dezamăgită. Expoziția este luni și nu cred că mai termin.

Bunicul îi arătă două urme subțiri rămase în pământ, acolo unde fuseseră pietricelele.

— Ce ne spun aceste urme?

— Unde a stat cartonul! răspunse Ana. Dacă îl așez lângă ele, pot reface poziția de dimineață.

Fata potrivi cu grijă cartonul și verifică umbra. De data aceasta, semnul nou era la locul potrivit. În caiet, notă și incidentul cu vântul. Se gândi că un ceas solar trebuie să rămână nemișcat, altfel marcajele nu mai au aceeași legătură cu umbra. Își dădu seama că greșeala o ajutase să înțeleagă mai bine cum funcționa dispozitivul. În loc să ascundă întâmplarea, hotărî să o prezinte colegilor.

După-amiază, veni și Mihai, un vecin care lucra la o clepsidră. Avea nevoie de o bucată de carton pentru suportul celor două sticle. Ana îl invită să vadă ce construise ea. Mihai se miră că umbra bățului putea indica momente diferite ale zilei. A vrut să unească toate semnele cu o linie dreaptă, însă Ana îi explică de ce le lăsa exact acolo unde le observase. Cei doi au schimbat idei despre proiectele lor. Ana i-a oferit o bucată de carton dintr-o cutie veche, iar Mihai i-a adus câteva pietre plate, potrivite pentru a fixa foaia.

Duminică, cerul se acoperi de nori. Ana ieși la ora nouă, dar umbra bățului era foarte slabă. După câteva minute, dispăru aproape cu totul. Fata își scoase ceasul de mână și constată că acesta funcționa în continuare, în timp ce dispozitivul din grădină nu îi mai oferea un semn clar. În caiet, adăugă o observație: ceasul solar are nevoie de lumină solară suficientă și nu poate indica timpul în orice condiții. Apoi realiză un mic desen în care compara cele două situații, cu soare și cu nori. Îi plăcea că proiectul avea acum și o explicație despre limitele măsurătorilor.

Luni dimineața, Ana își aduse la școală modelul, caietul și desenele. Pe masă erau deja câteva clepsidre și un ceas de carton cu ace mobile. Când îi veni rândul, fata povesti cum începuse experimentul, cum suflase vântul și cum își refăcuse marcajele. Le arătă colegilor semnele făcute în diferite momente, fără să pretindă că ele pot fi folosite în orice grădină sau în orice anotimp. A explicat că vremurile și locurile diferite trebuie luate în considerare atunci când construim un asemenea ceas.

La sfârșit, o colegă întrebă dacă ar fi putut să lase cartonul într-un loc ferit de vânt încă de la început. Ana zâmbi și spuse că data viitoare l-ar fixa mai bine. Învățătoarea îi aminti că un experiment bun poate include atât reușite, cât și întrebări noi. Fata își privi caietul, plin de mici săgeți, semne și propoziții adăugate pe parcurs. Nu arăta exact ca desenul colorat pe care îl imaginase la început, dar fiecare pagină păstra o urmă a încercărilor ei. În drum spre bancă, Ana se gândi că învățase mai mult observând atent grădina și discutând cu ceilalți decât ar fi învățat dacă ar fi copiat pur și simplu un model de ceas. Era mulțumită că nu renunțase atunci când cartonul fusese mișcat.'''
assert len(long_passage.split()) >= 800, len(long_passage.split())
competencies['romanian.reading.literary']['lessons'][0]['reading_passage'] = long_passage
competencies['romanian.reading.literary']['lessons'][0]['visuals'].append({'type':'text','caption':'Lectură extinsă, text original', 'text':long_passage})

long_tasks=[
 ('romanian.reading.details',q('Ce pregătise clasa pentru expoziție?','o expoziție despre măsurarea timpului','Prima parte a textului precizează tema expoziției.|Clasa urma să arate felul în care oamenii observă și măsoară timpul.','Recitește primul alineat.',kind='reading',alternatives=['o expoziție despre felul în care oamenii pot observa și măsura timpul','expoziție despre măsurarea timpului']),8),
 ('romanian.reading.details',mc('De ce a devenit cartonul nepotrivit pentru măsurători la prânz?','Vântul l-a deplasat.',['Vântul l-a deplasat.','Mihai a șters toate semnele.','Bățul s-a rupt.','Ana nu a mai putut citi ora.'],'Textul descrie deplasarea cartonului de către vânt.','Caută întâmplarea de la prânz.'),8),
 ('romanian.reading.inference',mc('Ce trăsătură a Anei este cel mai bine susținută de încercarea de a reface poziția cartonului?','Perseverența',['Perseverența','Nepăsarea','Invidia','Lipsa curiozității'],'Ana rezolvă o dificultate și continuă lucrul.','Ce face după ce întâmpină o problemă?',difficulty=3),8),
 ('romanian.reading.main_idea',mc('Alege ideea principală a întregului text.','Ana descoperă prin încercări cum funcționează un ceas solar.',['Ana descoperă prin încercări cum funcționează un ceas solar.','Bunicul colecționează pietre.','Mihai organizează o expoziție în grădină.','O frunză cade pe carton.'],'Povestea urmărește experimentul, dificultățile și concluzia Anei.','Ce activitate leagă toate întâmplările?',difficulty=3),8),
 ('romanian.vocabulary.synonyms',short('În contextul „dezamăgită”, scrie un cuvânt cu sens asemănător.','descurajată','Ana se întristează fiindcă proiectul pare greu de terminat.|Descurajată exprima o stare asemănătoare.','Ce a simțit când a crezut că nu va termina?',alternatives=['supărată','mâhnită','tristă']),8),
 ('romanian.reading.inference',q('Explică de ce Ana a notat în caiet și întâmplarea neplăcută cu vântul.','Incidentul a ajutat-o să înțeleagă că ceasul trebuie fixat și a vrut să consemneze observațiile reale.','Ana înțelege că dispozitivul trebuie fixat.|Ea vrea să păstreze și observația despre greșeală.','Ce a învățat din acea greșeală?',kind='reading',rubric=rubric_for(['Identifică învățătura despre poziția dispozitivului.','Leagă notarea incidentului de sinceritatea observației ori învățarea din greșeli.'],[4,4]),difficulty=4),8),
 ('romanian.reading.details',q('Ordonează cele patru întâmplări importante.',['Ana plantează bățul.','Vântul deplasează cartonul.','Mihai aduce pietre plate.','Ana prezintă proiectul la școală.'],'Bățul apare dimineața.|Vântul acționează la prânz.|Mihai vine după-amiază.|Prezentarea are loc luni.','Caută reperele temporale.',kind='ordering',options=['Mihai aduce pietre plate.','Ana prezintă proiectul la școală.','Ana plantează bățul.','Vântul deplasează cartonul.']),8),
 ('romanian.reading.inference',q('Ce limită a ceasului solar a observat Ana duminică și de ce?','În zilele cu nori, lumina nu produce o umbră suficient de clară pentru a indica timpul.','Norii reduc lumina solară.|Umbra devine slabă sau dispare, deci semnul nu mai poate fi citit.','Compară umbra de duminică cu cea de sâmbătă.',kind='reading',rubric=rubric_for(['Identifică limita legată de cerul noros.','Explică lipsa umbrei clare.'],[4,4]),difficulty=3),8),
 ('romanian.grammar.verb',q('Din fragmentul „Ana ascultă sfatul. La fiecare oră întreagă, revenea lângă băț”, scrie verbul la timpul trecut imperfect.','revenea','Forma revenea descrie o acțiune repetată în trecut.','Caută verbul care exprimă o acțiune repetată în trecut.',kind='grammar'),8),
 ('romanian.syntax.subject_predicate',q('În „Cerul se acoperi de nori”, identifică subiectul.','Cerul','Ce s-a acoperit de nori? Cerul.','Întreabă despre cine sau ce se spune ceva.',kind='grammar'),8),
 ('romanian.orthography.hyphen',mc('Alege forma corectă pentru propoziția despre proiect.','Ana s-a bucurat de rezultate.',['Ana sa bucurat de rezultate.','Ana s-a bucurat de rezultate.','Ana sa-bucurat de rezultate.'],'S-a bucurat este o construcție verbală.|Cratima este obligatorie.','Apare o acțiune la trecut.'),8),
 ('romanian.writing.narrative',q('În 6–8 enunțuri, povestește despre o încercare imaginară în care o greșeală te ajută să descoperi ceva nou. Include un moment de dificultate și o concluzie.','Text propriu, cu o situație, dificultate, remediere și concluzie.','Povestirea are introducere, cuprins și încheiere.|Greșeala este legată de o învățătură clară.|Textul respectă cerințele de redactare.','Ce ai vrea să construiești sau să descoperi? Ce eroare ar putea apărea?',kind='composition',rubric=[{'id':'theme','description':'Situație imaginară și greșeală pertinentă','points':4},{'id':'development','description':'Dificultate, încercare nouă și concluzie coerentă','points':4},{'id':'length','description':'6–8 enunțuri','points':2},{'id':'language','description':'Corectitudine și exprimare clară','points':2}],difficulty=4),12),
]
# Replace the short generic language simulation with a linked, original extended passage.
old_ro = set(national_ro)
exercises[:] = [x for x in exercises if x['id'] not in old_ro]
new_ro=[]
for i,(cid,record,weight) in enumerate(long_tasks,1):
    qid=item(f'exam.en.ro.{i:02}',cid,record,'national_2026',weight,partial=bool(record['rubric']))
    exercises[-1]['passage']=long_passage
    new_ro.append(qid)
for record in tests:
    if record['id']=='en-iv-romanian':
        record['question_ids']=new_ro
        record['points']={qid:weight for qid,(_,_,weight) in zip(new_ro,long_tasks)}

# Reserve independent questions for the formal tests. The practice bank stays available
# for remediation and the content IDs remain stable across rebuilds.
def replace_item(id_, new, *, partial=False, passage=None):
    record = next(exercise for exercise in exercises if exercise['id'] == id_)
    for key in ('question', 'answer', 'solution', 'hints', 'answer_type', 'options', 'accepted_alternatives', 'difficulty', 'misconceptions', 'visual', 'rubric', 'explanation', 'passage'):
        record.pop(key, None)
    record.update({key: value for key, value in new.items() if value is not None})
    record['explanation'] = new.get('explanation') or record['solution'][-1]
    record['partial_credit'] = partial
    if passage:
        record['passage'] = passage


def replace_series(prefix, records):
    for index, record in enumerate(records, 1):
        replace_item(f'{prefix}.{index:02}', record, partial=bool(record.get('rubric')))


replace_series('exam.en.math', [
    q('Ce valoare are cifra 6 din numărul 463 218?',60000,'6 este cifra zecilor de mii.|6 × 10 000 = 60 000.','Numără ordinele de la dreapta.'),
    q('Rotunjește 47 650 la ordinul miilor.',48000,'47 650 este mai aproape de 48 000 decât de 47 000.|Cifra sutelor este 6, deci rotunjim în sus.','Privește cifra sutelor.'),
    q('Calculează 7 486 + 2 357.',9843,'Adună pe ordine, cu trecere peste ordin.|7 486 + 2 357 = 9 843.','Așază cifrele pe coloane.'),
    q('Calculează 146 × 32.',4672,'146 × 30 = 4 380.|146 × 2 = 292.|4 380 + 292 = 4 672.','Descompune 32 în 30 și 2.'),
    q('Calculează 8 568 : 24.',357,'24 × 300 = 7 200.|24 × 50 = 1 200.|24 × 7 = 168.|300 + 50 + 7 = 357.','Verifică prin înmulțire.'),
    q('Cât reprezintă 3/7 din 294?',126,'294 : 7 = 42.|42 × 3 = 126.','Află mai întâi o șeptime.'),
    q('La atelier au sosit 8 pachete a câte 18 foi. Copiii folosesc 39 de foi. Câte rămân?',105,'8 × 18 = 144.|144 − 39 = 105.','Calculează întâi totalul foilor.'),
    q('Care este perimetrul unui pătrat cu latura de 14 cm? Scrie valoarea în cm.',56,'Un pătrat are patru laturi egale.|4 × 14 = 56 cm.','Adună toate cele patru laturi.'),
    q('Un dreptunghi acoperă 11 coloane și 6 rânduri de pătrățele de 1 cm². Care este aria în cm²?',66,'Fiecare rând conține 11 pătrățele.|6 × 11 = 66 cm².','Numără pătrățelele pe rânduri.'),
    q('Transformă 4 litri și 250 ml în mililitri.',4250,'4 l = 4 000 ml.|4 000 + 250 = 4 250 ml.','Un litru are 1 000 ml.'),
    q('Câte minute durează o oră și 45 de minute?',105,'O oră = 60 minute.|60 + 45 = 105 minute.','Transformă întâi ora în minute.'),
    q('Tabelul arată că s-au citit 12 cărți luni, 15 marți și 9 miercuri. Câte cărți s-au citit în total?',36,'12 + 15 + 9 = 36.','Adună cele trei valori.',visual={'type':'table','headers':['Zi','Cărți'],'rows':[['Luni',12],['Marți',15],['Miercuri',9]]}),
])

replace_series('exam.cnva.math', [
    q('Calculează (180 − 7 × 18) : 6 + 9.',18,'7 × 18 = 126.|180 − 126 = 54.|54 : 6 = 9.|9 + 9 = 18.','Începe cu înmulțirea.',difficulty=3),
    q('Află numărul ascuns: 48 + ◻ × 7 = 300.',36,'300 − 48 = 252.|252 : 7 = 36.','Folosește operațiile inverse.',difficulty=3),
    q('Scrie cel mai mare număr de patru cifre folosind o singură dată fiecare dintre cifrele 2, 0, 9 și 7.',9720,'Așază cifrele în ordine descrescătoare: 9, 7, 2, 0.','Cifra miilor trebuie să fie cât mai mare.',difficulty=3),
    q('Am adunat 9 la un număr, am înmulțit suma cu 5 și am scăzut 15. Rezultatul este 135. Află numărul.',21,'135 + 15 = 150.|150 : 5 = 30.|30 − 9 = 21.','Pornește de la rezultat.',difficulty=4),
    q('Din 180 de jetoane se aleg două treimi, apoi trei sferturi din cele rămase. Câte jetoane rămân după ambele alegeri?',15,'180 : 3 × 2 = 120.|180 − 120 = 60.|60 : 4 × 3 = 45.|60 − 45 = 15.','Al doilea pas se referă la rest.',difficulty=4),
    q('Șirul 20, 27, 34, 41, ... crește cu 7. Care este al paisprezecelea termen?',111,'De la termenul 1 la termenul 14 sunt 13 salturi.|13 × 7 = 91.|20 + 91 = 111.','Ai cu un salt mai puțin decât rangul termenului.',difficulty=4),
    q('Suma a șapte numere naturale consecutive este 294. Care este cel mai mic dintre ele?',39,'Numărul din mijloc este 294 : 7 = 42.|Sunt trei numere mai mici.|42 − 3 = 39.','Împarte suma pe părți egale în jurul mijlocului.',difficulty=4),
    q('Câte numere pare de două cifre distincte poți forma din 0, 1, 2 și 4?',7,'Cu 0 la unități, sunt 3 variante.|Cu 2 la unități, sunt 2 variante.|Cu 4 la unități, sunt 2 variante.|3 + 2 + 2 = 7.','Zero nu poate fi cifra zecilor.',difficulty=4),
    q('Într-un grafic, fiecare gradație reprezintă 4 elevi. Bara de înot are 8 gradații, iar cea de șah 5. Cu câți elevi este mai mare prima valoare?',12,'8 − 5 = 3 gradații.|3 × 4 = 12 elevi.','Compară înălțimea barelor.',difficulty=3),
    mc('Alege numărul cel mai mare.','470 090',['407 090','470 009','407 900','470 090'],'470 mii este mai mult decât 407 mii.|Dintre cele două numere cu 470 mii, 90 > 9.','Compară ordinele de la stânga.',difficulty=3),
    q('Ce rest obținem la împărțirea lui 6 578 la 31?',6,'31 × 212 = 6 572.|6 578 − 6 572 = 6.|Restul 6 este mai mic decât 31.','Caută câtul întreg, apoi verifică restul.',difficulty=4),
])

# Separate Vianu's multiple-choice examination from the county competition.
vianu_variants = [
    ('De la 15 la 99 inclusiv, câte numere impare sunt?',43,[41,42,43,44,45],'99 − 15 = 84.|84 : 2 + 1 = 43.','Include ambele capete.'),
    ('Împreună două numere dau 212 și diferența lor este 46. Care este numărul mai mic?',83,[79,83,106,129,166],'212 − 46 = 166.|166 : 2 = 83.','Înlătură diferența.'),
    ('Calculează (168 − 9 × (6 + 8)) : 7.',6,[4,6,8,12,24],'6 + 8 = 14.|9 × 14 = 126.|168 − 126 = 42.|42 : 7 = 6.','Începe cu paranteza interioară.'),
    ('Din 420 de bile, 3/7 sunt albastre. Din rest, o treime sunt roșii. Câte sunt roșii?',80,[60,70,80,100,140],'420 : 7 × 3 = 180.|420 − 180 = 240.|240 : 3 = 80.','Lucrează cu restul.'),
    ('Un număr triplat și apoi mărit cu 17 este 98. Care este numărul?',27,[23,26,27,32,39],'98 − 17 = 81.|81 : 3 = 27.','Fă operațiile inverse.'),
    ('Din 1, 4, 7, 8 formezi numere de două cifre distincte. Câte sunt pare?',6,[4,5,6,8,12],'Cifra unităților poate fi 4 sau 8.|Pentru zeci rămân trei opțiuni.|2 × 3 = 6.','Alege întâi cifra unităților.'),
    ('Un dreptunghi are perimetrul 108 m și lungimea de două ori lățimea. Află lățimea în metri.',18,[12,15,18,27,36],'108 : 2 = 54.|Lungimea și lățimea însumează trei părți egale.|54 : 3 = 18.','Folosește semiperimetrul.'),
    ('Două cutii mari și trei mici conțin 51 de creioane. Două mari și cinci mici conțin 65. Câte creioane sunt într-o cutie mică?',7,[5,6,7,9,14],'65 − 51 = 14.|14 : 2 = 7.','Compară cele două situații.'),
    ('Pe un raft sunt 19 triciclete și biciclete, cu 47 de roți în total. Câte triciclete sunt?',9,[7,8,9,10,12],'19 × 2 = 38.|47 − 38 = 9.|Fiecare tricicletă aduce o roată suplimentară.','Presupune că sunt doar biciclete.'),
    ('Care este cel mai mic număr de patru cifre distincte care au suma 12?',1029,[1029,1038,1047,1209,2019],'Cifra miilor minimă este 1.|Cifra sutelor minimă este 0.|Cifra zecilor minimă rămasă este 2.|Cifra unităților este 9: 1 + 0 + 2 + 9 = 12.','Minimizează cifrele pe rând.'),
    ('Suma a cinci numere naturale consecutive este 315. Care este al doilea număr din șir?',62,[61,62,63,64,65],'315 : 5 = 63.|Al doilea este cu 1 mai mic decât numărul din mijloc.|63 − 1 = 62.','Gândește-te la numărul din mijloc.'),
    ('Ce rest are împărțirea 5 827 : 29?',27,[7,12,21,24,27],'29 × 200 = 5 800.|5 827 − 5 800 = 27.','Verifică dacă restul este mai mic decât împărțitorul.'),
    ('Două semnale se repetă la fiecare 9 minute și respectiv 12 minute. Au sunat împreună acum. După câte minute vor suna din nou împreună?',36,[18,21,27,36,108],'Multiplii lui 9: 9, 18, 27, 36.|Multiplii lui 12: 12, 24, 36.|Primul comun este 36.','Scrie multiplii celor două intervale.'),
    ('Dintr-o figură cu 15 × 9 pătrățele se elimină două dreptunghiuri nealăturate de 4 × 3 pătrățele. Câte pătrățele rămân?',111,[99,108,111,120,123],'15 × 9 = 135.|2 × 4 × 3 = 24.|135 − 24 = 111.','Scade suprafața celor două decupaje.'),
    ('Dintr-un săculeț cu bile de cinci culori, câte bile trebuie extrase pentru a garanta cel puțin trei bile de aceeași culoare?',11,[6,9,10,11,15],'Se pot extrage 2 bile din fiecare culoare, adică 10, fără a avea trei la fel.|A unsprezecea garantează trei.','Construiește cazul cel mai nefavorabil.'),
]
replace_series('exam.vianu.ii', [mc(statement,str(answer),[str(n) for n in options],solution,hint,difficulty=4) for statement,answer,options,solution,hint in vianu_variants])

county_passage = 'Într-o după-amiază liniștită, Mara a găsit lângă poartă o carte cu paginile îndoite. Pe copertă era desenat un copac. Ea a dus cartea la biblioteca din sat. Bibliotecara i-a spus că volumul putea fi reparat. Mara a ajutat-o să netezească paginile, iar mai târziu a citit o poveste unui copil mai mic. Când a plecat acasă, s-a bucurat că salvase cartea și că îi dăduse altcuiva prilejul să descopere o poveste.'
county_variants = [
    q('Unde a găsit Mara cartea?','lângă poartă','Primul enunț spune că volumul era lângă poartă.','Recitește începutul.',kind='reading',alternatives=['lângă poarta casei']),
    q('Ce trăsătură a Marei reiese din faptele ei? Motivează cu un fapt din text.','Grijulie, deoarece ajută la repararea cărții.', 'Mara are grijă de carte și ajută la repararea ei.','Ce face Mara pentru carte?',kind='reading',rubric=rubric_for(['Identifică o trăsătură susținută de text.','Motivează printr-o acțiune a Marei.'],[4,4])),
    mc('Care este ideea principală a textului?','Mara salvează o carte și împărtășește bucuria lecturii.',['Mara salvează o carte și împărtășește bucuria lecturii.','Un copac a crescut la poartă.','Bibliotecara pleacă din sat.','Mara cumpără un caiet.'],'Acțiunile principale sunt găsirea, repararea și citirea cărții.','Caută ideea care unește toate întâmplările.'),
    short('Scrie un sinonim potrivit pentru „liniștită” în primul enunț.','calmă','Liniștită și calmă au sens apropiat în acest context.','Ce însușire are după-amiaza?',alternatives=['pașnică','tihnită']),
    mc('În expresia „o foaie de hârtie”, ce sens are cuvântul foaie?','bucată subțire de hârtie',['frunză de copac','bucată subțire de hârtie','o carte întreagă','o frunză de salată'],'Contextul explică materialul.','Citește expresia întreagă.'),
    mc('Care cuvânt face parte din familia cuvântului „carte”?','cărticică',['cartof','cărticică','cort','cărucior'],'Cărticică păstrează baza de sens a cuvântului carte.','Caută legătura atât de formă, cât și de sens.'),
    q('Extrage substantivul de gen feminin, plural, din grupul „paginile îndoite”.','paginile','Paginile denumește obiectele.','Care cuvânt numește obiectele?',kind='grammar'),
    q('Identifică adjectivul din „o după-amiază liniștită”.','liniștită','Liniștită arată însușirea după-amiezii.','Cum este după-amiaza?',kind='grammar'),
    q('Identifică verbul complet din „Mara a găsit o carte”.','a găsit','Verbul la trecut cuprinde ambele cuvinte.','Ce a făcut Mara?',kind='grammar'),
    q('Identifică subiectul în „În bibliotecă a sosit un copil”.','un copil','Cine a sosit? Un copil.','Locul nu este cel care realizează acțiunea.',kind='grammar',alternatives=['copil']),
    mc('Alege forma scrisă corect.','s-a bucurat',['sa bucurat','s-a bucurat','s-a-bucurat','sa-bucurat'],'Cratima leagă forma scurtă s și auxiliarul a.','Este o acțiune la trecut.'),
    q('Scrie un text narativ cu titlul „Un dar neașteptat”, în 8–10 enunțuri. Include o faptă bună, o replică de dialog și o concluzie.', 'Compunere originală care cuprinde toate cerințele.', 'Textul prezintă o întâmplare legată de titlu.|Fapta bună și dialogul au un rol în acțiune.|Concluzia încheie povestirea.', 'Planifică introducerea, cuprinsul și încheierea.',kind='composition',rubric=rubric_for(['Respectă tema și include fapta bună.','Construiește o povestire coerentă.','Include o replică de dialog și o concluzie.','Respectă întinderea și scrierea corectă.'],[6,6,4,4]),difficulty=4),
]
replace_series('exam.county.ro', county_variants)
for i in range(1,4):
    next(e for e in exercises if e['id']==f'exam.county.ro.{i:02}')['passage']=county_passage

# The national reading tasks use the broad class-IV notion of the past tense.
for record in exercises:
    if record['id']=='exam.en.ro.09':
        record['question']=record['question'].replace('verbul la timpul trecut imperfect','verbul care arată o acțiune repetată în trecut')

# The 2025 county language competition has an independently confirmed scoring format.
SOURCES['caleidoscop_lingvist_2025']={'id':'caleidoscop_lingvist_2025','title':'Caleidoscop Lingvist — clasa a IV-a, variantă 2, subiect și barem, 12 aprilie 2025','url':'https://scoala5.ro/wp-content/uploads/2025/04/CL_4_2025.pdf','year':2025}
lingvist_passage='La sfârșitul iernii, Teo a observat o vrabie care venea zilnic pe pervaz. A construit o mică hrănitoare din lemn și a așezat-o într-un loc ferit. Într-o dimineață, vântul a răsturnat-o. Teo a reparat hrănitoarea împreună cu sora lui și a legat-o de o ramură zdravănă. Când s-a întors primăvara, în grădină au apărut alte păsări. Cei doi copii au înțeles că lucrurile simple, făcute cu răbdare, pot fi de folos.'
lingvist_items=[
 ('romanian.reading.details','Unde venea vrabia zilnic?','pe pervaz',['pe pervaz','pe acoperiș','în pod','la fântână'],'Primul enunț precizează locul.','Recitește începutul.'),
 ('romanian.reading.details','Din ce material a construit Teo hrănitoarea?','lemn',['lemn','hârtie','piatră','sticlă'],'Textul numește lemnul.','Caută cu ce a lucrat Teo.'),
 ('romanian.reading.inference','Ce învățăm din repararea hrănitoarei?','Teo nu renunță când întâmpină o dificultate.',['Teo nu renunță când întâmpină o dificultate.','Teo nu vrea să ajute păsările.','Teo aruncă hrănitoarea.','Teo se temea de sora lui.'],'Teo remediază problema și continuă.','Urmărește ce se întâmplă după vânt.'),
 ('romanian.reading.main_idea','Care titlu se potrivește cel mai bine textului?','O hrănitoare pentru păsări',['O hrănitoare pentru păsări','Călătorie pe mare','Un copac magic','O zi de școală'],'Toate întâmplările sunt legate de hrănitoare.','Caută activitatea principală.'),
 ('romanian.vocabulary.synonyms','Sinonimul potrivit pentru „zdravănă” este:','rezistentă',['rezistentă','fragilă','gălăgioasă','mică'],'O ramură zdravănă este rezistentă.','Gândește-te la o ramură care nu se rupe ușor.'),
 ('romanian.vocabulary.synonyms','Alege antonimul pentru „simplu”.','complicat',['complicat','ușor','clar','obișnuit'],'Complicat exprimă sensul opus.','Caută sensul contrar.'),
 ('romanian.vocabulary.polysemy','În care enunț „ramură” se referă la un domeniu?','Astronomia este o ramură a științei.',['Astronomia este o ramură a științei.','Pasărea se așază pe ramură.','Ramura s-a rupt.','Frunzele ramurii sunt verzi.'],'În primul enunț, ramură înseamnă domeniu.','Compară sensurile în context.'),
 ('romanian.vocabulary.word_family','Care cuvânt este înrudit cu „lemn”?','lemnos',['lemnos','lemur','lumină','lămâie'],'Lemnos este format de la lemn.','Caută baza de formare și legătura de sens.'),
 ('romanian.grammar.noun','Care cuvânt este substantiv comun?','vrabie',['vrabie','mică','veneau','zilnic'],'Vrabie denumește o ființă.','Caută cuvântul care dă un nume.'),
 ('romanian.grammar.adjective','Alege adjectivul potrivit pentru „păsări”.','vesele',['vesele','vesel','veseli','veselă'],'Păsări este feminin plural.','Adjectivul se acordă în gen și număr.'),
 ('romanian.grammar.pronoun','În „Ei au reparat hrănitoarea”, care este pronumele personal?','Ei',['Ei','au','reparat','hrănitoarea'],'Ei înlocuiește numele celor doi copii.','Cine a reparat?'),
 ('romanian.grammar.verb','Ce timp are verbul „a observat”?','trecut',['trecut','prezent','viitor','nu este verb'],'Observarea a avut loc înaintea momentului vorbirii.','Întreabă când s-a petrecut.'),
 ('romanian.syntax.subject_predicate','Identifică subiectul din „În grădină au apărut păsările”.','păsările',['păsările','grădină','au','apărut'],'Ce a apărut? Păsările.','Locul arată unde apar păsările.'),
 ('romanian.syntax.subject_predicate','Identifică predicatul verbal din „Teo a construit o hrănitoare”.','a construit',['a construit','Teo','construit','hrănitoare'],'Forma verbală completă este a construit.','Ce a făcut Teo?'),
 ('romanian.orthography.hyphen','Alege scrierea corectă.','s-a întors',['s-a întors','sa întors','s-a-ntors','sa-ntors'],'În această construcție, s și a se scriu cu cratimă.','Este vorba despre o acțiune.'),
 ('romanian.orthography.spelling','Cum se scrie corect cuvântul?','îngrijire',['îngrijire','ângrijire','îngrijre','ingrijire'],'La începutul cuvântului se folosește î.','Verifică și diacriticele.'),
 ('romanian.orthography.punctuation','Care enunț este corect punctuat?','Ai văzut vrabia?',['Ai văzut vrabia?','Ai văzut vrabia.','Ai, văzut vrabia?','Ai văzut, vrabia.'],'Întrebarea se încheie cu semnul întrebării.','Citește enunțul ca pe o întrebare.'),
 ('romanian.syntax.sentence','Ce fel de enunț este „Ce frumos cântă păsările!”?','exclamativ',['exclamativ','interogativ','enunțiativ neutru','nu este enunț'],'Exprimă admirație și se încheie cu semnul exclamării.','Identifică intenția celui care vorbește.'),
]
lingvist_ids=[]
for i,(cid,statement,answer,options,solution,hint) in enumerate(lingvist_items,1):
    lingvist_ids.append(item(f'exam.lingvist.{i:02}',cid,mc(statement,answer,options,solution,hint,difficulty=3),'caleidoscop_lingvist_2025',5))
    if i<=5:
        exercises[-1]['passage']=lingvist_passage
test('caleidoscop-lingvist-arges','Caleidoscop Lingvist Argeș — antrenament județean original','romanian','olympiad',90,lingvist_ids,'caleidoscop_lingvist_2025','18 itemi grilă × 5 p + 10 p din oficiu, conform baremului public din 12 aprilie 2025. Textul și exercițiile sunt originale.',10,year=2025)

# Use a distinct literary context for the Brătianu simulation, while keeping
# the historical distribution of points and the written presentation criteria.
bratianu_passage = 'Într-o amiază luminoasă, un băiat a descoperit lângă fântână o pisică speriată. Crengile subțiri se mișcau în vânt. El a apropiat încet un bol cu apă, apoi a așteptat răbdător. Pisica s-a liniștit și a băut din bol. Băiatul a zâmbit și a chemat un adult să o ajute.'
replace_item('exam.bratianu.romanian.1',q(bratianu_passage+'\n\nScrie câte un sinonim potrivit contextului pentru „luminoasă”, „descoperit”, „încet”, „răbdător”.','clară; găsit; lent; calm','Alege cuvinte cu sens asemănător, potrivite contextului.|Exemple: clară, găsit, lent, calm.','Recitește enunțul în care apare fiecare cuvânt.',kind='reasoning',rubric=rubric_for(['Sinonim potrivit pentru luminoasă.','Sinonim potrivit pentru descoperit.','Sinonim potrivit pentru încet.','Sinonim potrivit pentru răbdător.'],[1,1,1,1]),difficulty=4),partial=True)
replace_item('exam.bratianu.romanian.2',q('Scrie câte un enunț în care „broască”, „bancă” și „cap” să aibă alte sensuri decât în „broască de lac”, „bancă din parc”, „capul omului”.','Am reparat broasca ușii. Tata a mers la bancă. A prins sfoara de un cap al bățului.','Broască poate denumi mecanismul încuietorii.|Bancă poate denumi o instituție financiară.|Cap poate denumi extremitatea unui obiect.','Alege contexte în care sensul se schimbă.',kind='reasoning',rubric=rubric_for(['Enunț corect cu broască = mecanism de închidere.','Enunț corect cu bancă = instituție financiară.','Enunț corect cu cap = extremitate ori alt sens adecvat.'],[2,2,2]),difficulty=4),partial=True)
replace_item('exam.bratianu.romanian.3',q(bratianu_passage+'\n\nExtrage un substantiv comun feminin plural, un adjectiv feminin plural, un verb la trecut și un pronume personal.','crengile; subțiri; a descoperit; el','Substantivul este crengile.|Adjectivul este subțiri.|Un verb la trecut este a descoperit.|Pronumele este el.','Verifică genul, numărul și partea de vorbire.',kind='reasoning',rubric=rubric_for(['Substantiv feminin plural potrivit.','Adjectiv feminin plural potrivit.','Verb la trecut potrivit.','Pronume personal potrivit.'],[1,1,1,1]),difficulty=4),partial=True)
replace_item('exam.bratianu.romanian.4',q('Scrie patru cuvinte înrudite cu „pădure”, fără a folosi forme de plural.','pădurar; pădurice; a împăduri; a despăduri','Cuvintele au baza pădur- și sunt înrudite ca sens.','Gândește-te la persoana care îngrijește pădurea și la acțiunile legate de pădure.',kind='reasoning',rubric=rubric_for(['Un cuvânt înrudit corect.']*4,[1]*4),difficulty=4),partial=True)
bratianu_writing=next(e for e in exercises if e['id']=='exam.bratianu.romanian.7')
bratianu_writing['question']=bratianu_writing['question'].replace(zs,bratianu_passage)

# Diagrams contain the data from the question, never a calculated unknown.
def geo(kind, **data):
    return {'type': 'geometry_diagram', 'kind': kind, **data}


geometry_visuals = {
    'math.geometry.position.01': geo('rectangle', ratio=[3, 2], highlight='opposite'),
    'math.geometry.position.02': geo('angle', caption='Linia punctată reprezintă marginea foii.'),
    'math.geometry.position.03': geo('coordinate_grid', rows=4, columns=4, start=[1, 1]),
    'math.geometry.figures.01': geo('triangle'),
    'math.geometry.figures.02': geo('rectangle', ratio=[3, 2]),
    'math.geometry.figures.03': geo('collection', shapes=['square', 'circle', 'triangle', 'rhombus']),
    'math.geometry.perimeter.01': geo('rectangle', ratio=[1, 1], top='9 cm'),
    'math.geometry.perimeter.02': geo('rectangle', ratio=[3, 2], top='? m', left='11 m', center='P = 58 m', caption='Schiță orientativă'),
    'math.geometry.perimeter.03': geo('triangle', sides=[7, 9, 12], unit='cm'),
    'math.geometry.area.01': geo('grid', rows=7, columns=7, caption='Un pătrățel are aria de 1 cm².'),
    'math.geometry.area.02': geo('grid', rows=5, columns=8, empty=[[5, 0, 3, 2]], caption='Un pătrățel are aria de 1 cm². Cele albe sunt necolorate.'),
    'math.geometry.area.03': geo('partial_grid', columns=9, caption='În total sunt 36 de pătrățele. Numărul de rânduri trebuie aflat.'),
    'math.geometry.solids.01': geo('collection', shapes=['cone', 'cylinder', 'cube', 'sphere']),
    'math.geometry.solids.02': geo('cube'),
    'math.geometry.solids.03': geo('layers', rows=4, columns=2, layers=3, caption='Fiecare cub are volumul de 1 cm³.'),
    'exam.zinca.math.3': geo('grid', rows=4, columns=6, top='120 cm', left='80 cm', caption='O dală are latura de 20 cm.'),
    'exam.competition.07': geo('rectangle', ratio=[3, 1], top='3 × lățimea', left='? m', center='P = 80 m'),
    'exam.competition.14': geo('grid', rows=8, columns=12, empty=[[0, 0, 3, 4], [9, 4, 3, 4]], caption='Zonele albe reprezintă cele două decupaje.'),
    'exam.vianu.ii.07': geo('rectangle', ratio=[2, 1], top='2 × lățimea', left='? m', center='P = 108 m'),
    'exam.vianu.ii.14': geo('grid', rows=9, columns=15, empty=[[0, 0, 4, 3], [11, 6, 4, 3]], caption='Zonele albe reprezintă dreptunghiurile eliminate.'),
    'exam.en.math.08': geo('rectangle', ratio=[1, 1], top='14 cm'),
    'exam.en.math.09': geo('grid', rows=6, columns=11, caption='Un pătrățel are aria de 1 cm².'),
}
for exercise in exercises:
    if exercise['id'] in geometry_visuals:
        exercise['visual'] = geometry_visuals[exercise['id']]

geometry_examples = {
    'math.geometry.position': geo('rectangle', ratio=[1, 1], highlight='adjacent'),
    'math.geometry.figures': geo('rectangle', ratio=[1, 1]),
    'math.geometry.perimeter': geo('rectangle', ratio=[8, 5], top='8 cm', left='5 cm'),
    'math.geometry.area': geo('grid', rows=4, columns=6, caption='Un pătrățel are aria de 1 cm².'),
    'math.geometry.solids': geo('cube'),
}
for competency, visual in geometry_examples.items():
    competencies[competency]['lessons'][0]['worked_examples'][0]['visual'] = visual

if __name__ == '__main__':
    from extra_content import extend_bank
    extend_bank(competencies, exercises, q)
    from expanded_content import expand_bank
    expand_bank(competencies, exercises, q, tests)
    curriculum={'subjects':subjects,'sources':list(SOURCES.values()),'tests':tests}
    for filename, data in [('curriculum.json',curriculum),('exercises.json',exercises)]:
        (ROOT / filename).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(competencies)} competențe, {len(exercises)} exerciții, {len(tests)} simulări.')
