"""
Script to create initial Spanish translation file with common translations.
This creates a django.po file with all the strings we've marked for translation.
"""

import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent
LOCALE_DIR = BASE_DIR / 'locale' / 'es' / 'LC_MESSAGES'
LOCALE_DIR.mkdir(parents=True, exist_ok=True)

# Spanish translations
TRANSLATIONS = {
    "Shop": "Tienda",
    "Login": "Iniciar sesión",
    "Sign Up": "Registrarse",
    "Profile": "Perfil",
    "Orders": "Pedidos",
    "Admin Panel": "Panel de Administración",
    "Logout": "Cerrar sesión",
    "Products": "Productos",
    "Description": "Descripción",
    "Material": "Material",
    "Select Size": "Seleccionar Talla",
    "Size Guide": "Guía de Tallas",
    "Add to Cart": "Añadir al Carrito",
    "In Stock": "En Stock",
    "Out of Stock": "Sin Stock",
    "Low Stock": "Poco Stock",
    "You May Also Like": "También Te Puede Gustar",
    "Size": "Talla",
    "Measurements": "Medidas",
    "Language": "Idioma",
    "Change language": "Cambiar idioma",
    "Please select a size": "Por favor seleccione una talla",
    "Limited stock available. Some sizes may be out of stock.": "Stock limitado disponible. Algunas tallas pueden estar agotadas.",
    "Limited stock remaining. Order soon!": "Queda poco stock. ¡Ordene pronto!",
    "Product currently unavailable": "Producto actualmente no disponible",
    "Click to zoom": "Clic para ampliar",
    "No Image Available": "No hay imagen disponible",
    "DROP": "LANZAMIENTO",
    "Search products...": "Buscar productos...",
    "User menu": "Menú de usuario",
    "Filters": "Filtros",
    "Category": "Categoría",
    "All Categories": "Todas las Categorías",
    "Special": "Especial",
    "Drops Only": "Solo Lanzamientos",
    "✓ Drops Only (click to clear)": "✓ Solo Lanzamientos (clic para limpiar)",
    "Sort By": "Ordenar Por",
    "Newest": "Más Recientes",
    "Name A-Z": "Nombre A-Z",
    "Name Z-A": "Nombre Z-A",
    "Price: Low to High": "Precio: Menor a Mayor",
    "Price: High to Low": "Precio: Mayor a Menor",
    "Drops": "Lanzamientos",
    "All Products": "Todos los Productos",
    "Search Results for \"": "Resultados de búsqueda para \"",
    "Previous": "Anterior",
    "Next": "Siguiente",
    "Page ": "Página ",
    " of ": " de ",
    "No products found": "No se encontraron productos",
    "Try adjusting your search terms": "Intente ajustar los términos de búsqueda",
    "Check back later for new products": "Vuelva más tarde para ver nuevos productos",
    "View all products": "Ver todos los productos",
    "View Details": "Ver Detalles",
    "Your trusted e-commerce platform for quality products.": "Su plataforma de comercio electrónico confiable para productos de calidad.",
    "Account": "Cuenta",
    "Support": "Soporte",
    "Contact Us": "Contáctenos",
    "Shipping Info": "Información de Envío",
    "Returns": "Devoluciones",
    "All rights reserved.": "Todos los derechos reservados.",
    "Language changed successfully": "Idioma cambiado exitosamente",
}

# Create django.po file content
po_content = '''# SOME DESCRIPTIVE TITLE.
# Copyright (C) YEAR THE PACKAGE'S COPYRIGHT HOLDER
# This file is distributed under the same license as the PACKAGE package.
# FIRST AUTHOR <EMAIL@ADDRESS>, YEAR.
#
#, fuzzy
msgid ""
msgstr ""
"Project-Id-Version: NiceCommerce 1.0\\n"
"Report-Msgid-Bugs-To: \\n"
"POT-Creation-Date: 2024-12-25 01:00:00+0000\\n"
"PO-Revision-Date: YEAR-MO-DA HO:MI+ZONE\\n"
"Last-Translator: FULL NAME <EMAIL@ADDRESS>\\n"
"Language-Team: Spanish\\n"
"Language: es\\n"
"MIME-Version: 1.0\\n"
"Content-Type: text/plain; charset=UTF-8\\n"
"Content-Transfer-Encoding: 8bit\\n"
"Plural-Forms: nplurals=2; plural=(n != 1);\\n"

'''

# Add translations
for msgid, msgstr in sorted(TRANSLATIONS.items()):
    # Escape quotes in strings
    msgid_escaped = msgid.replace('\\', '\\\\').replace('"', '\\"')
    msgstr_escaped = msgstr.replace('\\', '\\\\').replace('"', '\\"')
    
    po_content += f'msgid "{msgid_escaped}"\n'
    po_content += f'msgstr "{msgstr_escaped}"\n\n'

# Write to file
po_file = LOCALE_DIR / 'django.po'
po_file.write_text(po_content, encoding='utf-8')

print(f"✓ Created {po_file}")
print(f"✓ Added {len(TRANSLATIONS)} translations")
print(f"\nNext steps:")
print(f"1. Run: python manage.py makemessages -l es (to update with any new strings)")
print(f"2. Run: python manage.py compilemessages (to compile translations)")
print(f"3. Restart your Django server")

