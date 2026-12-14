# CE Flooring · DATART: předávací poznámky pro Clauda

Web **CE Flooring** sdružuje reporty Samsung flooringu v prodejnách DATART pro tým Cheil / FFM:
- **DA Flooring** (`reports/da/`, hotový): týdenní report dostupnosti 4 prioritních modelů Samsung
  (lednice + pračky/sušičky) v 8 prodejnách. Název, podoba a názvosloví DA stránky se nemění.
- **TV Flooring** (`reports/tv/`, list `TV_flooring`, ve schvalování): týdenní vývoj cen a incentiv TV za celý DATART
  (bez prodejen). Stránka je postavená na `/tv/`, ale v rozcestníku zatím není (`"listed": false` v `reports.json`);
  po schválení uživatelem nastav `"listed": true` → kořen webu se změní na rozcestník DA / TV.

Uživatel píše česky; rozhraní stránek je anglicky, komentáře prodejen zůstávají česky.

## Struktura webu
- `reports.json` = seznam reportů (id, název, list ve sheetu, šablona, sloupce, proměnná s heslem, `enabled`).
- `scripts/build.py` sestaví `site/<id>/index.html` pro každý zapnutý report (vlastní zámek heslem) a `site/index.html`:
  - **jeden zapnutý report** → kořen webu JE ten report (uživatel nepozná rozdíl; teď DA),
  - **dva a více** → kořen je rozcestník (`hub.html`): výběr DA / TV, heslo se zadává až na stránce reportu.
- Šablona reportu dostane data v `__DATA__` jako `{report, updated, columns, rows, refresh?}` (šifrované).
  DA ukládá heslo v `sessionStorage` pod klíčem `daf-pw`; TV šablona má mít vlastní klíč.

## Jak to funguje
- **Zdroj dat:** Google Sheet „Flooring“ (ID v `scripts/build.py`), list `DA_Flooring`. Sloupce se hledají podle názvu:
  `Week, Store, REF, WM, SKU, Brand/Multibrand, Orig price, Action price, Incentive before action, Comments, GSCM`.
  Sheet vlastní `cheilersczsk@gmail.com`; uživatel ho nemůže upravovat, opravy dělá vlastník/tým.
- **Build:** `scripts/build.py` přečte sheet servisním účtem (`ffm-download@ffm-kpi.iam.gserviceaccount.com`,
  secret `GCP_SA_KEY`), vloží data do šablon reportů (`reports/<id>/template.html`) a zapíše `site/`. Data jsou zašifrovaná heslem
  (AES-256-GCM, PBKDF2-SHA256 250 000 iterací). Každý report má vlastní heslo: DA = secret `PAGE_PASSWORD`,
  TV = `PAGE_PASSWORD_TV` (když chybí, použije se `PAGE_PASSWORD`); mapování je `password_env` v `reports.json`. Bez hesla build v Actions skončí chybou.
- **Nasazení:** `.github/workflows/update.yml` → GitHub Pages. Spouští se:
  - každé pondělí od 12:00 Praha (několik záložních cron slotů, protože GitHub plánované běhy občas vynechá;
    krok „gate“ pustí plánovaný běh jen v pondělí od 12:00 a jen jednou, podle `last_run.txt`; opožděný slot
    v úterý se přeskočí a ruční/push build v pondělí dopoledne pondělní obnovu ve 12:00 neblokuje),
  - ručně tlačítkem **↻ Refresh data now** na stránce (volá `workflow_dispatch` tokenem ze secretu `DISPATCH_TOKEN`,
    který je jen uvnitř zašifrovaných dat; fine-grained PAT, jen tento repozitář, Actions: Read and write),
  - ručně v GitHubu: Actions → Update CE Flooring → Run workflow,
  - push do `reports/**`, `reports.json`, `hub.html`, `scripts/**`, `assets/**`, workflow nebo `refresh.txt`
    (Claude bez tokenu spustí obnovu tak, že zapíše řádek do `refresh.txt` a pushne).
- Job `stamp` po každém nasazení commitne `last_run.txt` → **před pushem vždy `git fetch` + `git rebase origin/main`**.
- Data se do repozitáře nikdy neukládají (repo je veřejné). `site/` a `*.json` jsou v `.gitignore`.

## DA Flooring: pravidla dohodnutá s uživatelem (neměnit bez zadání)
- **8 prodejen** podle GSCM (pořadí v `CONFIG.stores` v `reports/da/template.html`): Brno Avion, Brno Olympia, Liberec Nisa,
  Olomouc Kafkova, Ostrava Avion, Praha Zličín, Teplice, Čestlice. Liberec Forum a Liberec Géčko jsou vyřazené.
  „Datart Praha U Makra“ = Čestlice (stejné GSCM C000045475). Prodejny se párují vždy podle GSCM, ne podle názvu.
- **Týdny od W44** (`CONFIG.firstWeek`), W42 se nezobrazuje. Pořadí podle čísla týdne, přelom roku ošetřen.
- **4 prioritní SKU** (sloupce matice, v tomto pořadí): RB38C776ASREF, RB34C603CB1EF (počítá se i RB34C603CB1),
  WW90DG6U25LBU4, DV90DG6845LBU4. Překlep WW90DGU85LKU4 = WW90DG6U85LKU4.
- **Stavy:** B/MB s aspoň jedním číslem = Available ✓; „Stock“ = Stock only ! (má přednost i před cenami);
  „N/A“ nebo prázdné/x bez čísel = **Not on display** ✕ (N/A a Not present jsou sloučené); žádný řádek = **No promo** – (šedá; prázdný řádek znamená, že v prodejně neproběhlo promo). Prodejna bez jediného řádku v týdnu
  má u názvu štítek „no promo“ a v panelu blok „No promo in W..“ (dřív „Not reported“ / n/a).
  Komentář se hledá i ve sloupci ceny nebo B/MB, když ho tam prodejna napíše.
- **Product availability** = dostupné buňky / buňky s řádkem (8 × 4 bez buněk No promo; No promo se do základu nepočítá);
  srovnání s předchozím týdnem v p. b.
- **Incentiva** = hodnota ze sheetu / 10 (Kč). Karta incentiv ukazuje pro každé SKU hodnotu, kterou hlásí nejvíc
  prodejen (nikdy průměr; při shodě hodnota nejblíž mediánu), bez poznámek na kartě.
- **Overview (1 obrazovka, bez scrollu):** jen 2 karty (availability, incentiva 4 SKU), matice + panel
  „What matters this week“ (jen Samsung: chybějící prioritní SKU s komentáři prodejen, „missing since“, prodejny
  bez řádku = No promo). Žádná konkurence, žádné další ukazatele/karty. Název prodejny v matici vede do Store by store,
  klik na buňku vypíše detail pod tabulkou.
- **Store by store (samostatná část, `#store/<prodejna>`):** 8 prodejen jen se Samsungem; tlačítko **Competitors**
  (`#competitors`) = konkurence za všechny prodejny dohromady, 1 řádek na produkt (při rozdílech hodnota většiny),
  nahoře 3 highlights: Highest salesperson incentive, Highest incentive vs price, Highest discount.
  Sloupce: Original price · Discount price · Discount % · Incentive (CZK).
- Bez žlutých vlaječek a bez červených stavových bublin v panelu signálů. Sekce „Data notes“ byla odstraněna.
- Vzhled: tmavý design, oranžový akcent, loga Samsung + Cheil (bílé PNG v `assets/`) vpravo nahoře, 24 px.
- Čísla: mezera pro tisíce, desetinná čárka.

## TV Flooring: pravidla dohodnutá s uživatelem
- Sloupce: `Brand, SKU, Week, Orig price, Promo price, Incentive`; týden je číslo (41 → W41). Žádné prodejny.
- **Prázdný řádek = produkt v tom týdnu fyzicky nebyl.** V daném týdnu se ukazují a počítají jen přítomné modely.
- Incentiva / 10 = Kč (jako DA). Číslo se čte i z textu typu „304 !!!!“.
- Samsung je hlavní, ale srovnání musí být férové, ne „za každou cenu o Samsungu“: karty vždy Samsung vs konkurence
  stejnou metrikou, relativně (% ceny, podíl modelů), signály ukazují pohyby všech značek.
- 3 karty: incentiva v % ceny na regále (medián, + medián v Kč), podíl modelů v akci + medián akční slevy,
  pohyby proti minulému týdnu (kolik modelů změnilo cenu/incentivu, ▲▼). Cena na regále = akční, jinak původní.
- Tabulka modelů: značky (Samsung nahoře), úhlopříčka, týdny (max 8) s cenou a incentivou, ▲▼ změna, – = nebyl;
  přepínač Price + incentive / Price / Incentive, filtr značka, úhlopříčka, „Changed this week“; klik = graf vývoje.
- Panel „What matters this week“: největší změny incentiv a cen (všechny značky, Samsung oranžově), in/out of store.

## PowerPoint shrnutí (`ppt/`)
Schválená šablona prezentace obsahuje data klienta, proto **není v repozitáři**; vyžádej si od uživatele poslední
verzi. Postup: `python scripts/build.py --local sheet.json` (bez hesla) → `python ppt/extract_week.py site/da/index.html W48 > w48.json`
→ `python ppt/fill_deck.py SABLONA.pptx w48.json DA_Flooring_W48_Summary.pptx`. Skript doplní týden, matici,
tabulky prodejen a loga; texty KPI a signálů na slidu 1 a podtitulky je nutné upravit ručně. Pozor: layout prezentace
je z doby před úpravami z meetingu 23. 11. (4 KPI, konkurence na slidu 1) a dlouhé komentáře prodejen se do tabulek
nevejdou; pokud ji uživatel chce dál používat, je potřeba ji sladit s aktuální stránkou.

## Kontrola před nasazením
Sestavit lokálně bez hesla (`python scripts/build.py --local da=sheet.json`), servírovat `site/` přes
`python -m http.server` (odkazy rozcestníku na `da/` přes file:// nefungují), otevřít v headless Chrome (1440×900 i 1366×768), zkontrolovat, že Overview nescrolluje,
že prokliky fungují a v konzoli nejsou chyby; pak build s `PAGE_PASSWORD` a ověřit odemčení.
