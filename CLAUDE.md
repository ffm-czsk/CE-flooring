# DA Flooring · DATART: předávací poznámky pro Clauda

Týdenní report dostupnosti 4 prioritních modelů Samsung (lednice + pračky/sušičky) v 8 prodejnách DATART
pro tým Cheil / FFM. Uživatel píše česky; rozhraní stránky je anglicky, komentáře prodejen zůstávají česky.

## Jak to funguje
- **Zdroj dat:** Google Sheet „Flooring“ (ID v `scripts/build.py`), list `DA_Flooring`. Sloupce se hledají podle názvu:
  `Week, Store, REF, WM, SKU, Brand/Multibrand, Orig price, Action price, Incentive before action, Comments, GSCM`.
  Sheet vlastní `cheilersczsk@gmail.com`; uživatel ho nemůže upravovat, opravy dělá vlastník/tým.
- **Build:** `scripts/build.py` přečte sheet servisním účtem (`ffm-download@ffm-kpi.iam.gserviceaccount.com`,
  secret `GCP_SA_KEY`), vloží data do `template.html` a zapíše `site/index.html`. Data jsou zašifrovaná heslem
  (AES-256-GCM, PBKDF2-SHA256 250 000 iterací; secret `PAGE_PASSWORD`). Bez hesla build v Actions skončí chybou.
- **Nasazení:** `.github/workflows/update.yml` → GitHub Pages. Spouští se:
  - každé pondělí od 12:00 Praha (několik záložních cron slotů, protože GitHub plánované běhy občas vynechá;
    krok „gate“ pustí jen první běh po 12:00 a jen jednou za den podle `last_run.txt`),
  - ručně tlačítkem **↻ Refresh data now** na stránce (volá `workflow_dispatch` tokenem ze secretu `DISPATCH_TOKEN`,
    který je jen uvnitř zašifrovaných dat; fine-grained PAT, jen tento repozitář, Actions: Read and write),
  - ručně v GitHubu: Actions → Update DA Flooring → Run workflow,
  - push do `template.html`, `scripts/**`, `assets/**`, workflow nebo `refresh.txt`
    (Claude bez tokenu spustí obnovu tak, že zapíše řádek do `refresh.txt` a pushne).
- Job `stamp` po každém nasazení commitne `last_run.txt` → **před pushem vždy `git fetch` + `git rebase origin/main`**.
- Data se do repozitáře nikdy neukládají (repo je veřejné). `site/` a `*.json` jsou v `.gitignore`.

## Pravidla dohodnutá s uživatelem (neměnit bez zadání)
- **8 prodejen** podle GSCM (pořadí v `CONFIG.stores` v `template.html`): Brno Avion, Brno Olympia, Liberec Nisa,
  Olomouc Kafkova, Ostrava Avion, Praha Zličín, Teplice, Čestlice. Liberec Forum a Liberec Géčko jsou vyřazené.
  „Datart Praha U Makra“ = Čestlice (stejné GSCM C000045475). Prodejny se párují vždy podle GSCM, ne podle názvu.
- **Týdny od W44** (`CONFIG.firstWeek`), W42 se nezobrazuje. Pořadí podle čísla týdne, přelom roku ošetřen.
- **4 prioritní SKU** (sloupce matice, v tomto pořadí): RB38C776ASREF, RB34C603CB1EF (počítá se i RB34C603CB1),
  WW90DG6U25LBU4, DV90DG6845LBU4. Překlep WW90DGU85LKU4 = WW90DG6U85LKU4.
- **Stavy:** B/MB s aspoň jedním číslem = Available ✓; „Stock“ = Stock only ! (má přednost i před cenami);
  „N/A“ nebo prázdné/x bez čísel = **Not on display** ✕ (N/A a Not present jsou sloučené); žádný řádek = n/a (šedá).
  Komentář se hledá i ve sloupci ceny nebo B/MB, když ho tam prodejna napíše.
- **Product availability** = dostupné buňky / 32 (8 × 4) každý týden, nereportovaná prodejna = nedostupná;
  srovnání s předchozím týdnem v p. b.
- **Incentiva** = hodnota ze sheetu / 10 (Kč). Karta incentiv ukazuje pro každé SKU hodnotu, kterou hlásí nejvíc
  prodejen (nikdy průměr; při shodě hodnota nejblíž mediánu), bez poznámek na kartě.
- **Overview (1 obrazovka, bez scrollu):** jen 2 karty (availability, incentiva 4 SKU), matice + panel
  „What matters this week“ (jen Samsung: chybějící prioritní SKU s komentáři prodejen, „missing since“, nereportované
  prodejny). Žádná konkurence, žádné další ukazatele/karty. Název prodejny v matici vede do Store by store,
  klik na buňku vypíše detail pod tabulkou.
- **Store by store (samostatná část, `#store/<prodejna>`):** 8 prodejen jen se Samsungem; tlačítko **Competitors**
  (`#competitors`) = konkurence za všechny prodejny dohromady, 1 řádek na produkt (při rozdílech hodnota většiny),
  nahoře 3 highlights: Highest salesperson incentive, Highest incentive vs price, Highest discount.
  Sloupce: Original price · Discount price · Discount % · Incentive (CZK).
- Bez žlutých vlaječek a bez červených stavových bublin v panelu signálů. Sekce „Data notes“ byla odstraněna.
- Vzhled: tmavý design, oranžový akcent, loga Samsung + Cheil (bílé PNG v `assets/`) vpravo nahoře, 24 px.
- Čísla: mezera pro tisíce, desetinná čárka.

## PowerPoint shrnutí (`ppt/`)
Schválená šablona prezentace obsahuje data klienta, proto **není v repozitáři**; vyžádej si od uživatele poslední
verzi. Postup: `python scripts/build.py --local sheet.json` (bez hesla) → `python ppt/extract_week.py site/index.html W48 > w48.json`
→ `python ppt/fill_deck.py SABLONA.pptx w48.json DA_Flooring_W48_Summary.pptx`. Skript doplní týden, matici,
tabulky prodejen a loga; texty KPI a signálů na slidu 1 a podtitulky je nutné upravit ručně. Pozor: layout prezentace
je z doby před úpravami z meetingu 23. 11. (4 KPI, konkurence na slidu 1) a dlouhé komentáře prodejen se do tabulek
nevejdou; pokud ji uživatel chce dál používat, je potřeba ji sladit s aktuální stránkou.

## Kontrola před nasazením
Sestavit lokálně bez hesla, otevřít v headless Chrome (1440×900 i 1366×768), zkontrolovat, že Overview nescrolluje,
že prokliky fungují a v konzoli nejsou chyby; pak build s `PAGE_PASSWORD` a ověřit odemčení.
