# Interfața Raisa

Aplicația studentului este servită direct de backend, din `index.html`, `styles.css` și `app.js`. Nu este necesar un pas de compilare și nu sunt necesare pachete JavaScript pentru utilizarea obișnuită.

## Teste de interfață

Pentru a rula local verificările de interfață pe Node.js 18+, instalează dependența de dezvoltare:

```bash
cd frontend
npm install
npm test
```

Testele folosesc JSDOM și simulează contractul API. Ele parcurg lecții, exerciții adaptative cu încercări repetate, indicii, teste cu salvare automată, raportul adultului, evaluarea răspunsurilor deschise, rezultatele pe coduri și formatele de răspuns, atât la matematică, cât și la limba română. Nu este necesară o cheie API.

Verificarea serviciilor reale și a persistenței se efectuează prin testele backend descrise în documentația principală.
