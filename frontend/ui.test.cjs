const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const { JSDOM } = require('jsdom');

const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const script = fs.readFileSync(path.join(__dirname, 'app.js'), 'utf8');

function subject(id, name) {
  const lesson = {
    id: `${id}.lesson`, title: `Lecție ${name}`, explanation: 'Explicație',
    definitions: ['Regulă'], visuals: [{ type: 'fraction', numerator: 1, denominator: 4 }],
    worked_examples: [{ question: 'Exemplu', steps: ['Rezolvare'], answer: 4 }],
    common_mistakes: ['Greșeală'], strategies: ['Strategie'],
    comprehension: ['Încercare'], challenges: ['Provocare'],
  };
  const competency = { id: `${id}.competency`, title: `Competență ${name}`, prerequisites: [], lessons: [lesson] };
  return { id, name, chapters: [{ id: `${id}.chapter`, title: 'Capitol', topics: [{ id: `${id}.topic`, title: 'Temă', competencies: [competency] }] }] };
}

const curriculum = { subjects: [subject('math', 'Matematică'), subject('romanian', 'Limba și literatura română')] };

function question(subjectId, id) {
  const math = subjectId === 'math';
  return {
    id, subject: subjectId, topic: `${subjectId}.topic`, competency: `${subjectId}.competency`, difficulty: 2,
    question: math ? 'Cât este 4 + 5?' : 'Scrie un sinonim pentru vesel.',
    answer_type: math ? 'number' : 'short_text',
  };
}

function expected(question) {
  return question.subject === 'math' ? '9' : 'bucuros';
}

function fixture({ coded = false, url = 'http://127.0.0.1:8000', storage = {}, fetchOverride = null } = {}) {
  const dom = new JSDOM(html, { url, runScripts: 'outside-only' });
  const window = dom.window;
  const document = window.document;
  for (const [key, value] of Object.entries(storage)) window.localStorage.setItem(key, value);
  window.scrollTo = () => {};
  window.confirm = () => true;
  let activeQuestion = question('math', 'q0');
  let lastFeedback = null, lastAttempt = null, lastHint = null;
  let testQuestions = [];
  let testStartedAt = null, testSubmitted = false;
  let answers = {};
  let counter = 0;
  let attempts = 0;
  let practiceReviews = [{ id: 1, question: { ...question('romanian', 'r-question'), answer_type: 'composition', question: 'Scrie un text scurt.' }, answer: 'Un text <img src=x onerror=alert(1)>.', reasoning: '', rubric: [{ description: 'Respectarea cerinței', max_points: 1 }], solution: ['Respectă cerința.'] }];
  const requests = [];

  function results() {
    const review = testQuestions.map(q => ({
      question: q, answer: answers[q.id]?.answer,
      correct: answers[q.id]?.answer === expected(q),
      points: answers[q.id]?.answer === expected(q) ? 1 : 0,
      max_points: 1, feedback: 'Explicație', solution: ['Soluție'],
      competency: q.competency, lesson_id: `${q.subject}.lesson`,
    }));
    if (coded) {
      return { session_id: 'b', title: 'Test codificat', scoring_method: 'codes', score_kind: 'coded_assessment', review: review.map(item => ({ ...item, assessment_code: item.correct ? '10' : '79', allowed_codes: { '10': 'Răspuns corect', '79': 'Răspuns incorect' } })), weak_competencies: [], pending_count: 0 };
    }
    return {
      session_id: 'b', title: 'Test', score: review.reduce((sum, item) => sum + item.points, 0), max_points: review.length,
      score_kind: 'local_verified', review, weak_competencies: review.filter(item => !item.correct).map(item => item.competency),
    };
  }

  window.fetch = async (url, options = {}) => {
    const body = options.body ? JSON.parse(options.body) : {};
    requests.push({ url, method: options.method, body });
    let data;
    if (url === '/api/curriculum') data = curriculum;
    else if (url === '/api/tests') data = { tests: [{ id: 'sample', title: 'Simulare școală', type: 'admission', subject: 'mixed', duration_minutes: 10 }] };
    else if (url === '/api/progress') data = { total_attempts: attempts, correct_attempts: 1, completed_tests: 1, studied_lessons: 1 };
    else if (url === '/api/progress/competencies') data = { competencies: curriculum.subjects.map(s => ({ id: `${s.id}.competency`, title: `Competență ${s.name}`, subject: s.id, mastery: 0.5, status: 'În dezvoltare' })) };
    else if (url.startsWith('/api/lessons/')) data = curriculum.subjects.find(s => url.endsWith(`${s.id}.lesson`)).chapters[0].topics[0].competencies[0].lessons[0];
    else if (url === '/api/practice/start') {
      activeQuestion = question(body.subject, `q${++counter}`);
      lastFeedback = lastAttempt = lastHint = null;
      data = { session_id: 'a', question: activeQuestion, question_number: counter };
    } else if (url === '/api/practice/a') {
      data = { session_id: 'a', question: activeQuestion, question_number: counter, last_feedback: lastFeedback, last_attempt: lastAttempt, last_hint: lastHint };
    } else if (url.endsWith('/next')) {
      activeQuestion = question(activeQuestion.subject, `q${++counter}`);
      lastFeedback = lastAttempt = lastHint = null;
      data = { session_id: 'a', question: activeQuestion, question_number: counter };
    } else if (url.endsWith('/retry')) data = { session_id: 'a', question: activeQuestion };
    else if (url.endsWith('/hint')) data = lastHint = { hint: 'Un indiciu util.', can_retry: true };
    else if (url.endsWith('/ocr')) {
      const q = testQuestions.find(item => item.id === body.question_id) || activeQuestion;
      data = { question_id: q.id, text: expected(q), answer: expected(q), reasoning: '', unclear: false, ai_used: true };
    }
    else if (url.endsWith('/answer')) {
      attempts++;
      const correct = body.answer === expected(activeQuestion);
      data = { correct, feedback: correct ? 'Foarte bine!' : 'Mai gândește-te.', explanation: correct ? 'Corect.' : '', can_retry: !correct, recommended_next_action: correct ? 'next_question' : 'retry' };
      lastFeedback = data; lastAttempt = { answer: body.answer, reasoning: body.reasoning, submission_id: body.submission_id };
    } else if (url === '/api/tests/start') {
      testQuestions = [question(body.subject, 't1'), question(body.subject, 't2')];
      answers = {}; testStartedAt = new Date().toISOString(); testSubmitted = false;
      data = { session_id: 'b', title: 'Test de recapitulare', subject: body.subject, questions: testQuestions, answers, duration_minutes: 30, started_at: testStartedAt };
    } else if (url === '/api/tests/b') {
      data = { session_id: 'b', title: 'Test de recapitulare', subject: testQuestions[0].subject, questions: testQuestions, answers, duration_minutes: 30, started_at: testStartedAt, submitted: testSubmitted };
    } else if (url === '/api/tests/b/answers') {
      answers[body.question_id] = { answer: body.answer, reasoning: body.reasoning };
      data = { ok: true };
    } else if (url === '/api/admin/tests/b') {
      data = results();
      data.review[1].correct = null;
      data.review[1].points = null;
      data.review[1].rubric = [{ description: 'Argumentare', max_points: 1 }];
      if (coded) data.review[1].assessment_code = null;
    } else if (['/api/tests/b/submit', '/api/tests/b/results'].includes(url)) { if (url.endsWith('/submit')) testSubmitted = true; data = results(); }
    else if (url.endsWith('/analysis')) data = { feedback: 'Răspuns analizat', hint: 'Indiciu' };
    else if (url === '/api/admin/login') data = { token: 'test-token' };
    else if (url === '/api/admin/settings') data = { enabled: true, provider: 'openai', model: '', key_configured: false, review_intervals: [1, 3, 7, 14, 30] };
    else if (url === '/api/admin/ai/usage') data = { requests: 0, input_tokens: 0, output_tokens: 0, estimated_cost_usd: 0 };
    else if (url === '/api/admin/tests') data = { tests: [{ id: 'b', title: 'Test', score: 1, max_points: 2, score_kind: coded ? 'coded_assessment' : 'local_verified' }] };
    else if (url === '/api/admin/practice-reviews') data = { reviews: practiceReviews };
    else if (url === '/api/admin/practice-reviews/1' && options.method === 'PUT') { practiceReviews = []; data = { ok: true }; }
    else if (url === '/api/admin/tests/b/grade' && options.method === 'PUT') data = { ok: true };
    else throw Error(`Cerere neașteptată: ${url}`);
    return { ok: true, json: async () => data };
  };
  if (fetchOverride) window.fetch = fetchOverride;

  const wait = (ms = 40) => new Promise(resolve => setTimeout(resolve, ms));
  const exactText = (selector, text) => [...document.querySelectorAll(selector)].find(node => node.textContent.trim() === text);
  async function click(selector, text) {
    const target = exactText(selector, text);
    assert(target, `Lipsește ${text}`);
    target.click();
    await wait();
  }
  function fill(selector, value) {
    const node = document.querySelector(selector);
    assert(node, `Lipsește câmpul ${selector}`);
    node.value = value;
    node.dispatchEvent(new window.Event('input', { bubbles: true }));
  }
  function visible(text) { assert(document.querySelector('#content').textContent.includes(text), `Lipsește textul ${text}`); }
  async function navigate(hash) { window.location.hash = hash; await wait(80); }
  window.eval(`${script}\nwindow.testAnswerControl = answerControl;`);
  return { dom, window, document, requests, wait, click, fill, visible, navigate };
}

for (const [subjectId, name, answer] of [['math', 'Matematică', '9'], ['romanian', 'Limba și literatura română', 'bucuros']]) {
  test(`Fluxul elevului și al adultului: ${name}`, async () => {
    const ui = fixture();
    try {
      await ui.wait(100);
      ui.visible('Hai să învățăm împreună!');
      assert.equal(ui.document.querySelectorAll('.primary-nav a').length, 3);
      await ui.navigate('#/teorie');
      if (subjectId !== 'math') await ui.click('.subject-tabs button', name);
      ui.visible(`Lecție ${name}`);
      assert(ui.document.querySelector('.bar-model'));
      await ui.click('a', 'Exersează această lecție →');
      ui.visible('Competența aleasă');
      await ui.click('button', 'Începe exercițiile →');
      assert.equal(ui.document.querySelectorAll('.question-text').length, 1);
      await ui.click('button', 'Am nevoie de un indiciu');
      ui.visible('Un indiciu util.');
      ui.fill('.question-form input[type=text]', '0');
      await ui.click('button', 'Verifică răspunsul');
      ui.visible('Mai gândește-te.');
      ui.fill('.question-form input[type=text]', answer);
      await ui.click('button', 'Încearcă din nou');
      ui.visible('Foarte bine!');
      await ui.click('button', 'Următorul exercițiu →');
      ui.visible('Exercițiul 2');
      await ui.navigate('#/teste');
      ui.visible('Configurează un test');
      await ui.click('button', 'Începe testul →');
      ui.visible('Exercițiul 1 din 2');
      assert.equal(ui.document.querySelector('.feedback'), null);
      ui.fill('.question-form input[type=text]', answer);
      await ui.click('button', 'Următorul →');
      ui.visible('Exercițiul 2 din 2');
      ui.fill('.question-form input[type=text]', '0');
      await ui.click('button', 'Predă testul');
      ui.visible('1 / 2 puncte');
      assert.equal(ui.requests.filter(request => request.url === '/api/tests/b/answers').length, 2);
      await ui.click('button', 'Analizează răspunsul');
      ui.visible('Răspuns analizat');
      await ui.navigate('#/adult');
      ui.visible('Acces pentru adulți');
      ui.fill('input[type=password]', 'test');
      await ui.click('button', 'Autentificare');
      ui.visible('Configurarea tutorului AI');
      ui.visible('Istoricul testelor');
      ui.visible('Respectarea cerinței');
      ui.visible('<img src=x onerror=alert(1)>');
      assert.equal(ui.document.querySelector('#content img'), null);
      ui.fill('.practice-review-form select', 'partial');
      ui.fill('.practice-review-form textarea', 'Mai adaugă un exemplu.');
      await ui.click('button', 'Salvează evaluarea exercițiului');
      ui.visible('Nu sunt răspunsuri deschise de evaluat.');
      const gradeRequest = ui.requests.find(request => request.url === '/api/admin/practice-reviews/1');
      assert.deepEqual(gradeRequest.body, { assessment: 'partial', feedback: 'Mai adaugă un exemplu.' });
      await ui.click('button', 'Deschide');
      ui.visible('Salvează evaluarea');
    } finally { ui.dom.window.close(); }
  });
}

test('Formatele de răspuns acceptate', async () => {
  const ui = fixture();
  try {
    await ui.wait(100);
    const make = (answer_type, extra = {}) => ui.window.testAnswerControl({ id: 'z', subject: 'math', answer_type, ...extra });
    for (const [type, answer] of [['number', '42'], ['fraction', '3/4'], ['short_text', 'copac'], ['fill_blank', 's-a'], ['reasoning', 'Am împărțit.'], ['multi_step', '1. Citire\n2. Calcul'], ['reading', 'Pentru că ploua.'], ['grammar', 'substantiv'], ['composition', 'O poveste scurtă']]) {
      const control = make(type);
      control.wrapper.querySelector('input, textarea').value = answer;
      assert.equal(control.value().answer, answer);
    }
    const single = make('multiple_choice', { options: ['A', 'B'] });
    single.wrapper.querySelectorAll('input')[1].checked = true;
    assert.equal(single.value().answer, 'B');
    const multiple = make('multiple_select', { options: ['A', 'B', 'C'] });
    multiple.wrapper.querySelectorAll('input')[0].checked = true;
    multiple.wrapper.querySelectorAll('input')[2].checked = true;
    assert.deepEqual(Array.from(multiple.value().answer), ['A', 'C']);
    const matching = make('matching', { matching_left: ['dreapta', 'sus'], matching_right: ['jos', 'stânga'] });
    const matches = matching.wrapper.querySelectorAll('select');
    matches[0].value = 'stânga'; matches[1].value = 'jos';
    assert.deepEqual(JSON.parse(JSON.stringify(matching.value().answer)), { dreapta: 'stânga', sus: 'jos' });
    const ordering = make('ordering', { options: ['3', '1', '2'] });
    const selects = ordering.wrapper.querySelectorAll('select');
    ['1', '2', '3'].forEach((value, i) => { selects[i].value = value; });
    assert.deepEqual(Array.from(ordering.value().answer), ['1', '2', '3']);
  } finally { ui.dom.window.close(); }
});

test('Reîncărcarea păstrează lecția, răspunsul netrimis, exercițiul și poziția în test', async () => {
  let ui = fixture();
  async function reload(url = ui.window.location.href) {
    const storage = Object.fromEntries(Object.keys(ui.window.localStorage).map(key => [key, ui.window.localStorage.getItem(key)]));
    const fetchOverride = ui.window.fetch;
    ui.dom.window.close();
    ui = fixture({ url, storage, fetchOverride });
    await ui.wait(100);
  }
  try {
    await ui.wait(100);
    await ui.navigate('#/teorie');
    await ui.click('.subject-tabs button', 'Limba și literatura română');
    assert.equal(ui.window.location.hash, '#/teorie/romanian.lesson');
    await reload();
    ui.visible('Lecție Limba și literatura română');
    await ui.click('a', 'Exersează această lecție →');
    await ui.click('button', 'Începe exercițiile →');
    assert.equal(ui.window.location.hash, '#/exercitii/a');
    ui.fill('.question-form input[type=text]', 'bucuros');
    await reload();
    assert.equal(ui.document.querySelector('.question-form input[type=text]').value, 'bucuros');
    await ui.click('button', 'Verifică răspunsul');
    await reload();
    ui.visible('Foarte bine!');
    assert(ui.document.querySelector('.question-form input[type=text]').disabled);
    await ui.click('button', 'Următorul exercițiu →');
    await reload('http://127.0.0.1:8000');
    ui.visible('Exercițiul 2');
    assert.equal(ui.window.location.hash, '#/exercitii/a');
    await ui.navigate('#/teste');
    await ui.click('button', 'Începe testul →');
    assert.equal(ui.window.location.hash, '#/teste/b');
    ui.fill('.question-form input[type=text]', 'bucuros');
    await ui.click('button', 'Următorul →');
    ui.fill('.question-form input[type=text]', 'bucuros');
    // Simulate reload before the delayed network autosave can run.
    await reload();
    ui.visible('Exercițiul 2 din 2');
    assert.equal(ui.document.querySelector('.question-form input[type=text]').value, 'bucuros');
    await ui.click('button', 'Predă testul');
    ui.visible('2 / 2 puncte');
    await reload();
    ui.visible('2 / 2 puncte');
  } finally { ui.dom.window.close(); }
});

test('Atașarea răspunsului pregătește textul pentru corectare și salvarea testului', async () => {
  const ui = fixture();
  const upload = async () => {
    const picker = ui.document.querySelector('.ocr-panel input[type=file]');
    assert(picker);
    const file = new ui.window.File(['Răspuns: 9'], 'rezolvare.txt', { type: 'text/plain' });
    Object.defineProperty(picker, 'files', { value: [file], configurable: true });
    picker.dispatchEvent(new ui.window.Event('change', { bubbles: true }));
    await ui.wait(100);
  };
  try {
    await ui.wait(100);
    await ui.navigate('#/exercitii');
    await ui.click('button', 'Începe exercițiile →');
    ui.visible('Atașează documente');
    ui.visible('Fă o poză');
    ui.fill('.question-form input[type=text]', '5');
    await upload();
    assert.equal(ui.document.querySelector('.question-form input[type=text]').value, '5');
    await ui.click('button', 'Folosește textul extras');
    assert.equal(ui.document.querySelector('.question-form input[type=text]').value, '9');
    await ui.click('button', 'Verifică răspunsul');
    ui.visible('Foarte bine!');
    assert.equal(ui.document.querySelector('.ocr-panel'), null);
    const ocrRequest = ui.requests.find(request => request.url === '/api/practice/a/ocr');
    assert.equal(ocrRequest.body.files[0].name, 'rezolvare.txt');
    const answerRequest = ui.requests.find(request => request.url === '/api/practice/a/answer');
    assert.equal(answerRequest.body.answer, '9');
    assert(!('files' in answerRequest.body));

    await ui.navigate('#/teste');
    await ui.click('button', 'Începe testul →');
    await upload();
    assert.equal(ui.document.querySelector('.question-form input[type=text]').value, '9');
    await ui.click('button', 'Următorul →');
    assert(ui.requests.some(request => request.url === '/api/tests/b/ocr'));
    assert(ui.requests.some(request => request.url === '/api/tests/b/answers' && request.body.answer === '9'));
    const choice = ui.window.testAnswerControl({ id: 'choice', subject: 'math', answer_type: 'multiple_choice', options: ['A', 'B'] }, null, '', false, '/practice/a/ocr');
    assert.equal(choice.wrapper.querySelector('.ocr-panel'), null);
  } finally { ui.dom.window.close(); }
});

test('Camera capturează o fotografie și eliberează fluxul video după OCR', async () => {
  const ui = fixture();
  try {
    await ui.wait(100);
    await ui.navigate('#/exercitii');
    await ui.click('button', 'Începe exercițiile →');
    let stopped = false;
    Object.defineProperty(ui.window.navigator, 'mediaDevices', { value: {
      getUserMedia: async () => ({ getTracks: () => [{ stop: () => { stopped = true; } }] }),
    }, configurable: true });
    ui.window.HTMLCanvasElement.prototype.getContext = () => ({ drawImage() {} });
    ui.window.HTMLCanvasElement.prototype.toBlob = callback => callback(new ui.window.Blob(['synthetic image'], { type: 'image/jpeg' }));
    const video = ui.document.querySelector('.ocr-camera video');
    Object.defineProperty(video, 'videoWidth', { value: 640 });
    Object.defineProperty(video, 'videoHeight', { value: 480 });
    await ui.click('button', 'Fă o poză');
    assert.equal(ui.document.querySelector('.ocr-camera').hidden, false);
    await ui.click('button', 'Capturează fotografia');
    await ui.wait(100);
    assert(stopped);
    assert.equal(ui.document.querySelector('.ocr-camera').hidden, true);
    assert.equal(ui.document.querySelector('.question-form input[type=text]').value, '9');
    assert.equal(ui.requests.find(request => request.url === '/api/practice/a/ocr').body.files[0].name, 'fotografie.jpg');
  } finally { ui.dom.window.close(); }
});


test('Evaluare națională pe coduri și verificare de către adult', async () => {
  const ui = fixture({ coded: true });
  try {
    await ui.wait(100);
    await ui.navigate('#/teste');
    await ui.click('button', 'Începe testul →');
    ui.fill('.question-form input[type=text]', '9');
    await ui.click('button', 'Următorul →');
    ui.fill('.question-form input[type=text]', '0');
    await ui.click('button', 'Predă testul');
    ui.visible('Rezultate pe coduri');
    ui.visible('Cod 10');
    ui.visible('Cod 79');
    assert.equal(ui.document.querySelector('.progress-track'), null);
    assert.equal(ui.document.querySelectorAll('.code-pill').length, 2);
    await ui.navigate('#/adult');
    ui.fill('input[type=password]', 'test');
    await ui.click('button', 'Autentificare');
    ui.visible('Evaluare pe coduri');
    await ui.click('button', 'Deschide');
    ui.visible('În așteptarea evaluării');
    ui.fill('.question-form select', '10');
    await ui.click('button', 'Salvează evaluarea');
    const gradeRequest = ui.requests.find(request => request.url === '/api/admin/tests/b/grade');
    assert.equal(gradeRequest.body.assessment_code, '10');
    assert(!('points' in gradeRequest.body));
  } finally { ui.dom.window.close(); }
});
