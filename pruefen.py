"""Prueflauf von aussen: Status, Antwortzeit und Zertifikat je Ziel. Nur Standardbibliothek, nur GET."""
import datetime, json, pathlib, socket, ssl, sys, time, urllib.error, urllib.parse, urllib.request

ZIELE = json.loads(pathlib.Path("ziele.json").read_text(encoding="utf-8"))
ORDNER = pathlib.Path("protokoll")
WARTEN = 30            # Sekunden bis zur einen Wiederholung
LANGSAM_MS = 5000      # nur Vermerk, kein Alarm
WARNUNG, ALARM = 21, 7  # Resttage des Zertifikats
VERLAUF = 1000         # Zeilen im Verlauf


class KeineWeiterleitung(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def abruf(url):
    # Der Parameter umgeht den Seitencache, sonst waere die Datenbank nicht geprueft.
    ziel = url + ("&" if "?" in url else "?") + "betriebspruefung=" + str(int(time.time()))
    anfrage = urllib.request.Request(ziel, headers={"User-Agent": "Betriebspruefung/1.0"})
    start = time.monotonic()
    try:
        with urllib.request.build_opener(KeineWeiterleitung).open(anfrage, timeout=20) as a:
            a.read()
            status, fehler = a.status, ""
    except urllib.error.HTTPError as f:
        status, fehler = f.code, "HTTP " + str(f.code)
    except Exception as f:  # Netz, Namensaufloesung, TLS, Zeitueberschreitung
        status, fehler = 0, type(getattr(f, "reason", f)).__name__
    return {"status": status, "ms": round((time.monotonic() - start) * 1000), "fehler": fehler}


def zertifikatstage(url):
    t = urllib.parse.urlsplit(url)
    try:
        with socket.create_connection((t.hostname, t.port or 443), timeout=20) as s:
            with ssl.create_default_context().wrap_socket(s, server_hostname=t.hostname) as w:
                ende = ssl.cert_time_to_seconds(w.getpeercert()["notAfter"])
        return int((ende - time.time()) // 86400)
    except Exception:
        return None


def pruefe(ziel):
    seiten = {}
    for name, url in ziel["seiten"].items():
        e = abruf(url)
        if e["status"] != 200:
            time.sleep(WARTEN)
            e = abruf(url)
        seiten[name] = e
    tage = zertifikatstage(next(iter(ziel["seiten"].values())))
    if tage is None:
        time.sleep(WARTEN)
        tage = zertifikatstage(next(iter(ziel["seiten"].values())))
    gruende = [n + ": " + (e["fehler"] or "HTTP " + str(e["status"])) for n, e in seiten.items() if e["status"] != 200]
    if tage is None:
        gruende.append("Zertifikat nicht lesbar oder ungueltig")
    elif tage < ALARM:
        gruende.append("Zertifikat laeuft in " + str(tage) + " Tagen ab")
    hinweise = [n + ": " + str(e["ms"]) + " ms" for n, e in seiten.items() if e["ms"] > LANGSAM_MS]
    if tage is not None and ALARM <= tage < WARNUNG:
        hinweise.append("Zertifikat laeuft in " + str(tage) + " Tagen ab")
    return {"stand": "alarm" if gruende else "warnung" if hinweise else "ok",
            "seiten": seiten, "zertifikat_tage": tage, "gruende": gruende, "hinweise": hinweise}


def main():
    ORDNER.mkdir(exist_ok=True)
    jetzt = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    datei, verlauf = ORDNER / "stand.json", ORDNER / "verlauf.jsonl"
    alt = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else {"ziele": {}}
    neu = {"version": 1, "geprueft": jetzt, "ziele": {z["name"]: pruefe(z) for z in ZIELE}}
    wechsel = []
    for name, e in neu["ziele"].items():
        vorher = alt["ziele"].get(name, {})
        e["seit"] = vorher.get("seit", jetzt) if vorher.get("stand") == e["stand"] else jetzt
        if vorher.get("stand", "ok") != e["stand"]:
            wechsel.append({"ziel": name, "von": vorher.get("stand", "ok"), "nach": e["stand"], "gruende": e["gruende"] + e["hinweise"]})
    datei.write_text(json.dumps(neu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    zeilen = verlauf.read_text(encoding="utf-8").splitlines() if verlauf.exists() else []
    for name, e in neu["ziele"].items():
        zeilen.append(json.dumps({"zeit": jetzt, "ziel": name, "stand": e["stand"], "ms": {n: s["ms"] for n, s in e["seiten"].items()},
                                  "status": {n: s["status"] for n, s in e["seiten"].items()}, "zertifikat_tage": e["zertifikat_tage"]}, ensure_ascii=False))
    verlauf.write_text("\n".join(zeilen[-VERLAUF:]) + "\n", encoding="utf-8", newline="\n")
    pathlib.Path("wechsel.json").write_text(json.dumps(wechsel, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"wechsel": wechsel, "stand": {n: e["stand"] for n, e in neu["ziele"].items()}}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
