"""Original Romanian language practice items and reading contexts."""


def add_romanian(add, choice):
    def selections(competency, rows):
        for question, answer, wrong, explanation in rows:
            choice(competency, question, answer, wrong, explanation, 'Recitește cerința și verifică fiecare variantă.')

    def fill(competency, rows, *, kind='fill_blank'):
        for question, answer, explanation in rows:
            add(competency,question,answer,explanation,'Citește întregul enunț și verifică forma cuvântului.',kind=kind)

    selections('romanian.communication.dialogue', [
        ('Cum îi ceri politicos unui coleg să îți împrumute rigla?', 'Îmi împrumuți, te rog, rigla?', ['Dă-mi rigla!','Rigla trebuie luată.','Nu-mi pasă de riglă.'], 'O rugăminte politicoasă folosește o formulă adecvată și precizează obiectul.'),
        ('Ce spui când întrerupi din greșeală un vorbitor?', 'Scuză-mă, te rog, continuă.', ['Vorbește mai repede!','Acum vorbesc eu.','Nu mai ascult.'], 'Ceri scuze și îi lași vorbitorului posibilitatea de a continua.'),
        ('Cum ceri o informație la muzeu?', 'Vă rog, unde se află sala de pictură?', ['Unde-i asta?','Vreau să intru imediat!','Sala e undeva.'], 'Întrebarea precizează informația dorită și folosește o formulă de politețe.'),
        ('Cum răspunzi când primești un ajutor?', 'Mulțumesc pentru ajutor!', ['Era și timpul!','Nu trebuia să vorbești.','Pleacă!'], 'Mulțumirea exprimă aprecierea față de persoana care te-a ajutat.'),
        ('Ce faci când un coleg are altă opinie?', 'Îl ascult și îmi explic calm părerea.', ['Îl întrerup mereu.','Ridic vocea.','Îi interzic să răspundă.'], 'Dialogul presupune respect și ascultare.'),
        ('Ce întrebare te ajută să afli de ce este închisă biblioteca?', 'De ce este închisă biblioteca?', ['Unde este biblioteca?','Ce culoare are ușa?','Când ai venit?'], 'Întrebarea începută cu „de ce” cere cauza.'),
        ('Ce formulă este potrivită la începutul unui mesaj către doamna învățătoare?', 'Bună ziua, doamna învățătoare!', ['Salut, tu!','Hei!','Ce faci, măi?'], 'Formula se adaptează relației cu destinatarul.'),
        ('Ce răspuns arată că ai ascultat explicația?', 'Am înțeles primii doi pași. Îmi explicați din nou ultimul?', ['Nu știu despre ce vorbiți.','Îmi place pauza.','Vreau altă carte.'], 'Răspunsul face referire la informația auzită și cere o lămurire precisă.')])

    for sentence, answer, distractors in [
        ('Umbrela roșie stă lângă ușă.','roșie',['umbrela','stă','ușă']),
        ('În grădină au răsărit lalele galbene.','galbene',['grădină','lalele','au răsărit']),
        ('Un vânt rece bate dinspre munte.','rece',['vânt','bate','munte']),
        ('Pe masă se află un caiet subțire.','subțire',['masă','caiet','se află'])]:
        choice('romanian.grammar.adjective',f'Care este adjectivul din enunțul „{sentence}”?',answer,distractors,f'„{answer}” arată o însușire a substantivului determinat.','Caută cuvântul care răspunde la întrebarea „cum este?”.',difficulty=1)
    fill('romanian.grammar.adjective', [
        ('Completează cu forma potrivită a adjectivului „curat”: ferestre … .','curate','Adjectivul se acordă cu „ferestre”, feminin plural.'),
        ('Completează cu forma potrivită a adjectivului „albastru”: cerneală … .','albastră','„Cerneală” este feminin singular.'),
        ('Completează cu forma potrivită a adjectivului „mic”: copii … .','mici','„Copii” este masculin plural.'),
        ('Completează cu forma potrivită a adjectivului „harnic”: fetițe … .','harnice','„Fetițe” este feminin plural.'),
        ('Completează cu forma potrivită a adjectivului „vechi”: poduri … .','vechi','La plural, forma corectă este „poduri vechi”.'),
        ('Completează cu forma potrivită a adjectivului „nou”: pantofi … .','noi','„Pantofi” este masculin plural.')])

    for word, gender, plural in [('copac','masculin','copaci'),('fereastră','feminin','ferestre'),('scaun','neutru','scaune'),('nor','masculin','nori'),('frunză','feminin','frunze'),('tablou','neutru','tablouri')]:
        choice('romanian.grammar.noun',f'Ce gen are substantivul „{word}”?',gender,[g for g in ('masculin','feminin','neutru') if g!=gender],f'„{word}” este de genul {gender}.','Numără: un/doi, o/două sau un/două.',difficulty=1)
        add('romanian.grammar.noun',f'Scrie forma de plural nearticulat pentru substantivul „{word}”.',plural,f'La plural spunem „{plural}”.','Gândește-te la mai multe obiecte de același fel.',kind='grammar',difficulty=2)

    for word, person, number in [('eu','I','singular'),('tu','a II-a','singular'),('ea','a III-a','singular'),('voi','a II-a','plural'),('noi','I','plural'),('ele','a III-a','plural')]:
        answer=f'persoana {person}, {number}'
        wrong=[f'persoana {p}, {n}' for p,n in [('I',number),('a II-a',number),('a III-a',number),(person,'plural' if number=='singular' else 'singular')] if f'persoana {p}, {n}'!=answer]
        choice('romanian.grammar.pronoun',f'Ce persoană și număr are pronumele „{word}”?',answer,wrong,f'Pronumele „{word}” este la {answer}.','Cine vorbește, cui se vorbește sau despre cine se vorbește?',difficulty=2)
    fill('romanian.grammar.pronoun', [('Înlocuiește „Maria” cu pronumele personal potrivit: Maria cântă.','ea','Maria este o persoană despre care se vorbește, feminin singular.'),('Înlocuiește „Vlad și Andrei”: Vlad și Andrei citesc.','ei','Două persoane de gen masculin sunt înlocuite prin „ei”.'),('Înlocuiește „Daria și Ioana”: Daria și Ioana desenează.','ele','Substantivele proprii feminine sunt înlocuite prin „ele”.'),('Completează cu pronumele de persoana I, plural: … mergem la școală.','noi','„Noi” indică vorbitorul și alte persoane.')])

    for sentence, answer, tense in [('Ieri am adunat castane.','am adunat','trecut'),('Mâine vom construi o machetă.','vom construi','viitor'),('Acum copiii cântă.','cântă','prezent'),('Colega mea a desenat un castel.','a desenat','trecut'),('Peste o săptămână veți pleca în excursie.','veți pleca','viitor'),('În fiecare dimineață citesc o pagină.','citesc','prezent')]:
        add('romanian.grammar.verb',f'Identifică verbul complet din „{sentence}”.',answer,f'„{answer}” exprimă acțiunea din propoziție.','Caută ce face persoana; copiază toate cuvintele care formează verbul.',kind='grammar',difficulty=1 if tense=='prezent' else 2)
        choice('romanian.grammar.verb',f'La ce timp este verbul din „{sentence}”?',tense,[t for t in ('trecut','prezent','viitor') if t!=tense],f'Acțiunea este exprimată la {tense}.','Gândește-te când are loc acțiunea.',difficulty=2)

    for sentence, correct, other, explanation in [
        ('Mara … dus la antrenament.','s-a','sa','„S-a dus” este o formă verbală.'),('Ana și-a pus cartea în geanta … .','sa','s-a','„Sa” arată cui îi aparține geanta.'),('Copiii … întâlnit în parc.','s-au','sau','„S-au întâlnit” este o formă verbală.'),('Vrei ceai … apă?','sau','s-au','„Sau” arată o alegere.'),('Ioana … adus lui Radu o carte.','i-a','ia','„I-a adus” se scrie cu cratimă.'),('Te rog, … creionul de pe bancă.','ia','i-a','„Ia” este forma verbului „a lua”.'),('Am mers … teatru.','la','l-a','„La” indică locul.'),('Unchiul … condus până la gară.','l-a','la','„L-a condus” leagă pronumele de verb.'),('… întâlnit cu prietenii ieri.','Ne-am','Neam','„Ne-am întâlnit” se scrie cu cratimă.'),('Bunicii și nepoții fac parte din același … .','neam','ne-am','„Neam” este un substantiv.'),('Nu știu dacă … veni astăzi.','va','v-a','„Va veni” exprimă viitorul.'),('Doamna … spus regula.','v-a','va','„V-a spus” include pronumele personal.')]:
        choice('romanian.orthography.hyphen',f'Completează corect: „{sentence}”',correct,[other],explanation,'Verifică dacă sunt două cuvinte rostite împreună.',difficulty=2)

    for sentence, answer, why in [('Unde ai pus caietul…','?','Enunțul pune o întrebare.'),('Ce frumos miroase liliacul…','!','Enunțul exprimă admirație.'),('Am plantat trei flori în grădină…','.','Enunțul este o constatare.'),('Am nevoie de trei materiale… hârtie, lipici și foarfecă.',':','Două puncte introduc enumerarea.'),('Andrei… vino, te rog, aici!',',','Virgula desparte apelativul de restul enunțului.'),('Pe masă se află mere… pere și prune.',',','Virgula separă elementele unei enumerări.')]:
        choice('romanian.orthography.punctuation',f'Alege semnul care înlocuiește punctele de suspensie: „{sentence}”',answer,[s for s in ('.','?', '!',':',',') if s!=answer],why,'Citește enunțul cu intonația potrivită.',difficulty=2)
    selections('romanian.orthography.punctuation', [
        ('Care enunț este punctuat corect?', '— Unde mergi? a întrebat Ana.', ['— Unde mergi. a întrebat Ana.','— Unde mergi, a întrebat Ana?','Unde mergi! a întrebat Ana.'], 'Întrebarea directă se încheie cu semnul întrebării.'),
        ('Alege enumerarea punctuată corect.', 'Am luat pâine, lapte și unt.', ['Am luat, pâine lapte și unt.','Am luat pâine, lapte, și unt.','Am luat pâine lapte și unt.'], 'Folosim virgula între termenii enumerați, înainte de ultimul legat prin „și” nu este necesară.')])

    for correct, bad1, bad2 in [('început','ânceput','ânceputt'),('pământ','pămînt','pămănt'),('coborâre','coborîre','coborăre'),('hotărât','hotărît','hotărăt'),('înger','ânger','inger'),('reînnoire','reânnoire','reînoire'),('școală','scoală','școalâ'),('frumoasă','frumoasâ','frumossă')]:
        choice('romanian.orthography.spelling',f'Alege forma corectă a cuvântului cu diacritice: „{correct.replace("â","a").replace("ă","a").replace("î","i").replace("ș","s")}”.',correct,[bad1,bad2],f'Forma corectă este „{correct}”.','Verifică literele și diacriticele.',difficulty=2)
    for word, syllables in [('pădure','pă-du-re'),('fluture','flu-tu-re'),('calendar','ca-len-dar'),('albină','al-bi-nă'),('creion','cre-ion'),('umbrelă','um-bre-lă')]:
        add('romanian.orthography.spelling',f'Câte silabe are cuvântul „{word}”?',len(syllables.split('-')),f'Despărțirea este {syllables}.','Rostește cuvântul rar, pe silabe.',difficulty=2)

    # Original short passages each supply a factual question, a main-idea
    # question and an inference with evidence from the passage.
    passages = [
        ('Într-o dimineață, Daria găsi în curtea școlii un ghiveci răsturnat. A ridicat planta, a pus pământ proaspăt și a udat-o. În fiecare pauză a verificat dacă frunzele și-au revenit.', 'Unde a găsit Daria ghiveciul?','În curtea școlii',['În bibliotecă','În parc','Acasă'],'Daria salvează planta',['O excursie la munte','Pauza de masă','Un ghiveci cumpărat'],'Ce trăsătură dovedește Daria?','Grijă',['Nepăsare','Nerăbdare','Lăcomie'],'A îngrijit planta și a verificat-o în fiecare pauză.'),
        ('Matei și Raluca construiau o barcă din hârtie. Prima barcă s-a scufundat. Matei a propus să îndoaie marginile mai sus. A doua barcă a plutit în lighean până la capătul încercării.', 'Din ce material era făcută barca?','Hârtie',['Lemn','Metal','Plastic'],'O barcă îmbunătățită',['O vizită la mare','O colecție de scoici','O zi de iarnă'],'Ce i-a ajutat să reușească?','Au schimbat modul de pliere',['Au renunțat','Au ascuns ligheanul','Au folosit metal'],'Au îndoit marginile mai sus după prima încercare.'),
        ('La biblioteca satului, Ilie a observat o carte cu o pagină desprinsă. A anunțat bibliotecara, care i-a arătat cum se repară o carte cu grijă. La plecare, Ilie a promis să întoarcă volumul la timp.', 'Cui i-a spus Ilie despre pagină?','Bibliotecarei',['Fratelui','Medicului','Șoferului'],'Grija pentru cărți',['Un joc pe calculator','Închiderea bibliotecii','Cumpărarea unui caiet'],'De ce a anunțat bibliotecara?','Ca să ajute la repararea cărții',['Ca să o ascundă','Ca să întrerupă lectura tuturor','Ca să primească o jucărie'],'A observat deteriorarea cărții și a cerut ajutor.'),
        ('Înaintea concursului de desen, Sorina își pregăti creioanele. Colegul ei nu avea culoarea verde. Sorina îi împrumută un creion și amândoi au terminat desenele înainte de sonerie.', 'Ce culoare îi lipsea colegului?','Verde',['Albastru','Roșu','Galben'],'Un creion împărțit',['O sonerie stricată','O excursie','Un caiet pierdut'],'Ce arată gestul Sorinei?','Generozitate',['Egoism','Neatenție','Supărare'],'Și-a împărțit materialele cu un coleg.'),
        ('Într-o seară de vară, bunicul i-a arătat Lunei cum să observe stelele. Au stins lumina de pe terasă și au așteptat câteva minute. Treptat, ochii lor s-au obișnuit cu întunericul și au zărit mai multe stele.', 'Unde se aflau Luna și bunicul?','Pe terasă',['În clasă','În magazin','În autobuz'],'O seară sub stele',['O dimineață la școală','Un joc pe plajă','Un desen cu flori'],'De ce au stins lumina?','Pentru a vedea mai bine stelele',['Pentru a colora cerul','Pentru a încălzi terasa','Pentru a porni televizorul'],'În întuneric, după acomodarea ochilor, au zărit mai multe stele.'),
        ('La atelierul de ceramică, Luca a încercat să modeleze un vas. Pereții vasului erau prea subțiri și s-au lăsat. Îndrumătoarea i-a arătat cum să păstreze grosimea lutului. Luca a încercat din nou, iar vasul și-a păstrat forma.', 'Ce material a folosit Luca?','Lut',['Hârtie','Sticlă','Nisip'],'Vasul de lut',['Un pod din lemn','O plimbare prin pădure','Un joc de fotbal'],'Ce a învățat Luca?','Să păstreze o grosime potrivită a pereților vasului',['Să facă pereții cât mai subțiri','Să abandoneze modelajul','Să folosească hârtie'],'Îndrumătoarea l-a învățat să păstreze grosimea lutului.'),
        ('Într-o zi ploioasă, Mara a găsit o broască țestoasă pe potecă. A observat că se îndrepta spre iarbă și s-a oprit, lăsând-o să treacă. Apoi le-a povestit colegilor de ce este important să nu speriem animalele.', 'Ce animal a întâlnit Mara?','O broască țestoasă',['O pisică','Un arici','O găină'],'Întâlnirea de pe potecă',['Un meci de baschet','O lecție de matematică','Un tort aniversar'],'De ce s-a oprit Mara?','Ca să lase animalul să treacă liniștit',['Ca să alerge după el','Ca să blocheze poteca','Ca să îl sperie'],'A lăsat animalul să se îndrepte spre iarbă.'),
        ('La piață, Tudor a cumpărat câteva mere și pere. Când a ajuns acasă, a observat că o pară era lovită. A tăiat partea stricată și a folosit restul într-o salată de fructe.', 'Ce fruct era lovit?','O pară',['Un măr','O prună','O piersică'],'Fructele folosite cu grijă',['O vizită de iarnă','O zi la bazin','Un caiet de desen'],'De ce a folosit partea bună a fructului?','Pentru a evita risipa',['Pentru a arunca toate fructele','Pentru a pierde timpul','Pentru a cumpăra o carte'],'A recuperat partea bună și a folosit-o în salată.'),
        ('În timpul excursiei, Alex a găsit pe marginea drumului un ambalaj. L-a pus într-un sac pentru deșeuri. Când grupul a ajuns la cabană, mai mulți colegi au început să facă la fel.', 'Ce a găsit Alex?','Un ambalaj',['O hartă','O cheie','Un fular'],'O potecă mai curată',['O furtună pe mare','Un spectacol','O zi la patinoar'],'Ce efect a avut gestul lui Alex?','Colegii au urmat exemplul lui',['Toți au părăsit cabana','A început să ningă','Au pierdut drumul'],'Mai mulți colegi au început să strângă deșeurile.'),
        ('Bianca a pregătit un teatru de umbre din carton. Când lampa era prea aproape, umbrele acopereau tot ecranul. A mutat lampa și a găsit o poziție în care spectatorii puteau distinge personajele.', 'Din ce a pregătit Bianca teatrul?','Carton',['Lut','Metal','Sticlă'],'Teatrul de umbre',['Un concurs de înot','O salată de fructe','O vizită la dentist'],'Cum a rezolvat Bianca dificultatea?','A schimbat poziția lămpii',['A stins definitiv lampa','A rupt cartonul','A plecat fără explicație'],'După ce a mutat lampa, personajele se vedeau mai bine.')]
    for text, fact, answer, wrong, title, other_titles, inference, inferred, distractors, evidence in passages:
        prefix=f'Text: „{text}”\n\n'
        choice('romanian.reading.details',prefix+fact,answer,wrong,f'În text este precizat: {answer}.','Caută informația exactă în text.',difficulty=1)
        choice('romanian.reading.main_idea',prefix+'Alege titlul care exprimă cel mai bine ideea principală.',title,other_titles,f'Titlul „{title}” surprinde întâmplarea principală.','Gândește-te la ceea ce se întâmplă de la început până la sfârșit.',difficulty=2)
        choice('romanian.reading.inference',prefix+inference,inferred,distractors,evidence,'Caută o faptă sau o explicație care susține răspunsul.',difficulty=3)

    for text, question, answer, criterion in [
        ('Când colegul său s-a împiedicat, Paul l-a ajutat să se ridice și a mers cu el până la bancă.','Ce trăsătură a lui Paul reiese din text? Motivează.','Paul este grijuliu, deoarece și-a ajutat colegul să se ridice.','Identifică o trăsătură precum grijuliu sau solidar și o susține cu o faptă din fragment.'),
        ('Rina a încercat de mai multe ori să lege șireturile. După fiecare încercare, a repetat pașii până a reușit.','Ce trăsătură dovedește Rina? Explică.','Rina este perseverentă, pentru că repetă încercarea până reușește.','Identifică perseverența și o justifică prin încercările repetate.'),
        ('Un băiat a găsit un portofel lângă poarta școlii și l-a predat unui adult responsabil.','Ce trăsătură sugerează comportamentul băiatului? Motivează.','Este cinstit, deoarece a predat portofelul găsit.','Identifică cinstea sau responsabilitatea și justifică prin predarea portofelului.')]:
        add('romanian.reading.inference',f'Text: „{text}”\n\n{question}',answer,criterion,'Alege o trăsătură și citează sau reformulează un fapt concret.',kind='reasoning',rubric=[{'id':'trait','description':criterion,'points':6},{'id':'clarity','description':'Răspuns clar, formulat într-un enunț coerent.','points':2}],difficulty=3)

    for event,date,time,location in [('Târg de știință','15 martie','10:00','sala de sport'),('Lectură în aer liber','21 mai','14:00','parcul central'),('Atelier de origami','6 iunie','11:30','biblioteca școlii'),('Expoziție de fotografie','12 octombrie','16:00','sala mare')]:
        prefix=f'Anunț: „{event} — {date}, ora {time}, {location}.”\n\n'
        choice('romanian.reading.functional',prefix+'La ce oră începe evenimentul?',time,['09:00','12:00','17:00'],'Anunțul precizează ora '+time+'.','Caută informația după cuvântul „ora”.',difficulty=1)
        choice('romanian.reading.functional',prefix+'Unde are loc evenimentul?',location,[x for x in ('sala de sport','parcul central','biblioteca școlii','sala mare') if x!=location],f'Locul este {location}.','Caută locul precizat în anunț.',difficulty=1)
    selections('romanian.reading.functional', [
        ('Text: „Se amestecă făina cu apa, apoi se frământă aluatul.” Ce fel de text este?', 'Instrucțiune de preparare', ['Invitație','Povestire fantastică','Scrisoare de mulțumire'], 'Textul prezintă pași de urmat.'),
        ('Text: „Mierla este o pasăre întâlnită în parcuri și grădini.” Scopul textului este să…', 'informeze', ['invite la o petrecere','prezinte un dialog','exprime o rugăminte'], 'Textul oferă o informație despre o pasăre.')])

    for lines, rhyme in [
        (['Vântul trece peste vale','Frunze joacă pe cărare','Un nor mic se duce-n zare','Ploaia cade pe petale'],'cărare – zare'),
        (['Pe un drum de lângă lac','Zboară frunze de copac','Un copil adună flori','Sub lumina din culori'],'lac – copac'),
        (['Sub un nor de dimineață','Râul se trezește-n ceață','Apoi soarele răsare','Și sclipește peste mare'],'dimineață – ceață'),
        (['Din grădină, pe cărări','Se aud încet cântări','Peste câmpul plin de flori','Se ridică stoluri de cocori'],'cărări – cântări')]:
        text='\n'.join(lines)
        add('romanian.reading.literary',f'Citește poezia:\n{text}\n\nCâte versuri are strofa?',len(lines),'Fiecare rând al strofei este un vers. Sunt patru versuri.','Numără rândurile poeziei.',difficulty=1)
        first,second=rhyme.split(' – ')
        last=[line.split()[-1] for line in lines]
        wrong=[f'{first} – {w}' for w in last if w not in (first,second)]
        choice('romanian.reading.literary',f'Citește poezia:\n{text}\n\nCare pereche de cuvinte de la sfârșitul versurilor rimează?',rhyme,wrong,f'„{first}” și „{second}” au finaluri sonore asemănătoare.','Ascultă sunetele de la sfârșitul cuvintelor.',difficulty=2)
    selections('romanian.reading.literary', [
        ('„— Îmi dai, te rog, harta? — Sigur!” Ce mod de expunere apare?', 'Dialog', ['Descriere','Enumerare de reguli','Expunere informativă'], 'Personajele își adresează replici.'),
        ('„Pădurea era deasă, cu stejari înalți și poteci înguste.” Ce predomină?', 'Descrierea', ['Dialogul','Instrucțiunile','Povestirea unei acțiuni'], 'Enunțul prezintă însușirile unui loc.')])

    for sentence, kind in [('Ai găsit cheia?','interogativ'),('Ce munte frumos!','exclamativ'),('Bunicii au sosit ieri.','enunțiativ'),('Nu am uitat umbrela.','enunțiativ'),('Când pleacă autobuzul?','interogativ'),('Cât de bine ai desenat!','exclamativ'),('Fetele pregătesc sceneta.','enunțiativ'),('Unde începe poteca?','interogativ')]:
        choice('romanian.syntax.sentence',f'Ce fel de enunț este „{sentence}”?',kind,[k for k in ('interogativ','exclamativ','enunțiativ') if k!=kind],f'Enunțul este {kind}.','Privește scopul enunțului și semnul final.',difficulty=1)
    selections('romanian.syntax.sentence', [('Care enunț este negativ?', 'Nu găsesc cheia.', ['Am găsit cheia.','Cheia este pe masă.','A venit tata.'], 'Cuvântul „nu” neagă acțiunea.'),('Care enunț este afirmativ?', 'Copiii au venit.', ['Nu am venit.','Nu deschidem ușa.','Nimeni nu cântă.'], 'Enunțul afirmă că acțiunea a avut loc.')])
    for sentence, subject, predicate in [('Pe cer zboară norii.','norii','zboară'),('Maria a pregătit ghiozdanul.','Maria','a pregătit'),('În grădină au înflorit trandafirii.','trandafirii','au înflorit'),('Mâine elevii vor vizita muzeul.','elevii','vor vizita'),('La fereastră cântă o pasăre.','o pasăre','cântă'),('Copiii construiesc o machetă.','Copiii','construiesc')]:
        add('romanian.syntax.subject_predicate',f'Scrie subiectul din „{sentence}”.',subject,f'„{subject}” răspunde la întrebarea „cine?” sau „ce?”.','Află cine face acțiunea.',kind='grammar',difficulty=2,alternatives=('pasăre',) if subject=='o pasăre' else ())
        add('romanian.syntax.subject_predicate',f'Scrie predicatul verbal complet din „{sentence}”.',predicate,f'„{predicate}” arată ce face subiectul.','Găsește verbul care exprimă acțiunea.',kind='grammar',difficulty=2)

    selections('romanian.vocabulary.polysemy', [
        ('Ce înseamnă „bancă” în „Am depus bani la bancă”?','Instituție financiară',['Obiect de șezut','Mal de râu','Clădire de școală'],'Contextul este legat de bani.'),
        ('Ce înseamnă „broască” în „Meșterul a reparat broasca ușii”?','Mecanism de închidere',['Animal','Lampă','Balama'],'Broasca ușii este mecanismul încuietorii.'),
        ('Ce înseamnă „ochi” în „Am mâncat un ochi de ou”?','Ou prăjit',['Organ al vederii','Fereastră','Nod de sfoară'],'În contextul mâncării desemnează un ou prăjit.'),
        ('Ce înseamnă „cap” în „Am ajuns la capătul podului, la un cap al acestuia”?','Extremitate',['Parte a corpului','Acoperiș','Cartea unui elev'],'Cuvântul indică extremitatea podului.'),
        ('În ce propoziție „poartă” este verb?', 'Ana poartă o pălărie.', ['Am deschis o poartă.','Poarta este verde.','O poartă stă lângă gard.'],'În „poartă o pălărie”, cuvântul exprimă acțiunea.'),
        ('Ce înseamnă expresia „a bate pasul pe loc”?','A nu progresa',['A merge repede','A construi o cale','A deschide ușa'],'Expresia indică lipsa progresului.'),
        ('Ce înseamnă expresia „a da o mână de ajutor”?','A ajuta',['A ridica o mână','A saluta','A desena o mână'],'Expresia înseamnă a oferi sprijin.'),
        ('În ce enunț „toc” denumește un obiect de păstrare?', 'Am pus ochelarii în toc.', ['Pantoful are un toc înalt.','Toc legumele pentru supă.','Toc lemnul mărunt.'],'Tocul este o cutie sau un suport protector.')])

    for word, synonym, antonym, distractor, context in [('vesel','bucuros','trist','înalt','Copilul este vesel.'),('rapid','iute','lent','rotund','Trenul este rapid.'),('curat','îngrijit','murdar','rece','Caietul este curat.'),('generos','darnic','zgârcit','lung','Vecinul este generos.'),('liniștit','calm','agitat','gustos','Copilul este liniștit.'),('greu','dificil','ușor','albastru','Exercițiul este greu.')]:
        choice('romanian.vocabulary.synonyms',f'În enunțul „{context}”, alege sinonimul potrivit pentru „{word}”.',synonym,[antonym,distractor],f'„{synonym}” are sens apropiat în acest context.','Un sinonim păstrează sensul în propoziție.',difficulty=2)
        choice('romanian.vocabulary.synonyms',f'În enunțul „{context}”, alege antonimul pentru „{word}”.',antonym,[synonym,distractor],f'„{antonym}” are sens opus în acest context.','Caută cuvântul cu sens contrar.',difficulty=2)
    for base, correct, wrong, family, unrelated in [('pădure','pădurar',['frunză','copac','umbra'],['pădurar','pădurice'],['copac','iarbă']),('munte','muntean',['vale','stâncă','râu'],['muntean','muntos'],['vale','stâncă']),('frunză','frunziș',['ramură','floare','copac'],['frunziș','înfrunzit'],['ramură','copac']),('carte','cărticică',['caiet','pagină','creion'],['cărticică','cărturar'],['caiet','pagină']),('joc','jucător',['minge','teren','echipă'],['jucător','jucărie'],['minge','teren']),('piatră','pietricică',['nisip','lut','stâncă'],['pietricică','pietros'],['nisip','lut'])]:
        choice('romanian.vocabulary.word_family',f'Care cuvânt face parte din familia lexicală a lui „{base}”?',correct,wrong,f'„{correct}” este înrudit ca formă și sens cu „{base}”.','Caută baza comună a cuvintelor.',difficulty=2)
        add('romanian.vocabulary.word_family',f'Selectează toate cuvintele din familia lexicală a lui „{base}”.',family,f'Cuvintele înrudite sunt {", ".join(family)}.','Cuvintele din aceeași familie provin din aceeași bază.',kind='multiple_select',options=family+unrelated,difficulty=3)

    # Each writing item has its own assessment requirements for AI grading.
    def writing(competency, question, model, criteria, hint, difficulty):
        rubric=[{'id':f'criterion_{i+1}','description':description,'points':points} for i,(description,points) in enumerate(criteria)]
        add(competency,question,model,'|'.join(description for description,_ in criteria),hint,kind='composition',rubric=rubric,difficulty=difficulty)

    for event,date,time,location in [('o expoziție de machete','18 aprilie','11:00','sala de festivități'),('un concurs de lectură','7 mai','14:00','bibliotecă'),('un atelier de pictură','22 iunie','10:30','curtea școlii'),('o serbare de toamnă','9 octombrie','16:00','sala de sport')]:
        writing('romanian.writing.functional',f'Scrie o invitație imaginară pentru {event}, pe {date}, la ora {time}, în {location}. Adresează-te colegilor.',f'Dragi colegi, vă invit la {event}, pe {date}, la ora {time}, în {location}. Vă aștept cu drag!', [('Precizează destinatarii și scopul invitației.',2),(f'Menționează {event}, data {date}, ora {time} și locul: {location}.',5),('Folosește un ton potrivit și o formulă de adresare.',1),('Exprimare clară, ortografie și punctuație.',2)],'Include cine este invitat, ce eveniment are loc, când și unde.',2)
    for who, reason in [('unui coleg','ți-a explicat un exercițiu dificil'),('bibliotecarei','ți-a recomandat o carte interesantă'),('echipei tale','a colaborat la construirea unei machete'),('unui prieten imaginar','te-a ajutat să recuperezi o jucărie pierdută')]:
        writing('romanian.writing.functional',f'Scrie un mesaj imaginar de mulțumire {who}, pentru că {reason}.',f'Mesaj politicos de mulțumire adresat {who} care precizează motivul: {reason}.',[('Destinatarul este clar.',2),(f'Exprimă explicit mulțumirea pentru că {reason}.',4),('Ton adecvat, mesaj coerent și concis.',2),('Ortografie și punctuație corecte.',2)],'Adresează-te destinatarului, precizează motivul și încheie politicos.',2)
    for title, event, details in [('Ziua jocurilor','marți, ora 13, în sala de sport','Adu încălțăminte sport.'),('Plantăm flori','joi, ora 10, în curtea școlii','Adu mănuși de grădinărit.')]:
        writing('romanian.writing.functional',f'Redactează un afiș imaginar cu titlul „{title}”: {event}. Include indicația „{details}”.',f'{title}! Vino {event}. {details} Te așteptăm!', [('Titlu care identifică activitatea.',2),(f'Include toate datele: {event}.',4),(f'Transmite indicația: {details}',2),('Mesaj concis, clar și corect.',2)],'Un afiș trebuie să ofere rapid informațiile esențiale.',2)
    for title, requirement in [('Harta din carte','Include o descoperire, un obstacol și o replică de dialog.'),('Umbrela zburătoare','Include o întâmplare neașteptată și o soluție.'),('O zi la atelier','Include un obiect construit, o greșeală și ce ai învățat.'),('Prietenul din parc','Include o faptă bună și o replică de dialog.'),('Mesajul din sticlă','Include o descoperire, două personaje și un final surprinzător.'),('O întrecere neobișnuită','Include o regulă, un moment de dificultate și o concluzie.')]:
        writing('romanian.writing.narrative',f'Scrie o povestire imaginară de 6–8 enunțuri cu titlul „{title}”. {requirement}',f'Povestire originală legată de titlul „{title}”, cu introducere, acțiune și încheiere. {requirement}', [('Respectă titlul și construiește o întâmplare imaginară.',2),(requirement,4),('Respectă lungimea de 6–8 enunțuri și ordinea logică a întâmplărilor.',2),('Ortografie, punctuație și exprimare clară.',2)],'Fă un plan: cine, unde, ce se întâmplă, cum se încheie.',3)
    for subject in ['o bibliotecă imaginară','o grădină la începutul primăverii','o cabană la munte','un mic muzeu de jucării']:
        writing('romanian.writing.narrative',f'Descrie în 5–7 enunțuri {subject}. Folosește cel puțin trei adjective și două detalii legate de simțuri.',f'Descriere originală a locului: {subject}, cu însușiri și detalii senzoriale.', [('Locul este descris clar și rămâne tema textului.',2),('Folosește cel puțin trei adjective potrivite.',2),('Include două detalii legate de simțuri.',2),('Respectă lungimea de 5–7 enunțuri și legătura dintre ele.',2),('Ortografie și punctuație corecte.',2)],'Imaginează-ți ce vezi, ce auzi sau ce simți în acel loc.',3)
