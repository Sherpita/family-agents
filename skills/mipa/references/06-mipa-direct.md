## §6 — MIPA-DIRECT (Dirección de Prompt)

### 6.1 Propósito
Forzar reflexión estructural antes de cualquier cambio de diseño. Obliga a definir intención clara sin saltar directamente a la reescritura.

### 6.2 Las 5 líneas pre-cambio
Antes de diseñar o refinar NADA, el modelo debe escribir estas 5 líneas:

```
1. INTENCIÓN: ¿Qué debe lograr el prompt al ser ejecutado?
2. USUARIO: ¿Quién lo usa y con qué nivel técnico?
3. MODELO: ¿En qué modelo(s) se ejecutará?
4. ENTRADA: ¿Qué datos recibirá el prompt como input?
5. SALIDA: ¿Qué formato y contenido debe producir?
```

Ningún cambio se aplica hasta que estas 5 líneas estén completas. Si falta información, se pregunta al usuario antes de continuar.

---
