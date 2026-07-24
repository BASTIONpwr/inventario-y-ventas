#!/usr/bin/env python3
"""
===================================================================
 SISTEMA DE INVENTARIO Y VENTAS - TIENDA DE ROPA
===================================================================
Controla entradas de mercancia, ventas e inventario desde una base
de datos SQLite (un solo archivo: tienda.db) que se crea
automaticamente junto a este script.

COMO USARLO:
    python3 inventario_tienda.py

REQUISITOS:
    Solo Python 3. No necesitas instalar nada mas (sqlite3 y csv
    vienen incluidos).
===================================================================
"""

import os
import csv
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "tienda.db")


# ============================================================
# UTILIDADES DE ENTRADA (validan lo que escribe el usuario)
# ============================================================

def pedir_float(mensaje, permitir_vacio=False, default=None):
    while True:
        valor = input(mensaje).strip().replace("$", "")
        if permitir_vacio and valor == "":
            return default
        try:
            return float(valor)
        except ValueError:
            print("   \u26a0\ufe0f  Escribe solo un numero (ej. 80.50). Intenta de nuevo.")


def pedir_int(mensaje, permitir_vacio=False, default=None):
    while True:
        valor = input(mensaje).strip()
        if permitir_vacio and valor == "":
            return default
        try:
            return int(valor)
        except ValueError:
            print("   \u26a0\ufe0f  Escribe solo un numero entero (ej. 10). Intenta de nuevo.")


# ============================================================
# BASE DE DATOS
# ============================================================

def conectar():
    return sqlite3.connect(DB_NAME)


def crear_tablas():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE NOT NULL,
            nombre TEXT NOT NULL,
            categoria TEXT,
            talla TEXT,
            color TEXT,
            precio_costo REAL NOT NULL,
            precio_venta REAL NOT NULL,
            stock_actual INTEGER DEFAULT 0,
            stock_minimo INTEGER DEFAULT 5,
            fecha_creacion TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS entradas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id INTEGER NOT NULL,
            cantidad INTEGER NOT NULL,
            precio_costo REAL,
            proveedor TEXT,
            fecha TEXT,
            FOREIGN KEY (producto_id) REFERENCES productos(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ventas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id INTEGER NOT NULL,
            cantidad INTEGER NOT NULL,
            precio_venta REAL NOT NULL,
            total REAL NOT NULL,
            fecha TEXT,
            metodo_pago TEXT
        )
    ''')

    conn.commit()
    conn.close()


# ============================================================
# PRODUCTOS
# ============================================================

def agregar_producto():
    print("\n--- AGREGAR PRODUCTO NUEVO ---")
    nombre = input("Nombre del producto (ej. Playera basica): ").strip()
    categoria = input("Categoria (ej. Playeras, Pantalones, Vestidos): ").strip()
    talla = input("Talla (ej. S, M, L, XL o 28, 30...): ").strip()
    color = input("Color: ").strip()

    precio_costo = pedir_float("Precio de costo, solo el numero (ej. 80.50): ")
    precio_venta = pedir_float("Precio de venta, solo el numero (ej. 150): ")
    stock_inicial = pedir_int("Cantidad inicial en stock: ")
    stock_minimo = pedir_int(
        "Stock minimo antes de avisarte para reabastecer (Enter = 5): ",
        permitir_vacio=True, default=5
    )

    if precio_costo < 0 or precio_venta <= 0 or stock_inicial < 0:
        print("\u26a0\ufe0f  Los precios y cantidades deben ser positivos. Intenta de nuevo.")
        return

    conn = conectar()
    cursor = conn.cursor()

    # Se inserta primero para obtener un ID, y con ese ID se arma el codigo
    cursor.execute('''
        INSERT INTO productos (codigo, nombre, categoria, talla, color,
                                precio_costo, precio_venta, stock_actual,
                                stock_minimo, fecha_creacion)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', ('TEMP', nombre, categoria, talla, color, precio_costo,
          precio_venta, stock_inicial, stock_minimo,
          datetime.now().strftime("%Y-%m-%d %H:%M")))

    producto_id = cursor.lastrowid
    cat_prefix = (categoria[:3] or "GEN").upper()
    color_prefix = (color[:3] or "N-A").upper()
    codigo = f"{cat_prefix}-{color_prefix}-{talla.upper()}-{producto_id:03d}"

    cursor.execute('UPDATE productos SET codigo = ? WHERE id = ?', (codigo, producto_id))
    conn.commit()
    conn.close()

    print(f"\n\u2705 Producto agregado. Codigo: {codigo}")
    print(f"   Usa este codigo en la etiqueta fisica de la prenda.")


def buscar_producto(termino=None):
    if termino is None:
        termino = input("Buscar por nombre, codigo o categoria: ").strip()

    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM productos
        WHERE nombre LIKE ? OR codigo LIKE ? OR categoria LIKE ?
        ORDER BY categoria, nombre
    ''', (f'%{termino}%', f'%{termino}%', f'%{termino}%'))
    resultados = cursor.fetchall()
    conn.close()
    return resultados


def mostrar_productos(productos):
    if not productos:
        print("No se encontraron productos.")
        return
    print(f"\n{'CODIGO':<16}{'NOMBRE':<20}{'TALLA':<7}{'COLOR':<10}{'STOCK':<7}{'PRECIO':<9}")
    print("-" * 69)
    for p in productos:
        # p: id, codigo, nombre, categoria, talla, color, costo, venta, stock, stock_min, fecha
        alerta = " \u26a0\ufe0f" if p[8] <= p[9] else ""
        print(f"{p[1]:<16}{p[2]:<20}{p[4]:<7}{p[5]:<10}{p[8]:<7}${p[7]:<8.2f}{alerta}")


def listar_inventario():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM productos ORDER BY categoria, nombre')
    productos = cursor.fetchall()
    conn.close()
    mostrar_productos(productos)
    if productos:
        valor_total = sum(p[7] * p[8] for p in productos)
        print(f"\nProductos distintos: {len(productos)}   |   Valor del inventario a precio de venta: ${valor_total:,.2f}")


def productos_bajo_stock():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM productos WHERE stock_actual <= stock_minimo ORDER BY stock_actual')
    productos = cursor.fetchall()
    conn.close()
    print("\n\u26a0\ufe0f  PRODUCTOS QUE DEBERIAS REABASTECER PRONTO:")
    mostrar_productos(productos)


def _seleccionar_producto(termino):
    productos = buscar_producto(termino)
    if not productos:
        print("\u274c Producto no encontrado.")
        return None
    if len(productos) == 1:
        return productos[0]

    mostrar_productos(productos)
    codigo = input("Hay varias coincidencias. Escribe el codigo EXACTO: ").strip()
    for p in productos:
        if p[1] == codigo:
            return p
    print("\u274c Codigo no encontrado entre los resultados.")
    return None


# ============================================================
# ENTRADAS DE MERCANCIA
# ============================================================

def registrar_entrada():
    print("\n--- REGISTRAR ENTRADA DE MERCANCIA ---")
    termino = input("Codigo o nombre del producto que esta llegando: ").strip()
    producto = _seleccionar_producto(termino)
    if producto is None:
        print("Si es un producto nuevo, agregalo primero con la opcion 1 del menu.")
        return

    producto_id, nombre, precio_costo_actual = producto[0], producto[2], producto[6]

    cantidad = pedir_int(f"Cantidad que esta entrando de '{nombre}': ")
    if cantidad <= 0:
        print("\u274c La cantidad debe ser mayor a cero.")
        return

    precio_costo = pedir_float(
        f"Precio de costo actual (Enter = mantener ${precio_costo_actual:.2f}): ",
        permitir_vacio=True, default=precio_costo_actual
    )
    proveedor = input("Proveedor (opcional, Enter para omitir): ").strip()

    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO entradas (producto_id, cantidad, precio_costo, proveedor, fecha)
        VALUES (?, ?, ?, ?, ?)
    ''', (producto_id, cantidad, precio_costo, proveedor,
          datetime.now().strftime("%Y-%m-%d %H:%M")))

    cursor.execute('''
        UPDATE productos SET stock_actual = stock_actual + ?, precio_costo = ?
        WHERE id = ?
    ''', (cantidad, precio_costo, producto_id))

    conn.commit()
    conn.close()
    print(f"\u2705 Entrada registrada: +{cantidad} unidades de '{nombre}'.")


# ============================================================
# VENTAS
# ============================================================

def registrar_venta():
    print("\n--- REGISTRAR VENTA ---")
    termino = input("Codigo o nombre del producto vendido: ").strip()
    producto = _seleccionar_producto(termino)
    if producto is None:
        return

    producto_id, nombre, precio_venta_actual, stock_actual = (
        producto[0], producto[2], producto[7], producto[8]
    )

    cantidad = pedir_int(f"Cantidad vendida (stock disponible: {stock_actual}): ")
    if cantidad <= 0:
        print("\u274c La cantidad debe ser mayor a cero.")
        return
    if cantidad > stock_actual:
        print(f"\u274c No hay suficiente stock. Solo quedan {stock_actual} unidades de '{nombre}'.")
        return

    precio_venta = pedir_float(
        f"Precio de venta unitario (Enter = ${precio_venta_actual:.2f}): ",
        permitir_vacio=True, default=precio_venta_actual
    )
    total = precio_venta * cantidad
    metodo_pago = input("Metodo de pago (efectivo/tarjeta/transferencia, Enter = efectivo): ").strip() or "efectivo"

    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO ventas (producto_id, cantidad, precio_venta, total, fecha, metodo_pago)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (producto_id, cantidad, precio_venta, total,
          datetime.now().strftime("%Y-%m-%d %H:%M"), metodo_pago))

    cursor.execute('UPDATE productos SET stock_actual = stock_actual - ? WHERE id = ?',
                   (cantidad, producto_id))

    conn.commit()
    conn.close()
    print(f"\u2705 Venta registrada: {cantidad}x '{nombre}' = ${total:.2f} ({metodo_pago})")


def historial_ventas():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT v.fecha, p.codigo, p.nombre, v.cantidad, v.total, v.metodo_pago
        FROM ventas v
        JOIN productos p ON v.producto_id = p.id
        ORDER BY v.fecha DESC
        LIMIT 30
    ''')
    ventas = cursor.fetchall()
    conn.close()

    if not ventas:
        print("Aun no hay ventas registradas.")
        return

    print(f"\n{'FECHA':<18}{'CODIGO':<16}{'PRODUCTO':<20}{'CANT':<6}{'TOTAL':<9}{'PAGO'}")
    print("-" * 80)
    total_general = 0
    for v in ventas:
        print(f"{v[0]:<18}{v[1]:<16}{v[2]:<20}{v[3]:<6}${v[4]:<8.2f}{v[5]}")
        total_general += v[4]
    print("-" * 80)
    print(f"Total de las ultimas {len(ventas)} ventas mostradas: ${total_general:,.2f}")


def reporte_del_dia():
    hoy = datetime.now().strftime("%Y-%m-%d")
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*), SUM(total) FROM ventas WHERE fecha LIKE ?', (f'{hoy}%',))
    num_ventas, total = cursor.fetchone()
    conn.close()

    total = total or 0
    print(f"\n\U0001f4ca RESUMEN DE HOY ({hoy})")
    print(f"   Ventas realizadas: {num_ventas or 0}")
    print(f"   Total vendido: ${total:,.2f}")


# ============================================================
# EXPORTAR A EXCEL/CSV
# ============================================================

def exportar_inventario_csv():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT codigo, nombre, categoria, talla, color, precio_costo,
               precio_venta, stock_actual, stock_minimo
        FROM productos ORDER BY categoria, nombre
    ''')
    productos = cursor.fetchall()
    conn.close()

    nombre_archivo = os.path.join(
        BASE_DIR, f"inventario_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    )
    with open(nombre_archivo, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['Codigo', 'Nombre', 'Categoria', 'Talla', 'Color',
                          'Precio Costo', 'Precio Venta', 'Stock Actual', 'Stock Minimo'])
        writer.writerows(productos)

    print(f"\u2705 Inventario exportado a '{os.path.basename(nombre_archivo)}' (abrelo con Excel).")


# ============================================================
# MENU PRINCIPAL
# ============================================================

def menu():
    crear_tablas()
    opciones = {
        '1': ("Agregar producto nuevo", agregar_producto),
        '2': ("Registrar entrada de mercancia", registrar_entrada),
        '3': ("Registrar venta", registrar_venta),
        '4': ("Ver inventario completo", listar_inventario),
        '5': ("Ver productos con stock bajo", productos_bajo_stock),
        '6': ("Buscar producto", lambda: mostrar_productos(buscar_producto())),
        '7': ("Ver historial de ventas", historial_ventas),
        '8': ("Resumen de ventas de hoy", reporte_del_dia),
        '9': ("Exportar inventario a Excel/CSV", exportar_inventario_csv),
    }

    while True:
        print("\n" + "=" * 42)
        print("   SISTEMA DE INVENTARIO Y VENTAS")
        print("=" * 42)
        for clave, (texto, _) in opciones.items():
            print(f"{clave}. {texto}")
        print("0. Salir")

        opcion = input("\nElige una opcion: ").strip()

        if opcion == '0':
            print("\n\u00a1Hasta luego! \U0001f44b")
            break
        elif opcion in opciones:
            opciones[opcion][1]()
        else:
            print("Opcion no valida, intenta de nuevo.")


if __name__ == "__main__":
    try:
        menu()
    except KeyboardInterrupt:
        print("\n\nPrograma cerrado.")
