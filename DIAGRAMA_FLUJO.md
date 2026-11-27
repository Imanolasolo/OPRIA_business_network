# Diagrama de Flujo: Persistencia de Escaparate

## Flujo de Guardado

```mermaid
graph TD
    A["👤 Admin llena formulario"] --> B["🖱️ Click: Guardar oferta"]
    B --> C["💾 save_offer()"]
    C --> D["📊 Guardar en BD<br/>showcase_offers"]
    D --> E["🔄 st.session_state<br/>showcase_saved = True"]
    E --> F["🔃 st.rerun()"]
    F --> G["📌 render_admin_showcase()"]
    G --> H["✅ Inicializar flag"]
    H --> I{"showcase_saved<br/>== True?"}
    I -->|Si| J["✨ st.success<br/>Oferta guardada"]
    J --> K["🔄 Reset flag<br/>showcase_saved = False"]
    K --> L["📋 Mostrar lista<br/>de ofertas"]
    L --> M["✅ Fin - Usuario ve el éxito"]
    I -->|No| L
```

## Flujo de Persistencia Entre Sesiones

```mermaid
graph TD
    A["👤 Usuario ve oferta<br/>y cierra app"] --> B["❌ Session state<br/>se borra"]
    B --> C["💾 Ofertas siguen<br/>en la BD"]
    C --> D["⏳ Usuario reabre app<br/>al día siguiente"]
    D --> E["🔌 Conexión a BD"]
    E --> F["📊 list_public_offers()"]
    F --> G["SELECT * FROM<br/>showcase_offers"]
    G --> H["📋 Renderizar ofertas"]
    H --> I["✅ OFERTAS PERSISTEN"]
```

## Comparación: Antes vs Después

### ANTES (Incorrecto)
```
Usuario guarda oferta
         ↓
save_offer() → BD ✅
st.session_state.pop() → Elimina flag ❌
         ↓
st.rerun()
         ↓
render_admin_showcase()
  if st.session_state.pop("showcase_saved"):  
    → Flag ya no existe ❌
    → Mensaje NO se muestra ❌
         ↓
Usuario cierra app
         ↓
Session state se borra (normal)
         ↓
Usuario reabre app
         ↓
Ofertas EN BD ✅
Pero usuario pensó que no se guardaron ❌
```

### DESPUÉS (Correcto)
```
Usuario guarda oferta
         ↓
save_offer() → BD ✅
st.session_state["showcase_saved"] = True ✅
         ↓
st.rerun()
         ↓
render_admin_showcase()
  if "showcase_saved" not in st.session_state:
    st.session_state.showcase_saved = False
         ↓
  if st.session_state.showcase_saved:
    st.success("Oferta guardada.") ✅
    st.session_state.showcase_saved = False
         ↓
Usuario cierra app
         ↓
Session state se borra (normal)
Pero OFERTAS SIGUEN EN BD ✅
         ↓
Usuario reabre app
         ↓
render_admin_showcase() llama list_admin_offers()
         ↓
SELECT FROM showcase_offers → Ofertas ahí ✅
         ↓
Oferta se muestra ✅
```

## Componentes Involucrados

```mermaid
graph LR
    A["📝 modules/admin/showcase.py<br/>RENDER"]
    B["💾 database_operations/showcase.py<br/>LÓGICA"]
    C["🗄️ database/opria_business_network.db<br/>PERSISTENCIA"]
    D["📊 showcase_offers<br/>TABLA"]
    
    A -->|save_offer| B
    B -->|INSERT/UPDATE| C
    C -->|contiene| D
    A -->|list_admin_offers| B
    B -->|SELECT| C
    
    style A fill:#ff9999
    style B fill:#99ccff
    style C fill:#99ff99
    style D fill:#ffff99
```

## Ciclo de Vida de la Oferta

```mermaid
sequenceDiagram
    participant U as 👤 Usuario
    participant W as 🌐 Web
    participant S as 🧠 Session
    participant B as 🗄️ BD

    U->>W: Llena formulario
    U->>W: Click: Guardar
    W->>B: INSERT/UPDATE
    B->>B: Guardar ofertas
    W->>S: showcase_saved = True
    W->>W: rerun()
    
    W->>W: render_admin_showcase()
    W->>W: if showcase_saved: show message
    W->>S: showcase_saved = False
    W->>B: list_admin_offers()
    B->>W: Retorna ofertas
    W->>U: Muestra: "Oferta guardada"
    
    U->>U: Cierra navegador
    S->>S: Session state se borra
    
    U->>U: Reabre navegador (horas después)
    W->>W: render_admin_showcase()
    W->>B: list_admin_offers()
    B->>W: SELECT FROM showcase_offers
    W->>U: Muestra todas las ofertas
    U->>U: ✅ Ofertas aún ahí!
```

## Estados de la Oferta

```mermaid
graph TD
    A["Crear"] -->|Guardar| B["DRAFT<br/>(Solo visible admin)"]
    B -->|Cambiar estado| C["PUBLISHED<br/>(Visible para todos)"]
    C -->|Cambiar estado| B
    B -->|Eliminar| D["❌ Eliminada"]
    C -->|Eliminar| D
    
    style B fill:#ffcccc
    style C fill:#ccffcc
    style D fill:#cccccc
```

## Base de Datos: Tabla showcase_offers

```
┌────────────────────────────────────────────┐
│          showcase_offers                   │
├────────────────────────────────────────────┤
│ id (PRIMARY KEY)        [bca4aff7-...]    │
│ title                   [Consultoría...] │
│ description             [Largo texto...]  │
│ category                [service]        │
│ provider                [OPRIA]          │
│ pricing                 [free]           │
│ price_cents             [NULL]           │
│ currency                [NULL]           │
│ access_url              [https://...]    │
│ instructions            [Instrucciones...]│
│ status                  [published] ✅    │
│ created_by              [user-id]        │
│ created_at              [2026-11-09...]  │
│ updated_at              [2026-11-09...]  │
└────────────────────────────────────────────┘
     ↓ Persiste en disco
     ↓ No se borra al cerrar app
     ✅ Se recupera al reabrir
```

## Patrón Correcto de Session State en Streamlit

```python
# ✅ CORRECTO
if "flag" not in st.session_state:
    st.session_state.flag = False

if st.session_state.flag:
    # hacer algo
    st.session_state.flag = False  # Reset manual


# ❌ INCORRECTO
if st.session_state.pop("flag", False):
    # hacer algo
    # Flag ya no existe, se elimina destructivamente
```

## Resumen Técnico

| Aspecto | Detalles |
|---------|----------|
| **Lugar donde se guardan las ofertas** | BD: `showcase_offers` |
| **Lugar donde vive session_state** | Memoria de Streamlit (ephemeral) |
| **Qué persiste entre sesiones** | BD (ofertas) ✅ |
| **Qué NO persiste entre sesiones** | session_state (mensajes) ✅ |
| **Patrón correcto** | Datos en BD, estado visual en session_state |
| **El problema** | Usar `.pop()` que destruye el estado |
| **La solución** | Inicializar seguramente, usar sin destruir |

---

**Conclusión:** Las ofertas **sí persisten** porque están en la BD.  
El mensaje "Oferta guardada" **ahora también funciona** porque el session_state se maneja correctamente.
