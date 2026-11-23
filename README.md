# OPRIA Business Network (MVP)

Aplicación web modular en Streamlit con persistencia SQLite. La interfaz, las
operaciones de negocio y la autorización del MVP viven en este servicio; no
hay una API HTTP independiente.

## Alcance implementado

- Registro con contraseña bcrypt y aprobación manual de acceso por OPRIA;
  no se envían correos ni se requiere verificación de correo.
- Member, Organization y OPRIA Admin workspaces.
- Perfiles con visibilidad de directorio configurable; correo oculto por
  defecto y compartido solo con una conexión aceptada cuando el propietario
  habilita esa preferencia.
- Solicitudes de conexión, oportunidades y eventos moderados por OPRIA.
- Descarga de documentos informativos desde los apartados y modalidades de
  participación de la portada.
- Filtrado de oportunidades y eventos según visibilidad y membresía.
- Gestión OPRIA de organizaciones e integrantes.
- Escaparate público de ofertas de OPRIA: el administrador puede crear,
  editar, publicar o volver a borrador webinars, ebooks, aplicaciones y
  servicios. Las ofertas publicadas aparecen en la portada y en el panel de
  usuario; los borradores solo están disponibles para administradores activos.
  La publicación de ofertas por miembros y sus permisos aún no están disponibles.

No incluye pagos, carga o entrega de archivos por usuarios, cursos ni
integración automática con OPRIA OOMS.

Para crear una oferta, entra en **Administración → Escaparate → Crear oferta**,
rellena los campos e indica un enlace o instrucciones de acceso. Selecciona
**Publicado** para hacerla visible; vuelve a **Borrador** para retirarla.
Las ofertas de pago muestran precio y moneda, pero el pago y la entrega se
coordinan fuera de la plataforma.

Los PDF informativos de la portada se encuentran en `pdfs/`. Para actualizar
uno, sustituye el archivo conservando su nombre y distribuye esa carpeta junto
con la aplicación.

## Idioma

Los botones **ES / EN** de la navegación pública y de la barra lateral
permiten cambiar el idioma durante la sesión. La portada, el acceso, el
registro, la navegación y algunas secciones del panel de usuario están
disponibles en ambos idiomas; otras secciones de usuario y administración
todavía están pendientes de traducir. Los contenidos publicados por usuarios
y los PDF se muestran en su idioma original.

## Ejecución local

Desde esta carpeta:

```text
python -m venv .venv
python -m pip install -r requirements.txt
python -m streamlit run main.py
```

La aplicación inicia/migra el esquema de forma aditiva: conserva las tablas y
filas existentes y añade `membership_requests.organization_id` y metadatos de
moderación a eventos cuando faltan.
La base configurada por defecto es `database/opria_business_network.db`; se
puede cambiar con `DATABASE_PATH`.

Configura las variables necesarias en `.env` usando `.env.example` como
referencia. El registro no envía correos ni requiere verificación: las cuentas
nuevas quedan pendientes hasta que OPRIA apruebe su acceso. La cuenta
administrativa inicial se crea al iniciar la aplicación o ejecutar el seed si
se configuran `BOOTSTRAP_ADMIN_EMAIL` y `BOOTSTRAP_ADMIN_PASSWORD`. Las cuentas
ya existentes no se promueven ni se modifican.

## Despliegue en Streamlit Community Cloud

En la configuración de la aplicación, abre **Settings → Secrets** y añade las
credenciales en formato TOML, en el nivel raíz (sin encabezado de sección):

```toml
BOOTSTRAP_ADMIN_EMAIL = "admin@example.com"
BOOTSTRAP_ADMIN_PASSWORD = "sustituir-por-una-contraseña-segura"
BOOTSTRAP_ADMIN_NAME = "OPRIA Administrator"
```

El nombre es opcional; la contraseña debe tener al menos 12 caracteres y no
superar 72 bytes UTF-8. Utiliza credenciales propias y no publiques este archivo
ni muestres la contraseña en la aplicación. Para pruebas locales puedes usar
`.streamlit/secrets.toml` dentro de esta carpeta, o seguir utilizando `.env`.
Los secretos de Streamlit tienen prioridad sobre `.env` para estas tres claves.
Un archivo local no se sube automáticamente a Cloud: configura los secretos en
el panel de la aplicación y reiníciala si es necesario.

Al arrancar, la aplicación crea el administrador si aún no existe y permite
acceder desde **Login**. Si el correo ya pertenece a un usuario sin el rol
superadmin, no se conceden privilegios y el arranque indicará un error. Cambiar
los secretos no modifica la contraseña de una cuenta ya creada.

**Importante:** SQLite en Community Cloud usa almacenamiento local no
garantizado como persistente. Reinicios o redespliegues pueden borrar la base
de datos y los datos de usuarios; los secretos no son una base de datos ni
protegen esos datos. Para producción, usa una base de datos externa persistente
y adapta la aplicación, que actualmente solo admite SQLite.

## Comprobaciones

```text
python -m compileall -q .
python -m unittest discover -s tests -v
```

La SQLite existente es apropiada para validar el MVP en una instancia; antes de
escalar concurrencia o usar varias instancias debe revisarse la estrategia de
persistencia.