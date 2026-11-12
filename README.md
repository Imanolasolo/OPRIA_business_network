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
administrativa inicial solo se crea por el proceso de seed con
`BOOTSTRAP_ADMIN_EMAIL` y `BOOTSTRAP_ADMIN_PASSWORD`; las cuentas ya existentes
no se promueven.

## Comprobaciones

```text
python -m compileall -q .
python -m unittest discover -s tests -v
```

La SQLite existente es apropiada para validar el MVP en una instancia; antes de
escalar concurrencia o usar varias instancias debe revisarse la estrategia de
persistencia.