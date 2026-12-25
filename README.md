# Raisa

Aplicație locală pentru învățare și pregătire la matematică și limba și literatura română, clasele a III-a și a IV-a, cu extinderi pentru admiterea în clasa a V-a și concursuri.

Interfața elevului cuprinde **Teorie**, **Teste** și **Probleme și exerciții**. Progresul, setările tutorelui AI și evaluarea manuală a răspunsurilor deschise sunt disponibile în zona pentru adulți.

## Instalare și pornire

Necesită Python 3.11+ și un navigator modern. Nu este necesar Node.js pentru rulare. În terminal, din directorul proiectului:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.template .env
chmod 600 .env
python -m backend
```

Deschide [http://127.0.0.1:8000](http://127.0.0.1:8000). La prima pornire, serverul generează și afișează în terminal un cod de acces pentru adulți. Îl poți stabili și folosind `RAISA_ADMIN_PIN` în fișierul `.env`. Codul este salvat sub formă de hash, iar accesul în zona adultului expiră după o oră. Dacă ai pierdut codul, stabilește unul nou în `.env` și repornește serverul.

```bash
python -m backend --port 8080 --db .data/raisa.sqlite3
```

Aplicația este proiectată pentru un singur elev, pe un calculator de familie, și pornește pe interfața locală. Pentru utilizarea de la distanță, administratorul trebuie să asigure autentificarea, HTTPS și izolarea datelor (de exemplu, un tunel autentificat către calculatorul local). Nu publica direct baza de date sau serverul pe internet.

## Găzduire pe Vercel

Proiectul include aplicația Flask pentru Vercel, pe lângă serverul local. Versiunea online folosește un proiect protejat cu un cod de acces al familiei și o bază PostgreSQL persistentă (de exemplu, Neon din Vercel Marketplace). Conectează depozitul GitHub la Vercel și configurează în Production următoarele variabile:

| Variabilă | Rol |
| --- | --- |
| `DATABASE_URL` | Conexiune PostgreSQL, furnizată de integrarea de baze de date |
| `RAISA_ACCESS_CODE` | Codul privat de acces al familiei |
| `RAISA_REQUIRE_FAMILY_ACCESS` | `true` pentru acces cu cod de familie sau `false` pentru acces public la zona elevului |
| `RAISA_ADMIN_PIN` | Codul separat pentru Spațiul adultului |
| `RAISA_SESSION_SECRET` | Secret aleatoriu lung pentru semnarea sesiunilor |
| `OPENAI_API_KEY` | Cheia OpenAI, configurată exclusiv ca secret Vercel |
| `OPENAI_MODEL` | Modelul AI ales |
| `AI_GRADING_ENABLED` | `true` pentru evaluarea AI a textelor scrise |

Cheile și codurile private se introduc prin setările Vercel, niciodată în fișierele Git. Baza online pornește cu banca de exerciții și un profil de progres nou. Dacă activezi accesul public, vizitatorii folosesc profilul comun de progres și cota AI; Spațiul adultului necesită în continuare PIN-ul separat. Fotografiile mai mari sunt comprimate în browser; pentru PDF sau mai multe atașamente, limita versiunii online este de aproximativ 3 MB de fișiere per cerere, din cauza dimensiunii maxime a solicitărilor Vercel. Poți analiza paginile separat.

## Cum se folosește

- **Teorie**. Alege disciplina și capitolul. Lecțiile conțin explicații, concepte, exemple rezolvate, reprezentări vizuale, exerciții de înțelegere și legături spre exerciții adaptive.
- **Probleme și exerciții**. Alege o temă, nivelul sau dificultatea automată și eventual pregătirea pentru o admitere/concurs. Lucrează câte un exercițiu și folosește indiciul când ai nevoie. Un răspuns corect independent contribuie mai mult la consolidare decât o reîncercare asistată. După greșeli repetate, aplicația arată metoda și caută un exercițiu echivalent sau o competență prealabilă.
- **Rezolvare pe hârtie**. La răspunsurile scrise, inclusiv în teste, poți atașa fotografii, PDF, DOCX ori TXT sau poți folosi camera dispozitivului. Agentul OCR extrage textul din imagini și PDF-uri prin modelul AI configurat; textul din Word și TXT este citit local. Rezolvarea extrasă apare în câmpurile de răspuns, unde poate fi verificată și editată înainte de corectare. Atașamentele sunt limitate la 3 fișiere, 20 MB în total și cel mult 10 pagini sau imagini vizuale. Atașează doar rezolvarea, fără date personale.
- **Geometrie**. Întrebările au reprezentări cu figuri, dimensiuni, rețele de pătrățele și corpuri geometrice, inclusiv în simulări și la generarea de exerciții noi de perimetru și arie.
- **Teste**. Configurează un test personalizat sau alege o simulare din catalog. Răspunsurile se salvează în timpul lucrului, iar analiza apare după predare. Simulările cu format istoric verificat au punctajul propriu, consemnat în catalog și în sursele de cercetare.
- **Zona adulților**. Introdu codul de acces pentru a consulta competențele, testele și utilizarea AI, a verifica punctajele pe baza baremului și a exporta sau șterge istoricul.

## Configurarea tutorelui AI

Aplicația funcționează local fără cheie API. Pentru conexiune, configurează aceste valori în `.env` sau în zona adultului:

```dotenv
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-nano
AI_TUTOR_ENABLED=true
AI_GENERATION_ENABLED=true
AI_DAILY_REQUEST_LIMIT=100
RAISA_ADMIN_PIN=
```

Modelul implicit este `gpt-4.1-nano`. Poți alege orice model disponibil pentru contul tău care acceptă Responses API și rezultate structurate. În zona adulților poți regla efortul de raționament, tokenurile de ieșire, timpul de răspuns, reîncercările, limita zilnică, prețurile estimate pe milion de tokenuri, bugetul și activarea evaluării răspunsurilor deschise sau generării de exerciții. Costul este o estimare bazată pe prețurile introduse de administrator. Bugetul pozitiv necesită prețuri configurate. Butonul de testare a conexiunii efectuează o solicitare tehnică fără date educaționale ale elevului.

Răspunsurile numerice în formate echivalente (de exemplu `5 lei și 25 de bani` pentru `525` bani) sunt verificate local. Dacă este necesară interpretarea unei formulări numerice în cuvinte, modelul configurat primește vocabularul educațional filtrat și returnează o valoare numerică, pe care aplicația o compară prin aritmetică exactă cu soluția exercițiului. Funcția este disponibilă atât la exerciții, cât și la teste.

Cheia este citită pe server din variabila de mediu sau din fișierul privat `.data/openai-key` (permisiuni 0600). Variabila de mediu are prioritate. Nu este disponibilă prin API-ul de citire a setărilor. Fișierul `.env` și datele locale sunt excluse din controlul versiunilor.

### Confidențialitate și punctaje

Tutorele primește un context educațional filtrat, construit din întrebări verificate, răspunsuri matematice/variante permise, informații pedagogice și progres agregat relevant. Când adultul activează evaluarea AI a răspunsurilor deschise, textul răspunsului la limba română poate fi trimis pentru punctaj pe criterii și feedback, după verificarea locală a indicatorilor de date personale. Filtrul local nu poate recunoaște toate datele personale; elevul trebuie să folosească exemple imaginare, fără informații de identificare. Răspunsurile care nu trec filtrul sunt disponibile pentru evaluarea locală de către adult. Folosește funcția de evaluare AI numai în condițiile aplicabile furnizorului și ghidului pentru utilizatori sub 18 ani. Documentația tehnică este în `docs/ai-evaluation.md`.

Punctajul calculat local, punctajul în curs de verificare, estimările AI și punctajul verificat de adult au semnificații distincte. Un barem care include raționamentul sau o compunere poate necesita verificare manuală, iar punctele încă neevaluate rămân în așteptare. Simulările din bancă sunt materiale de pregătire, etichetate cu proveniența lor.

## Dezvoltare

- `knowledge/curriculum.json`, `knowledge/exercises.json`, `knowledge/tests.json` (dacă există) — conținut local cu identificatori stabili, lecții, condiții prealabile, exerciții, soluții și proveniență.
- `knowledge/research.md` — cercetare curriculară, admitere, evaluare și concursuri, cu surse și limite de verificare.
- `backend/app/application.py` — selecție, sesiuni, evaluare, progres și teste.
- `backend/app/learning/` — aritmetică exactă, evaluare locală, stăpânirea competențelor, remediere și recapitulare.
- `backend/app/knowledge/` — încărcare, relații între competențe și regăsire de context din SQLite.
- `backend/app/services/ai/` — integrarea SDK OpenAI, filtre, scheme Pydantic, prompturi versionate, generare și validare, monitorizarea utilizării.
- `frontend/` — interfață în limba română, HTML/CSS/JavaScript servit local de backend.
- `tests/` — verificări automate.

Pentru modificări de conținut folosește identificatori noi pentru întrebări noi și păstrează identificatorii competențelor existente. Verifică toate referințele către condiții prealabile, lecții și exerciții. Datele de lucru sunt salvate implicit în `.data/raisa.sqlite3`, în modul WAL. Înainte de copierea manuală a bazei de date oprește aplicația, sau folosește exportul din zona adultului. Pentru a porni cu o bază nouă, specifică un alt fișier folosind `--db`.

## Testare

```bash
python -m unittest discover -s tests -p 'test_application.py' -v
python -m unittest discover -s tests -p 'test_http_routes.py' -v
python -m unittest discover -s tests -p 'test_content.py' -v
python -m pip install pytest
python -m pytest -q
node --check frontend/app.js
```

Pentru testele interfeței, rulează `npm install` și `npm test` în `frontend/`. Aceste teste de dezvoltare folosesc JSDOM și un contract API simulat; aplicația nu are dependențe JavaScript în timpul rulării.

Testele automatizate includ ambele discipline, feedback local și AI simulat, refacerea după întreruperea serviciului AI, remediere, predare de test, răspunsuri duplicate, persistență, aritmetică și filtrarea inputurilor. Testarea reală a unui model necesită cheia proprie și poate avea costuri; consultă documentația evaluării AI pentru opțiuni.

## Surse tehnice

- [Documentația oficială OpenAI](https://developers.openai.com/api/docs/)
- [Responses API](https://developers.openai.com/api/reference/responses/overview)
- [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- [Gestionarea stării conversaționale](https://developers.openai.com/api/docs/guides/conversation-state)
- [Ghidul OpenAI pentru utilizatorii sub 18 ani](https://developers.openai.com/api/docs/guides/safety-checks/under-18-api-guidance)
