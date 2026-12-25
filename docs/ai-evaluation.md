# Tutorul AI și evaluarea sa

## Arhitectura

Tutorul local utilizează definiții separate pentru analiză de greșeli, explicație, indicii, generare de exerciții, normalizare numerică, evaluare după barem și verificare independentă. Interacțiunile adaptive folosesc schema `TutorResponse`, iar serviciul furnizorului utilizează SDK-ul Python oficial și `client.responses.parse(..., text_format=Schema, store=False)`. Modelul implicit este `gpt-6.1-terra` și poate fi schimbat de adult. Refuzurile, erorile, răspunsurile incomplete și răspunsurile invalide primesc o alternativă locală. Nu se modifică baze de date prin acțiuni propuse de model.

Normalizarea numerică încearcă mai întâi conversii exacte locale. Pentru formulări în cuvinte, modelul primește numai tokenuri numerice plauzibile și vocabular educațional recunoscut, unitatea cerută și tipul de răspuns. Rezultatul numeric din schema `NormalizedNumber` este verificat local înainte de calculul corectitudinii și al progresului. Cerința cu datele problemei și soluția așteptată lipsesc din această cerere.

Agentul OCR are o solicitare separată și schema `OCRResponse`. Pentru fotografii și PDF-uri, aplicația pregătește materialul în memorie și îl transmite prin Responses API cu `store=False`; imaginile sunt reorientate și recodificate fără metadatele originale, iar fișierele PDF sunt refăcute din paginile lor. Textul din TXT și DOCX este extras local, iar imaginile încorporate în DOCX sunt transcrise când există. Agentul OCR copiază răspunsul, inclusiv greșelile și calculele vizibile, fără a rezolva exercițiul. Elevul verifică textul extras și poate corecta transcrierea. Fluxul obișnuit de evaluare primește apoi doar textul răspunsului și raționamentul; atașamentele nu sunt salvate în baza locală. Imaginile și PDF-urile sunt trimise furnizorului AI configurat, deci trebuie să conțină doar rezolvări fără date de identificare. Cererile OCR intră în cota de utilizare AI și în contabilizarea costului estimat.

Versiunea inițială a prompturilor este 1.0.0. Fișierele din `backend/app/services/ai/prompts/` sunt gestionate împreună cu aplicația. `examples.json` conține 66 de exemple sintetice de tutoriat, cu greșeli distincte și răspunsuri alternative corecte. La fiecare cerere sunt selectate până la șapte exemple relevante, pentru a limita costul. Evaluarea independentă se află în `evaluation.json` (15 cazuri distincte, sintetice). Nu intră în prompt. Nu se antrenează automat modele pe datele copiilor.

## Confidențialitate și limite

În solicitările obișnuite de tutoriat, textul liber al copilului rămâne local. La furnizor se transmit cerința și soluția verificată, răspunsul numeric în limite plauzibile, vocabularul reconstruit din exercițiul verificat, egalități aritmetice strict ancorate în datele exercițiului, câteva rezultate agregate și categorii de greșeli. La evaluarea după barem activată explicit de adult, răspunsurile scrise de la limba română sunt analizate pe baza textului introdus, după filtrarea locală a indicatorilor de date personale. Filtrul nu poate identifica toate datele personale, așadar cerințele și interfața solicită folosirea unor exemple imaginare, fără date de identificare. Răspunsurile respinse de filtru sunt evaluate local de adult. Cererea de notare conține numai răspunsul curent și conținutul exercițiului necesar baremului. Rezultatul este o estimare de punctaj, cu criterii, dovezi și feedback afișate elevului și adultului.

Ghidul OpenAI pentru minori cere implementarea Zero Data Retention înainte de prelucrarea prin API a datelor personale ale unui copil sub 13 ani sau vârsta aplicabilă de consimțământ digital. Aplicația nu presupune că `store=False` înseamnă ZDR. Integrarea rămâne limitată la date didactice anonimizate și nu permite transmiterea liberă de date personale. Adultul verifică cerințele legale și condițiile propriului cont înainte de activare. Explicațiile sunt filtrate local pentru conținut neadecvat, cereri de date personale, linkuri, markup executabil și dezvăluirea prematură a rezultatului.

Generarea matematică folosește șabloane cu parametri verificați și răspunsuri calculate exact. Exercițiile sunt reconstruite și comparate de validator înainte de afișare. Pentru limba română există contexte și variante verificate, la competențe de vocabular, gramatică, ortografie și lectură. Modelul poate propune parametri ori selecții de context, iar aplicația construiește textul din material verificat. La competențele complexe fără validare locală se utilizează banca de exerciții și se poate solicita verificare de adult.

Cota zilnică este rezervată tranzacțional în SQLite înainte de fiecare cerere, inclusiv încercări repetate. Se înregistrează numărul de tokeni, starea, versiunea promptului, modelul și costul estimat pe baza tarifelor configurate. Un buget pozitiv fără tarife configurate blochează cererile externe și activează alternativa locală. Estimarea costului nu este o factură a furnizorului. Explicațiile corecte obișnuite sunt locale. Serviciul pentru explicații generice are un cache SQLite limitat, bazat numai pe conținutul verificat, model și versiunea promptului; feedbackul personalizat nu este reutilizat.

## Teste automate fără conexiune

```bash
python3 -m unittest discover -s tests -p test_ai.py -v
```

Testele verifică exemplele și schema, separarea setului de evaluare, calculele exacte, respingerea expresiilor nesigure, filtrarea datelor, validarea feedbackului și acțiunilor, cote, indisponibilitatea serviciului, furnizorul simulat și generarea de exerciții în ambele discipline.

## Compararea live a prompturilor și modelelor

Este necesară o cheie validă pentru cont, setată în variabila de mediu `OPENAI_API_KEY`; nu se transmite nicio dată de elev. Evaluează aceleași exerciții sintetice pentru mai multe modele alese de adult și variantele `zero_shot`, `few_shot`.

```bash
python3 -m backend.app.services.ai.evaluation \
  --models IDENTIFICATOR_MODEL_A IDENTIFICATOR_MODEL_B \
  --variants zero_shot few_shot \
  --input-price TARIF_INTRARE --output-price TARIF_IEȘIRE --budget BUGET_USD \
  --output evaluare-ai.json
```

Tarifele sunt USD per milion de tokeni și trebuie obținute din tarifele furnizorului pentru modelele comparate. Pentru tarife diferite rulează separat fiecare model. Rezultatul JSON include rata conformității cu schema, validarea regulilor aplicației, corespondența diagnosticului cu eticheta verificată, prudența, dezvăluirea prematură, latența individuală/medie și costul estimat. Câmpurile de evaluare umană sunt goale inițial. Un evaluator adult acordă note 1–5 pentru adecvare la clasa a IV-a, calitatea limbii române, utilitate și validitatea matematică, apoi analizează rezultatele pe tipuri de greșeli. Categoriile diagnostice acceptabile pot fi echivalente semantic, deci rata automată este orientativă. Nu s-au rulat comparații live fără cheie configurată.

## Documentație oficială consultată

- [OpenAI Responses API](https://developers.openai.com/api/reference/responses/overview)
- [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- [Conversation state](https://developers.openai.com/api/docs/guides/conversation-state)
- [Under-18 API guidance](https://developers.openai.com/api/docs/guides/safety-checks/under-18-api-guidance)
