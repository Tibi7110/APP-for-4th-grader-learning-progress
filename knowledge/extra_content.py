"""Original supplementary practice bank, built deterministically with stable IDs.

Each arithmetic problem derives its answer and worked steps from the same data.
Romanian exercises use original sentences, passages and task-specific criteria.
"""
from collections import Counter
from random import Random


def extend_bank(competencies, exercises, q):
    counts = Counter()

    def add(competency, question, answer, solution, hint, *, difficulty=2, kind='number', options=None, visual=None, rubric=None, alternatives=()):
        counts[competency] += 1
        identifier = f'{competency}.extra.{counts[competency]:03}'
        if options is not None and kind in ('multiple_choice', 'multiple_select'):
            options = list(options)
            Random(identifier).shuffle(options)
        item = q(question, answer, solution, hint, kind=kind, options=options, difficulty=difficulty,
                 visual=visual, rubric=rubric, alternatives=alternatives)
        metadata = competencies[competency]
        subject = competency.split('.')[0]
        item.update(id=identifier, subject=subject, topic=competency.rsplit('.', 1)[0], competency=competency,
                    prerequisites=metadata['prerequisites'], grade=metadata['grade'], validation_status='verified',
                    source='Exercițiu original; extinderea băncii de practică pentru clasa a IV-a',
                    provenance='original_local', explanation=item['solution'][-1],
                    misconceptions=['conceptual_error', 'incomplete_reasoning'])
        exercises.append({key: value for key, value in item.items() if value is not None})

    def choice(competency, question, answer, distractors, explanation, hint, **kwargs):
        add(competency, question, answer, explanation, hint, kind='multiple_choice',
            options=[answer, *distractors], **kwargs)

    def geo(kind, **data):
        return {'type': 'geometry_diagram', 'kind': kind, **data}

    def fmt(number):
        return f'{number:,}'.replace(',', ' ')

    # Numbers and operations: three distinct task types per competency, with
    # increasing difficulty and values chosen within the primary-school range.
    for i, n in enumerate((42816, 57049, 306725, 819032, 640587, 293746)):
        place = (10, 100, 1000, 10000, 100000, 1000)[i]
        digit = n // place % 10
        add('math.numbers.place_value', f'Ce valoare are cifra de la ordinul { {10:"zecilor",100:"sutelor",1000:"miilor",10000:"zecilor de mii",100000:"sutelor de mii"}[place]} în numărul {fmt(n)}?', digit*place,
            f'Cifra de la ordinul cerut este {digit}.|{digit} × {fmt(place)} = {fmt(digit*place)}.', 'Numără ordinele de la dreapta la stânga.', difficulty=1+i//3)
        add('math.numbers.place_value', f'Scrie numărul {fmt(n//1000)} de mii și {n%1000} de unități.', n,
            f'{fmt(n//1000)} × 1 000 + {n%1000} = {fmt(n)}.', 'Înmulțește numărul de mii cu 1 000.', difficulty=2)
        add('math.numbers.place_value', f'Câte sute întregi sunt în {fmt(n)}?', n//100,
            f'{fmt(n)} = {fmt(n//100)} × 100 + {n%100}. Sunt {fmt(n//100)} sute întregi.', 'Împarte la 100 și păstrează câtul.', difficulty=3)
        a, b = n, n//100*100+(n%100+37)%100
        sign = '<' if a < b else '>'
        choice('math.numbers.compare', f'Completează cu semnul corect: {fmt(a)} … {fmt(b)}.', sign,
               [other for other in ('<', '=', '>') if other != sign], f'{fmt(a)} {sign} {fmt(b)}.', 'Compară cifrele de la stânga.', difficulty=2)
        values = [n+200, n-100, n+20, n]
        add('math.numbers.compare', f'Ordonează descrescător: {", ".join(map(fmt, values))}.', [fmt(v) for v in sorted(values, reverse=True)],
            'Începem cu numărul cel mai mare.|'+' > '.join(fmt(v) for v in sorted(values, reverse=True)), 'Compară mai întâi ordinele mai mari.', kind='ordering', options=list(map(fmt,values)), difficulty=3)
        values = [n+3, n+30, n-3, n+300]
        choice('math.numbers.compare', 'Care dintre aceste numere este cel mai mic?', fmt(n-3), [fmt(v) for v in values if v != n-3], f'{fmt(n-3)} este mai mic decât celelalte trei numere.', 'Compară sutele, apoi zecile și unitățile.', difficulty=1)
        for unit, name in [(10,'zeci'),(100,'sute'),(1000,'mii')]:
            result = (n+unit//2)//unit*unit
            add('math.numbers.rounding', f'Rotunjește {fmt(n)} la {name}.', result,
                f'Numărul se află între {fmt(n//unit*unit)} și {fmt((n//unit+1)*unit)}.|Cel mai apropiat multiplu este {fmt(result)}.',
                f'Compară distanțele până la multiplii de {fmt(unit)}.', difficulty=1 if unit==10 else 2)

    def roman(value):
        parts = []
        for amount, symbol in ((1000,'M'),(900,'CM'),(500,'D'),(400,'CD'),(100,'C'),(90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')):
            count, value = divmod(value, amount)
            parts.append(symbol*count)
        return ''.join(parts)

    for n in (14, 29, 48, 76, 94, 163, 249, 584, 926):
        difficulty = 1 if n<30 else 2 if n<100 else 3
        add('math.numbers.roman', f'Scrie numărul {n} cu cifre romane.', roman(n), f'{n} se descompune pe ordine.|Forma romană este {roman(n)}.', 'Scrie separat sutele, zecile și unitățile.', kind='short_text', difficulty=difficulty)
        add('math.numbers.roman', f'Transformă {roman(n+1)} în număr scris cu cifre arabe.', n+1, f'{roman(n+1)} reprezintă {n+1}.', 'Caută întâi perechile în care se scade (IV, IX, XL, XC, CD, CM).', difficulty=difficulty)

    for i, (a,b) in enumerate(((458,267),(3072,859),(18406,7258),(63590,29476),(270481,183629),(84275,16836))):
        add('math.operations.add_subtract', f'Calculează {fmt(a)} + {fmt(b)}.', a+b, f'Aliniem ordinele și adunăm de la unități.|{fmt(a)} + {fmt(b)} = {fmt(a+b)}.', 'Atenție la transportul către ordinul următor.', difficulty=1+i//2)
        add('math.operations.add_subtract', f'Calculează {fmt(a)} − {fmt(b)}.', a-b, f'Aliniem ordinele și scădem de la unități.|{fmt(a)} − {fmt(b)} = {fmt(a-b)}.|Proba: {fmt(a-b)} + {fmt(b)} = {fmt(a)}.', 'Împrumută de la ordinul următor când este necesar.', difficulty=1+i//2)
        c=100+i*135
        add('math.operations.add_subtract', f'Calculează {fmt(a)} + {fmt(b)} − {fmt(c)}.', a+b-c, f'{fmt(a)} + {fmt(b)} = {fmt(a+b)}.|{fmt(a+b)} − {fmt(c)} = {fmt(a+b-c)}.', 'Calculează de la stânga la dreapta.', difficulty=3)

    for i, (a,b) in enumerate(((13,6),(48,7),(126,12),(208,34),(315,26),(407,123))):
        tens, ones = b//10*10, b%10
        solution = (f'{a} × {b} = {a*b}.' if not tens else f'{a} × {tens} = {a*tens}.|{a} × {ones} = {a*ones}.|{a*tens} + {a*ones} = {fmt(a*b)}.')
        add('math.operations.multiply', f'Calculează {a} × {b}.', a*b, solution, 'Descompune factorul în zeci și unități.', difficulty=1+i//2)
        add('math.operations.multiply', f'Calculează 25 × {a} × 4.', a*100, f'25 × 4 = 100.|{a} × 100 = {fmt(a*100)}.', 'Grupează factorii care formează 100.', difficulty=3)
        add('math.operations.multiply', f'În fiecare dintre cele {a} de cutii sunt {b} obiecte. Câte obiecte sunt în total?', a*b, f'{a} × {b} = {fmt(a*b)} obiecte.', 'Înmulțește numărul cutiilor cu numărul de obiecte dintr-o cutie.', difficulty=2+i//3)
        add('math.operations.divide', f'Calculează {fmt(a*b)} : {b}.', a, f'{a} × {b} = {fmt(a*b)}.|Prin urmare {fmt(a*b)} : {b} = {a}.', 'Folosește înmulțirea pentru verificare.', difficulty=1+i//2)
        r=(i+2)%b or 1
        add('math.operations.divide', f'Ce rest obții când împarți {fmt(a*b+r)} la {b}?', r, f'{fmt(a*b+r)} = {a} × {b} + {r}.|Restul este {r}, mai mic decât {b}.', 'Află cel mai mare multiplu al împărțitorului care nu depășește deîmpărțitul.', difficulty=3)
        add('math.operations.divide', f'Dacă repartizăm {fmt(a*b)} de fișe în {b} pachete egale, câte fișe conține fiecare?', a, f'{fmt(a*b)} : {b} = {a} fișe.', 'Împarte totalul la numărul de pachete.', difficulty=2)

    for a,b,c in ((7,4,3),(12,5,4),(16,7,5),(21,8,6),(24,9,7),(32,6,9)):
        add('math.operations.order', f'Calculează {a} + {b} × {c}.', a+b*c, f'{b} × {c} = {b*c}.|{a} + {b*c} = {a+b*c}.', 'Înmulțirea se face înaintea adunării.', difficulty=1)
        add('math.operations.order', f'Calculează ({a} + {b}) × {c} − {b}.', (a+b)*c-b, f'{a} + {b} = {a+b}.|{a+b} × {c} = {(a+b)*c}.|{(a+b)*c} − {b} = {(a+b)*c-b}.', 'Rezolvă mai întâi paranteza.', difficulty=2)
        add('math.operations.order', f'Calculează [{(a+b)*c} − {b} × {c}] : {c}.', a, f'{b} × {c} = {b*c}.|{(a+b)*c} − {b*c} = {a*c}.|{a*c} : {c} = {a}.', 'Respectă ordinea operațiilor în paranteza pătrată.', difficulty=3)
        add('math.operations.unknown', f'Află numărul necunoscut: □ + {a*b} = {a*b+c*10}.', c*10, f'□ = {a*b+c*10} − {a*b} = {c*10}.', 'Scade termenul cunoscut din sumă.', difficulty=1)
        add('math.operations.unknown', f'Află numărul necunoscut: □ × {b} = {a*b}.', a, f'□ = {a*b} : {b} = {a}.', 'Folosește operația inversă înmulțirii.', difficulty=2)
        add('math.operations.unknown', f'Află □: (□ + {c}) × {b} = {(a+c)*b}.', a, f'{(a+c)*b} : {b} = {a+c}.|{a+c} − {c} = {a}.', 'Pornește de la rezultat și desfă operațiile în ordine inversă.', difficulty=3)

    # Fractions: comparisons, diagrams, operations with a common denominator,
    # and applications to quantities where the part is an integer.
    for i, (d,n,m) in enumerate(((5,1,3),(6,2,3),(7,2,4),(8,3,4),(9,2,5),(10,4,5))):
        add('math.fractions.representation', f'Din {d} părți egale ale unei benzi, {n} sunt colorate. Scrie fracția colorată.', f'{n}/{d}', f'{n} părți colorate din {d} părți egale înseamnă {n}/{d}.', 'La numitor scrie numărul total de părți.', kind='fraction', visual={'type':'fraction','numerator':n,'denominator':d}, difficulty=1)
        add('math.fractions.representation', f'O tabletă are {d} bucăți egale. Se mănâncă {m} bucăți. Ce fracție a rămas?', f'{d-m}/{d}', f'{d} − {m} = {d-m} bucăți.|Fracția rămasă este {d-m}/{d}.', 'Află mai întâi câte bucăți nu au fost mâncate.', kind='fraction', difficulty=2)
        choice('math.fractions.representation', f'Care fracție are numitorul {d} și numărătorul {m}?', f'{m}/{d}', [f'{d}/{m}',f'{m+1}/{d}',f'{m}/{d+1}'], f'Numărătorul {m} se scrie deasupra numitorului {d}.', 'Numitorul se scrie jos.', difficulty=1)
        choice('math.fractions.compare', f'Compară {n}/{d} și {m}/{d}. Alege semnul dintre ele.', '<', ['=','>'], f'Numitorii sunt egali, iar {n} < {m}, deci {n}/{d} < {m}/{d}.', 'Compară numărătorii.', difficulty=1)
        choice('math.fractions.compare', 'Care dintre fracții este cea mai mare?', f'1/{d}', [f'1/{d+1}',f'1/{d+2}',f'1/{d+3}'], f'O parte din {d} părți egale este mai mare decât o parte din mai multe părți egale ale aceluiași întreg.', 'La numărător egal, numitorul mai mic dă fracția mai mare.', difficulty=2)
        choice('math.fractions.compare', f'Compară fracțiile {n}/{d} … {2*n}/{2*d}.', '=', ['<','>'], f'Înmulțind numărătorul și numitorul cu 2, valoarea fracției rămâne aceeași.', 'Sunt fracții echivalente?', difficulty=3)
        add('math.fractions.add_subtract', f'Calculează {n}/{d} + {m}/{d}.', f'{n+m}/{d}', f'Adunăm numărătorii: {n} + {m} = {n+m}.|Rezultatul este {n+m}/{d}.', 'Păstrează numitorul comun.', kind='fraction', difficulty=1)
        add('math.fractions.add_subtract', f'Calculează {m}/{d} − {n}/{d}.', f'{m-n}/{d}', f'{m} − {n} = {m-n}.|Rezultatul este {m-n}/{d}.', 'Scade doar numărătorii.', kind='fraction', difficulty=1)
        add('math.fractions.add_subtract', f'Calculează {d}/{d} − {n}/{d} + {m}/{d}.', f'{d-n+m}/{d}', f'{d}/{d} − {n}/{d} = {d-n}/{d}.|{d-n}/{d} + {m}/{d} = {d-n+m}/{d}.', 'Efectuează operațiile de la stânga la dreapta.', kind='fraction', difficulty=3)
        total=d*(18+i*5)
        add('math.fractions.fraction_of_quantity', f'Cât reprezintă {m}/{d} din {total}?', total//d*m, f'{total} : {d} = {total//d}.|{total//d} × {m} = {total//d*m}.', 'Află o parte, apoi înmulțește cu numărătorul.', difficulty=2)
        add('math.fractions.fraction_of_quantity', f'O bibliotecă are {total} de cărți. {n}/{d} dintre ele sunt împrumutate. Câte cărți rămân?', total-total//d*n, f'{total} : {d} × {n} = {total//d*n} cărți împrumutate.|{total} − {total//d*n} = {total-total//d*n}.', 'Calculează partea împrumutată, apoi restul.', difficulty=3)
        add('math.fractions.fraction_of_quantity', f'{n}/{d} dintr-un număr înseamnă {n*(12+i)}. Care este numărul?', d*(12+i), f'{n*(12+i)} : {n} = {12+i} (o parte).|{12+i} × {d} = {d*(12+i)}.', 'Află valoarea unei singure părți.', difficulty=4)

    # Word problems use varied situations and separate reasoning methods.
    stories = [('Biblioteca','cărți'),('Atelierul','fișe'),('Muzeul','bilete'),('Grădinița','jucării'),('Clubul','jetoane'),('Școala','caiete')]
    for i, (place, objects) in enumerate(stories):
        a,b,c=6+i,24+3*i,17+4*i
        add('math.problems.direct', f'{place} primește {a} pachete a câte {b} de {objects}. Distribuie {c} dintre ele. Câte rămân?', a*b-c, f'{a} × {b} = {a*b} obiecte.|{a*b} − {c} = {a*b-c} obiecte.', 'Află mai întâi câte obiecte au fost primite.', difficulty=2)
        add('math.problems.direct', f'Pentru o serbare sunt {a+3} rânduri a câte {b} scaune. Sunt ocupate {a} rânduri și încă {c} scaune. Câte scaune rămân libere?', 3*b-c, f'Rămân 3 rânduri înainte de a scădea scaunele suplimentare: 3 × {b} = {3*b}.|{3*b} − {c} = {3*b-c}.', 'Scade locurile ocupate din total.', difficulty=3)
        price=4+i; budget=(a+2)*price+3
        add('math.problems.direct', f'Ana are {budget} lei. Cumpără {a} caiete a câte {price} lei. Câți lei îi rămân?', budget-a*price, f'{a} × {price} = {a*price} lei.|{budget} − {a*price} = {budget-a*price}.', 'Calculează cât costă toate caietele.', difficulty=2)
        small=15+3*i; delta=8+2*i; large=small+delta
        add('math.problems.bar_model', f'Doi copii au împreună {small+large} de jetoane. Primul are cu {delta} mai multe decât al doilea. Câte are al doilea?', small, f'{small+large} − {delta} = {small*2}.|{small*2} : 2 = {small}.', 'Elimină diferența pentru a obține două părți egale.', difficulty=2)
        ratio=2+i%3
        add('math.problems.bar_model', f'Suma a două numere este {small*(ratio+1)}. Numărul mare este de {ratio} ori numărul mic. Află numărul mare.', small*ratio, f'Avem {ratio+1} părți egale.|{small*(ratio+1)} : {ratio+1} = {small}.|{small} × {ratio} = {small*ratio}.', 'Reprezintă numărul mic printr-un segment.', difficulty=3)
        add('math.problems.bar_model', f'Trei rafturi au {small*6} de cărți. Al doilea are dublul primului, iar al treilea triplul primului. Câte cărți are al doilea raft?', small*2, f'1 + 2 + 3 = 6 părți.|{small*6} : 6 = {small}.|2 × {small} = {small*2}.', 'Desenează trei bare de lungimi 1, 2 și 3 părți.', difficulty=4)
        add('math.problems.comparison', f'{a} bilete identice costă {a*price} lei. Cât costă {a+3} bilete?', (a+3)*price, f'{a*price} : {a} = {price} lei/bilet.|{a+3} × {price} = {(a+3)*price} lei.', 'Află prețul unui bilet.', difficulty=2)
        first=2*(price+3)+3*price; second=2*(price+3)+6*price
        add('math.problems.comparison', f'Două agende și trei pixuri costă {first} lei. Două agende și șase pixuri costă {second} lei. Cât costă un pix?', price, f'{second} − {first} = {3*price} lei pentru 3 pixuri.|{3*price} : 3 = {price} lei.', 'Agendele au același preț în ambele situații.', difficulty=3)
        add('math.problems.comparison', f'3 pungi roșii și 2 albastre conțin {3*(price+2)+2*price} bile. 5 pungi roșii și 2 albastre conțin {5*(price+2)+2*price} bile. Câte bile are o pungă roșie?', price+2, f'Diferența de {2*(price+2)} bile corespunde la 2 pungi roșii.|{2*(price+2)} : 2 = {price+2}.', 'Scade totalurile pentru a elimina pungile albastre.', difficulty=3)
        add('math.problems.reverse', f'Mă gândesc la un număr. Îi adun {c}, apoi îl înmulțesc cu {price}. Obțin {(small+c)*price}. La ce număr m-am gândit?', small, f'{(small+c)*price} : {price} = {small+c}.|{small+c} − {c} = {small}.', 'Desfă mai întâi înmulțirea.', difficulty=2)
        add('math.problems.reverse', f'După ce citește o treime dintr-o carte, un copil mai are {small*2} pagini. Câte pagini are cartea?', small*3, f'{small*2} reprezintă două treimi.|{small*2} : 2 = {small}.|{small} × 3 = {small*3}.', 'Restul este format din două părți egale.', difficulty=3)
        add('math.problems.reverse', f'Dintr-un buget se cheltuiește un sfert, apoi încă {c} lei. Rămân {small*3-c} lei. Care era bugetul inițial?', small*4, f'{small*3-c} + {c} = {small*3} lei (trei sferturi).|{small*3} : 3 = {small}.|{small} × 4 = {small*4}.', 'Adaugă ultima cheltuială, apoi află un sfert.', difficulty=4)
        total=12+2*i; high=3+i
        add('math.problems.false_assumption', f'Într-o curte sunt {total} găini și iepuri, cu {total*2+2*high} de picioare în total. Câți iepuri sunt?', high, f'Dacă toate erau găini, aveam {total*2} picioare.|Diferența: {2*high} picioare.|{2*high} : 2 = {high} iepuri.', 'Imaginează-ți că toate animalele au două picioare.', difficulty=4)
        add('math.problems.false_assumption', f'Într-o cutie sunt {total} monede de 10 și 50 bani, în valoare de {total*10+40*high} bani. Câte monede de 50 bani sunt?', high, f'Total ipotetic: {total} × 10 = {total*10} bani.|Diferența este {40*high} bani.|{40*high} : 40 = {high}.', 'O monedă de 50 bani adaugă 40 bani față de una de 10 bani.', difficulty=4)
        add('math.problems.false_assumption', f'Un magazin vinde {total} pachete cu câte 3 sau 5 creioane. În total sunt {total*3+2*high} de creioane. Câte pachete au 5 creioane?', high, f'Dacă toate aveau câte 3: {total*3}.|Diferența este {2*high}.|Fiecare pachet mare aduce 2 creioane suplimentare, deci {high} pachete.', 'Pornește de la pachetele mai mici.', difficulty=4)
        start=3+i; step=4+i
        add('math.patterns.sequences', f'Completează șirul cu pas constant: {", ".join(str(start+j*step) for j in range(4))}, …', start+4*step, f'Pasul este {step}.|{start+3*step} + {step} = {start+4*step}.', 'Calculează diferența dintre doi termeni consecutivi.', difficulty=1)
        add('math.patterns.sequences', f'Suma a trei numere consecutive este {3*small}. Care este cel mai mic?', small-1, f'Numărul din mijloc este {3*small} : 3 = {small}.|Cel mai mic este {small-1}.', 'Numărul din mijloc este media celor trei.', difficulty=3)
        add('math.patterns.sequences', f'Câte numere sunt în șirul {start}, {start+step}, {start+2*step}, …, {start+(a-1)*step}? Pasul este {step}.', a, f'({start+(a-1)*step} − {start}) : {step} = {a-1} salturi.|Adăugăm primul termen: {a}.', 'Numărul de termeni este cu unu mai mare decât numărul de salturi.', difficulty=3)
        add('math.patterns.combinatorics', f'Ai {3+i} tricouri și {2+i} perechi de pantaloni. Câte ținute diferite, cu un tricou și o pereche de pantaloni, poți forma?', (3+i)*(2+i), f'Fiecare tricou se poate combina cu {2+i} perechi.|{3+i} × {2+i} = {(3+i)*(2+i)}.', 'Construiește un tabel cu alegerile posibile.', difficulty=3)
        add('math.patterns.combinatorics', f'Într-un săculeț sunt multe bile din {4+i} culori. Câte bile trebuie să scoți fără să privești ca să fii sigur că ai cel puțin două de aceeași culoare?', 5+i, f'În cel mai nefavorabil caz scoți {4+i} bile de culori diferite.|Bila următoare repetă o culoare: {5+i}.', 'Imaginează-ți că primele bile au toate culori diferite.', difficulty=4)
        digits=list(range(1,4+i)) if i<4 else list(range(0,5+i))
        count=len(digits)
        first=count-(0 in digits)
        add('math.patterns.combinatorics', f'Câte numere de două cifre distincte poți forma cu cifrele {", ".join(map(str,digits))}? (Prima cifră nu poate fi 0.)', first*(count-1), f'{first} alegeri pentru zeci și {count-1} pentru unități.|{first} × {count-1} = {first*(count-1)}.', 'Alege pe rând cifra zecilor și o cifră diferită la unități.', difficulty=4)

    # Geometry diagrams show the given quantities and leave unknowns unlabelled.
    for i, (length,width) in enumerate(((6,4),(8,3),(9,5),(11,6),(12,7),(14,8))):
        add('math.geometry.perimeter', f'Un teren dreptunghiular are lungimea {length} m și lățimea {width} m. Cât măsoară gardul de jur împrejur, în metri?', 2*(length+width), f'P = 2 × ({length} + {width}) = {2*(length+width)} m.', 'Adună lungimea și lățimea, apoi dublează.', visual=geo('rectangle',ratio=[length,width],top=f'{length} m',left=f'{width} m'), difficulty=2)
        side=length+2
        add('math.geometry.perimeter', f'Un pătrat are perimetrul {4*side} cm. Cât măsoară o latură, în centimetri?', side, f'Pătratul are 4 laturi egale.|{4*side} : 4 = {side} cm.', 'Împarte perimetrul la patru.', visual=geo('rectangle',ratio=[1,1],top='? cm',center=f'P = {4*side} cm'), difficulty=3)
        add('math.geometry.perimeter', f'Perimetrul unui dreptunghi este {2*(length+width)} cm. Lățimea este {width} cm. Află lungimea, în centimetri.', length, f'{2*(length+width)} : 2 = {length+width} cm.|{length+width} − {width} = {length} cm.', 'Semiperimetrul este suma lungimii și a lățimii.', visual=geo('rectangle',ratio=[3,2],top='? cm',left=f'{width} cm',center=f'P = {2*(length+width)} cm',caption='Schiță orientativă'), difficulty=3)
        add('math.geometry.area', f'Un dreptunghi este acoperit de {width} rânduri a câte {length} pătrățele de 1 cm². Care este aria lui, în cm²?', length*width, f'{width} × {length} = {length*width} cm².', 'Numără pătrățelele din toate rândurile.', visual=geo('grid',rows=width,columns=length,caption='Fiecare pătrățel are aria de 1 cm².'), difficulty=1)
        add('math.geometry.area', f'O imagine cu {width} rânduri și {length} coloane de pătrățele are un decupaj de 2 × 2 pătrățele. Câte cm² sunt colorați dacă fiecare pătrățel are 1 cm²?', length*width-4, f'Aria totală: {length} × {width} = {length*width} cm².|Aria decupajului: 2 × 2 = 4 cm².|{length*width} − 4 = {length*width-4} cm².', 'Scade aria decupajului din aria totală.', visual=geo('grid',rows=width,columns=length,empty=[[0,0,2,2]],caption='Zona albă este decupajul.'), difficulty=3)
        add('math.geometry.area', f'Un dreptunghi are {length*width} pătrățele, câte {length} pe fiecare rând. Câte rânduri are?', width, f'{length*width} : {length} = {width} rânduri.', 'Împarte numărul total la numărul de pătrățele dintr-un rând.', visual=geo('partial_grid',columns=length,caption=f'În total sunt {length*width} pătrățele.'), difficulty=2)
        rows,cols,layers=2+i%3,2+(i+1)%3,2+i%2
        add('math.geometry.solids', f'O construcție are {layers} straturi, fiecare cu {rows} rânduri de câte {cols} cuburi. Câte cuburi conține?', layers*rows*cols, f'Un strat conține {rows} × {cols} = {rows*cols} cuburi.|{layers} × {rows*cols} = {layers*rows*cols} cuburi.', 'Calculează câte cuburi are un strat.', visual=geo('layers',rows=rows,columns=cols,layers=layers), difficulty=3)
        add('math.geometry.solids', f'Pentru {i+2} cuburi separate, câte fețe au toate cuburile în total?', 6*(i+2), f'Fiecare cub are 6 fețe.|{i+2} × 6 = {6*(i+2)} fețe.', 'Numără fețele unui cub.', visual=geo('cube'), difficulty=2)
        x,y=i%3,i//3; dx,dy=2,2
        origin=f'{chr(65+x)}{y+1}'
        destination=f'{chr(65+x+dx)}{y+dy+1}'
        add('math.geometry.position', f'Pe rețea pornești din {origin}. Mergi {dx} coloane la dreapta și {dy} rânduri în jos. La ce celulă ajungi?', destination, f'Din coloana {chr(65+x)} ajungi în {chr(65+x+dx)}.|Din rândul {y+1} ajungi în rândul {y+dy+1}.|Celula este {destination}.', 'Coloanele sunt litere, rândurile sunt numere.', kind='short_text', visual=geo('coordinate_grid',rows=5,columns=5,start=[x,y]), difficulty=2)
        x,y=2+i%3,3+i//3; dx,dy=1,2
        origin=f'{chr(65+x)}{y+1}'; destination=f'{chr(65+x-dx)}{y-dy+1}'
        add('math.geometry.position', f'Pornești din {origin}. Mergi o coloană la stânga și două rânduri în sus. Scrie celula finală.', destination, f'Coloana devine {chr(65+x-dx)}, rândul devine {y-dy+1}.|Ajungem la {destination}.', 'La stânga scad literele, în sus scad numerele.', kind='short_text', visual=geo('coordinate_grid',rows=5,columns=5,start=[x,y]), difficulty=2)
    for name, shape, sides, vertices in [('pătrat','square',4,4),('triunghi','triangle',3,3),('romb','rhombus',4,4),('cerc','circle',0,0)]:
        add('math.geometry.figures', f'Câte vârfuri are un {name}?', vertices, f'Figura are {vertices} vârfuri.', 'Privește punctele în care se întâlnesc laturile.', visual=geo('collection',shapes=[shape]), difficulty=1)
        if shape!='circle':
            add('math.geometry.figures', f'Desenezi trei figuri separate, fiecare fiind un {name}. Câte laturi au împreună?', 3*sides, f'O figură are {sides} laturi.|3 × {sides} = {3*sides}.', 'Numără laturile fiecărei figuri.', visual=geo('collection',shapes=[shape]), difficulty=2)
    for question, answer, distractors, explanation in [
        ('Ce figură are patru laturi egale și patru unghiuri drepte?','Pătrat',['Romb fără unghiuri drepte','Triunghi','Cerc'],'Pătratul are toate laturile egale și unghiuri drepte.'),
        ('Ce figură are un contur curbat și niciun vârf?','Cerc',['Pătrat','Triunghi','Romb'],'Cercul are contur curbat.'),
        ('Care dintre figuri are exact trei laturi?','Triunghi',['Romb','Pătrat','Cerc'],'Triunghiul are trei laturi.'),
        ('Care dintre figuri are exact patru axe de simetrie?','Pătrat',['Triunghi oarecare','Cerc','Romb care nu este pătrat'],'Pătratul are două diagonale și două axe prin mijlocul laturilor.')]:
        choice('math.geometry.figures',question,answer,distractors,explanation,'Privește proprietățile figurilor.',visual=geo('collection',shapes=['square','circle','triangle','rhombus']),difficulty=2)
    add('math.geometry.figures','Câte diagonale are un dreptunghi?',2,'Diagonalele unesc perechile de vârfuri opuse. Sunt două.','Imaginează-ți segmentele dintre colțurile opuse.',visual=geo('rectangle',ratio=[3,2]),difficulty=2)
    choice('math.geometry.position','Două laturi alăturate ale unui pătrat formează ce fel de unghi?','Drept',['Ascuțit','Obtuz'],'Laturile alăturate sunt perpendiculare și formează un unghi drept.','Gândește-te la colțul unei foi.',visual=geo('rectangle',ratio=[1,1],highlight='adjacent'),difficulty=1)
    for question, answer, explanation in [('Care corp are toate fețele pătrate egale?','Cub','Cubul are șase fețe pătrate egale.'),('Care corp are o bază circulară și un vârf?','Con','Conul are o bază circulară și un vârf.'),('Care corp seamănă cu o minge?','Sferă','Sfera este rotundă în toate direcțiile.')]:
        choice('math.geometry.solids',question,answer,[s for s in ('Cub','Con','Sferă','Cilindru') if s!=answer],explanation,'Privește forma corpurilor.',visual=geo('collection',shapes=['cube','cone','sphere','cylinder']),difficulty=1)

    # Measures, time, money and reading information from tables.
    for i in range(6):
        a=2+i; b=15+12*i
        for name,unit,factor in [('lungime','cm',100),('masă','g',1000),('capacitate','ml',1000)]:
            main={'lungime':'m','masă':'kg','capacitate':'l'}[name]
            add('math.measurement.conversions', f'Exprimă în {unit}: {a} {main} și {b} {unit}.', a*factor+b, f'1 {main} = {factor} {unit}.|{a} × {factor} + {b} = {a*factor+b} {unit}.', 'Transformă mai întâi unitatea mai mare.', difficulty=1+i//3)
        add('math.measurement.time_money', f'O activitate durează {a} ore și {b%60} minute. Câte minute durează în total?', a*60+b%60, f'{a} × 60 = {a*60} minute.|{a*60} + {b%60} = {a*60+b%60}.', 'O oră are 60 de minute.', difficulty=1)
        cost=100*(8+i)+25+5*i; paid=20+i*5
        add('math.measurement.time_money', f'O carte costă {cost//100} lei și {cost%100} bani. Plătești {paid} lei. Ce rest primești, în bani?', paid*100-cost, f'{paid} lei = {paid*100} bani.|Prețul este {cost} bani.|{paid*100} − {cost} = {paid*100-cost} bani.', 'Transformă ambele sume în bani.', difficulty=2)
        start=(9+i)*60+35; duration=45+10*i; end=start+duration
        add('math.measurement.time_money', f'Trenul pleacă la {start//60:02}:{start%60:02} și călătoria durează {duration} minute. La ce oră ajunge? (Scrie HH:MM.)', f'{end//60:02}:{end%60:02}', f'Adăugăm {duration} minute la {start//60:02}:{start%60:02}.|Ora sosirii este {end//60:02}:{end%60:02}.', 'Când treci de 60 de minute, adaugă o oră.', kind='short_text', difficulty=3)
        values=[24+3*i,18+2*i,32+4*i]; table={'type':'table','headers':['Ziua','Cărți împrumutate'],'rows':[[day,str(value)] for day,value in zip(('Luni','Marți','Miercuri'),values)]}
        add('math.data.interpret', 'Câte cărți au fost împrumutate în total în cele trei zile, conform tabelului?', sum(values), f'{values[0]} + {values[1]} + {values[2]} = {sum(values)} cărți.', 'Adună valorile din cele trei rânduri.', visual=table, difficulty=2)
        add('math.data.interpret', 'Cu câte cărți mai multe s-au împrumutat miercuri decât marți, conform tabelului?', values[2]-values[1], f'{values[2]} − {values[1]} = {values[2]-values[1]} cărți.', 'Citește cele două valori și calculează diferența.', visual=table, difficulty=1)
        table2={'type':'table','headers':['Activitate','Elevi'],'rows':[['Desen',str(11+i)],['Muzică',str(7+i)],['Sport',str(16+i*2)]]}
        add('math.data.interpret', 'Fiecare elev a ales o singură activitate. Câți elevi au ales desenul sau muzica?', 18+2*i, f'{11+i} + {7+i} = {18+2*i} elevi.', 'Adună primele două valori din tabel.', visual=table2, difficulty=2)

    # The language exercises are collected separately so every sentence and
    # distractor can be reviewed and maintained without changing stable IDs.
    from extra_romanian import add_romanian
    add_romanian(add, choice)
