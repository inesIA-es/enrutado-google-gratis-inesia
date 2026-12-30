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
# Adaptado el 2026-12-30 de google/skills (Apache-2.0, ideas reescritas):
# modelos retirados que la skill oficial de Gemini manda no recomendar.
MODELOS_RETIRADOS = ("gemini-2.5-", "gemini-2.0-", "gemini-1.5-", "gemini-1.0-",
                     "gemini-pro", "text-embedding-004", "multimodal-embedding-001",
                     "imagen-3.0")

def modelo_valido(modelo):
    return not modelo.startswith(MODELOS_RETIRADOS)

def nivel_confirmacion(tarea, coste_estimado_eur=0.0, escribe=False):
    """Niveles tipo R/RC/M de las skills oficiales, con normas de Jose.

    R: solo lectura local, sin confirmación. RC: consume cuota/cómputo
    gratuito, vista previa con parámetros exactos. M: gasta dinero o
    escribe fuera, exige estimación y OK previo de Jose, nunca en el
    mismo turno en que se presenta la vista previa.
    """
    if escribe or coste_estimado_eur > 0:
        return "M"
    if tarea in RUTAS:
        return "RC"
    return "R"

def vista_previa(tarea, parametros, coste_estimado_eur=0.0, escribe=False):
    """Vista previa en seco: no ejecuta nada, deja los parámetros exactos."""
    return {"nivel": nivel_confirmacion(tarea, coste_estimado_eur, escribe),
            "tarea": tarea, "modelo": RUTAS.get(tarea),
            "parametros": parametros, "coste_estimado_eur": coste_estimado_eur,
            "ejecutado": False,
            "requiere_ok": nivel_confirmacion(tarea, coste_estimado_eur, escribe) == "M"}

def preparar_rag(contextos, top_k=3, umbral=0.5):
    """Filtra contextos recuperados: umbral, deduplicación y cita obligatoria.

    Sin contextos por encima del umbral se devuelve vacío: eso es una
    respuesta válida y se declara, no se rellena inventando.
    """
    vistos, salida = set(), []
    for c in sorted(contextos, key=lambda x: -x.get("similitud", 0)):
        texto = (c.get("texto") or "").strip()
        if c.get("similitud", 0) < umbral or not texto or texto in vistos:
            continue
        vistos.add(texto)
        salida.append({"texto": texto, "fuente": c.get("fuente", "sin fuente"),
                       "similitud": c.get("similitud", 0)})
        if len(salida) >= top_k:
            break
    return salida

def extraer_uso(resp):
    """Tokens medidos de la respuesta, para distinguir medido de estimado."""
    u = resp.get("usageMetadata") or {}
    return {"entrada": u.get("promptTokenCount"), "salida": u.get("candidatesTokenCount"),
            "total": u.get("totalTokenCount")}

def evaluar_casos(casos, predicciones):
    """Eval local determinista: aciertos con denominador y fallos agrupados.

    No se baja el umbral para que pase: si falla, se arregla la ruta.
    """
    fallos = {}
    aciertos = 0
    for caso, pred in zip(casos, predicciones):
        if pred == caso["esperado"]:
            aciertos += 1
        else:
            clave = f"{caso['esperado']}->{pred}"
            fallos[clave] = fallos.get(clave, 0) + 1
    total = len(casos)
    return {"aciertos": aciertos, "total": total,
            "tasa": (aciertos / total) if total else None, "fallos": fallos}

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
    if not modelo_valido(modelo):
        raise ValueError(f"modelo retirado, no usar: {modelo}")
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
