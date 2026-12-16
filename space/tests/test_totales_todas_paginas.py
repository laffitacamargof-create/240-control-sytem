"""El TOTAL suma todas las paginas del conjunto filtrado, no solo la visible."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "static" / "index.html").read_text(encoding="utf-8")


def test_frontend_suma_todas_las_paginas_si_servidor_no_manda_totales():
    for text in ("async function fetchAllPages", "function sumFields",
                 "needFields.some(f=>rt[f]===undefined",
                 "fetchAllPages(reportUrl", "fetchAllPages(legacyUrl",
                 "fetchAllPages(arqueoUrl",
                 "suma todos los datos del filtro, también los de las páginas siguientes"):
        assert text in INDEX, text


def test_fetch_all_pages_recorre_paginas_siguientes(tmp_path):
    # Simula servidor viejo: pagina de 100, total 1080, sin totals.
    js = tmp_path / "sim.js"
    helper = INDEX[INDEX.index("async function fetchAllPages"):INDEX.index("async function loadTable(){")]
    js.write_text(
        "const ALL=Array.from({length:1080},(_,i)=>({Cantidad:1,Importe:2}));\n"
        "async function api(url){const u=new URL('http://x/'+url);"
        "const off=+u.searchParams.get('offset'),lim=+u.searchParams.get('limit');"
        "return {rows:ALL.slice(off,off+lim),total:ALL.length,totals:{}};}\n"
        + helper
        + "(async()=>{const first=await api('r/page?offset=0&limit=100');"
          "const all=await fetchAllPages((o,l)=>'r/page?offset='+o+'&limit='+l,first);"
          "const t=sumFields(all,['Cantidad','Importe']);"
          "if(all.length!==1080||t.Cantidad!==1080||t.Importe!==2160)"
          "{console.error(JSON.stringify({n:all.length,t}));process.exit(1)}"
          "console.log('ok',all.length,t.Cantidad,t.Importe)})();\n",
        encoding="utf-8")
    r = subprocess.run(["node", str(js)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "ok 1080 1080 2160" in r.stdout
