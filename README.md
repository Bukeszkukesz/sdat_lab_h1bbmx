# sdat_lab_h1bbmx

Szoftverfejlesztés és tervezés – laborgyakorlat: kvízjáték TDD-vel.  
A feladat leírása: [QUIZ_PROJECT.md](QUIZ_PROJECT.md).

## Oktatói utasítás (aláírás feltétele)

> Tisztelt Hallgatók!
>
> Ahogy azt a Szofverfejlesztés és tervezés tárgy teljesítésével kapcsolatban november 17-én a fórumon is jeleztem, az aláírás feltétele, hogy mindenki megossza velem egy GitHub-on a laborgyakorlat legalább első két fázisának megoldását, a pytest-futások naplóival együtt.
>
> Mivel az aláírást csak ezen a héten tudom megadni, kérem, hogy a repository linkjét legkésőbb holnap délig küldjék el nekem.

## A megoldás állapota

| Fázis | Mappa | Állapot | Tesztek |
| --- | --- | --- | --- |
| Stage 1 – alap kvíz | [stage_one/](stage_one/) | kész | 17 teszt (`pytest`) |
| Stage 2 – kérdések JSON-fájlból, súlyozott pontszám | [stage_two/](stage_two/) | kész | 20 teszt (`pytest` / `unittest`) |
| Stage 3 – körök, keverés, időmérés, adaptív súlyok | [stage_three/](stage_three/) | kész | 18 teszt (`pytest` / `unittest`) |

### Stage 1

- [stage_one/quiz.py](stage_one/quiz.py): 5 beépített kérdés (`QUESTIONS`), kis- és nagybetű-, valamint szóközfüggetlen válaszellenőrzés (`is_correct_answer`), pontszámítás (`calculate_score`), a játékmenet (`play_quiz`) injektálható I/O függvényekkel.
- [stage_one/tests/test_quiz.py](stage_one/tests/test_quiz.py): kérdésadatok és A–D opciók ellenőrzése, helyes/hibás/üres/érvénytelen válaszok, kis-nagybetű és szóköz normalizálás, pontszámítás, teljes kérdésfolyam (`unittest.mock.Mock` alapú I/O-val).

### Stage 2

- [stage_two/loader.py](stage_two/loader.py): JSON betöltés és szigorú validálás (`load_questions`, `validate_question`); hiba esetén `QuizDataError` érthető hibaüzenettel (hiányzó vagy olvashatatlan fájl, hibás JSON, kevesebb mint 5 kérdés, hiányzó mezők, üres kérdésszöveg vagy opció, nem pontosan 4 opció, nem A–D címkék, érvénytelen `correct_answer`, nem támogatott `difficulty`). Hibás kérdést nem hagy ki csendben és nem helyettesít alapértékkel.
- [stage_two/quiz.py](stage_two/quiz.py): válasz-normalizálás (`normalize_answer`, `is_correct`), nehézségi súlyozás (`easy = 1`, `medium = 2`, `hard = 3` – `weight_of`), súlyozott pontszám és felfelé kerekített százalék számítása (`weighted_score`), játékmenet (`run_quiz`) és parancssori belépési pont (`main`). Alapértelmezett kérdésfájl: [quiz_questions.json](quiz_questions.json) (64 kérdés), más fájl parancssori argumentumként adható meg.
- Tesztek: [test_loader.py](stage_two/tests/test_loader.py) (`TemporaryDirectory` alapú ideiglenes fájlokkal + a mellékelt `quiz_questions.json` ellenőrzésével), [test_quiz.py](stage_two/tests/test_quiz.py). A tesztek `unittest.TestCase` alapúak, így `pytest`-tel és `python -m unittest -v`-vel is futnak.

### Stage 3

- [stage_three/loader.py](stage_three/loader.py): a Stage 2 JSON-betöltő és validáló modulja változatlanul.
- [stage_three/quiz.py](stage_three/quiz.py): többkörös, adaptív kvízmotor (a kérdéseket a kérdésszövegük azonosítja):
  - `shuffled`: minden kör elején másolaton keveri meg az elérhető kérdéskészletet;
  - `play_round`: méri a válaszidőt a kérdés és a lehetőségek kiírásától a válasz beküldéséig (`clock=time.monotonic`), és rögzíti a kör eredményeit;
  - `average_time`, `fast_correct`: kiszámítja a kör átlagos válaszidejét (minden válasz alapján), és azonosítja a helyes, az átlagnál *szigorúan* gyorsabb válaszokat;
  - `next_pool`: a gyors, helyes kérdéseket (a leggyorsabbal kezdve) csak addig hagyja ki a következő körből, amíg legalább 5 kérdés (`MIN_POOL = 5`) marad a készletben; a kivezetett kérdések nem térnek vissza;
  - `base_weight`, `next_weights`: első körben az alap nehézségi súlyt használja, a későbbi körökben pedig az alapsúlyhoz +1-et ad, ha az előző körben hibás volt a válasz vagy legalább 10 másodpercig (`SLOW_SECONDS = 10`) tartott (mindkettő fennállása esetén is csak +1);
  - `round_score`: kiszámítja a kör eredményét az adott kör súlyaival (helyes válaszok száma, súlyozott pontszám, százalék);
  - `wants_to_play_again`, `run_game`, `main`: kör végi újrajátszás (`y`/`yes` vagy `n`/`no`), fájlból indított játék.
- Tesztek: [test_quiz.py](stage_three/tests/test_quiz.py). Az időmérés valódi várakozás nélkül, cserélhető órával (`FakeClock`) tesztelt, a keverés pedig cserélhető `rng` példánnyal.

## Futtatás

Linux/macOS (a projekt segédszkriptjeivel), az adott stage mappájában:

```bash
./setup_venv.sh
./run_tests.sh
./run_quiz.sh
```

Windows (PowerShell), az adott stage mappájában:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -v tests
.venv\Scripts\python quiz.py                    # Stage 2 és 3: opcionálisan: quiz.py <kérdésfájl.json>
```