"""Verified Romanian microtemplates.

All word sets are authored and reviewed in Romanian. Free-form model text is
never accepted as an exercise. Parameter changes select a different verified
context, word or grammatical pattern.
"""
import random
import uuid

# Entries are (statement, expected answer, distractors, explanation, hint).
_ITEMS = {
    "romanian.vocabulary.synonyms": [
        ("Alege sinonimul cuvântului «fericit».", "bucuros", ["trist","grăbit"], "«Bucuros» are un sens asemănător cu «fericit».", "Caută un cuvânt care exprimă bucurie."),
        ("Alege sinonimul cuvântului «a zări».", "a observa", ["a uita","a ascunde"], "«A zări» și «a observa» înseamnă a vedea ceva.", "Care verb este legat de vedere?"),
        ("Alege sinonimul cuvântului «harnic».", "silitor", ["leneș","obosit"], "«Silitor» descrie o persoană care muncește cu sârguință.", "Caută trăsătura asemănătoare."),
    ],
    "romanian.vocabulary.polysemy": [
        ("În enunțul «Fata are păr lung», ce înseamnă «păr»?", "firele de pe cap", ["pom fructifer","fruct"], "Contextul arată că este vorba de firele de păr.", "Ce anume poate fi lung pe capul fetei?"),
        ("În enunțul «Am cumpărat un toc pentru ochelari», ce este «toc»?", "cutia protectoare", ["partea pantofului","instrument de scris"], "Tocul pentru ochelari este o cutie protectoare.", "Ce obiect poate adăposti ochelarii?"),
        ("În enunțul «El a spart o nucă», ce este «nucă»?", "fructul", ["copacul","lemnul"], "În context, «nucă» denumește fructul nucului.", "Ce poți sparge pentru a găsi miezul?"),
    ],
    "romanian.vocabulary.word_family": [
        ("Alege un cuvânt din familia lexicală a lui «floare».", "florar", ["frunză","grădină"], "«Florar» este format de la rădăcina cuvântului «floare».", "Caută cuvântul înrudit ca formă și sens."),
        ("Alege un cuvânt din familia lexicală a lui «pădure».", "pădurar", ["copac","frunză"], "«Pădurar» este înrudit cu «pădure».", "Cuvintele din aceeași familie au o rădăcină comună."),
        ("Alege un cuvânt din familia lexicală a lui «carte».", "cărticică", ["caiet","stilou"], "«Cărticică» provine de la «carte».", "Care cuvânt arată o carte mică?"),
    ],
    "romanian.grammar.noun": [
        ("Identifică substantivul în «El desenează castelul».", "castelul", ["El","desenează"], "«Castelul» denumește un lucru.", "Ce anume desenează?"),
        ("Ce număr are substantivul «vapoare»?", "plural", ["singular"], "«Vapoare» denumește mai multe obiecte.", "Câte obiecte sugerează forma cuvântului?"),
        ("Alege substantivul propriu din «Orașul Sibiu este frumos».", "Sibiu", ["Orașul","frumos"], "«Sibiu» este numele propriu al unui oraș.", "Caută numele unei localități."),
    ],
    "romanian.grammar.adjective": [
        ("Identifică adjectivul: «Soarele cald luminează».", "cald", ["Soarele","luminează"], "«Cald» exprimă o însușire a soarelui.", "Cum este soarele?"),
        ("Identifică adjectivul: «Cățelul vesel latră».", "vesel", ["Cățelul","latră"], "«Vesel» descrie cățelul.", "Cum este cățelul?"),
        ("Completează acordul: «florile ...».", "roșii", ["roșu","roșie"], "Adjectivul «roșii» se acordă în număr și gen cu «florile».", "Substantivul este feminin, la plural."),
    ],
    "romanian.grammar.pronoun": [
        ("Alege pronumele personal: «Voi scrieți frumos».", "Voi", ["scrieți","frumos"], "«Voi» ține locul numelui mai multor persoane cărora li se vorbește.", "Care cuvânt arată cui i se vorbește?"),
        ("Alege pronumele personal: «Ele ascultă muzică».", "Ele", ["ascultă","muzică"], "«Ele» este un pronume personal, la plural.", "Cine ascultă?"),
        ("Înlocuiește «Ana și Lia» cu pronumele personal potrivit.", "ele", ["el","noi"], "«Ele» ține locul celor două nume feminine.", "Este vorba despre două persoane de gen feminin."),
    ],
    "romanian.grammar.verb": [
        ("Identifică verbul: «Clopotele răsună».", "răsună", ["Clopotele"], "«Răsună» exprimă acțiunea.", "Ce fac clopotele?"),
        ("Ce timp are verbul din «Ieri am citit»?", "trecut", ["prezent","viitor"], "«Am citit» exprimă o acțiune petrecută înainte de momentul vorbirii.", "Când s-a petrecut acțiunea?"),
        ("Ce timp are verbul din «Mâine voi pleca»?", "viitor", ["prezent","trecut"], "«Voi pleca» exprimă o acțiune care urmează.", "Mâine vine după astăzi."),
    ],
    "romanian.syntax.subject_predicate": [
        ("Identifică subiectul: «Pe lac plutesc lebedele».", "lebedele", ["lac","plutesc"], "Lebedele fac acțiunea de a pluti.", "Cine sau ce plutește?"),
        ("Identifică predicatul: «Frunzele cad pe alee».", "cad", ["Frunzele","alee"], "«Cad» exprimă ce fac frunzele.", "Ce fac frunzele?"),
        ("Identifică subiectul: «Lângă poartă latră câinele».", "câinele", ["poartă","latră"], "Câinele este cel care latră.", "Cine face acțiunea?"),
    ],
    "romanian.syntax.sentence": [
        ("Alege propoziția care exprimă o întrebare.", "Unde mergem?", ["Mergem la teatru.","Ce frumos!"], "«Unde mergem?» cere o informație.", "Caută enunțul care așteaptă un răspuns."),
        ("Alege propoziția simplă alcătuită numai din subiect și predicat.", "Păsările zboară.", ["Păsările mici zboară.","Păsările zboară sus."], "«Păsările» este subiectul, «zboară» este predicatul.", "Caută două părți principale, fără alte cuvinte."),
        ("Alege propoziția care exprimă o exclamație.", "Ce veselie!", ["Când venim?","Vine trenul."], "Exclamația exprimă o stare și se încheie cu semnul exclamării.", "Care enunț exprimă o emoție?"),
    ],
    "romanian.orthography.hyphen": [
        ("Alege forma corectă: «Ei ... întâlnit în parc».", "s-au", ["sau"], "«S-au» se scrie cu cratimă în forma verbului.", "Este o acțiune la trecut."),
        ("Alege forma corectă: «Tu ... întrebat ceva».", "m-ai", ["mai"], "«M-ai» include pronumele și verbul auxiliar.", "Pe cine ai întrebat?"),
        ("Alege forma corectă: «Am văzut cartea ...».", "sa", ["s-a"], "«Sa» arată posesia, ca în «cartea lui/ei».", "Cui îi aparține cartea?"),
        ("Alege forma corectă: «Bunica ... spus o poveste».", "mi-a", ["mia"], "«Mi-a» se scrie cu cratimă când cuprinde pronumele și auxiliarul.", "Cui a spus povestea?"),
    ],
    "romanian.orthography.spelling": [
        ("Alege forma scrisă corect.", "început", ["ânceput","începutt"], "La începutul cuvântului folosim «î».", "Verifică litera de la începutul cuvântului."),
        ("Alege forma corectă: «doi ...».", "copii", ["copiii","copi"], "Pluralul nearticulat al lui «copil» se scrie cu doi i.", "Cerința spune «doi», deci nu folosește articolul hotărât."),
        ("Alege forma scrisă corect.", "câmp", ["cîmp","câmpă"], "În interiorul cuvântului «câmp» se scrie «â».", "Verifică litera dintre c și m."),
    ],
    "romanian.orthography.punctuation": [
        ("Ce semn se pune la finalul întrebării «Unde este caietul»?", "?", [".","!"], "La sfârșitul unei întrebări directe scriem semnul întrebării.", "Enunțul cere un răspuns."),
        ("Alege semnul potrivit la finalul enunțului «Ce surpriză minunată»!", "!", [".","?"], "Semnul exclamării exprimă surpriza.", "Ce emoție exprimă enunțul?"),
        ("În «Am cumpărat mere pere și prune», ce semn lipsește între «mere» și «pere»?", ",", [":","."], "Virgula desparte termenii unei enumerări.", "Observă că sunt enumerate mai multe fructe."),
    ],
    "romanian.reading.details": [
        ("Text: La prima oră, Nora a desenat un castel. După pauză a citit o poveste. Ce a făcut după pauză?", "a citit o poveste", ["a desenat un castel","a luat micul dejun"], "Textul spune explicit că după pauză Nora a citit.", "Recitește a doua propoziție."),
        ("Text: Într-o cutie verde erau trei nasturi și două panglici. Ce culoare avea cutia?", "verde", ["roșie","albastră"], "Culoarea este precizată în prima parte a enunțului.", "Caută adjectivul de lângă «cutie»."),
        ("Text: Pufi s-a ascuns sub masă când a început ploaia. Unde s-a ascuns?", "sub masă", ["sub scaun","în dulap"], "Locul este menționat clar în text.", "Caută cuvintele care răspund la «Unde?»."),
    ],
    "romanian.reading.inference": [
        ("Text: Când a ajuns la stație, Dinu a văzut autobuzul îndepărtându-se. Ce putem deduce?", "Dinu a pierdut autobuzul", ["Dinu conducea autobuzul","Autobuzul aștepta"], "Imaginea autobuzului care se îndepărtează sugerează că Dinu nu a urcat.", "Leagă sosirea la stație de plecarea autobuzului."),
        ("Text: Iarna, Ilinca a ieșit din casă cu mănuși și căciulă. Cum era probabil vremea?", "frig", ["caniculă","foarte cald"], "Îmbrăcămintea de iarnă indică o temperatură scăzută.", "De ce purtăm mănuși și căciulă iarna?"),
        ("Text: După alergare, Matei și-a umplut paharul cu apă și a băut imediat. Ce putem deduce?", "Îi era sete.", ["Îi era somn.","Îi era frig."], "Gestul de a bea imediat după alergare sugerează setea.", "Ce nevoie apare adesea după efort?"),
    ],
    "romanian.reading.main_idea": [
        ("Text: Bunica a plantat semințe. Le-a udat zilnic, iar după câteva săptămâni au crescut plante. Alege ideea principală.", "Bunica a îngrijit plantele.", ["Bunica a mers la piață.","Plantele s-au uscat."], "Toate enunțurile descriu plantarea și îngrijirea semințelor.", "Ce acțiune leagă toate detaliile?"),
        ("Text: Elevii au adunat hârtiile din curte. Au sortat deșeurile și au lăsat locul curat. Alege ideea principală.", "Elevii au curățat curtea.", ["Elevii au jucat fotbal.","Curtea era inundată."], "Textul relatează activități de curățenie.", "Ce scop comun au acțiunile elevilor?"),
    ],
    "romanian.reading.functional": [
        ("Anunț: Biblioteca se deschide la ora 9 și se închide la ora 16. Când se deschide?", "ora 9", ["ora 16","ora 18"], "Anunțul precizează ora de deschidere.", "Caută informația după «se deschide»."),
        ("Invitație: Te așteptăm sâmbătă, la ora 11, la atelier. În ce zi are loc atelierul?", "sâmbătă", ["duminică","luni"], "Ziua este scrisă explicit în invitație.", "Deosebește ziua de oră."),
    ],
}


def render_romanian(competency, index):
    items = _ITEMS.get(competency, [])
    if not 0 <= index < len(items):
        return None
    question, answer, distractors, explanation, hint = items[index]
    # Stable option order varies with the item, avoiding a fixed correct slot.
    options = distractors[:]
    options.insert(index % (len(distractors) + 1), answer)
    return {"question": question, "answer": answer, "answer_type":"multiple_choice",
            "options": options, "accepted_alternatives": [], "solution":[explanation],
            "explanation": explanation, "hints":[hint]}


def generate_romanian(exercise, mode, seen, settings, usage_tracker):
    from .schemas import QuestionParameters
    from .service import invoke_task, is_enabled
    competency = exercise.get("competency")
    indices = [index for index, item in enumerate(_ITEMS.get(competency, [])) if item[0] not in seen]
    if not indices:
        return None
    choice = random.choice(indices)
    parameter_source = "deterministic"
    if is_enabled(settings, "generation_enabled", "AI_GENERATION_ENABLED", True):
        # The model can select a verified new educational context using the
        # 1-based choice index a. It cannot provide arbitrary exercise text.
        payload = {"subject":"romanian", "competency":competency, "mode":mode,
                   "template":"verified_romanian_context", "choice_count":len(indices),
                   "difficulty": exercise.get("difficulty", 2),
                   "observed_misconceptions": exercise.get("observed_misconceptions", [])[:5],
                   "practice_mode": exercise.get("practice_mode", "curriculum")}
        response, _ = invoke_task("generation", payload, QuestionParameters, settings, usage_tracker)
        if response and 1 <= response.a <= len(indices):
            choice = indices[response.a-1]
            parameter_source = "openai"
    rendered = render_romanian(competency, choice)
    result = {
        "id":"gen-"+uuid.uuid4().hex, "subject":"romanian", "topic":exercise.get("topic"),
        "competency":competency, "difficulty":max(1, min(5, int(exercise.get("difficulty",2)) - (1 if mode == "remedial" else 0))),
        **rendered, "misconceptions":list(exercise.get("misconceptions", [])),
        "prerequisites":list(exercise.get("prerequisites", [])),
        "source":"Șablon lingvistic verificat local", "validation_status":"verified",
        "provenance":{"template":"romanian_verified", "index":choice, "mode":mode,
                      "parameter_source":parameter_source, "generator_version":"1.0.0"}
    }
    return result if validate_romanian(result) else None


def validate_romanian(exercise):
    provenance = exercise.get("provenance") or {}
    index = provenance.get("index")
    if type(index) is not int:
        return False
    expected = render_romanian(exercise.get("competency"), index)
    return bool(expected) and all(exercise.get(key) == value for key, value in expected.items())
