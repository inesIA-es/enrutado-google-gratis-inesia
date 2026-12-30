---
name: enrutado_google_gratis
description: "Enrutar tareas en lote a los modelos gratuitos de Google (Decision 2 clasifica, Transcribe 1 transcribe, Helium analiza documentos largos, Gemma 4 resume/traduce en lote) con caché, registro de cuota y puerta de privacidad, para escaneo, monitor, radar y subtítulos de inesIA a coste 0. Usar antes de gastar créditos de pago en clasificar, transcribir o resumir material público."
---

# Enrutado Google gratis inesIA

Skill propia creada el 2026-12-30 adaptando la idea de enrutado del post de
@lwssfxhj (2026-12-29), reescrita con las normas de Jose. No se pegó texto de
terceros en ningún agente ni se instaló nada externo: el enrutador es
`enrutador.py`, junto a esta skill.

## Reparto fijo

| Tarea | Modelo | Cuota gratuita verificada |
|---|---|---|
| Clasificar y puntuar en lote | Gemini Decision 2 | 10.000/día por proyecto, 200/min |
| Transcribir audio/vídeo | Gemini Transcribe 1 | 300/día por proyecto, 93 idiomas |
| Documento largo / análisis | Gemini Helium | sin cuota oficial publicada; probar y registrar |
| Resumir, traducir, limpiar en lote | Gemma 4 31B | sin cuota oficial publicada; probar y registrar |

Muse entiende la necesidad, planifica, enruta, comprueba y decide. Google
hace el trabajo en lote. Embudo tipo: 1.000 piezas → Decision filtra las 50
→ Helium analiza y elige 10 → Muse lee solo esas 10 y verifica fuentes.

## Reglas duras

- **Solo material público** por el nivel gratuito: Google puede usar los
  datos para mejorar su producto. Nada de clientes, nada privado; el
  enrutador bloquea `publico=False`.
- **Pausa al agotar cuota, nunca paso a pago solo.** Gastar sigue exigiendo
  estimación y OK previo de Jose.
- Cuota por proyecto, no por clave: crear claves no la aumenta. Reinicio a
  medianoche del Pacífico; cifras oficiales no garantizadas.
- Clave solo por vía segura (conector registrado o Vaultwarden en servidor),
  nunca en código, chat ni registros.
- Caché por huella de contenido: repetir llamada no gasta cuota.
- Registro local de llamadas por modelo y día; distinguir medido de estimado
  en cualquier panel o informe.
- A Decision se le pasa fuente y fecha, no solo titular: sin fuente duda de
  la sustancia, y eso es correcto.
- Gemma 4 puede filtrar su razonamiento en la respuesta: pedir salida
  estricta y recortar antes de usar. Helium/Gemma sin cuota verificada:
  tratar un 429 como pausa, no como error a reintentar en bucle.

## Prueba de la adaptación (2026-12-30, coste 0 €)

Embudo a escala con 20 titulares públicos: Decision 20/20 mercados,
latencia mediana 0,57 s, trampa de claves riesgo 0,99; caché en la segunda
llamada idéntica; puerta de privacidad bloquea; Gemma 4 resume el top 5
(20,7 s, con razonamiento filtrado); Helium analiza el top 2 en 4,2 s y
acierta la verificación previa a publicar. Informe en
`~/workspace/especialistas/enrutado-google-gratis-2026-12-30/`.
