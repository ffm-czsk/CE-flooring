# CE Flooring · DATART

Web se Samsung flooring reporty pro DATART: **DA Flooring** (týdenní dostupnost prioritních modelů v 8 prodejnách, souhrn konkurence) a připravovaný **TV Flooring**. Seznam reportů je v `reports.json`; podrobnosti a dohodnutá pravidla v `CLAUDE.md`.

- **Stránka:** https://ffm-czsk.github.io/CE-flooring/
- **Zdroj dat:** Google Sheet „Flooring“, list `DA_Flooring` (čte se servisním účtem `ffm-download@ffm-kpi.iam.gserviceaccount.com`).
- **Aktualizace:** každé pondělí od 12:00 (Praha) automaticky. Ručně: tlačítko **↻ Refresh data now** na stránce, nebo **Actions → Update CE Flooring → Run workflow**.

## Jak to funguje
1. GitHub Actions spustí `scripts/build.py`, který přečte list každého zapnutého reportu a vloží data do jeho šablony (`reports/<id>/template.html`). Dokud je zapnutý jen DA, kořen webu ukazuje rovnou DA; se dvěma reporty je v kořeni rozcestník.
2. Hotová stránka se nasadí na GitHub Pages. Data se do repozitáře neukládají.
3. Do `last_run.txt` se zapíše čas běhu (udržuje plán aktivní).

Když se nepodaří sheet přečíst nebo se změní hlavička, běh skončí chybou a na webu zůstane poslední dobrá verze. GitHub o chybě pošle e-mail.

## Nastavení
- Secrets (Settings → Secrets and variables → Actions): `GCP_SA_KEY` (celý JSON klíč servisního účtu), `PAGE_PASSWORD` (heslo stránky), `DISPATCH_TOKEN` (fine-grained token jen pro tento repozitář, Actions: Read and write; pro tlačítko na stránce).
- Pages: Settings → Pages → Source: **GitHub Actions**.
- Sheet musí být nasdílený se servisním účtem (stačí čtení).

## Pravidla dat
Prioritní SKU, seznam prodejen (GSCM), první týden a přepočet incentiv jsou v `CONFIG` na začátku skriptu v `reports/da/template.html`. Dohodnutá pravidla jsou popsaná v `CLAUDE.md`.

## Prezentace
`ppt/extract_week.py` a `ppt/fill_deck.py` doplní data do schválené šablony prezentace (šablona není v repozitáři, obsahuje data).
