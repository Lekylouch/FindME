# AVERTISSEMENT : script de l'ancienne interface (server.py, V2). Il ne fonctionne plus avec le site React
# et n'est pas lancé par pytest. Conservé pour trace.
"""Test de bout en bout dans un vrai navigateur (OPTIONNEL – seul fichier du projet à utiliser une bibliothèque externe).

Ce script n'est PAS nécessaire pour utiliser ou corriger le projet : il sert à rejouer, dans Chromium piloté
automatiquement, le parcours complet de l'interface (ordinateur + téléphone tactile + V2 démo).

    pip install playwright && python -m playwright install chromium
    python server.py --no-browser --port 8000 &            # (ou lancer le serveur dans un autre terminal)
    python tests/e2e_navigateur.py http://127.0.0.1:8000 dm      # d = ordinateur, m = téléphone
    python prepare_v2.py --demo  (puis relancer le serveur)
    python tests/e2e_navigateur.py http://127.0.0.1:8000 v       # v = Version 2 en mode démo
"""
import asyncio, sys
from playwright.async_api import async_playwright
BASE = sys.argv[1]; PART = sys.argv[2]
ok = True
def check(label, cond, extra=""):
    global ok; ok &= bool(cond); print(("  OK   " if cond else "  ÉCHEC"), label, extra if not cond else "")

async def pick(pg, sel, text):
    await pg.fill(sel, text); await pg.keyboard.press("Enter")

async def desktop(p):
    b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width":1440,"height":900})
    pg = await ctx.new_page(); bad=[]
    pg.on("pageerror", lambda e: bad.append("JS: "+str(e)))
    pg.on("console", lambda m: bad.append("console: "+m.text) if m.type=="error" else None)
    pg.on("response", lambda r: bad.append(f"HTTP {r.status} {r.url}") if r.status>=400 else None)
    pg.on("requestfailed", lambda r: bad.append("réseau: "+r.url))
    await pg.goto(BASE); await pg.wait_for_selector(".st"); await pg.wait_for_timeout(500)
    print("[V1 · ordinateur]")
    check("carte chargée : 376 sommets", await pg.locator(".st").count()==376)
    check("rendu vectoriel par défaut (pas d'image)", await pg.locator(".map-img").count()==0)
    check("V2 indiquée non disponible", await pg.get_attribute(".vbtn[data-v=v2]","aria-disabled")=="true")
    # autocomplétion sans accents
    await pg.fill("#from-input","alesia"); await pg.wait_for_selector("#from-list li[data-i]")
    check("autocomplétion « alesia » -> Alésia", "Alésia" in await pg.inner_text("#from-list li"))
    await pg.keyboard.press("Enter"); check("valeur choisie", await pg.input_value("#from-input")=="Alésia")
    # itinéraire de référence 1
    await pick(pg,"#from-input","saint denis univ"); await pick(pg,"#to-input","villejuif louis")
    await pg.wait_for_selector(".summary .big")
    check("33 min 13 s (capture n°1 du sujet)", await pg.inner_text(".summary .big")=="33 min 13 s", await pg.inner_text(".summary .big"))
    check("lignes 13 → 1 → 7", (await pg.locator(".leg.ride .badge").all_inner_texts())==["13","1","7"])
    await pg.click("label:has(input[value=zero])"); await pg.click("#route-form button[type=submit]"); await pg.wait_for_timeout(800)
    check("correspondances négligées : 25 min 32 s", await pg.inner_text(".summary .big")=="25 min 32 s")
    await pg.click("label:has(input[value=real])")
    await pick(pg,"#from-input","pont de neuilly"); await pick(pg,"#to-input","villejuif p. vaillant"); await pg.wait_for_timeout(1200)
    check("22 min 51 s (capture n°2 du sujet)", await pg.inner_text(".summary .big")=="22 min 51 s", await pg.inner_text(".summary .big"))
    await pg.click("#swap-btn"); await pg.wait_for_timeout(1200)
    check("inversion départ/arrivée -> 22 min 51 s", await pg.inner_text(".summary .big")=="22 min 51 s")
    await pick(pg,"#from-input","nation"); await pick(pg,"#to-input","nation"); await pg.click("#route-form button[type=submit]"); await pg.wait_for_timeout(600)
    check("départ = arrivée -> message d'erreur", "identiques" in await pg.inner_text("#route-error"))
    await pg.fill("#to-input","zzzzzz"); await pg.click("#route-form button[type=submit]"); await pg.wait_for_timeout(300)
    check("station inconnue -> message d'erreur", await pg.is_visible("#route-error"))
    # ACPM
    await pg.click("#t-mst"); await pg.click("#mst-run"); await pg.wait_for_function("document.querySelector('#mst-now').innerText.startsWith('375 / 375')", timeout=20000)
    check("ACPM : 5 h 39 min", await pg.inner_text("#mst-total")=="5 h 39 min")
    check("ACPM : 375 arêtes, 395/473 examinées", (await pg.inner_text("#mst-count"), await pg.inner_text("#mst-examined"))==("375","395/473"))
    check("animation : 375 arêtes dessinées", await pg.evaluate("[...document.querySelectorAll('.mst-edge')].filter(e=>e.style.display!=='none').length")==375)
    await pg.click("#mst-reset"); await pg.wait_for_timeout(200)
    check("retour à zéro : 0 arête visible", await pg.evaluate("[...document.querySelectorAll('.mst-edge')].filter(e=>e.style.display!=='none').length")==0)
    # connexité
    await pg.click("#t-conn"); await pg.click("#conn-run"); await pg.wait_for_selector(".verdict")
    check("réseau connexe", await pg.is_visible(".verdict.ok"))
    check("376 sommets, 1 composante, profondeur 26", (await pg.locator("#conn-result .stat-v").all_inner_texts())==["376","1","26"])
    await pg.click("#sim summary"); await pick(pg,"#close-input","alesia"); await pg.click("#conn-run"); await pg.wait_for_selector(".verdict.ko")
    check("fermer Alésia -> non connexe, 2 composantes", (await pg.locator("#conn-result .stat-v").all_inner_texts())[:2]==["375","2"])
    check("la station isolée est Porte d'Orléans", "Porte d'Orléans" in await pg.inner_text(".comp-list"))
    await pg.click(".closed-chip"); await pg.click("#line-chips button[data-line='4']"); await pg.click("#conn-run"); await pg.wait_for_timeout(600)
    check("fermer la ligne 4 : réseau toujours connexe (autres lignes)", await pg.is_visible(".verdict.ok"))
    # thème + plan officiel
    await pg.click("#theme-btn"); t=await pg.evaluate("document.documentElement.dataset.theme")
    await pg.reload(); await pg.wait_for_selector(".st")
    check("thème mémorisé après rechargement", await pg.evaluate("document.documentElement.dataset.theme")==t)
    await pg.click("#sw-official"); await pg.wait_for_selector(".map-img")
    check("plan officiel : image affichée", await pg.locator(".map-img").count()==1)
    await pg.click("#sw-official"); await pg.wait_for_timeout(500)
    check("retour plan moderne", await pg.locator(".map-img").count()==0)
    # clic sur la carte
    await pg.click("#t-route"); await pg.locator(".st").nth(10).click(force=True); await pg.locator(".st").nth(200).click(force=True); await pg.wait_for_timeout(1000)
    check("2 clics sur le plan -> itinéraire calculé", await pg.locator(".summary .big").count()==1)
    print("  erreurs navigateur/réseau :", bad or "aucune"); check("aucune erreur JS ni requête échouée", not bad)
    await b.close()

async def mobile(p):
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=3, has_touch=True, is_mobile=True,
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    pg = await ctx.new_page(); bad=[]
    pg.on("pageerror", lambda e: bad.append(str(e))); pg.on("response", lambda r: bad.append(f"HTTP {r.status}") if r.status>=400 else None)
    await pg.goto(BASE); await pg.wait_for_selector(".st"); await pg.wait_for_timeout(500)
    print("[V1 · téléphone 390×844, tactile]")
    check("pas de défilement horizontal", await pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
    fs = await pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#from-input')).fontSize)")
    check("champs ≥ 16 px (pas de zoom automatique iPhone)", fs>=16, f"{fs}px")
    small = await pg.evaluate("[...document.querySelectorAll('button:not([hidden]),.tabs button')].filter(b=>b.offsetParent&&(b.getBoundingClientRect().height<30||b.getBoundingClientRect().width<30)).map(b=>b.id||b.className)")
    check("zones tactiles ≥ 30 px", not small, small)
    await pg.tap("#from-input"); await pg.fill("#from-input","saint denis univ"); await pg.tap("#from-list li[data-i]")
    check("choix tactile dans la liste", await pg.input_value("#from-input")=="Saint-Denis-Université")
    await pg.tap("#to-input"); await pg.fill("#to-input","villejuif louis"); await pg.tap("#to-list li[data-i]")
    await pg.wait_for_selector(".summary .big"); await pg.wait_for_timeout(900)
    check("itinéraire sur téléphone : 33 min 13 s", await pg.inner_text(".summary .big")=="33 min 13 s")
    check("panneau replié automatiquement (peek)", await pg.get_attribute("#panel","data-sheet")=="peek")
    r = await pg.evaluate("(()=>{const p=document.querySelector('#panel').getBoundingClientRect();return [p.left>=0,p.right<=innerWidth,p.bottom<=innerHeight]})()")
    check("panneau entièrement visible dans l'écran", all(r), r)
    await pg.tap("#sheet-handle"); await pg.wait_for_timeout(500)
    check("poignée : peek -> min", await pg.get_attribute("#panel","data-sheet")=="min")
    await pg.tap("#sheet-handle"); await pg.wait_for_timeout(500)
    check("poignée : min -> full", await pg.get_attribute("#panel","data-sheet")=="full")
    print("  erreurs :", bad or "aucune"); check("aucune erreur", not bad)
    await b.close()

async def v2(p):
    b = await p.chromium.launch(); ctx = await b.new_context(viewport={"width":1440,"height":900}); pg = await ctx.new_page(); bad=[]
    pg.on("pageerror", lambda e: bad.append(str(e))); pg.on("response", lambda r: bad.append(f"HTTP {r.status} {r.url}") if r.status>=400 else None)
    await pg.goto(BASE); await pg.wait_for_selector(".st")
    print("[V2 · mode démo]")
    check("V2 disponible", await pg.get_attribute(".vbtn[data-v=v2]","aria-disabled")=="false")
    check("étiquette DÉMO visible", "DÉMO" in await pg.inner_text(".vbtn[data-v=v2]"))
    await pg.click(".vbtn[data-v=v2]"); await pg.wait_for_timeout(900)
    check("V2 : 11 sommets", await pg.locator(".st").count()==11, await pg.locator(".st").count())
    await pick(pg,"#from-input","alpha"); await pick(pg,"#to-input","foxtrot"); await pg.wait_for_selector(".summary .big")
    check("V2 : correspondances négligées par défaut (énoncé) : 10 min 30 s", await pg.inner_text(".summary .big")=="10 min 30 s", await pg.inner_text(".summary .big"))
    await pg.click("label:has(input[value=real])"); await pg.click("#route-form button[type=submit]"); await pg.wait_for_timeout(700)
    check("Alpha → Foxtrot selon les données = 12 min 05 s (130+190+95+310 s)", await pg.inner_text(".summary .big")=="12 min 05 s", await pg.inner_text(".summary .big"))
    await pg.click("#t-conn"); await pg.click("#conn-run"); await pg.wait_for_selector(".verdict")
    check("démo : réseau NON connexe (ligne 7 isolée) - détecté", await pg.is_visible(".verdict.ko"))
    await pg.click("#t-mst"); await pg.click("#mst-run"); await pg.wait_for_timeout(1500)
    check("ACPM V2 calculé", int(await pg.inner_text("#mst-count"))>0)
    await pg.click(".vbtn[data-v=v1]"); await pg.wait_for_timeout(900)
    check("retour V1 : 376 sommets", await pg.locator(".st").count()==376)
    print("  erreurs :", bad or "aucune"); check("aucune erreur", not bad)
    await b.close()

async def main():
    async with async_playwright() as p:
        for part in PART: await {"d":desktop,"m":mobile,"v":v2}[part](p)
    print("\nRÉSULTAT GLOBAL :", "TOUT PASSE" if ok else "ÉCHEC")
asyncio.run(main())
