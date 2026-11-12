"""Public OPRIA showcase offers and administrator-only management."""

import re
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from database.connection import database_connection
from database_operations.mvp import _require_admin, new_id

CATEGORIES = {
    "webinar": "Webinar",
    "ebook": "Ebook",
    "app": "Aplicación",
    "service": "Servicio",
}
PRICING = {"free": "Gratis", "paid": "De pago"}
STATUSES = {"draft": "Borrador", "published": "Publicado"}


def _validated_offer(values):
    def text(key, label, maximum, required=True):
        value = values.get(key, "").strip()
        if required and not value:
            raise ValueError(f"Indica {label}.")
        if len(value) > maximum:
            raise ValueError(f"{label.capitalize()} no puede superar {maximum} caracteres.")
        return value

    title = text("title", "el título", 200)
    description = text("description", "la descripción", 5000)
    provider = text("provider", "el responsable", 200)
    category = values.get("category")
    pricing = values.get("pricing")
    status = values.get("status")
    if category not in CATEGORIES or pricing not in PRICING or status not in STATUSES:
        raise ValueError("Selecciona una categoría, modalidad y estado válidos.")

    url = text("access_url", "el enlace", 2000, required=False)
    instructions = text("instructions", "las instrucciones", 2000, required=False)
    if not url and not instructions:
        raise ValueError("Indica un enlace o instrucciones para solicitar acceso.")
    if url:
        try:
            parsed = urlsplit(url)
            valid_url = (
                parsed.scheme in ("http", "https")
                and bool(parsed.hostname)
                and parsed.username is None
                and parsed.password is None
                and not any(char.isspace() or ord(char) < 32 for char in url)
            )
            parsed.port
        except ValueError:
            valid_url = False
        if not valid_url:
            raise ValueError("El enlace debe ser una URL HTTP o HTTPS válida.")

    price_cents = currency = None
    if pricing == "paid":
        price = text("price", "el precio", 20)
        if not re.fullmatch(r"\d{1,8}(?:[.,]\d{1,2})?", price):
            raise ValueError("Indica un precio válido con hasta dos decimales.")
        try:
            amount = Decimal(price.replace(",", "."))
        except InvalidOperation as error:
            raise ValueError("Indica un precio válido.") from error
        if amount <= 0:
            raise ValueError("El precio debe ser mayor que cero.")
        price_cents = int(amount * 100)
        currency = text("currency", "la moneda", 3).upper()
        if not re.fullmatch(r"[A-Z]{3}", currency):
            raise ValueError("Indica la moneda con tres letras, por ejemplo EUR o USD.")

    return (title, description, category, provider, pricing, price_cents, currency,
            url, instructions, status)


def save_offer(admin_id, values, offer_id=None):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        fields = _validated_offer(values)
        if offer_id:
            result = connection.execute(
                """UPDATE showcase_offers SET title=?, description=?, category=?, provider=?,
                   pricing=?, price_cents=?, currency=?, access_url=?, instructions=?, status=?,
                   updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                (*fields, offer_id),
            )
            if result.rowcount != 1:
                raise ValueError("La oferta ya no existe.")
            action = "showcase_offer_updated"
        else:
            offer_id = new_id()
            connection.execute(
                """INSERT INTO showcase_offers
                   (id, title, description, category, provider, pricing, price_cents, currency,
                    access_url, instructions, status, created_by)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (offer_id, *fields, admin_id),
            )
            action = "showcase_offer_created"
        connection.execute(
            """INSERT INTO audit_logs (id, user_id, action, entity_type, entity_id, details)
               VALUES (?, ?, ?, 'showcase_offer', ?, ?)""",
            (new_id(), admin_id, action, offer_id, f"status={fields[-1]}"),
        )
    return offer_id


def list_public_offers():
    with database_connection() as connection:
        return [dict(row) for row in connection.execute(
            """SELECT id, title, description, category, provider, pricing, price_cents,
                      currency, access_url, instructions
               FROM showcase_offers WHERE status='published'
               ORDER BY created_at DESC, id DESC"""
        )]


def list_admin_offers(admin_id):
    with database_connection() as connection:
        _require_admin(connection, admin_id)
        return [dict(row) for row in connection.execute(
            "SELECT * FROM showcase_offers ORDER BY created_at DESC, id DESC"
        )]
