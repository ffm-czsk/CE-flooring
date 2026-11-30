"""Read one week's priority-SKU data out of the page model, for the PowerPoint summary.

Needs a page built WITHOUT a password (the model runs in the browser):
  python scripts/build.py --local sheet.json          # sheet.json = Sheets API values of DA_Flooring
  python ppt/extract_week.py site/da/index.html W48 > w48.json
Requires Playwright with Chromium (or set CHROME=/path/to/chrome).
"""
import asyncio, json, os, pathlib, sys
from playwright.async_api import async_playwright

JS = r"""(wk)=>{
  const out={week:wk,prev:prevWeek(wk),skus:SKUS(),stores:[]};
  for(const s of M.stores){const r={store:short(s),reported:reported(wk,s),cells:[]};
    for(const k of SKUS()){const c=cellState(ptRows(wk,s,k)),rows=c.rows;
      r.cells.push({sku:k,state:c.s,
        inc:(rows.find(x=>x.status==='ok'&&x.inc!=null)||{}).inc??null,
        note:[...new Set(rows.map(x=>x.note).filter(Boolean))].join(' / ')})}
    out.stores.push(r)}
  const a=avail(wk),p=out.prev?avail(out.prev):null;
  out.availability={ok:a.ok,n:a.n,unreported:a.unrep,pct:a.pct,prevPct:p?p.pct:null};
  out.incentives=SKUS().map(k=>{const r=incentive(wk,k);return{sku:k,value:r?r.v:null}});
  return out}"""

async def main(page, week):
    async with async_playwright() as p:
        kw = {"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}
        b = await p.chromium.launch(args=["--no-sandbox"], **kw)
        pg = await b.new_page()
        await pg.goto(pathlib.Path(page).resolve().as_uri())
        await pg.wait_for_timeout(500)
        if not await pg.evaluate("typeof M!=='undefined' && !!M"):
            sys.exit("The page did not start: build it without PAGE_PASSWORD.")
        if week not in await pg.evaluate("M.weeks"):
            sys.exit(f"{week} is not in the data. Weeks: {await pg.evaluate('M.weeks')}")
        print(json.dumps(await pg.evaluate(JS, week), ensure_ascii=False, indent=1))
        await b.close()

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2].upper()))
