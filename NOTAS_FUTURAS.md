# Notas Futuras: Escalafón y Session State en Streamlit

## Patrón Correcto para Session State en Streamlit

Basado en la solución del escalafón, este es el patrón que debe usarse **SIEMPRE**:

```python
# ✅ CORRECTO - Usar este patrón
if "mi_flag" not in st.session_state:
    st.session_state.mi_flag = False

if st.session_state.mi_flag:
    # hacer algo
    st.session_state.mi_flag = False  # Reset manual

# ❌ INCORRECTO - NUNCA usar esto
if st.session_state.pop("mi_flag", False):
    # hacer algo
    # st.session_state.pop() destruye el estado!
```

## Búsqueda de Otros Problemas Similares

He verificado que en el codebase hay otros usos de `.pop()`:

**Ubicación:** `modules/admin/dashboard.py`
```python
st.session_state.pop("admin_delete_user_id", None)
```

**Estado:** ⚠️ Estos usos son **diferentes**
- Se usan como cleanup después de un modal
- No son para feedback visual
- Probablemente están OK, pero revisar contexto

**Recomendación:** Verificar si estos también deberían seguir el patrón seguro.

## Patrón General para Cualquier Feedback Visual en Streamlit

```python
# En tu página/componente
def render_mi_pagina():
    # 1. Inicializar todos los flags
    for flag in ["guardado", "error", "enviado"]:
        if flag not in st.session_state:
            st.session_state[flag] = False
    
    # 2. Mostrar mensajes basados en flags (sin destruir)
    if st.session_state.guardado:
        st.success("Guardado exitosamente")
        st.session_state.guardado = False
    
    if st.session_state.error:
        st.error("Ocurrió un error")
        st.session_state.error = False
    
    # 3. Mostrar contenido
    with st.form("mi_forma"):
        # ... campos del formulario
        if st.form_submit_button("Guardar"):
            try:
                # guardar datos
                st.session_state.guardado = True
                st.rerun()
            except Exception as e:
                st.session_state.error = True
                st.rerun()
```

## Dónde Viven Los Datos

Importante entender la diferencia:

| Tipo de Dato | Ubicación | Persiste | Uso |
|-------------|-----------|----------|-----|
| Ofertas | BD (tabla showcase_offers) | Sí, entre sesiones | Datos reales |
| Mensaje "Oferta guardada" | session_state (memoria) | No, solo esta sesión | Feedback visual |
| Usuario autenticado | BD + session_state | Sesión con timeout | Control de acceso |
| Carrito de compra | session_state (ideal: BD) | No, solo sesión actual | Estado temporal |

## Recomendaciones para el Futuro

### 1. Para Nuevos Formularios
Siempre usa el patrón seguro de session_state:
```python
if "formulario_guardado" not in st.session_state:
    st.session_state.formulario_guardado = False
```

### 2. Para Modales/Dialógos  
Puede usar `.pop()` para limpiar DESPUÉS de cerrar:
```python
if show_modal(...):
    # usuarios interactúa
    pass
st.session_state.pop("modal_id", None)  # Cleanup OK aquí
```

### 3. Para Datos Críticos
Siempre guarda en BD, nunca solo en session_state:
```python
# ❌ Malo - Se pierde al cerrar
def guardar_mala(titulo):
    st.session_state.mis_datos = titulo

# ✅ Bueno - Persiste
def guardar_bien(titulo):
    # Guardar en BD
    save_to_database(titulo)
    # Feedback visual
    st.session_state.guardado = True
    st.rerun()
```

### 4. Para Caching de Datos
Usa `@st.cache_data` en funciones de lectura:
```python
@st.cache_data
def list_public_offers():
    # Esta función se ejecuta una sola vez
    # El resultado se cachea
    return get_offers_from_db()
```

## Tests Incluidos

He incluido `tests/test_showcase_persistence.py` como referencia para:
- Testing de session state
- Verificación de BD
- Testing de funciones de datos

**Patrón para nuevos tests:**
```python
def test_mi_feature():
    # 1. Verificar que los datos se guardan
    result = save_data(...)
    assert result is not None
    
    # 2. Verificar que se recuperan
    retrieved = get_data(...)
    assert retrieved == result
    
    # 3. Verificar session state
    session = MockSessionState()
    session["flag"] = True
    assert session["flag"] == True
    session["flag"] = False
    assert session["flag"] == False
```

## Lectura Recomendada

- Streamlit Session State docs: https://docs.streamlit.io/library/api-reference/session-state
- Streamlit Caching: https://docs.streamlit.io/library/api-reference/performance/st.cache_data
- Best practices: https://docs.streamlit.io/library/get-started/main-concepts

## Checklist para Futuras Features con Formularios

- [ ] Inicializar todos los session_state flags
- [ ] NO usar `.pop()` para feedback visual
- [ ] Guardar datos críticos en BD
- [ ] Usar session_state solo para UI feedback
- [ ] Reset manual después de mostrar mensaje
- [ ] Testing de persistencia
- [ ] Testing de session state

## Lecciones Aprendidas

1. **Session state es ephemeral** - No persiste entre cierres
2. **BD es persistent** - Persiste entre cierres
3. **`.pop()` es destructivo** - Elimina el valor después de leerlo
4. **Inicializar es importante** - Previene errores de "key not found"
5. **Patrón seguro** - Inicializar, usar, resetear manualmente

## Contacto / Preguntas

Si hay dudas sobre session state o persistencia:
1. Revisar `DIAGRAMA_FLUJO.md` para ver el flujo visual
2. Ver `tests/test_showcase_persistence.py` para ejemplos
3. Revisar esta guía para el patrón correcto

---

**Documento creado:** 2026-11-27  
**Basado en:** Solución de persistencia del escalafón  
**Versión:** 1.0
