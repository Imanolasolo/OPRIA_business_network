# Guía de Verificación: Escaparate Funciona Correctamente

## Cómo Verificar que la Solución Funciona

### 1. Crear una Nueva Oferta (Test Manual)

**Paso 1: Accede como Admin**
- Inicia sesión con tu cuenta de administrador
- Dirígete a **Dashboard Admin → Escaparate**

**Paso 2: Crear una oferta**
- Haz clic en **"Crear oferta"**
- Llena los campos:
  - Título: "Mi Primera Oferta Test"
  - Descripción: "Esta es una oferta de prueba"
  - Categoría: Selecciona cualquiera
  - Responsable: "OPRIA"
  - Modalidad: "Gratis"
  - Enlace: https://ejemplo.com
  - Estado: "Publicado" (importante!)
- Haz clic en **"Guardar oferta"**

**Paso 3: Verifica el Mensaje**
- Deberías ver: **"Oferta guardada."** ✅
- Si la ves, el mensaje funciona correctamente

**Paso 4: Cierra la App**
- Cierra completamente la app (cierra la pestaña o tab de Streamlit)
- NO simplemente refresques la página

**Paso 5: Reabre la App**
- Abre la URL nuevamente
- Inicia sesión nuevamente
- Ve a **Dashboard Admin → Escaparate**

**Paso 6: Verifica que la Oferta Persista**
- Deberías ver la oferta "Mi Primera Oferta Test" en la lista
- Haz clic en ella para expandir y ver los detalles
- **¡Si la ves, la persistencia funciona!** ✅

### 2. Verificar que los Usuarios Ven las Ofertas Publicadas

**Paso 1: Desde otra sesión (o sin iniciar sesión)**
- Abre la URL en otra pestaña o navegador (SIN iniciar sesión)
- Ve a la página **Landing**

**Paso 2: Ve al Escaparate**
- Busca la sección "Escaparate" en la página
- Haz clic en **"Escaparate"** (expander)

**Paso 3: Verifica que tu oferta aparece**
- Deberías ver "Mi Primera Oferta Test"
- **¡Si la ves, los usuarios ven tus ofertas!** ✅

### 3. Test Automatizado

**Ejecutar desde terminal:**

```bash
cd "F:\CODECODIX\Codecodix_AI_Lab\OPRIA OS\OPRIA_Framework\opria_business_network\opria_business_network"
python -c "import sys; sys.path.insert(0, '.'); exec(open('tests/test_showcase_persistence.py').read())"
```

**Resultado esperado:**
```
[SUCCESS] All tests passed!
Offers ARE correctly persisted in the database.
Session state handling is correct.
```

## Troubleshooting

### Problema: No veo el mensaje "Oferta guardada"

**Solución:**
1. Verifica que el archivo `modules/admin/showcase.py` esté actualizado
2. Busca la línea `if "showcase_saved" not in st.session_state:`
3. Si no está, significa que la solución no se aplicó correctamente

### Problema: La oferta no aparece después de reabrir la app

**Verificar:**
1. ¿Guardaste la oferta con estado **"Publicado"**?
   - Solo las ofertas publicadas se ven para usuarios
   - Los borradores solo se ven en Admin

2. ¿Recargaste completamente la página?
   - En Streamlit, a veces necesitas cerrar completamente la app
   - No es suficiente refrescar con F5

3. ¿Verificó correctamente la BD?
   - Ejecuta: `python tests/test_showcase_persistence.py --verbose`
   - Verifica que la tabla tenga datos

### Problema: El test falla

**Verificar:**
1. ¿Tienes Python 3.8+?
   ```bash
   python --version
   ```

2. ¿Tienes la BD inicializada?
   ```bash
   ls database/opria_business_network.db
   ```

3. ¿Has creado alguna oferta?
   - El test funciona aunque no haya ofertas
   - Pero es más útil si tienes al menos una

## Comportamiento Esperado

### Cuando Guardas una Oferta:

| Acción | Resultado |
|--------|-----------|
| Haces clic "Guardar oferta" | ✅ Se guarda en BD |
| Inmediatamente después | ✅ Ves "Oferta guardada." |
| Refresca la página (F5) | ✅ Oferta sigue ahí |
| Cierra y reabre la app | ✅ Oferta sigue ahí |

### Cuando Cambias a "Publicado":

| Acción | Resultado |
|--------|-----------|
| Cambias estado a "Publicado" | ✅ Se actualiza en BD |
| Guardas los cambios | ✅ Ves "Oferta guardada." |
| Visitas Landing sin iniciar sesión | ✅ Ves la oferta en Escaparate |
| Cierra y reabre navegador | ✅ La oferta sigue siendo visible |

## Cambios en el Código

**Archivo editado:** `modules/admin/showcase.py`

**Líneas modificadas:** 70-77

**Antes:**
```python
def render_admin_showcase(user):
    st.subheader("Escaparate")
    if st.session_state.pop("showcase_saved", False):
        st.success("Oferta guardada.")
```

**Después:**
```python
def render_admin_showcase(user):
    st.subheader("Escaparate")
    
    # Initialize session flag for showcase if not present
    if "showcase_saved" not in st.session_state:
        st.session_state.showcase_saved = False
    
    if st.session_state.showcase_saved:
        st.success("Oferta guardada.")
        st.session_state.showcase_saved = False
```

## Base de Datos

**Tabla:** `showcase_offers`
**Base de datos:** `database/opria_business_network.db`

**Consulta para verificar ofertas:**
```bash
sqlite3 database/opria_business_network.db
> SELECT id, title, status, created_at FROM showcase_offers ORDER BY created_at DESC;
```

## Contacto / Soporte

Si algo no funciona:
1. Revisa que la solución esté aplicada en `modules/admin/showcase.py`
2. Ejecuta el test automatizado
3. Verifica la BD directamente con SQLite
4. Revisa la consola de Streamlit para errores

## Resumen Rápido

✅ **Oferta guardada en DB** → Persiste entre sesiones  
✅ **Mensaje "Oferta guardada"** → Se muestra correctamente  
✅ **Ofertas públicas** → Visibles en Landing  
✅ **Ofertas borrador** → Solo visibles en Admin  

¡Todo debería funcionar ahora! 🎉
