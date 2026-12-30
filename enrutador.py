#!/usr/bin/env python3
"""Enrutador inesIA a modelos gratuitos de Google. Solo material público.

Rutas: clasificar->Decision 2, transcribir->Transcribe 1,
documento_largo->Helium, lote->Gemma 4. Caché por huella, registro de
cuota local y pausa al agotar: nunca pasa a pago solo.
Clave solo por el conector registrado TU_CONECTOR (sustituto seguro).
"""
import hashlib, json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

BASE = "https://generativelanguage.googleapis.com/v1beta"
ESTADO = os.path.expanduser("~/.cache/enrutado-google-gratis")
LIMITES_DIA = {"gemini-decision-2": 10000, "gemini-transcribe-1": 300,
               "gemini-helium": None, "gemma-4-31b-it": None}  # None: sin verificar
RUTAS = {"clasificar": "gemini-decision-2", "transcribir": "gemini-transcribe-1",
         "documento_largo": "gemini-helium", "lote": "gemma-4-31b-it"}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        raise RuntimeError("redirección rechazada")

def _post(ruta, cuerpo):
    req = urllib.request.Request(BASE + ruta, data=json.dumps(cuerpo).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    add_surrogate_to_request(req, "TU_CONECTOR",
                             allowed_hosts=["generativelanguage.googleapis.com"])
    t = time.time()
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=180) as r:
            return r.status, read_json_response(r), time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:400]}, time.time() - t

def _registro():
    os.makedirs(ESTADO, exist_ok=True)
    p = os.path.join(ESTADO, "cuota.json")
    hoy = time.strftime("%Y-%m-%d")
    d = json.load(open(p)) if os.path.exists(p) else {}
    if d.get("dia") != hoy:
        d = {"dia": hoy, "llamadas": {}}
    return p, d

def enrutar(tarea, cuerpo, publico=True):
    """Devuelve (estado, respuesta, segundos, desde_cache)."""
    if not publico:
        raise ValueError("puerta de privacidad: nivel gratuito solo material público")
    modelo = RUTAS[tarea]
    p, cuota = _registro()
    usadas = cuota["llamadas"].get(modelo, 0)
    limite = LIMITES_DIA[modelo]
    if limite is not None and usadas >= limite:
        return 429, {"error": f"cuota diaria agotada {modelo}: pausa, no pago"}, 0.0, False
    huella = hashlib.sha256(json.dumps([tarea, cuerpo], sort_keys=True,
                                       ensure_ascii=False).encode()).hexdigest()
    cache = os.path.join(ESTADO, huella + ".json")
    if os.path.exists(cache):
        return 200, json.load(open(cache)), 0.0, True
    if tarea == "clasificar":
        st, resp, dt = _post("/decisions", {"model": modelo, **cuerpo})
    elif tarea == "transcribir":
        st, resp, dt = _post("/interactions", {"model": modelo, **cuerpo})
    else:
        st, resp, dt = _post(f"/models/{modelo}:generateContent", cuerpo)
    if st == 200:
        json.dump(resp, open(cache, "w"), ensure_ascii=False)
        cuota["llamadas"][modelo] = usadas + 1
        json.dump(cuota, open(p, "w"), ensure_ascii=False)
    return st, resp, dt, False

def texto_generado(resp):
    try:
        return "".join(p.get("text", "") for p in
                       resp["candidates"][0]["content"]["parts"]).strip()
    except Exception:
        return json.dumps(resp, ensure_ascii=False)[:500]
