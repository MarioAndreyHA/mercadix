from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
import math
import os
import uuid
import json
import jwt
import datetime
from functools import wraps



app = Flask(__name__)
CORS(app)

# LLAVE MAESTRA PARA ENCRIPTAR .env
app.config['SECRET_KEY'] = 'mercadix_super_secreto_2026_seguridad_extrema'

def token_requerido(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        token = None
        # Vue enviará el token en el encabezado "Authorization: Bearer <token>"
        if 'Authorization' in request.headers:
            partes = request.headers['Authorization'].split()
            if len(partes) == 2 and partes[0] == 'Bearer':
                token = partes[1]
        
        if not token:
            return jsonify({'error': 'Acceso denegado: Falta el token de seguridad'}), 401
            
        try:
            # Desencriptamos el token usando nuestra llave maestra
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            usuario_id_token = data['usuario_id']
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Tu sesión ha expirado, vuelve a iniciar sesión'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token inválido o corrupto'}), 401
            
        # Le pasamos el ID del usuario verificado a la ruta que lo solicitó
        return f(usuario_id_token, *args, **kwargs)
    return decorador

# ============================================================================
# CONFIGURACIÓN DE BASE DE DATOS
# ============================================================================
DB_HOST = "localhost"
DB_NAME = "tienda"
DB_USER = "postgres"
DB_PASS = "admin"

import os # Asegúrate de tener esto arriba con tus imports

def obtener_conexion():
    url_bd = os.getenv("DATABASE_URL")
    # Si existe DATABASE_URL, estamos en Render
    if url_bd:
        return psycopg2.connect(url_bd, sslmode='require', client_encoding='utf8')
    
    # Si no existe, usamos tu base de datos local
    return psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        client_encoding='utf8'
    )

# CONFIGURACIÓN PARA SUBIDA DE IMÁGENES
CARPETA_SUBIDAS = os.path.join(os.getcwd(), 'static', 'uploads')
os.makedirs(CARPETA_SUBIDAS, exist_ok=True) 
app.config['UPLOAD_FOLDER'] = CARPETA_SUBIDAS
@app.route('/', methods=['GET'])
def inicio():
    return jsonify({"mensaje": "¡La API de la tienda está conectada!"})

# ============================================================================
# RUTAS DE USUARIOS Y AUTENTICACIÓN
# ============================================================================

@app.route('/api/registro', methods=['POST'])
def registrar_usuario():
    datos = request.json
    nombre = datos.get('nombre')
    apellidos = datos.get('apellidos')
    email = datos.get('correo') 
    password = datos.get('password')
    telefono = datos.get('telefono')
    direccion = datos.get('direccion')
    referencias = datos.get('referencias', '') # NUEVO CAMPO
    rol = datos.get('rol', 'cliente') 
    
    password_hash = generate_password_hash(password)
    
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
        if cursor.fetchone():
            return jsonify({"error": "Este correo ya está registrado"}), 400
            
        cursor.execute(
            """
            INSERT INTO usuarios (nombre, apellidos, email, password_hash, telefono, direccion, referencias, rol) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id, nombre, apellidos, email, telefono, direccion, referencias, rol;
            """,
            (nombre, apellidos, email, password_hash, telefono, direccion, referencias, rol)
        )
        
        nuevo = cursor.fetchone()
        conexion.commit()
        cursor.close()
        conexion.close()
        
        return jsonify({
            "mensaje": "Cuenta creada",
            "usuario": {
                "id": nuevo[0], "nombre": nuevo[1], "apellidos": nuevo[2], 
                "email": nuevo[3], "telefono": nuevo[4], "direccion": nuevo[5], 
                "referencias": nuevo[6], "rol": nuevo[7]
            }
        }), 201
    except Exception as e:
        if 'conexion' in locals(): conexion.rollback()
        return jsonify({"error": "Error interno al registrar."}), 500


@app.route('/api/login', methods=['POST'])
def iniciar_sesion():
    datos = request.json
    email = datos.get('email')
    password_ingresado = datos.get('password')
    
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM usuarios WHERE email = %s;", (email,))
        usuario = cursor.fetchone()
        cursor.close()
        conexion.close()
        
        if usuario and check_password_hash(usuario['password_hash'], password_ingresado):
            token = jwt.encode({
                'usuario_id': usuario['id'],
                'rol': usuario['rol'],
                'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
            }, app.config['SECRET_KEY'], algorithm="HS256")

            return jsonify({
                "mensaje": "Login exitoso",
                "token": token,
                "usuario": { 
                    "id": usuario['id'], "nombre": usuario['nombre'], 
                    "apellidos": usuario['apellidos'], "email": usuario['email'], 
                    "telefono": usuario['telefono'], "direccion": usuario['direccion'], 
                    "referencias": usuario.get('referencias', ''), "rol": usuario['rol']
                }
            }), 200
        else:
            return jsonify({"error": "Correo o contraseña incorrectos"}), 401
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================================================
# RUTAS DE PRODUCTOS (CATÁLOGO E INVENTARIO)
# ============================================================================

@app.route('/api/categorias', methods=['GET'])
def obtener_categorias():
    """Devuelve la lista de categorías únicas de absolutamente toda la base de datos"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        # Buscamos todas las categorías que existen, sin repetir
        cursor.execute("SELECT DISTINCT categoria FROM productos WHERE categoria IS NOT NULL ORDER BY categoria;")
        categorias = [fila[0] for fila in cursor.fetchall()]
        cursor.close()
        conexion.close()
        return jsonify(["Todas"] + categorias), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/productos', methods=['GET'])
def listar_productos():
    """Devuelve productos limitados por página y filtrados desde la base de datos"""
    try:
        # 1. Recibimos qué página quiere ver el usuario y qué está buscando
        pagina = int(request.args.get('page', 1))
        limite = int(request.args.get('limit', 12)) # Mostraremos 12 productos por página
        categoria = request.args.get('categoria', 'Todas')
        busqueda = request.args.get('busqueda', '')
        
        offset = (pagina - 1) * limite
        
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        
        # 2. Armamos la consulta dinámicamente según lo que haya filtrado
        query_base = "FROM productos p LEFT JOIN usuarios u ON p.vendedor_id = u.id WHERE 1=1"
        parametros = []
        
        if categoria != 'Todas':
            query_base += " AND p.categoria = %s"
            parametros.append(categoria)
            
        if busqueda:
            # ILIKE ignora mayúsculas y minúsculas
            query_base += " AND (p.nombre ILIKE %s OR p.descripcion ILIKE %s)"
            parametros.extend([f"%{busqueda}%", f"%{busqueda}%"])
        
        # 3. Contamos cuántos resultados hay en total para saber cuántas páginas pintar
        cursor.execute(f"SELECT COUNT(*) as total {query_base}", tuple(parametros))
        total_productos = cursor.fetchone()['total']
        total_paginas = math.ceil(total_productos / limite) if total_productos > 0 else 1
        
        # 4. Traemos ÚNICAMENTE los 12 productos de la página solicitada
        query_final = f"SELECT p.*, u.nombre AS vendedor_nombre {query_base} ORDER BY p.id DESC LIMIT %s OFFSET %s;"
        parametros.extend([limite, offset])
        
        cursor.execute(query_final, tuple(parametros))
        productos = cursor.fetchall()
        
        cursor.close()
        conexion.close()
        
        return jsonify({
            "productos": productos,
            "total_paginas": total_paginas,
            "pagina_actual": pagina,
            "total_productos": total_productos
        }), 200
    except Exception as e:
        print(f"❌ ERROR AL CARGAR CATÁLOGO: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/productos', methods=['POST'])
def crear_producto():
    """Ruta para agregar productos nuevos con categoría"""
    datos = request.json
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        galeria_json = json.dumps(datos.get('galeria', []))
        cursor.execute(
            """
            INSERT INTO productos (nombre, descripcion, precio, stock, imagen_url, vendedor_id, categoria, galeria) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id;
            """,
            (datos.get('nombre'), datos.get('descripcion'), datos.get('precio'), 
             datos.get('stock'), datos.get('imagen_url'), datos.get('vendedor_id'), 
             datos.get('categoria', 'Otros'), galeria_json)
        )
        nuevo_id = cursor.fetchone()[0]
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Producto agregado", "producto_id": nuevo_id}), 201
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/api/productos/<int:producto_id>', methods=['PUT'])
def actualizar_producto(producto_id):
    """Actualiza los datos de un producto, incluyendo su categoría"""
    datos = request.json
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        galeria_json = json.dumps(datos.get('galeria', []))
        cursor.execute(
            """
            UPDATE productos 
            SET nombre = %s, descripcion = %s, precio = %s, stock = %s, imagen_url = %s, categoria = %s, galeria = %s
            WHERE id = %s AND vendedor_id = %s;
            """,
            (datos['nombre'], datos['descripcion'], datos['precio'], datos['stock'], 
             datos['imagen_url'], datos.get('categoria', 'Otros'), galeria_json, producto_id, datos['vendedor_id'])
        )
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Producto actualizado"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        return jsonify({"error": "Error interno al actualizar producto"}), 500


@app.route('/api/productos/<int:producto_id>', methods=['DELETE'])
def eliminar_producto(producto_id):
    """Elimina un producto del catálogo"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM productos WHERE id = %s;", (producto_id,))
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Producto eliminado correctamente"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        print(f"❌ ERROR AL ELIMINAR: {str(e)}")
        return jsonify({"error": "No se puede eliminar un producto que ya tiene ventas registradas"}), 400


@app.route('/api/productos/vendedor/<int:vendedor_id>', methods=['GET'])
def obtener_productos_vendedor(vendedor_id):
    """Devuelve los productos de un vendedor específico"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM productos WHERE vendedor_id = %s ORDER BY id DESC;", (vendedor_id,))
        productos_vendedor = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(productos_vendedor), 200
    except Exception as e:
        print(f"❌ ERROR AL OBTENER INVENTARIO: {str(e)}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# RUTAS DEL CARRITO DE COMPRAS
# ============================================================================

@app.route('/api/carrito/<int:usuario_id>', methods=['GET'])
def obtener_carrito(usuario_id):
    """Devuelve los productos que un usuario tiene en su carrito"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT c.producto_id as id, c.cantidad, p.nombre, p.precio, p.imagen_url, p.stock 
            FROM carrito c
            JOIN productos p ON c.producto_id = p.id
            WHERE c.usuario_id = %s
            ORDER BY c.id ASC;
        """, (usuario_id,))
        carrito_items = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(carrito_items), 200
    except Exception as e:
        print(f"❌ ERROR AL OBTENER CARRITO: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/carrito', methods=['POST'])
def agregar_al_carrito():
    """Agrega un producto al carrito o suma la cantidad si ya existe"""
    datos = request.json
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        
        # Usamos ON CONFLICT de PostgreSQL. Si el usuario ya tiene este producto, 
        # en lugar de dar error, simplemente actualizamos la cantidad.
        cursor.execute("""
            INSERT INTO carrito (usuario_id, producto_id, cantidad)
            VALUES (%s, %s, %s)
            ON CONFLICT (usuario_id, producto_id) 
            DO UPDATE SET cantidad = carrito.cantidad + EXCLUDED.cantidad;
        """, (datos['usuario_id'], datos['producto_id'], datos['cantidad']))
        
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Carrito actualizado"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        print(f"❌ ERROR AL ACTUALIZAR CARRITO: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/carrito/actualizar', methods=['PUT'])
def actualizar_cantidad_carrito():
    """Establece una cantidad exacta (para los botones + y - del frontend)"""
    datos = request.json
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("""
            UPDATE carrito SET cantidad = %s 
            WHERE usuario_id = %s AND producto_id = %s;
        """, (datos['cantidad'], datos['usuario_id'], datos['producto_id']))
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Cantidad actualizada"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/api/carrito/<int:usuario_id>/<int:producto_id>', methods=['DELETE'])
def eliminar_del_carrito(usuario_id, producto_id):
    """Quita un producto específico del carrito"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM carrito WHERE usuario_id = %s AND producto_id = %s;", (usuario_id, producto_id))
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Producto eliminado del carrito"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/api/carrito/<int:usuario_id>', methods=['DELETE'])
def vaciar_carrito(usuario_id):
    """Vacía el carrito por completo (útil después de una compra exitosa)"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM carrito WHERE usuario_id = %s;", (usuario_id,))
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Carrito vaciado"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        return jsonify({"error": str(e)}), 500

# ============================================================================
# RUTAS DE ÓRDENES Y VENTAS
# ============================================================================

@app.route('/api/ordenes', methods=['POST'])
def crear_orden():
    """Procesa una compra y descuenta el stock"""
    datos = request.json
    usuario_id = datos.get('usuario_id')
    productos_req = datos.get('productos')
    
    try:
        if not productos_req or len(productos_req) == 0:
            raise Exception("Tu carrito está vacío.")
            
        total = sum(int(item['cantidad']) * float(item['precio']) for item in productos_req)
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        
        # Verificar Stock
        for item in productos_req:
            cursor.execute("SELECT stock, nombre FROM productos WHERE id = %s;", (item['id'],))
            resultado = cursor.fetchone()
            if resultado is None:
                raise Exception(f"El producto ya no existe.")
            stock_actual, nombre_prod = resultado
            if stock_actual < int(item['cantidad']):
                raise Exception(f"Stock insuficiente para '{nombre_prod}'. Quedan {stock_actual}.")
        
        # Crear Orden
        cursor.execute(
            "INSERT INTO ordenes (usuario_id, total, estado_pago) VALUES (%s, %s, %s) RETURNING id;",
            (usuario_id, total, 'Pagado')
        )
        orden_id = cursor.fetchone()[0]
        
        # Guardar Detalles y Descontar Stock
        for item in productos_req:
            cursor.execute(
                "INSERT INTO detalles_orden (orden_id, producto_id, cantidad, precio_unitario) VALUES (%s, %s, %s, %s);",
                (orden_id, item['id'], int(item['cantidad']), float(item['precio']))
            )
            cursor.execute(
                "UPDATE productos SET stock = stock - %s WHERE id = %s;",
                (int(item['cantidad']), item['id'])
            )
            
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Orden procesada exitosamente", "orden_id": orden_id}), 201
        
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        print(f"❌ ERROR AL CREAR ORDEN: {str(e)}")
        return jsonify({"error": str(e)}), 400


@app.route('/api/ordenes/usuario/<int:usuario_id>', methods=['GET'])
def historial_compras(usuario_id):
    """Devuelve el historial de compras de un cliente"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM ordenes WHERE usuario_id = %s ORDER BY id DESC;", (usuario_id,))
        ordenes = cursor.fetchall()
        
        for orden in ordenes:
            cursor.execute(
                """
                SELECT d.*, p.nombre, p.imagen_url, p.vendedor_id, u.nombre as vendedor_nombre 
                FROM detalles_orden d 
                JOIN productos p ON d.producto_id = p.id 
                LEFT JOIN usuarios u ON p.vendedor_id = u.id
                WHERE d.orden_id = %s;
                """, 
                (orden['id'],)
            )
            orden['detalles'] = cursor.fetchall()
            
        cursor.close()
        conexion.close()
        return jsonify(ordenes)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ventas/vendedor/<int:vendedor_id>', methods=['GET'])
def historial_ventas_vendedor(vendedor_id):
    """Devuelve las ventas con datos completos del cliente, fecha y estado de envío"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        cursor.execute(
            """
            SELECT 
                o.id AS orden_id,
                o.fecha,
                u.id AS cliente_id,
                u.nombre AS cliente_nombre,
                u.email AS cliente_email,
                u.telefono AS cliente_telefono,
                u.direccion AS cliente_direccion,
                u.referencias AS cliente_referencias,
                p.id AS producto_id, 
                p.nombre AS producto_nombre,
                p.imagen_url,
                det.cantidad,
                CAST(det.precio_unitario AS FLOAT) AS precio_unitario,
                CAST((det.cantidad * det.precio_unitario) AS FLOAT) AS subtotal,
                o.estado_pago,
                det.estado_envio
            FROM detalles_orden det
            JOIN productos p ON det.producto_id = p.id
            JOIN ordenes o ON det.orden_id = o.id
            JOIN usuarios u ON o.usuario_id = u.id
            WHERE p.vendedor_id = %s
            ORDER BY o.id DESC;
            """,
            (vendedor_id,)
        )
        ventas = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(ventas), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/ventas/envio', methods=['PUT'])
def actualizar_estado_envio():
    """Actualiza si un producto ya fue enviado"""
    datos = request.json
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute(
            "UPDATE detalles_orden SET estado_envio = %s WHERE orden_id = %s AND producto_id = %s;",
            (datos['estado_envio'], datos['orden_id'], datos['producto_id'])
        )
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Estado de envío actualizado"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/api/usuarios/<int:usuario_id>', methods=['PUT'])
@token_requerido 
def actualizar_perfil(usuario_id_token, usuario_id):
    """Permite al usuario actualizar sus datos y protege el cambio de contraseña"""
    if usuario_id_token != usuario_id:
        return jsonify({"error": "Bloqueo de seguridad: No tienes permiso para editar esta cuenta"}), 403

    datos = request.json
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        
        # Si el usuario está intentando cambiar su contraseña
        if datos.get('password_nuevo'):
            # 1. Verificamos su contraseña actual
            cursor.execute("SELECT password_hash FROM usuarios WHERE id = %s;", (usuario_id,))
            resultado = cursor.fetchone()
            
            # Si no existe o no coincide, bloqueamos la acción
            if not resultado or not check_password_hash(resultado[0], datos['password_actual']):
                return jsonify({"error": "La contraseña actual es incorrecta"}), 400
                
            # 2. Si todo está bien, encriptamos la nueva y actualizamos todo
            password_hash = generate_password_hash(datos['password_nuevo'])
            cursor.execute(
                """
                UPDATE usuarios 
                SET nombre = %s, apellidos = %s, telefono = %s, direccion = %s, password_hash = %s
                WHERE id = %s;
                """,
                (datos['nombre'], datos['apellidos'], datos['telefono'], datos['direccion'], password_hash, usuario_id)
            )
        else:
            # Si los campos de contraseña vienen vacíos, solo actualizamos los datos públicos
            cursor.execute(
                """
                UPDATE usuarios 
                SET nombre = %s, apellidos = %s, telefono = %s, direccion = %s, referencias = %s
                WHERE id = %s;
                """,
                (datos['nombre'], datos['apellidos'], datos['telefono'], datos['direccion'], datos.get('referencias', ''), usuario_id)
            )
            
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Perfil actualizado correctamente"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        return jsonify({"error": str(e)}), 500

# ============================================================================
# RUTAS DE RESEÑAS
# ============================================================================

@app.route('/api/resenas', methods=['POST'])
def crear_resena():
    datos = request.json
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute(
            "INSERT INTO resenas (producto_id, usuario_id, calificacion, comentario) VALUES (%s, %s, %s, %s);",
            (datos['producto_id'], datos['usuario_id'], datos['calificacion'], datos['comentario'])
        )
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Reseña guardada"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/resenas/producto/<int:producto_id>', methods=['GET'])
def obtener_resenas(producto_id):
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT r.*, u.nombre as usuario_nombre 
            FROM resenas r 
            JOIN usuarios u ON r.usuario_id = u.id 
            WHERE r.producto_id = %s 
            ORDER BY r.id DESC;
        """, (producto_id,))
        resenas = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(resenas), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================================================
# RUTAS DE CHAT Y MENSAJES
# ============================================================================

@app.route('/api/mensajes', methods=['POST'])
def enviar_mensaje():
    datos = request.json
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("""
            INSERT INTO mensajes (orden_id, producto_id, remitente_id, destinatario_id, contenido)
            VALUES (%s, %s, %s, %s, %s)
        """, (datos['orden_id'], datos['producto_id'], datos['remitente_id'], datos['destinatario_id'], datos['contenido']))
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Mensaje enviado correctamente"}), 201
    except Exception as e:
        print(f"❌ ERROR AL ENVIAR MENSAJE: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/mensajes/chat/<int:orden_id>/<int:producto_id>', methods=['GET'])
def obtener_chat(orden_id, producto_id):
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT m.*, u.nombre as remitente_nombre 
            FROM mensajes m
            JOIN usuarios u ON m.remitente_id = u.id
            WHERE m.orden_id = %s AND m.producto_id = %s
            ORDER BY m.fecha ASC;
        """, (orden_id, producto_id))
        mensajes = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(mensajes), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/mensajes/bandeja/<int:usuario_id>', methods=['GET'])
def obtener_bandeja_entrada(usuario_id):
    """Devuelve la lista de chats activos para el inbox del menú principal"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        # Usamos DISTINCT ON de PostgreSQL para traer solo el último mensaje de cada chat
        cursor.execute("""
            SELECT DISTINCT ON (m.orden_id, m.producto_id)
                m.orden_id, m.producto_id, p.nombre as producto_nombre,
                m.contenido as ultimo_mensaje, m.fecha,
                CASE 
                    WHEN m.remitente_id = %s THEN m.destinatario_id 
                    ELSE m.remitente_id 
                END as contacto_id,
                u_contacto.nombre as contacto_nombre
            FROM mensajes m
            JOIN productos p ON m.producto_id = p.id
            JOIN usuarios u_contacto ON (
                CASE WHEN m.remitente_id = %s THEN m.destinatario_id ELSE m.remitente_id END
            ) = u_contacto.id
            WHERE m.remitente_id = %s OR m.destinatario_id = %s
            ORDER BY m.orden_id, m.producto_id, m.fecha DESC;
        """, (usuario_id, usuario_id, usuario_id, usuario_id))
        bandeja = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(bandeja), 200
    except Exception as e:
        print(f"❌ ERROR AL CARGAR BANDEJA: {str(e)}")
        return jsonify({"error": str(e)}), 500

# ============================================================================
# RUTAS DE SUPER ADMIN
# ============================================================================

@app.route('/api/admin/metricas', methods=['GET'])
def obtener_metricas_globales():
    """Calcula métricas avanzadas y actividad reciente para el Dashboard"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("SELECT COUNT(*) as total_usuarios FROM usuarios;")
        total_usuarios = cursor.fetchone()['total_usuarios']
        
        cursor.execute("SELECT COUNT(*) as total_ordenes, COALESCE(SUM(total), 0) as ingresos_totales FROM ordenes WHERE estado_pago = 'Pagado';")
        ventas_data = cursor.fetchone()
        
        cursor.execute("SELECT COUNT(*) as total_productos FROM productos;")
        total_productos = cursor.fetchone()['total_productos']
        
        # NUEVO: Obtenemos las últimas 5 ventas en tiempo real
        cursor.execute("""
            SELECT o.id, o.total, o.fecha, u.nombre as cliente_nombre 
            FROM ordenes o 
            JOIN usuarios u ON o.usuario_id = u.id 
            ORDER BY o.id DESC LIMIT 5;
        """)
        ultimas_ventas = cursor.fetchall()
        
        # NUEVO: Calculamos cuántos admins, vendedores y clientes hay
        cursor.execute("SELECT rol, COUNT(*) as cantidad FROM usuarios GROUP BY rol;")
        roles_data = cursor.fetchall()

        cursor.close()
        conexion.close()
        
        return jsonify({
            "total_usuarios": total_usuarios,
            "total_ordenes": ventas_data['total_ordenes'],
            "ingresos_totales": ventas_data['ingresos_totales'],
            "total_productos": total_productos,
            "ultimas_ventas": ultimas_ventas,
            "distribucion_roles": roles_data
        }), 200
    except Exception as e:
        print(f"❌ ERROR EN MÉTRICAS ADMIN: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/usuarios', methods=['GET'])
def listar_todos_usuarios():
    """Devuelve la lista completa de personas registradas"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        # Traemos todo excepto las contraseñas
        cursor.execute("SELECT id, nombre, apellidos, email, telefono, rol FROM usuarios ORDER BY id DESC;")
        usuarios = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(usuarios), 200
    except Exception as e:
        print(f"❌ ERROR AL LISTAR USUARIOS: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/productos', methods=['GET'])
def admin_listar_todos_productos():
    """Auditoría global: Devuelve absolutamente todos los productos y quién los vende"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT p.*, u.nombre AS vendedor_nombre, u.email AS vendedor_email 
            FROM productos p 
            LEFT JOIN usuarios u ON p.vendedor_id = u.id 
            ORDER BY p.id DESC;
        """)
        productos = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(productos), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/usuarios/<int:usuario_id>', methods=['DELETE'])
def admin_eliminar_usuario(usuario_id):
    """Poder destructivo: Elimina a un usuario por completo"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM usuarios WHERE id = %s;", (usuario_id,))
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Usuario eliminado permanentemente"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        return jsonify({"error": "Error: Verifica que tu base de datos tenga ON DELETE CASCADE o que el usuario no tenga órdenes activas."}), 400

@app.route('/api/admin/productos/<int:producto_id>', methods=['DELETE'])
def admin_eliminar_producto(producto_id):
    """Poder destructivo: Elimina cualquier producto que incumpla las reglas"""
    try:
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM productos WHERE id = %s;", (producto_id,))
        conexion.commit()
        cursor.close()
        conexion.close()
        return jsonify({"mensaje": "Producto eliminado del sistema"}), 200
    except Exception as e:
        if 'conexion' in locals():
            conexion.rollback()
        return jsonify({"error": "No se puede eliminar porque ya está en un historial de compras."}), 400

@app.route('/api/upload', methods=['POST'])
def subir_imagen():
    """Recibe un archivo físico, lo guarda y devuelve su URL pública"""
    if 'imagen' not in request.files:
        return jsonify({"error": "No se envió ningún archivo"}), 400
        
    archivo = request.files['imagen']
    if archivo.filename == '':
        return jsonify({"error": "Nombre vacío"}), 400
        
    if archivo:
        extension = archivo.filename.rsplit('.', 1)[1].lower() if '.' in archivo.filename else 'jpg'
        nombre_unico = f"{uuid.uuid4().hex}.{extension}"
        ruta_guardado = os.path.join(app.config['UPLOAD_FOLDER'], nombre_unico)
        archivo.save(ruta_guardado)
        url_publica = f"http://127.0.0.1:5000/static/uploads/{nombre_unico}"
        return jsonify({"url": url_publica}), 200


@app.route('/ping', methods=['GET'])
def mantener_despierto():
    """Ruta ligera para el monitor de Uptime/Better Stack"""
    return "pong", 200


if __name__ == '__main__':
    app.run(debug=True, port=5000)