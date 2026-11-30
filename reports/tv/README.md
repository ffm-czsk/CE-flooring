# TV Flooring (připravuje se)

Data zatím nejsou. Až budou v Google Sheetu „Flooring“ na novém listu:
1. V `reports.json` u `tv` doplň `tab` (název listu) a `columns` (přesné názvy sloupců z hlavičky).
2. Vytvoř `reports/tv/template.html` (výchozí bod: kopie `reports/da/template.html`; data jsou v `__DATA__`,
   pole `rows` má sloupce v pořadí `columns`). Pravidla a logiku TV dohodni s uživatelem.
3. Nastav `"enabled": true`. Jakmile jsou zapnuté dva reporty, kořen webu ukáže rozcestník (DA / TV) a heslo se
   zadává až na stránce vybraného reportu.
