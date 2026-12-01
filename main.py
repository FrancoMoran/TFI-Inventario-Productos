# _IMPORTACION
import sqlite3
import os
from datetime import datetime
from colorama import Fore, Style, init

# Inicializa colorama para que cada print vuelva a su color normal automaticamente
init(autoreset=True)

# _CONFIGURACION
RUTA_DB = "inventario.db"
CARPETA_LOGS = "logs"
RUTA_LOG = f"{CARPETA_LOGS}/inventario.log"


def crear_carpeta():
    """Crea la carpeta de logs si no existe de forma segura."""
    try:
        os.makedirs(CARPETA_LOGS, exist_ok=True)
    except OSError as error:
        print(Fore.RED + f"No se pudo crear la carpeta de logs: {error}")


def registrar_log(nivel, mensaje):
    """Agrega una linea con fecha, nivel y mensaje al archivo de registro."""
    fecha_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    linea = f"{fecha_hora} | {nivel} | {mensaje}\n"
    archivo = None
    try:
        archivo = open(RUTA_LOG, "a", encoding="utf-8")
        archivo.write(linea)
    except OSError as error:
        print(Fore.RED + f"Error al escribir el log: {error}")
    finally:
        # Garantiza el cierre del archivo incluso si ocurre un error al escribir
        if archivo is not None and not archivo.closed:
            archivo.close()


# _MENSAJES CON COLORAMA
def mostrar_exito(texto):
    """Muestra un mensaje de operacion exitosa en verde."""
    print(Fore.GREEN + f"✔ {texto}")


def mostrar_error(texto):
    """Muestra un mensaje de error en rojo."""
    print(Fore.RED + f"✘{texto}")


def mostrar_aviso(texto):
    """Muestra un aviso o advertencia en amarillo."""
    print(Fore.YELLOW + f"! {texto}")


def mostrar_titulo(texto):
    """Muestra el titulo en cian brillante."""
    print()
    print(Fore.CYAN + Style.BRIGHT + f"=== {texto} ===")


# _BASE DE DATOS
def ejecutar_consulta(sql, parametros=(), traer_datos=False):
    """
    Ejecuta una consulta SQL parametrizada y cierra la conexion al finalizar.
    Devuelve una lista de tuplas si traer_datos es True, o la cantidad de filas afectadas.
    """
    conexion = None
    try:
        conexion = sqlite3.connect(RUTA_DB)
        cursor = conexion.cursor()
        cursor.execute(sql, parametros)

        if traer_datos:
            registros = cursor.fetchall()
            return list(registros)

        conexion.commit()
        return cursor.rowcount
    except sqlite3.Error as error:
        mostrar_error(f"Error en la base de datos: {error}")
        registrar_log("ERROR", f"Base de datos: {error}")
        return [] if traer_datos else 0
    finally:
        if conexion is not None:
            conexion.close()


def crear_tabla():
    """Crea la tabla 'productos' si aun no existe en la base de datos."""
    sql = """
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            descripcion TEXT,
            cantidad INTEGER NOT NULL,
            precio REAL NOT NULL,
            categoria TEXT
        )
    """
    ejecutar_consulta(sql)
    registrar_log("INFO", "Programa iniciado. Tabla 'productos' verificada.")


# _VALIDACIONES
def pedir_texto(mensaje, obligatorio=True, actual=None):
    """Solicita un texto por consola, permitiendo mantener un valor actual si se indica."""
    while True:
        if actual is not None:
            texto = input(f"{mensaje} [{actual}]: ").strip()
            return actual if texto == "" else texto

        texto = input(f"{mensaje}: ").strip()
        if texto == "" and obligatorio:
            mostrar_error("Este campo no puede estar vacio.")
            continue
        return texto


def pedir_entero(mensaje, actual=None):
    """Solicita un numero entero no negativo."""
    while True:
        if actual is not None:
            texto = input(f"{mensaje} [{actual}]: ").strip()
            if texto == "":
                return actual
        else:
            texto = input(f"{mensaje}: ").strip()

        try:
            numero = int(texto)
            if numero < 0:
                mostrar_error("El numero no puede ser negativo.")
                continue
            return numero
        except ValueError:
            mostrar_error("Ingresa un numero entero valido (ej: 10).")


def pedir_decimal(mensaje, actual=None):
    """Solicita un numero decimal no negativo (acepta coma o punto)."""
    while True:
        if actual is not None:
            texto = input(f"{mensaje} [{actual}]: ").strip()
            if texto == "":
                return actual
        else:
            texto = input(f"{mensaje}: ").strip()

        try:
            numero = float(texto.replace(",", "."))
            if numero < 0:
                mostrar_error("El numero no puede ser negativo.")
                continue
            return numero
        except ValueError:
            mostrar_error("Ingresa un numero valido (ej: 1500.50).")


def confirmar(mensaje: str) -> bool:
    """Pide confirmacion s/n y devuelve True solo si el usuario responde 's'."""
    respuesta = input(f"{mensaje} (s/n): ").strip().lower()
    return respuesta == "s"


# _LOGICA DE CRUD
def mostrar_tabla(productos):
    """Imprime una lista de tuplas de productos en formato de tabla."""
    if not productos:
        mostrar_aviso("No hay productos para mostrar.")
        return

    encabezado = f"{'ID':<5}{'NOMBRE':<22}{'CANT.':<8}{'PRECIO':<12}{'CATEGORiA':<16}DESCRIPCIoN"
    print(Fore.CYAN + Style.BRIGHT + encabezado)
    print(Fore.CYAN + "-" * 85)

    for producto in productos:
        # Cada producto es una tupla con las columnas de la tabla
        id_prod, nombre, descripcion, cantidad, precio, categoria = producto
        print(
            f"{id_prod:<5}{nombre[:20]:<22}{cantidad:<8}"
            f"${precio:<11.2f}{(categoria or '')[:14]:<16}{descripcion or ''}"
        )

    print(Fore.CYAN + "-" * 85)
    print(f"Total: {len(productos)} producto(s)")


def obtener_producto_por_id(id_producto):
    """Busca un producto por su ID y devuelve su tupla o None si no existe."""
    resultado = ejecutar_consulta(
        "SELECT * FROM productos WHERE id = ?", (id_producto,), traer_datos=True
    )
    try:
        return resultado[0]  # type: ignore
    except (IndexError, TypeError):
        return None 
    #return resultado[0] if resultado else None

# FUNCIONALIDADES

def registrar_producto():
    """Pide los datos de un nuevo producto y lo guarda en la base de datos."""
    mostrar_titulo("REGISTRAR PRODUCTO")
    nombre = pedir_texto("Nombre")
    descripcion = pedir_texto("Descripcion (opcional)", obligatorio=False)
    cantidad = pedir_entero("Cantidad")
    precio = pedir_decimal("Precio")
    categoria = pedir_texto("Categoria (opcional)", obligatorio=False)

    # Tupla con los valores del nuevo registro
    datos_producto = (nombre, descripcion, cantidad, precio, categoria)
    sql = """
        INSERT INTO productos (nombre, descripcion, cantidad, precio, categoria)
        VALUES (?, ?, ?, ?, ?)
    """
    filas = ejecutar_consulta(sql, datos_producto)
    if filas > 0: # type: ignore
        mostrar_exito(f"Producto '{nombre}' registrado correctamente.")
        registrar_log("INFO", f"Producto registrado: {nombre} (cant: {cantidad}, precio: {precio})")


def ver_productos():
    """Consulta los productos, permite ordenarlos y mostrarlos."""
    mostrar_titulo("LISTADO DE PRODUCTOS")
    productos = ejecutar_consulta("SELECT * FROM productos ORDER BY id", traer_datos=True)
    #Agrego seccion para dar opciones de visualizacion de los productos 
    if productos:
        ordenar_productos = {
            "1": ("ID", 0),
            "2": ("Nombre", 1),
            "3": ("Cantidad", 3),
            "4": ("Precio", 4),
        }
        print("Ordenar por: 1. ID | 2. Nombre | 3. Cantidad | 4. Precio")
        eleccion = input("Elegi criterio (Enter para ID): ").strip()
        if eleccion in ordenar_productos:
            _, indice = ordenar_productos[eleccion]
            # Ordenamos la lista en el lugar usando .sort() y minusculas si es texto
            if indice == 1:
                productos.sort(key=lambda item: item[indice].lower()) #type: ignore 
            else:
                productos.sort(key=lambda item: item[indice]) #type: ignore 

    mostrar_tabla(productos)
    registrar_log("INFO", "Se consulto el listado de productos.")


def actualizar_producto():
    """Actualiza los datos de un producto existente conservando valores si se deja vacio."""
    mostrar_titulo("ACTUALIZAR PRODUCTO")
    id_producto = pedir_entero("ID del producto a actualizar")
    producto = obtener_producto_por_id(id_producto)

    if producto is None:
        mostrar_error(f"No existe un producto con ID {id_producto}.")
        return

    _, nombre, descripcion, cantidad, precio, categoria = producto

    mostrar_aviso("Presiona Enter para mantener el valor actual.")
    nuevo_nombre = pedir_texto("Nombre", actual=nombre)
    nueva_descripcion = pedir_texto("Descripcion", actual=descripcion or "")
    nueva_cantidad = pedir_entero("Cantidad", actual=cantidad)
    nuevo_precio = pedir_decimal("Precio", actual=precio)
    nueva_categoria = pedir_texto("Categoria", actual=categoria or "")

    parametros = (
        nuevo_nombre,
        nueva_descripcion,
        nueva_cantidad,
        nuevo_precio,
        nueva_categoria,
        id_producto,
    )
    sql = """
        UPDATE productos
        SET nombre = ?, descripcion = ?, cantidad = ?, precio = ?, categoria = ?
        WHERE id = ?
    """
    filas = ejecutar_consulta(sql, parametros)
    try:   
        if filas > 0: # type: ignore
            mostrar_exito("Producto actualizado correctamente.")
            registrar_log("INFO", f"Producto actualizado: ID {id_producto} ({nuevo_nombre})")
    except TypeError:
        mostrar_error("No se pudo vveriicar la acetualizacion del registro")


def eliminar_producto():
    """Muestra un producto por ID, pide confirmacion y lo elimina de la base."""
    mostrar_titulo("ELIMINAR PRODUCTO")
    id_producto = pedir_entero("ID del producto a eliminar")
    producto = obtener_producto_por_id(id_producto)

    if producto is None:
        mostrar_error(f"No existe un producto con ID {id_producto}.")
        return
    
    mostrar_tabla([producto])
    if not confirmar("¿Seguro que queres eliminarlo?"):
        mostrar_aviso("Eliminacion cancelada.")
        return

    filas = ejecutar_consulta("DELETE FROM productos WHERE id = ?", (id_producto,))
    try:
        if filas > 0: # type: ignore
            mostrar_exito("Producto eliminado correctamente.")
            registrar_log("WARNING", f"Producto eliminado: ID {id_producto} ({producto[1]})")
    except TypeError:
        mostrar_error("No se puedo veriicar la eliminacion del producto")

# _MENU PRINCIPAL
def mostrar_menu(opciones_menu):
    """Imprime el menu principal incluyendo varias opciones."""
    print()
    print(Fore.MAGENTA + Style.BRIGHT + "╔══════════════════════════════════╗")
    print(Fore.MAGENTA + Style.BRIGHT + "║       SISTEMA DE INVENTARIO      ║")
    print(Fore.MAGENTA + Style.BRIGHT + "╚══════════════════════════════════╝")
    print("1. Registrar producto")
    print("2. Ver productos")
    print("3. Actualizar producto")
    print("4. Eliminar producto")
    print("0. Salir")


def main():
    """Inicia la aplicacion y gestiona el bucle principal del menu."""
    crear_carpeta()
    crear_tabla()

    acciones = {
        "1": ("Registrar producto", registrar_producto),
        "2": ("Ver productos", ver_productos),
        "3": ("Actualizar producto", actualizar_producto),
        "4": ("Eliminar producto", eliminar_producto),
    }

    while True:
        mostrar_menu(acciones)
        opcion = input("Elegi una opcion: ").strip()

        if opcion == "0":
            registrar_log("INFO", "Programa finalizado.")
            print(Fore.CYAN + "¡Hasta luego!")
            break
        elif opcion in acciones:
            _, funcion_elegida = acciones[opcion]
            funcion_elegida()
        else:
            mostrar_error("Opcion invalida. Proba de nuevo.")


if __name__ == "__main__":
    main()
# condicion para ejecutar este modulo como modulo principal ( que no entre en loop)