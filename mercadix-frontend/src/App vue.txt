<script setup>
import { ref, computed, onMounted, watch } from 'vue'

// ============================================================================
// 1. VARIABLES GENERALES Y NAVEGACIÓN
// ============================================================================
const textoBusqueda = ref('')
const mostrarMenuUsuario = ref(false)

// ============================================================================
// 2. SISTEMA DE USUARIOS Y AUTENTICACIÓN
// ============================================================================
const usuarioActual = ref(null) 
const mostrarLogin = ref(false)
const formLogin = ref({ email: '', password: '' })
const errorLogin = ref('') 

const formRegistro = ref({ nombre: '', apellidos: '', correo: '', password: '', telefono: '', direccion: '', referencias: '', rol: 'cliente' })

const iniciarSesion = async () => {
  errorLogin.value = '' 
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(formLogin.value)
    })
    const datos = await respuesta.json()
    
    if (respuesta.ok) {
      usuarioActual.value = datos.usuario 
      localStorage.setItem('usuarioMercadix', JSON.stringify(datos.usuario)) 
      localStorage.setItem('tokenMercadix', datos.token)
      mostrarLogin.value = false 
      formLogin.value = { email: '', password: '' } 
      
      if (vistaActual.value === 'registro') {
        vistaActual.value = 'catalogo'
      }
      
      await cargarCarritoBD()
    } else {
      errorLogin.value = datos.error 
    }
  } catch (error) {
    errorLogin.value = "Error al conectar con el servidor"
  }
}

const registrarCuenta = async () => {
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/registro`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(formRegistro.value)
    })
    
    const data = await respuesta.json()
    
    if (respuesta.ok) {
      mostrarAlerta('¡Cuenta Creada!', 'Bienvenido a Mercadix. Ya puedes iniciar sesión para comenzar.', 'exito', () => {
        formRegistro.value = { nombre: '', apellidos: '', correo: '', password: '', telefono: '', direccion: '', referencias: '', rol: 'cliente' }
        vistaActual.value = 'catalogo'
        mostrarLogin.value = true
      })
    } else {
      mostrarAlerta('Error en el Registro', data.error, 'error')
    }
  } catch (error) {
    console.error("Error al registrar:", error)
    mostrarAlerta('Error de Conexión', 'Hubo un problema al conectar con el servidor.', 'error')
  }
}

// VARIABLES DEL MODAL DE ALERTAS / ÉXITO
const modalAlerta = ref({
  visible: false,
  titulo: '',
  mensaje: '',
  tipo: 'exito', // Puede ser 'exito' o 'error'
  accionAceptar: null // Función opcional al cerrar el modal
})

const mostrarAlerta = (titulo, mensaje, tipo = 'exito', accion = null) => {
  modalAlerta.value = { visible: true, titulo, mensaje, tipo, accionAceptar: accion }
}

const cerrarAlerta = () => {
  if (modalAlerta.value.accionAceptar) {
    modalAlerta.value.accionAceptar()
  }
  modalAlerta.value.visible = false
}

// NUEVAS VARIABLES PARA EL PERFIL
const formPerfil = ref({ nombre: '', apellidos: '', telefono: '', direccion: '', referencias: '', password_actual: '', password_nuevo: '', password_confirmar: '' })
const mensajePerfil = ref('')
const errorPerfil = ref('')
const mostrarPasswords = ref(false)

const cargarDatosPerfil = async () => {
  if (!usuarioActual.value) return
  formPerfil.value = { 
    nombre: usuarioActual.value.nombre || '', 
    apellidos: usuarioActual.value.apellidos || '', 
    telefono: usuarioActual.value.telefono || '', 
    direccion: usuarioActual.value.direccion || '', 
    referencias: usuarioActual.value.referencias || '', 
    password_actual: '', password_nuevo: '', password_confirmar: '' 
  }
  mensajePerfil.value = ''
  errorPerfil.value = ''
  vistaActual.value = 'perfil'
}

const actualizarMiPerfil = async () => {
  errorPerfil.value = ''
  
  // Validación de seguridad frontal
  if (formPerfil.value.password_nuevo) {
    if (!formPerfil.value.password_actual) {
      errorPerfil.value = "Debes ingresar tu contraseña actual para hacer el cambio."
      return
    }
    if (formPerfil.value.password_nuevo !== formPerfil.value.password_confirmar) {
      errorPerfil.value = "Las contraseñas nuevas no coinciden."
      return
    }
  }

  try {
    const token = localStorage.getItem('tokenMercadix') // 1. Recuperamos la llave

    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/usuarios/${usuarioActual.value.id}`, {
      method: 'PUT',
      headers: { 
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}` // 2. Mostramos la llave al guardia
      },
      body: JSON.stringify(formPerfil.value)
    })
    
    if (respuesta.ok) {
      mostrarAlerta('Perfil Actualizado', 'Tus datos personales y de envío han sido guardados correctamente.', 'exito')
      
      // Actualizamos el almacenamiento local
      usuarioActual.value = {
        ...usuarioActual.value,
        nombre: formPerfil.value.nombre,
        apellidos: formPerfil.value.apellidos,
        telefono: formPerfil.value.telefono,
        direccion: formPerfil.value.direccion,
        referencias: formPerfil.value.referencias
      }
      localStorage.setItem('usuarioMercadix', JSON.stringify(usuarioActual.value))

      formPerfil.value.password_actual = ''
      formPerfil.value.password_nuevo = ''
      formPerfil.value.password_confirmar = ''
    } else {
      const data = await respuesta.json()
      errorPerfil.value = data.error 
    }
  } catch (error) { 
    console.error(error) 
    errorPerfil.value = "Error al conectar con el servidor."
  }
}

const cerrarSesion = () => {
  usuarioActual.value = null
  vistaActual.value = 'catalogo'
  carrito.value = [] // NUEVO: Limpiamos la pantalla del carrito por seguridad
  localStorage.setItem('carritoMercadix', JSON.stringify([]))
  localStorage.removeItem('usuarioMercadix')
  mostrarMenuUsuario.value = false
  localStorage.removeItem('tokenMercadix') // Destruimos el token al salir
}
// ============================================================================
// 3. CATÁLOGO Y RESEÑAS
// ============================================================================
const productos = ref([])
const productoSeleccionado = ref(null)
const resenasProducto = ref([])
const formResena = ref({ calificacion: 5, comentario: '' })
const cantidadDetalle = ref(1)
const categoriaSeleccionada = ref('Todas')
const categoriasDisponibles = ref(['Todas'])

// Variables de paginación
const paginaActual = ref(1)
const totalPaginas = ref(1)

// Descarga solo la lista de categorías
const cargarCategorias = async () => {
  try {
    const res = await fetch(`${import.meta.env.VITE_API_URL}/api/categorias`)
    if (res.ok) categoriasDisponibles.value = await res.json()
  } catch (e) { console.error("Error categorías:", e) }
}

// Descarga los productos enviándole a Python la página y los filtros
const cargarCatalogo = async (pagina = 1) => {
  paginaActual.value = pagina
  try {
    const url = new URL(`${import.meta.env.VITE_API_URL}/api/productos`)
    url.searchParams.append('page', pagina)
    url.searchParams.append('limit', 12)
    url.searchParams.append('categoria', categoriaSeleccionada.value)
    if (textoBusqueda.value) url.searchParams.append('busqueda', textoBusqueda.value)
    
    const res = await fetch(url)
    if (res.ok) {
      const data = await res.json()
      productos.value = data.productos
      totalPaginas.value = data.total_paginas
    }
  } catch (e) { console.error("Error catálogo:", e) }
}

watch([categoriaSeleccionada, textoBusqueda], () => {
  cargarCatalogo(1)
})

// NUEVA VARIABLE PARA CONTROLAR LA FOTO GRANDE
const imagenActivaDetalle = ref('')

const verDetalle = async (producto) => {
  // 1. LO QUE YA TENÍAS (Variables básicas y Scroll)
  productoSeleccionado.value = producto
  cantidadDetalle.value = 1 
  window.scrollTo({ top: 0, behavior: 'smooth' })

  // 2. LO NUEVO (Lógica de la Galería de Imágenes)
  imagenActivaDetalle.value = producto.imagen_url // Inicia mostrando la foto de portada
  
  // Aseguramos que la galería sea un array (por si PostgreSQL lo manda como texto)
  if (typeof productoSeleccionado.value.galeria === 'string') {
    productoSeleccionado.value.galeria = JSON.parse(productoSeleccionado.value.galeria)
  }
  // Si no tiene galería, le ponemos un arreglo vacío para que no marque error
  if (!productoSeleccionado.value.galeria) {
    productoSeleccionado.value.galeria = []
  }

  // 3. LO QUE YA TENÍAS (Cambio de vista y Descarga de Reseñas)
  vistaActual.value = 'detalle'

  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/resenas/producto/${producto.id}`)
    if (respuesta.ok) {
      resenasProducto.value = await respuesta.json()
    } else {
      resenasProducto.value = []
    }
  } catch (error) {
    console.error("Error al cargar reseñas:", error)
  }
}

const enviarResena = async () => {
  if (!usuarioActual.value) return
  const payload = {
    producto_id: productoSeleccionado.value.id,
    usuario_id: usuarioActual.value.id,
    calificacion: formResena.value.calificacion,
    comentario: formResena.value.comentario
  }
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/resenas`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    if (respuesta.ok) {
      formResena.value = { calificacion: 5, comentario: '' }
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/resenas/producto/${productoSeleccionado.value.id}`)
      resenasProducto.value = await res.json()
    }
  } catch (error) {
    console.error("Error enviando reseña:", error)
  }
}

// ============================================================================
// 4. CARRITO Y CHECKOUT (CONECTADO A LA BASE DE DATOS)
// ============================================================================
const carrito = ref([])
const mostrarCarrito = ref(false)
const mostrarOpcionesPago = ref(false)
const historialCompras = ref([])

// NUEVO: Función maestra que descarga el carrito desde PostgreSQL
const cargarCarritoBD = async () => {
  if (!usuarioActual.value) return
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/carrito/${usuarioActual.value.id}`)
    if (respuesta.ok) carrito.value = await respuesta.json()
  } catch (error) {
    console.error("Error al cargar carrito:", error)
  }
}

// Ahora solo guardamos en localStorage si es un visitante (sin cuenta)
watch(carrito, (nuevoCarrito) => {
  if (!usuarioActual.value) {
    localStorage.setItem('carritoMercadix', JSON.stringify(nuevoCarrito))
  }
}, { deep: true })

const agregarAlCarrito = async (producto, cantidadAgregar = 1) => {
  const itemExistente = carrito.value.find(item => item.id === producto.id)
  if (itemExistente && (itemExistente.cantidad + cantidadAgregar) > producto.stock) {
    alert(`¡Lo sentimos! Solo puedes llevar hasta ${producto.stock} unidades.`)
    return
  }

  if (usuarioActual.value) {
    // Si tiene cuenta, guardamos directo en PostgreSQL
    await fetch(`${import.meta.env.VITE_API_URL}/api/carrito`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ usuario_id: usuarioActual.value.id, producto_id: producto.id, cantidad: cantidadAgregar })
    })
    await cargarCarritoBD()
  } else {
    // Si es visitante, se queda en local
    if (itemExistente) itemExistente.cantidad += cantidadAgregar
    else if (producto.stock > 0) carrito.value.push({ ...producto, cantidad: cantidadAgregar })
  }
}

const totalArticulos = computed(() => carrito.value.reduce((t, item) => t + item.cantidad, 0))
const costoTotal = computed(() => carrito.value.reduce((t, item) => t + (item.cantidad * item.precio), 0))

const aumentarCantidad = async (productoId) => {
  const item = carrito.value.find(i => i.id === productoId)
  if (!item) return
  if (item.cantidad >= item.stock) {
    alert("Has alcanzado el límite de stock.")
    return
  }
  
  if (usuarioActual.value) {
    await fetch(`${import.meta.env.VITE_API_URL}/api/carrito/actualizar`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ usuario_id: usuarioActual.value.id, producto_id: productoId, cantidad: item.cantidad + 1 })
    })
    await cargarCarritoBD()
  } else {
    item.cantidad++
  }
}

const disminuirCantidad = async (productoId) => {
  const item = carrito.value.find(i => i.id === productoId)
  if (!item || item.cantidad <= 1) return
  
  if (usuarioActual.value) {
    await fetch(`${import.meta.env.VITE_API_URL}/api/carrito/actualizar`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ usuario_id: usuarioActual.value.id, producto_id: productoId, cantidad: item.cantidad - 1 })
    })
    await cargarCarritoBD()
  } else {
    item.cantidad--
  }
}

const eliminarDelCarrito = (productoId) => {
  const item = carrito.value.find(i => i.id === productoId)
  if (!item) return

  solicitarConfirmacion(
    'Quitar del Carrito',
    `¿Estás seguro de que deseas quitar "${item.nombre}" de tu carrito de compras?`,
    async () => {
      if (usuarioActual.value) {
        await fetch(`${import.meta.env.VITE_API_URL}/api/carrito/${usuarioActual.value.id}/${productoId}`, { method: 'DELETE' })
        await cargarCarritoBD()
      } else {
        // Modo visitante local
        carrito.value = carrito.value.filter(i => i.id !== productoId)
      }
    }
  )
}

const irAlCheckout = () => {
  if (carrito.value.length === 0) return
  if (!usuarioActual.value) {
    mostrarCarrito.value = false
    mostrarLogin.value = true
    return
  }
  mostrarCarrito.value = false
  vistaActual.value = 'checkout'
  mostrarOpcionesPago.value = false 
}

const enviarOrden = async (metodoElegido) => {
  if (carrito.value.length === 0) return
  const payload = {
    usuario_id: usuarioActual.value.id,
    metodo_pago: metodoElegido, 
    productos: carrito.value.map(item => ({ id: item.id, cantidad: item.cantidad, precio: item.precio }))
  }
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/ordenes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    if (respuesta.ok) {
      // NUEVO: Si la compra es un éxito, borramos el carrito de la base de datos
      await fetch(`${import.meta.env.VITE_API_URL}/api/carrito/${usuarioActual.value.id}`, { method: 'DELETE' })
      carrito.value = []
      await cargarHistorial() 
      vistaActual.value = 'historial'
    } else {
      const errorData = await respuesta.json()
      alert("⚠️ No se pudo procesar el pago:\n" + errorData.error)
    }
  } catch (error) {
    console.error("Error enviando orden:", error)
    alert("Error de conexión con el servidor.")
  }
}

const cargarHistorial = async () => {
  if (!usuarioActual.value) return
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/ordenes/usuario/${usuarioActual.value.id}`)
    if (respuesta.ok) {
      historialCompras.value = await respuesta.json()
      vistaActual.value = 'historial' 
    }
  } catch (error) {
    console.error("Error al cargar el historial:", error)
  }
}

// ============================================================================
// 5. PANEL DE VENDEDOR
// ============================================================================
const pestanaVendedor = ref('inventario') 
const misProductos = ref([])
const misVentas = ref([])
const mostrarFormularioProducto = ref(false)
const formProducto = ref({ nombre: '', descripcion: '', precio: '', stock: '', imagen_url: '', categoria: '', galeria: [] })
const productoEnEdicion = ref(null) 
const mensajeAdmin = ref('')
const filtroEnvio = ref('Todos')
const formularioModificado = ref(false)
const congelarDetector = ref(false)

const togglePanelVendedor = async () => {
  mostrarMenuUsuario.value = false
  if (vistaActual.value !== 'vendedor') { 
    vistaActual.value = 'vendedor'        
    await cargarMisProductos()
    await cargarMisVentas()
  } else {
    vistaActual.value = 'catalogo'
  }
}

// Observador inteligente: solo detecta cambios si el formulario está abierto en pantalla
watch(() => formProducto.value, () => {
  if (!congelarDetector.value && mostrarFormularioProducto.value) {
    formularioModificado.value = true
  }
}, { deep: true })


const cargarMisProductos = async () => {
  if (!usuarioActual.value) return
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/productos/vendedor/${usuarioActual.value.id}`)
    if (respuesta.ok) misProductos.value = await respuesta.json()
  } catch (error) {
    console.error("Error cargando mis productos:", error)
  }
}

const cargarMisVentas = async () => {
  if (!usuarioActual.value) return
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/ventas/vendedor/${usuarioActual.value.id}`)
    if (respuesta.ok) misVentas.value = await respuesta.json()
  } catch (error) {
    console.error("Error cargando ventas:", error)
  }
}

const guardarProducto = async () => {
  try {
    const payload = { ...formProducto.value, vendedor_id: usuarioActual.value.id }
    let url = `${import.meta.env.VITE_API_URL}/api/productos`
    let metodo = 'POST'
    if (productoEnEdicion.value) {
      url = `${import.meta.env.VITE_API_URL}/api/productos/${productoEnEdicion.value}`
      metodo = 'PUT'
    }
    const respuesta = await fetch(url, {
      method: metodo,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    
    if (respuesta.ok) {
      await cargarMisProductos()
      await cargarCatalogo(1)
      
      cancelarFormulario()
      
      mensajeAdmin.value = productoEnEdicion.value ? '¡Producto actualizado!' : '¡Producto publicado!'
      setTimeout(() => mensajeAdmin.value = '', 3000) 
    }
  } catch (error) {
    console.error("Error guardando producto:", error)
  }
}

const subiendoImagen = ref(false)

const manejarSubidaImagen = async (evento) => {
  const archivos = evento.target.files
  if (!archivos.length) return
  
  subiendoImagen.value = true
  
  for (let i = 0; i < archivos.length; i++) {
    const formData = new FormData()
    formData.append('imagen', archivos[i])
    
    try {
      const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/upload`, { method: 'POST', body: formData })
      const datos = await respuesta.json()
      
      if (respuesta.ok) {
        // Si no hay portada, la primera que sube se vuelve portada. Si ya hay, se va a la galería.
        if (!formProducto.value.imagen_url) {
          formProducto.value.imagen_url = datos.url
        } else {
          if (!formProducto.value.galeria) formProducto.value.galeria = []
          formProducto.value.galeria.push(datos.url)
        }
      }
    } catch (error) { console.error("Error al subir:", error) }
  }
  subiendoImagen.value = false
}

const hacerPortada = (urlSeleccionada, indexGaleria) => {
  // Intercambia la portada actual por la foto seleccionada de la galería
  const portadaAntigua = formProducto.value.imagen_url
  formProducto.value.imagen_url = urlSeleccionada
  formProducto.value.galeria.splice(indexGaleria, 1, portadaAntigua)
}

const eliminarFotoGaleria = (index) => {
  formProducto.value.galeria.splice(index, 1)
}

const prepararEdicion = (producto) => {
  congelarDetector.value = true 

  productoEnEdicion.value = producto.id
  formProducto.value = { ...producto }
  mostrarFormularioProducto.value = true 
  window.scrollTo({ top: 0, behavior: 'smooth' }) 

  formularioModificado.value = false
  setTimeout(() => congelarDetector.value = false, 100) 
}

const cancelarFormulario = () => {
  congelarDetector.value = true // Apagamos el detector de alertas
  
  formularioModificado.value = false
  formProducto.value = { nombre: '', descripcion: '', precio: '', stock: '', imagen_url: '', categoria: '', galeria: [] }
  mostrarFormularioProducto.value = false
  productoEnEdicion.value = null
  
  setTimeout(() => congelarDetector.value = false, 100) // Lo encendemos de nuevo
}

const eliminarProducto = (productoId) => {
  // Buscamos el producto en el inventario del vendedor para sacar su nombre
  const producto = misProductos.value.find(p => p.id === productoId)
  const nombre = producto ? producto.nombre : 'este producto'

  solicitarConfirmacion(
    'Eliminar Publicación',
    `¿Estás seguro de que deseas eliminar "${nombre}" de tu tienda? Esta acción no se puede deshacer y el producto desaparecerá del catálogo público.`,
    async () => {
      try {
        const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/productos/${productoId}`, { method: 'DELETE' })
        if (respuesta.ok) {
          await cargarMisProductos()
          cargarCatalogo(1) // Forzamos que el catálogo público se actualice también
        } else {
          alert("Error al eliminar el producto. Verifica que no tenga órdenes pendientes.")
        }
      } catch (error) {
        console.error("Error al eliminar:", error)
      }
    }
  )
}

const actualizarEstadoEnvio = async (ordenId, productoId, nuevoEstado) => {
  try {
    await fetch(`${import.meta.env.VITE_API_URL}/api/ventas/envio`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ orden_id: ordenId, producto_id: productoId, estado_envio: nuevoEstado })
    })
    await cargarMisVentas() // Recargamos para ver el cambio
  } catch (error) {
    console.error("Error al actualizar envío:", error)
  }
}

const ventasFiltradas = computed(() => {
  if (filtroEnvio.value === 'Todos') return misVentas.value
  return misVentas.value.filter(v => v.estado_envio === filtroEnvio.value)
})

// ============================================================================
// 6. SISTEMA DE CHAT
// ============================================================================
const chatConfig = ref({ visible: false, orden_id: null, producto_id: null, destinatario_id: null, nombre_contacto: '' })
const mensajesChat = ref([])
const nuevoMensaje = ref('')

const abrirChat = async (ordenId, productoId, destinatarioId, nombreContacto) => {
  chatConfig.value = { visible: true, orden_id: ordenId, producto_id: productoId, destinatario_id: destinatarioId, nombre_contacto: nombreContacto }
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/mensajes/chat/${ordenId}/${productoId}`)
    if (respuesta.ok) mensajesChat.value = await respuesta.json()
  } catch (error) {
    console.error("Error cargando chat:", error)
  }
}

const enviarMensajeChat = async () => {
  if (!nuevoMensaje.value.trim() || !usuarioActual.value) return
  const payload = {
    orden_id: chatConfig.value.orden_id,
    producto_id: chatConfig.value.producto_id,
    remitente_id: usuarioActual.value.id,
    destinatario_id: chatConfig.value.destinatario_id,
    contenido: nuevoMensaje.value
  }
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/mensajes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    })
    if (respuesta.ok) {
      nuevoMensaje.value = '' 
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/mensajes/chat/${chatConfig.value.orden_id}/${chatConfig.value.producto_id}`)
      mensajesChat.value = await res.json()
    }
  } catch (error) {
    console.error("Error enviando mensaje:", error)
  }
}

// ============================================================================
// 7. CICLO DE VIDA (Carga Inicial y Persistencia)
// ============================================================================
// NUEVO SISTEMA DE NAVEGACIÓN (Intercepta y valida antes de cambiar)
const vistaInterna = ref('catalogo')

const vistaActual = computed({
  get: () => vistaInterna.value,
  set: (nuevaVista) => {
    if (nuevaVista === vistaInterna.value) return

    // 1. Guardia: Evitar ir a registro/login si ya hay sesión
    if (usuarioActual.value && (nuevaVista === 'registro' || nuevaVista === 'login')) {
      vistaInterna.value = 'catalogo'
      return
    }

    // 2. Guardia del Vendedor: Bloquear si hay cambios sin guardar
    if (vistaInterna.value === 'vendedor' && nuevaVista !== 'vendedor') {
      if (formularioModificado.value) {
        // Disparamos el modal y DETENEMOS el cambio de pantalla
        solicitarConfirmacion(
          'Cambios sin guardar',
          'Estás a punto de salir de tu tienda pero tienes información sin guardar. ¿Deseas descartar estos cambios?',
          () => {
            cancelarFormulario()
            vistaInterna.value = nuevaVista // Si el usuario confirma, ahora sí cambiamos de pantalla
            if (nuevaVista === 'catalogo') cargarCatalogo(paginaActual.value || 1)
          }
        )
        return // Retorno temprano: bloquea el renderizado de Vue al instante
      } else {
        cancelarFormulario() // Si no había cambios, limpia silenciosamente
      }
    }

    // 3. Aplicamos el cambio de vista normalmente si pasó los guardias
    vistaInterna.value = nuevaVista
    
    // 4. Seguro del Catálogo (auto-refresh)
    if (nuevaVista === 'catalogo') {
      cargarCatalogo(paginaActual.value || 1)
    }

    // 5. Sincronizar con el historial del navegador
    localStorage.setItem('vistaMercadix', nuevaVista)
    if (history.state?.vista !== nuevaVista) {
      history.pushState({ vista: nuevaVista }, '', `#${nuevaVista}`)
    }
  }
})

onMounted(async () => {
  const sesionGuardada = localStorage.getItem('usuarioMercadix')
  if (sesionGuardada) usuarioActual.value = JSON.parse(sesionGuardada)

  const carritoGuardado = localStorage.getItem('carritoMercadix')
  if (carritoGuardado) carrito.value = JSON.parse(carritoGuardado)

  const vistaGuardada = localStorage.getItem('vistaMercadix')
  if (vistaGuardada) vistaActual.value = vistaGuardada

  history.replaceState({ vista: vistaActual.value }, '', `#${vistaActual.value}`)
  window.addEventListener('popstate', (evento) => {
    let vistaDestino = (evento.state && evento.state.vista) ? evento.state.vista : 'catalogo'
    
    if (usuarioActual.value && (vistaDestino === 'registro' || vistaDestino === 'login')) {
      vistaActual.value = 'catalogo'
    } else {
      vistaActual.value = vistaDestino
    }
  })

try {
    await cargarCategorias()
    await cargarCatalogo()

    if (usuarioActual.value) {
    await cargarCarritoBD()
      if (vistaActual.value === 'admin') {
        await cargarMisProductos()
        await cargarMisVentas()
      } else if (vistaActual.value === 'historial') {
        await cargarHistorial()
      }
    }
    
    if (vistaActual.value === 'checkout' && carrito.value.length === 0) {
      vistaActual.value = 'catalogo'
    }
  } catch (error) {
    console.error("Error al cargar datos iniciales:", error)
  }
})

// ============================================================================
// 8. BANDEJA DE MENSAJES (INBOX)
// ============================================================================
const bandejaMensajes = ref([])

const cargarBandeja = async () => {
  if (!usuarioActual.value) return
  try {
    const respuesta = await fetch(`${import.meta.env.VITE_API_URL}/api/mensajes/bandeja/${usuarioActual.value.id}`)
    if (respuesta.ok) {
      bandejaMensajes.value = await respuesta.json()
      vistaActual.value = 'inbox'
    }
  } catch (error) {
    console.error("Error al cargar la bandeja:", error)
  }
}

// ============================================================================
// 9. PANEL SUPER ADMIN
// ============================================================================
const subPestanaAdmin = ref('dashboard') // Controla qué pestaña del panel vemos
const usuariosPlataforma = ref([])
const productosPlataforma = ref([])
const metricasGlobales = ref({ total_usuarios: 0, total_ordenes: 0, ingresos_totales: 0, total_productos: 0 })
// Filtros inteligentes para el Super Admin
const adminBuscadorUsuarios = ref('')
const adminFiltroStock = ref('Todos')

// Computados para buscar en tiempo real
const usuariosFiltradosAdmin = computed(() => {
  if (!adminBuscadorUsuarios.value) return usuariosPlataforma.value
  const busqueda = adminBuscadorUsuarios.value.toLowerCase()
  return usuariosPlataforma.value.filter(u => 
    u.nombre.toLowerCase().includes(busqueda) || 
    (u.apellidos && u.apellidos.toLowerCase().includes(busqueda)) || 
    u.email.toLowerCase().includes(busqueda)
  )
})

const productosFiltradosAdmin = computed(() => {
  let filtrados = productosPlataforma.value
  if (adminFiltroStock.value === 'Agotados') filtrados = filtrados.filter(p => p.stock <= 0)
  if (adminFiltroStock.value === 'Disponibles') filtrados = filtrados.filter(p => p.stock > 0)
  return filtrados
})

const abrirPanelSuperAdmin = async () => {
  vistaActual.value = 'superadmin'
  subPestanaAdmin.value = 'dashboard'
  mostrarMenuUsuario.value = false
  
  if (!usuarioActual.value || usuarioActual.value.rol !== 'admin') return
  await recargarDatosAdmin()
}

const recargarDatosAdmin = async () => {
  try {
    // Descargamos todo al mismo tiempo para que sea rapidísimo
    const [resMetricas, resUsuarios, resProductos] = await Promise.all([
      fetch(`${import.meta.env.VITE_API_URL}/api/admin/metricas`),
      fetch(`${import.meta.env.VITE_API_URL}/api/admin/usuarios`),
      fetch(`${import.meta.env.VITE_API_URL}/api/admin/productos`)
    ])
    
    if (resMetricas.ok) metricasGlobales.value = await resMetricas.json()
    if (resUsuarios.ok) usuariosPlataforma.value = await resUsuarios.json()
    if (resProductos.ok) productosPlataforma.value = await resProductos.json()
  } catch (error) {
    console.error("Error cargando panel admin:", error)
  }
}

// Funciones Destructivas 
const eliminarUsuarioGlobal = (id, nombre, rol) => {
  if (rol === 'admin') return 
  
  solicitarConfirmacion(
    'Aniquilar Cuenta',
    `¿Estás absolutamente seguro de eliminar al usuario "${nombre}"? Perderá todos sus productos, historial y acceso. Esta acción es irreversible.`,
    async () => {
      try {
        const res = await fetch(`${import.meta.env.VITE_API_URL}/api/admin/usuarios/${id}`, { method: 'DELETE' })
        if (res.ok) await recargarDatosAdmin()
        else alert("⚠ Error al eliminar.") // Podemos hacer un modal de error después
      } catch (error) { console.error(error) }
    }
  )
}

const eliminarProductoGlobal = (id, nombre) => {
  solicitarConfirmacion(
    'Eliminar Producto',
    `¿Deseas eliminar el producto "${nombre}" permanentemente del catálogo?`,
    async () => {
      try {
        const res = await fetch(`${import.meta.env.VITE_API_URL}/api/admin/productos/${id}`, { method: 'DELETE' })
        if (res.ok) {
          await recargarDatosAdmin()
          cargarCatalogo(1) // Actualiza el catálogo público también
        } else alert("⚠️ Error al eliminar.")
      } catch (error) { console.error(error) }
    }
  )
}

// VARIABLES DEL MODAL DE CONFIRMACIÓN CUSTOM
const modalConfirmacion = ref({
  visible: false,
  titulo: '',
  mensaje: '',
  accionSecuencia: null // Guarda la función que se ejecutará si el usuario dice "Sí"
})

const solicitarConfirmacion = (titulo, mensaje, accion) => {
  modalConfirmacion.value = { visible: true, titulo, mensaje, accionSecuencia: accion }
}

const ejecutarConfirmacion = async () => {
  if (modalConfirmacion.value.accionSecuencia) {
    await modalConfirmacion.value.accionSecuencia()
  }
  modalConfirmacion.value.visible = false
}



</script>


<template>
  <div class="min-h-screen bg-mercadix-gray font-sans relative">
    
    <!-- ======================= BARRA DE NAVEGACIÓN ======================= -->
    <nav class="bg-mercadix-purple text-mercadix-light p-2.5 shadow-md sticky top-0 z-50">
      <div class="container mx-auto flex justify-between items-center">
        
        <h1 class="text-2xl font-bold tracking-widest cursor-pointer" @click="vistaActual = 'catalogo'; textoBusqueda = ''">MERCADIX</h1>
        
        <div class="hidden md:flex flex-1 max-w-lg mx-8 relative">
          <input 
            v-model="textoBusqueda" 
            @focus="vistaActual = 'catalogo'"
            type="text" 
            placeholder="Buscar bisutería, accesorios..." 
            class="w-full px-5 py-2.5 rounded-full text-gray-800 focus:outline-none focus:ring-4 focus:ring-mercadix-yellow shadow-inner bg-white border border-transparent"
          >
          <svg class="w-5 h-5 absolute right-4 top-3 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg>
        </div>
        
        <div class="flex items-center space-x-6">
          <button @click="vistaActual = 'catalogo'" class="hover:text-mercadix-yellow transition-colors font-medium">Catálogo</button>
          
          <button @click="mostrarCarrito = true" class="relative text-mercadix-yellow hover:opacity-80 transition-opacity">
            <svg class="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z"></path></svg>
            <span v-if="totalArticulos > 0" class="absolute -top-2 -right-2 bg-red-500 text-white text-xs font-bold rounded-full w-5 h-5 flex items-center justify-center">{{ totalArticulos }}</span>
          </button>
          
          <div v-if="usuarioActual" class="relative">
            <button @click="mostrarMenuUsuario = !mostrarMenuUsuario" class="flex items-center hover:text-mercadix-yellow transition-colors focus:outline-none">
              <svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5.121 17.804A13.937 13.937 0 0112 16c2.5 0 4.847.655 6.879 1.804M15 10a3 3 0 11-6 0 3 3 0 016 0zm6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
            </button>

            <div v-if="mostrarMenuUsuario" class="absolute right-0 mt-3 w-56 bg-white rounded-md shadow-2xl py-2 text-gray-800 border border-gray-100 origin-top-right">
              <div class="px-4 py-3 border-b border-gray-100">
                <p class="text-sm text-gray-500">Hola,</p>
                <p class="font-bold text-mercadix-dark truncate">{{ usuarioActual.nombre }}</p>
                <span class="text-[10px] bg-mercadix-dark text-mercadix-light px-2 py-0.5 rounded uppercase mt-1 inline-block">{{ usuarioActual.rol }}</span>
              </div>
              <div class="py-1">
                <button @click="cargarHistorial(); mostrarMenuUsuario = false" class="block w-full text-left px-4 py-2 text-sm hover:bg-gray-50 transition-colors font-medium">Mis Compras</button>
                <button @click="cargarBandeja(); mostrarMenuUsuario = false" class="block w-full text-left px-4 py-2 text-sm hover:bg-gray-50 transition-colors font-medium">Mis Mensajes</button>
                <button @click="cargarDatosPerfil(); mostrarMenuUsuario = false" class="block w-full text-left px-4 py-2 text-sm hover:bg-gray-50 transition-colors font-medium">Mi Perfil</button>
                
                <!-- BOTÓN DE VENDEDOR: Lo ven Vendedores Y también los Admins -->
                <button v-if="usuarioActual.rol === 'vendedor' || usuarioActual.rol === 'admin'" @click="togglePanelVendedor" class="block w-full text-left px-4 py-2 text-sm hover:bg-gray-50 transition-colors font-medium text-blue-600">
                  {{ vistaActual === 'vendedor' ? 'Salir de Tienda' : 'Panel Vendedor' }}
                </button>
                
                <!-- BOTÓN DE SUPER ADMIN: Lo ven SOLO los Admins -->
                <button v-if="usuarioActual.rol === 'admin'" @click="abrirPanelSuperAdmin" class="block w-full text-left px-4 py-2 text-sm hover:bg-gray-50 transition-colors font-bold text-red-600">
                  Panel Super Admin
                </button>
              </div>
              <div class="border-t border-gray-100 mt-1 pt-1">
                <button @click="cerrarSesion" class="block w-full text-left px-4 py-2 text-sm text-red-600 hover:bg-red-50 transition-colors font-bold">Cerrar Sesión</button>
              </div>
            </div>
          </div>
          
          <div v-else class="flex items-center space-x-3">
            <button @click="vistaActual = 'registro'; mostrarLogin = false" class="text-mercadix-purple font-bold px-4 py-2 hover:bg-purple-50 rounded-md transition-colors bg-white">Crear Cuenta</button>
            <button @click="mostrarLogin = true" class="bg-mercadix-orange text-mercadix-light px-5 py-2 rounded-md font-semibold hover:opacity-90 shadow-sm">Iniciar Sesión</button>
          </div>
        </div>
      </div>
    </nav>

<!-- ======================= 1. PANTALLA: CATÁLOGO ======================= -->
    <main v-if="vistaActual === 'catalogo'" class="container mx-auto p-8">
      <h2 class="text-3xl font-bold text-mercadix-dark mb-8">Descubre nuestros productos</h2>
      
      <!-- FILTRO DE CATEGORÍAS -->
      <div class="flex justify-end mb-8">
        <div class="flex items-center bg-white border border-gray-200 rounded-lg p-2 shadow-sm w-full md:w-auto">
          <svg class="w-5 h-5 text-gray-400 ml-2 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z"></path></svg>
          <span class="font-bold text-gray-700 text-sm mr-3">Filtrar:</span>
          <select 
            v-model="categoriaSeleccionada" 
            class="bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-md focus:ring-mercadix-purple focus:border-mercadix-purple block w-full md:w-64 p-2 cursor-pointer outline-none">
            <option v-for="cat in categoriasDisponibles" :key="cat" :value="cat">
              {{ cat === 'Todas' ? 'Todas las categorías' : cat }}
            </option>
          </select>
        </div>
      </div>

      <div v-if="productos.length === 0" class="text-center py-12">
        <span class="text-6xl mb-4 block">🔍</span>
        <h3 class="text-2xl font-bold text-gray-500">No encontramos resultados para "{{ textoBusqueda }}"</h3>
        <p class="text-gray-400 mt-2">Intenta buscar con otras palabras.</p>
      </div>

      <div v-else class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div v-for="producto in productos" :key="producto.id" :class="{'opacity-75': producto.stock === 0}" class="bg-mercadix-light p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow relative">
          
          <div @click="verDetalle(producto)" class="h-48 rounded-lg mb-4 overflow-hidden bg-gray-100 flex items-center justify-center relative cursor-pointer group">
            <img v-if="producto.imagen_url" :src="`${import.meta.env.VITE_API_URL}${producto.imagen_url}`" :alt="producto.nombre" :class="{'grayscale': Number(producto.stock) <= 0}" class="w-full h-full object-cover transition-transform group-hover:scale-105" />
            <span v-else class="text-gray-400">[ Sin Imagen ]</span>
            
            <div v-if="Number(producto.stock) <= 0" class="absolute inset-0 bg-black bg-opacity-40 flex items-center justify-center">
              <span class="text-white font-black text-2xl tracking-widest uppercase border-4 border-white px-4 py-2 rotate-[-10deg]">Agotado</span>
            </div>
          </div>
          
          <h3 @click="verDetalle(producto)" class="text-xl font-bold text-mercadix-dark mb-1 cursor-pointer hover:text-mercadix-purple transition-colors">{{ producto.nombre }}</h3>
          
          <div class="mb-3 h-6">
            <span v-if="producto.stock > 0 && producto.stock <= 10" class="text-xs font-bold text-orange-600 bg-orange-100 px-2 py-1 rounded-full">¡Últimas {{ producto.stock }} unidades!</span>
            <span v-else-if="producto.stock > 10" class="text-xs font-semibold text-green-700 bg-green-100 px-2 py-1 rounded-full">Stock: {{ producto.stock }}</span>
            <span v-else class="text-xs font-bold text-red-600 bg-red-100 px-2 py-1 rounded-full">Sin stock disponible</span>
          </div>

          <p class="text-gray-600 text-sm mb-4 h-10 line-clamp-2">{{ producto.descripcion }}</p>
          
          <div class="flex justify-between items-center mt-4">
            <span class="text-2xl font-bold text-mercadix-purple">${{ producto.precio }}</span>
            <button @click="agregarAlCarrito(producto)" :disabled="Number(producto.stock) <= 0" :class="Number(producto.stock) <= 0 ? 'bg-gray-300 text-gray-500 cursor-not-allowed' : 'bg-mercadix-orange text-mercadix-light hover:opacity-90 active:scale-95'" class="px-4 py-2 rounded-md font-semibold transition-all">
              {{ Number(producto.stock) <= 0 ? 'Agotado' : 'Agregar' }}
            </button>
          </div>
        </div>
      </div>

      <!-- BARRA DE PAGINACIÓN -->
      <div v-if="totalPaginas > 1" class="flex justify-center items-center space-x-2 mt-12 mb-8">
        <button 
          @click="cargarCatalogo(paginaActual - 1)" 
          :disabled="paginaActual === 1"
          class="px-4 py-2 rounded-lg font-bold text-sm transition-all border border-gray-200"
          :class="paginaActual === 1 ? 'bg-gray-100 text-gray-400 cursor-not-allowed' : 'bg-white text-gray-700 hover:bg-mercadix-purple hover:text-white hover:border-mercadix-purple'">
          &larr; Anterior
        </button>
        
        <div class="flex space-x-1">
          <button 
            v-for="pag in totalPaginas" :key="pag"
            @click="cargarCatalogo(pag)"
            :class="paginaActual === pag ? 'bg-mercadix-purple text-white shadow-md' : 'bg-white text-gray-600 hover:bg-purple-50'"
            class="w-10 h-10 rounded-lg font-bold text-sm border border-gray-200 transition-all flex items-center justify-center">
            {{ pag }}
          </button>
        </div>

        <button 
          @click="cargarCatalogo(paginaActual + 1)" 
          :disabled="paginaActual === totalPaginas"
          class="px-4 py-2 rounded-lg font-bold text-sm transition-all border border-gray-200"
          :class="paginaActual === totalPaginas ? 'bg-gray-100 text-gray-400 cursor-not-allowed' : 'bg-white text-gray-700 hover:bg-mercadix-purple hover:text-white hover:border-mercadix-purple'">
          Siguiente &rarr;
        </button>
      </div>

    </main>

    <!-- ======================= 2. PANTALLA: REGISTRO ======================= -->
    <main v-if="vistaActual === 'registro'" class="min-h-[80vh] flex items-center justify-center bg-gray-50 p-4">
      <div class="bg-white p-8 rounded-2xl shadow-lg w-full max-w-2xl animate-fade-in border border-gray-100">
        <div class="text-center mb-8">
          <h2 class="text-3xl font-black text-mercadix-dark">Únete a Mercadix</h2>
          <p class="text-gray-500 mt-2">Completa tus datos para empezar a comprar o vender</p>
        </div>

        <form @submit.prevent="registrarCuenta" class="space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-semibold text-gray-700 mb-1">Nombre(s)</label>
              <input v-model="formRegistro.nombre" type="text" required class="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-mercadix-purple focus:border-transparent">
            </div>
            <div>
              <label class="block text-sm font-semibold text-gray-700 mb-1">Apellidos</label>
              <input v-model="formRegistro.apellidos" type="text" required class="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-mercadix-purple focus:border-transparent">
            </div>
          </div>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-semibold text-gray-700 mb-1">Correo Electrónico</label>
              <input v-model="formRegistro.correo" type="email" required class="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-mercadix-purple focus:border-transparent">
            </div>
            <div>
              <label class="block text-sm font-semibold text-gray-700 mb-1">Contraseña</label>
              <input v-model="formRegistro.password" type="password" required class="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-mercadix-purple focus:border-transparent">
            </div>
          </div>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-semibold text-gray-700 mb-1">Teléfono</label>
              <input v-model="formRegistro.telefono" type="tel" required class="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-mercadix-purple focus:border-transparent">
            </div>
            <div>
              <label class="block text-sm font-semibold text-gray-700 mb-1">Dirección de Envío</label>
              <input v-model="formRegistro.direccion" type="text" required class="w-full px-4 py-3 rounded-lg border border-gray-300 focus:ring-2 focus:ring-mercadix-purple focus:border-transparent">
            </div>
          </div>
          <div class="pt-4 border-t border-gray-100 mt-6">
            <label class="block text-sm font-bold text-gray-800 mb-3">¿Qué quieres hacer en Mercadix?</label>
            <div class="flex flex-col sm:flex-row gap-4">
              <label class="flex-1 relative cursor-pointer">
                <input type="radio" v-model="formRegistro.rol" value="cliente" class="peer sr-only" name="rol_usuario">
                <div class="p-4 rounded-xl border-2 border-gray-200 peer-checked:border-mercadix-purple peer-checked:bg-purple-50 transition-all text-center">
                  <span class="text-2xl mb-2 block">🛍️</span>
                  <span class="font-bold text-gray-800">Quiero Comprar</span>
                  <p class="text-xs text-gray-500 mt-1">Acceso al catálogo y ofertas</p>
                </div>
              </label>
              <label class="flex-1 relative cursor-pointer">
                <input type="radio" v-model="formRegistro.rol" value="vendedor" class="peer sr-only" name="rol_usuario">
                <div class="p-4 rounded-xl border-2 border-gray-200 peer-checked:border-blue-500 peer-checked:bg-blue-50 transition-all text-center">
                  <span class="text-2xl mb-2 block">🏪</span>
                  <span class="font-bold text-gray-800">Quiero Vender</span>
                  <p class="text-xs text-gray-500 mt-1">Panel de control y ventas</p>
                </div>
              </label>
            </div>
          </div>
          <div class="pt-6">
            <button type="submit" class="w-full bg-mercadix-purple text-white font-bold text-lg py-4 rounded-xl hover:bg-purple-700 transition-all shadow-md active:scale-95">Crear mi cuenta</button>
            <button type="button" @click="vistaActual = 'catalogo'; mostrarLogin = true" class="w-full mt-4 text-gray-500 font-semibold hover:text-gray-700 transition-colors">Ya tengo una cuenta, iniciar sesión</button>
          </div>
        </form>
      </div>
    </main>

    <!-- ======================= 3. PANTALLA: MI PERFIL ======================= -->
    <main v-if="vistaActual === 'perfil'" class="container mx-auto p-8 max-w-2xl animate-fade-in">
      <div class="bg-white p-8 rounded-xl shadow-sm border border-gray-100">
        <h2 class="text-3xl font-bold text-mercadix-dark mb-6">Mi Perfil</h2>

        <form @submit.prevent="actualizarMiPerfil" class="space-y-4">
          <div class="grid grid-cols-2 gap-4">
            <div><label class="block text-sm font-medium text-gray-700 mb-1">Nombre</label><input v-model="formPerfil.nombre" required class="w-full border border-gray-300 px-4 py-2 rounded-md"></div>
            <div><label class="block text-sm font-medium text-gray-700 mb-1">Apellidos</label><input v-model="formPerfil.apellidos" class="w-full border border-gray-300 px-4 py-2 rounded-md"></div>
          </div>
          <div class="grid grid-cols-2 gap-4">
            <div><label class="block text-sm font-medium text-gray-700 mb-1">Teléfono</label><input v-model="formPerfil.telefono" class="w-full border border-gray-300 px-4 py-2 rounded-md"></div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Correo Electrónico</label>
              <!-- El correo está deshabilitado para que no lo cambien -->
              <input :value="usuarioActual.email" disabled class="w-full border border-gray-200 bg-gray-50 px-4 py-2 rounded-md text-gray-500 cursor-not-allowed">
            </div>
          </div>
          <div><label class="block text-sm font-medium text-gray-700 mb-1">Dirección de Entrega Principal</label><input v-model="formPerfil.direccion" required class="w-full border border-gray-300 px-4 py-2 rounded-md" autocomplete="off  "></div>
          
          <div><label class="block text-sm font-medium text-gray-700 mb-1">Referencias de la casa (Opcional)</label><input v-model="formPerfil.referencias" placeholder="Ej. Casa azul de dos pisos, portón negro..." class="w-full border border-gray-300 px-4 py-2 rounded-md"></div>
          <div class="border-t border-gray-200 mt-8 pt-6">
            <div class="flex justify-between items-center mb-4">
              <h4 class="font-bold text-gray-800 text-lg">Cambio de Contraseña</h4>
              
              <!-- Botón del Ojito -->
              <button type="button" @click="mostrarPasswords = !mostrarPasswords" class="text-gray-500 hover:text-mercadix-purple flex items-center text-sm font-semibold transition-colors focus:outline-none">
                <svg v-if="!mostrarPasswords" class="w-5 h-5 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"></path></svg>
                <svg v-else class="w-5 h-5 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 5.411m0 0L21 21"></path></svg>
                {{ mostrarPasswords ? 'Ocultar' : 'Mostrar' }}
              </button>
            </div>
            
            <p class="text-xs text-gray-500 mb-4">Solo llena estos campos si deseas modificar tu acceso actual.</p>

            <div class="space-y-4">
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">Contraseña Actual</label>
                <input v-model="formPerfil.password_actual" :type="mostrarPasswords ? 'text' : 'password'" placeholder="Tu contraseña actual" class="w-full border border-gray-300 px-4 py-2 rounded-md focus:ring-2 focus:ring-mercadix-purple outline-none">
              </div>
              
              <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label class="block text-sm font-medium text-gray-700 mb-1">Nueva Contraseña</label>
                  <input v-model="formPerfil.password_nuevo" :type="mostrarPasswords ? 'text' : 'password'" placeholder="La nueva contraseña" class="w-full border border-gray-300 px-4 py-2 rounded-md focus:ring-2 focus:ring-mercadix-purple outline-none">
                </div>
                <div>
                  <label class="block text-sm font-medium text-gray-700 mb-1">Confirmar Nueva Contraseña</label>
                  <input v-model="formPerfil.password_confirmar" :type="mostrarPasswords ? 'text' : 'password'" placeholder="Repítela para evitar errores" class="w-full border border-gray-300 px-4 py-2 rounded-md focus:ring-2 focus:ring-mercadix-purple outline-none">
                </div>
              </div>
            </div>
          </div>

          <!-- Alertas de Error (Si la contraseña está mal o no coinciden) -->
          <div v-if="errorPerfil" class="bg-red-50 text-red-600 p-4 rounded-lg mt-4 font-semibold text-sm border border-red-100 flex items-center">
             <span class="mr-2">⚠️</span> {{ errorPerfil }}
          </div>

          <button type="submit" class="w-full bg-mercadix-purple text-white py-3 rounded-md font-bold mt-6 hover:bg-opacity-90 shadow-sm active:scale-95 transition-all">Guardar Cambios del Perfil</button>
        </form>
      </div>
    </main>

    <!-- ======================= 4. PANTALLA: DETALLE ======================= -->
    <main v-if="vistaActual === 'detalle' && productoSeleccionado" class="container mx-auto p-8 animate-fade-in max-w-6xl">
      <button @click="vistaActual = 'catalogo'" class="text-blue-500 font-semibold hover:text-blue-700 mb-6 flex items-center transition-colors text-sm">&larr; Volver al listado</button>
      
      <div class="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden flex flex-col md:flex-row mb-8">
        <div class="md:w-7/12 bg-white flex items-center justify-center relative p-8 border-b md:border-b-0 md:border-r border-gray-100">
<!-- GALERÍA VISUAL DEL CLIENTE -->
          <div class="flex-1">
            <!-- Imagen Principal Seleccionada -->
            <div class="bg-gray-100 rounded-2xl overflow-hidden mb-4 border border-gray-200 h-96 flex items-center justify-center">
              <img :src="`${import.meta.env.VITE_API_URL}${imagenActivaDetalle || productoSeleccionado.imagen_url}`" class="w-full h-full object-contain mix-blend-multiply" />
            </div>
            
            <!-- Carrusel de Miniaturas -->
            <div class="flex space-x-3 overflow-x-auto pb-2 scrollbar-hide">
              <!-- Miniatura de Portada -->
              <button @click="imagenActivaDetalle = productoSeleccionado.imagen_url" :class="{'ring-2 ring-mercadix-purple border-transparent': imagenActivaDetalle === productoSeleccionado.imagen_url}" class="w-20 h-20 shrink-0 rounded-lg border border-gray-200 overflow-hidden bg-white">
                <img :src="`${import.meta.env.VITE_API_URL}${productoSeleccionado.imagen_url}`" class="w-full h-full object-cover" />
              </button>
              
              <!-- Miniaturas de Galería -->
              <button v-for="(img, index) in productoSeleccionado.galeria" :key="index" @click="imagenActivaDetalle = img" :class="{'ring-2 ring-mercadix-purple border-transparent': imagenActivaDetalle === img}" class="w-20 h-20 shrink-0 rounded-lg border border-gray-200 overflow-hidden bg-white transition-all">
                <img :src="`${import.meta.env.VITE_API_URL}${img}`" class="w-full h-full object-cover" />
              </button>
            </div>
          </div>

          <div v-if="Number(productoSeleccionado.stock) <= 0" class="absolute inset-0 bg-white bg-opacity-75 flex items-center justify-center">
            <span class="text-gray-800 font-black text-4xl uppercase border-4 border-gray-800 px-6 py-3 rotate-[-10deg]">Agotado</span>
          </div>
        </div>
        
        <div class="md:w-5/12 p-8 flex flex-col">
          <span class="text-sm text-gray-500 mb-2">Nuevo</span>
          <h2 class="text-2xl font-bold text-gray-900 mb-2 leading-tight">{{ productoSeleccionado.nombre }}</h2>
          <div class="flex items-center mb-4 space-x-2">
            <span class="text-blue-500 text-lg tracking-widest">★★★★★</span>
            <span class="text-sm text-gray-500">({{ resenasProducto.length }} opiniones)</span>
          </div>
          <div class="mb-6">
            <p class="text-4xl font-light text-gray-900 mb-1">${{ productoSeleccionado.precio }}</p>
            <p class="text-sm text-gray-500 font-medium">IVA incluido</p>
          </div>
          <div class="space-y-4 mb-6 text-sm">
            <div class="flex items-start text-blue-600">
              <span class="text-xl mr-3">🛡️</span>
              <div><p class="font-semibold text-gray-700">Compra Segura</p><p class="text-gray-500 font-normal">Tu información de pago está protegida.</p></div>
            </div>
            <div class="flex items-start text-green-600">
              <span class="text-xl mr-3">↩️</span>
              <div><p class="font-semibold">Devoluciones</p><p class="text-gray-500 font-normal">Contacta al vendedor si hay algún problema.</p></div>
            </div>
          </div>
          <div class="bg-gray-50 p-4 rounded-lg mb-6 border border-gray-100 flex items-center space-x-3">
            <div class="w-10 h-10 bg-gray-300 rounded-full flex items-center justify-center text-gray-600 font-bold uppercase">{{ (productoSeleccionado.vendedor_nombre || 'M')[0] }}</div>
            <div><p class="text-xs text-gray-500">Vendido por</p><p class="text-sm font-bold text-gray-800">{{ productoSeleccionado.vendedor_nombre || 'Mercadix Oficial' }}</p></div>
          </div>
          <p class="text-sm font-semibold mb-4 text-gray-800">
            Stock disponible: <span :class="Number(productoSeleccionado.stock) <= 10 ? 'text-orange-600' : 'text-gray-500'">{{ Number(productoSeleccionado.stock) > 0 ? productoSeleccionado.stock : 0 }} unidades</span>
          </p>
          <div class="flex items-center space-x-4 mt-auto">
            <div v-if="Number(productoSeleccionado.stock) > 0" class="flex items-center border border-gray-300 rounded-lg bg-white overflow-hidden h-14">
              <button @click="cantidadDetalle > 1 ? cantidadDetalle-- : null" class="w-12 h-full font-bold text-gray-600 hover:bg-gray-100 transition-colors">-</button>
              <span class="w-12 text-center font-semibold text-lg">{{ cantidadDetalle }}</span>
              <button @click="cantidadDetalle < productoSeleccionado.stock ? cantidadDetalle++ : null" class="w-12 h-full font-bold text-gray-600 hover:bg-gray-100 transition-colors">+</button>
            </div>
            <button @click="agregarAlCarrito(productoSeleccionado, cantidadDetalle)" :disabled="Number(productoSeleccionado.stock) <= 0" :class="Number(productoSeleccionado.stock) <= 0 ? 'bg-gray-300 text-gray-500 cursor-not-allowed w-full' : 'bg-blue-500 text-white hover:bg-blue-600 active:scale-95 flex-1'" class="py-4 rounded-lg font-bold text-lg transition-all shadow-sm h-14">
              {{ Number(productoSeleccionado.stock) <= 0 ? 'No Disponible' : 'Agregar al carrito' }}
            </button>
          </div>
        </div>
      </div>
      
      <div class="flex flex-col lg:flex-row gap-8">
        <div class="lg:w-7/12 bg-white rounded-lg shadow-sm border border-gray-200 p-8">
          <h3 class="text-2xl font-normal text-gray-800 mb-6 border-b pb-4">Descripción</h3>
          <div class="text-gray-600 text-lg leading-relaxed whitespace-pre-line">{{ productoSeleccionado.descripcion }}</div>
        </div>
        <div class="lg:w-5/12 bg-white rounded-lg shadow-sm border border-gray-200 p-8">
          <h3 class="text-2xl font-normal text-gray-800 mb-6 border-b pb-4">Opiniones del producto</h3>
          <div v-if="usuarioActual" class="mb-8 bg-gray-50 p-4 rounded-lg border border-gray-100">
            <h4 class="font-bold text-sm text-gray-700 mb-3">Deja tu opinión</h4>
            <form @submit.prevent="enviarResena" class="space-y-3">
              <select v-model="formResena.calificacion" class="w-full border border-gray-300 rounded p-2 text-sm bg-white">
                <option value="5">5 Estrellas - ¡Excelente!</option>
                <option value="4">4 Estrellas - Muy bueno</option>
                <option value="3">3 Estrellas - Bueno</option>
                <option value="2">2 Estrellas - Regular</option>
                <option value="1">1 Estrella - Malo</option>
              </select>
              <textarea v-model="formResena.comentario" required placeholder="¿Qué te pareció este producto?" class="w-full border border-gray-300 rounded p-2 text-sm focus:ring-2 focus:ring-blue-500" rows="3"></textarea>
              <button type="submit" class="bg-blue-500 text-white px-4 py-2 rounded font-bold text-sm hover:bg-blue-600 transition">Enviar opinión</button>
            </form>
          </div>
          <div v-else class="mb-8 p-4 bg-yellow-50 text-yellow-800 rounded-lg text-sm">Inicia sesión para dejar una opinión.</div>
          
          <div v-if="resenasProducto.length === 0" class="text-gray-500 text-center py-6">Aún no hay opiniones. ¡Sé el primero!</div>
          <div v-else class="space-y-6">
            <div v-for="resena in resenasProducto" :key="resena.id" class="border-b border-gray-100 pb-4">
              <div class="flex justify-between items-center mb-1">
                <div class="text-blue-500 text-sm tracking-widest">{{ '★'.repeat(resena.calificacion) }}{{ '☆'.repeat(5 - resena.calificacion) }}</div>
                <span class="text-xs text-gray-400">{{ new Date(resena.fecha).toLocaleDateString() }}</span>
              </div>
              <p class="text-gray-700 text-sm mt-2">{{ resena.comentario }}</p>
              <p class="text-xs text-gray-500 mt-2 font-semibold flex items-center">
                <span class="w-5 h-5 bg-gray-200 rounded-full flex items-center justify-center mr-2">{{ resena.usuario_nombre[0].toUpperCase() }}</span>{{ resena.usuario_nombre }}
              </p>
            </div>
          </div>
        </div>
      </div>
    </main>

    <!-- ======================= 5. PANTALLA: PANEL VENDEDOR ======================= -->
    <main v-if="vistaActual === 'vendedor'" class="container mx-auto p-8">
      <div class="flex border-b border-gray-200 mb-8 space-x-8">
        <button @click="pestanaVendedor = 'inventario'" :class="pestanaVendedor === 'inventario' ? 'border-b-2 border-mercadix-purple font-bold text-mercadix-purple' : 'text-gray-500 hover:text-gray-700'" class="pb-3 text-lg transition-colors">Mi Inventario</button>
        <button @click="pestanaVendedor = 'ventas'; cargarMisVentas()" :class="pestanaVendedor === 'ventas' ? 'border-b-2 border-mercadix-purple font-bold text-mercadix-purple' : 'text-gray-500 hover:text-gray-700'" class="pb-3 text-lg transition-colors">Mis Ventas</button>
      </div>

      <div v-if="pestanaVendedor === 'inventario'">
        <div class="flex justify-between items-center mb-8">
          <h2 class="text-2xl font-bold text-mercadix-dark">Productos en venta</h2>
          <button @click="mostrarFormularioProducto ? cancelarFormulario() : mostrarFormularioProducto = true" class="bg-mercadix-purple text-white px-6 py-2 rounded-md font-bold hover:bg-opacity-90 transition-colors shadow-sm">{{ mostrarFormularioProducto ? 'Cancelar' : '+ Agregar Producto' }}</button>
        </div>

        <div v-if="mensajeAdmin" class="bg-mercadix-green text-mercadix-light p-3 rounded mb-6 text-center font-semibold">{{ mensajeAdmin }}</div>

        <div v-if="mostrarFormularioProducto" class="max-w-2xl mx-auto bg-white p-8 rounded-xl shadow-md border border-gray-100 mb-8">
          <h3 class="text-xl font-bold text-gray-800 mb-6">{{ productoEnEdicion ? 'Editar producto' : 'Detalles del nuevo producto' }}</h3>
          <form @submit.prevent="guardarProducto" class="space-y-4">
            <div><label class="block text-sm font-medium text-gray-700 mb-1">Nombre</label><input v-model="formProducto.nombre" type="text" required class="w-full border border-gray-300 px-4 py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-mercadix-purple"></div>
            <div><label class="block text-sm font-medium text-gray-700 mb-1">Descripción</label><textarea v-model="formProducto.descripcion" required class="w-full border border-gray-300 px-4 py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-mercadix-purple" rows="3"></textarea></div>
            <div class="grid grid-cols-2 gap-4">
              <div><label class="block text-sm font-medium text-gray-700 mb-1">Precio ($)</label><input v-model="formProducto.precio" type="number" step="0.01" required class="w-full border border-gray-300 px-4 py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-mercadix-purple"></div>
              <div><label class="block text-sm font-medium text-gray-700 mb-1">Stock</label><input v-model="formProducto.stock" type="number" required class="w-full border border-gray-300 px-4 py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-mercadix-purple"></div>
            </div>
            <!-- GESTOR DE GALERÍA DE IMÁGENES -->
            <div class="col-span-1 md:col-span-2 border border-gray-200 rounded-xl p-4 bg-gray-50">
              <label class="block text-sm font-bold text-gray-700 mb-4 flex justify-between items-center">
                <span>Fotografías del Producto</span>
                <label class="cursor-pointer bg-mercadix-purple text-white px-4 py-2 rounded-lg text-xs hover:bg-opacity-90 transition shadow-sm">
                  <span v-if="subiendoImagen">⏳ Subiendo...</span>
                  <span v-else>+ Subir Fotos</span>
                  <input type="file" accept="image/*" multiple @change="manejarSubidaImagen" class="hidden" :disabled="subiendoImagen">
                </label>
              </label>

              <div v-if="!formProducto.imagen_url" class="text-center py-8 text-gray-400 border-2 border-dashed border-gray-300 rounded-lg">
                Ninguna imagen seleccionada.
              </div>

              <!-- Cuadrícula de fotos subidas -->
              <div v-else class="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <!-- Portada (Siempre la primera destacada) -->
                <div class="relative rounded-lg overflow-hidden border-2 border-mercadix-purple shadow-sm group">
                  <span class="absolute top-0 left-0 bg-mercadix-purple text-white text-[10px] font-black px-2 py-1 z-10 w-full text-center tracking-widest uppercase">Portada</span>
                  <img :src="`${import.meta.env.VITE_API_URL}${formProducto.imagen_url}`" class="h-32 w-full object-cover mt-6" />
                </div>
                
                <!-- Resto de la galería -->
                <div v-for="(img, index) in formProducto.galeria" :key="index" class="relative rounded-lg overflow-hidden border border-gray-300 group">
                  <img :src="`${import.meta.env.VITE_API_URL}${img}`" class="h-32 w-full object-cover" />
                  
                  <!-- Controles flotantes al pasar el mouse -->
                  <div class="absolute inset-0 bg-black bg-opacity-60 opacity-0 group-hover:opacity-100 flex flex-col items-center justify-center space-y-2 transition-opacity">
                    <button type="button" @click="hacerPortada(img, index)" class="text-[10px] font-bold bg-white text-gray-900 px-2 py-1 rounded w-3/4 hover:bg-gray-200">Hacer Portada</button>
                    <button type="button" @click="eliminarFotoGaleria(index)" class="text-[10px] font-bold bg-red-500 text-white px-2 py-1 rounded w-3/4 hover:bg-red-600">Eliminar</button>
                  </div>
                </div>
              </div>
            </div>
            <div><label class="block text-sm font-medium text-gray-700 mb-1">Categoría del Producto</label><input v-model="formProducto.categoria" type="text" required placeholder="Ej. Electrónica, Joyería, Herramientas..." class="w-full border border-gray-300 px-4 py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-mercadix-purple"></div>
            <button type="submit" class="w-full bg-mercadix-orange text-mercadix-light py-3 rounded-md font-bold hover:opacity-90 transition-colors mt-6 text-lg shadow-sm">{{ productoEnEdicion ? 'Guardar Cambios' : 'Publicar Producto' }}</button>
          </form>
        </div>

        <div v-if="misProductos.length === 0 && !mostrarFormularioProducto" class="text-center bg-gray-50 p-10 rounded-xl border border-gray-200"><p class="text-gray-500 text-lg">Aún no tienes productos a la venta.</p></div>
        <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div v-for="item in misProductos" :key="item.id" class="bg-white p-4 rounded-xl shadow-sm border border-gray-100 flex flex-col">
            <img v-if="item.imagen_url" :src="`${import.meta.env.VITE_API_URL}${item.imagen_url}`" class="w-full h-32 object-cover rounded-md mb-4 bg-gray-100" />
            <div v-else class="w-full h-32 rounded-md bg-gray-100 mb-4 flex items-center justify-center text-gray-400 text-sm">Sin img</div>
            <h4 class="font-bold text-mercadix-dark truncate">{{ item.nombre }}</h4>
            <p class="text-sm text-gray-500 mb-4">Stock: <span :class="Number(item.stock) <= 0 ? 'text-red-500 font-bold' : 'text-gray-700 font-bold'">{{ item.stock }}</span></p>
            <div class="mt-auto flex justify-between items-center border-t border-gray-100 pt-3">
              <span class="font-bold text-mercadix-purple">${{ item.precio }}</span>
              <div class="space-x-2"><button @click="prepararEdicion(item)" class="text-xs text-blue-500 hover:underline font-bold">Editar</button><button @click="eliminarProducto(item.id)" class="text-xs text-red-500 hover:underline font-bold">Borrar</button></div>
            </div>
          </div>
        </div>
      </div>

        <!-- VISTA: HISTORIAL DE VENTAS DEL VENDEDOR -->
      <div v-if="pestanaVendedor === 'ventas'">
        <div class="flex justify-between items-center mb-6">
          <h2 class="text-xl font-bold text-gray-800">Tus Pedidos Recibidos</h2>
          <select v-model="filtroEnvio" class="border border-gray-300 rounded-md p-2 text-sm font-semibold text-gray-700 bg-white shadow-sm">
            <option value="Todos">Mostrar Todos</option>
            <option value="Pendiente">⏳ Solo Pendientes</option>
            <option value="Preparando">📦 Solo Preparando</option>
            <option value="En Camino">🚚 Solo En Camino</option>
            <option value="Entregado">✅ Solo Entregados</option>
          </select>
        </div>

        <div v-if="ventasFiltradas.length === 0" class="text-center bg-gray-50 p-10 rounded-xl border border-gray-200">
          <p class="text-gray-500 text-lg">No hay ventas que coincidan con tu filtro.</p>
        </div>
        
        <div v-else class="space-y-6">
          <div v-for="(venta, index) in ventasFiltradas" :key="index" class="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
            <div class="bg-gray-50 border-b border-gray-200 p-4 flex justify-between items-center text-sm">
              <div class="font-semibold text-gray-600">
                Orden #{{ venta.orden_id }} <span class="mx-2">|</span> Fecha: {{ new Date(venta.fecha).toLocaleDateString() }}
              </div>
              <span class="px-3 py-1 text-xs rounded-full bg-green-100 text-green-800 font-bold uppercase">{{ venta.estado_pago }}</span>
            </div>
            
            <div class="p-6 flex flex-col lg:flex-row gap-6">
              <div class="flex flex-1 items-start space-x-4 border-r border-gray-100 pr-6">
                <img v-if="venta.imagen_url" :src="`${import.meta.env.VITE_API_URL}${venta.imagen_url}`" class="w-20 h-20 object-cover rounded shadow-sm" />
                <div>
                  <h4 class="font-bold text-gray-800 text-lg">{{ venta.producto_nombre }}</h4>
                  <p class="text-gray-500">Cantidad: <span class="font-bold text-gray-700">{{ venta.cantidad }}</span></p>
                  <p class="text-mercadix-purple font-bold text-xl mt-1">${{ venta.subtotal }}</p>
                </div>
              </div>
              
              <!-- Datos del Comprador -->
              <div class="flex-1 border-r border-gray-100 pr-6 text-sm text-gray-600 space-y-1">
                <h5 class="font-bold text-gray-800 mb-2 uppercase text-xs tracking-wider">Entregar a:</h5>
                <p class="font-bold text-mercadix-dark"><span class="mr-2">👤</span>{{ venta.cliente_nombre }}</p>
                <p><span class="mr-2">📞</span>{{ venta.cliente_telefono || 'Sin teléfono' }}</p>
                <p><span class="mr-2">✉️</span>{{ venta.cliente_email }}</p>
                <p class="mt-2 text-gray-800"><span class="mr-2">📍</span>{{ venta.cliente_direccion || 'Acordar con el vendedor' }}</p>
                <p v-if="venta.cliente_referencias" class="text-xs text-gray-500 ml-6 italic">Detalles: {{ venta.cliente_referencias }}</p>
              </div>

              <div class="w-full lg:w-48 flex flex-col space-y-3 justify-center">
                <label class="text-xs font-bold text-gray-500 uppercase">Estado del envío:</label>
                <select 
                  v-model="venta.estado_envio" 
                  @change="actualizarEstadoEnvio(venta.orden_id, venta.producto_id, venta.estado_envio)"
                  :class="venta.estado_envio === 'Entregado' ? 'border-green-500 text-green-700 bg-green-50' : 'border-orange-300 text-orange-700 bg-orange-50'"
                  class="border rounded-lg p-2 text-sm font-bold w-full cursor-pointer transition-colors outline-none focus:ring-2 focus:ring-mercadix-purple">
                  <option value="Pendiente">⏳ Pendiente</option>
                  <option value="Preparando">📦 Preparando</option>
                  <option value="En Camino">🚚 En Camino</option>
                  <option value="Entregado">✅ Entregado</option>
                </select>
                <button @click="abrirChat(venta.orden_id, venta.producto_id, venta.cliente_id, venta.cliente_nombre)" class="w-full bg-blue-50 text-blue-600 border border-blue-200 hover:bg-blue-100 py-2 rounded-lg font-bold text-sm transition-colors flex items-center justify-center shadow-sm">
                  💬 Chat Cliente
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>

    <!-- ======================= 6. PANTALLA: HISTORIAL ======================= -->
    <main v-if="vistaActual === 'historial'" class="container mx-auto p-8">
      <div class="max-w-4xl mx-auto">
        <div class="flex justify-between items-center mb-8">
          <h2 class="text-3xl font-bold text-mercadix-dark">Mi Historial de Compras</h2>
          <button @click="vistaActual = 'catalogo'" class="text-mercadix-purple font-semibold hover:underline">&larr; Volver a la tienda</button>
        </div>
        <div v-if="historialCompras.length === 0" class="bg-mercadix-light p-8 rounded-xl shadow-sm text-center text-gray-500 border border-gray-100">Aún no has realizado ninguna compra. ¡Anímate a explorar el catálogo!</div>
        <div v-else class="space-y-6">
          <div v-for="orden in historialCompras" :key="orden.id" class="bg-mercadix-light p-6 rounded-xl shadow-sm border border-gray-100">
            <div class="flex justify-between items-center border-b pb-4 mb-4">
              <div>
                <span class="font-bold text-lg text-mercadix-dark">Orden #{{ orden.id }}</span>
                <span class="ml-4 px-3 py-1 text-xs rounded-full bg-blue-100 text-blue-800 uppercase font-semibold tracking-wider">{{ orden.estado_pago }}</span>
              </div>
              <span class="text-xl font-bold text-mercadix-purple">Total: ${{ orden.total }}</span>
            </div>
            <div class="space-y-4">
<div v-for="(item, index) in orden.detalles" :key="index" class="flex flex-col border-b border-gray-100 pb-4 mb-4 last:border-0 last:mb-0 last:pb-0">
                
                <!-- Info del Producto -->
                <div class="flex items-center space-x-4 mb-4">
                  <img v-if="item.imagen_url" :src="`${import.meta.env.VITE_API_URL}${item.imagen_url}`" class="w-16 h-16 object-cover rounded-md bg-gray-200 shadow-sm" />
                  <div v-else class="w-16 h-16 rounded-md bg-gray-200 flex items-center justify-center text-xs text-gray-400">Sin img</div>
                  <div class="flex-1">
                    <h4 class="font-bold text-mercadix-dark text-lg">{{ item.nombre }}</h4>
                    <p class="text-sm text-gray-500">Precio unitario: <span class="font-semibold text-gray-700">${{ item.precio_unitario }}</span></p>
                  </div>
                  <div class="text-right flex flex-col items-end justify-center space-y-2">
                    <span class="font-bold text-mercadix-purple bg-purple-50 px-3 py-1 rounded-md">Cant: {{ item.cantidad }}</span>
                    <button @click="abrirChat(orden.id, item.producto_id, item.vendedor_id, item.vendedor_nombre)" class="text-xs text-blue-600 hover:text-blue-800 hover:bg-blue-100 font-bold flex items-center bg-blue-50 px-3 py-1.5 rounded-md transition-colors shadow-sm">💬 Contactar Vendedor</button>
                  </div>
                </div>

                <!-- LÍNEA DE TIEMPO DEL ENVÍO (Rastreo) -->
                <div class="w-full bg-white p-4 rounded-lg border border-gray-200 shadow-sm mt-2">
                  <p class="text-xs font-bold text-gray-500 uppercase tracking-widest mb-3">Estado del paquete: <span class="text-mercadix-purple">{{ item.estado_envio || 'Pendiente' }}</span></p>
                  
                  <div class="relative w-full">
                    <!-- Barra de progreso de fondo -->
                    <div class="overflow-hidden h-2 mb-2 text-xs flex rounded-full bg-gray-100">
                      <!-- Barra de progreso dinámica -->
                      <div :style="`width: ${!item.estado_envio || item.estado_envio === 'Pendiente' ? '25%' : item.estado_envio === 'Preparando' ? '50%' : item.estado_envio === 'En Camino' ? '75%' : '100%'}`"
                           class="shadow-none flex flex-col text-center whitespace-nowrap text-white justify-center bg-mercadix-purple transition-all duration-500"></div>
                    </div>
                    <!-- Textos de las etapas -->
                    <div class="flex justify-between text-[10px] sm:text-xs font-bold text-gray-400 px-1">
                      <span :class="{'text-mercadix-purple': ['Pendiente', 'Preparando', 'En Camino', 'Entregado'].includes(item.estado_envio || 'Pendiente')}">Pagado</span>
                      <span :class="{'text-mercadix-purple': ['Preparando', 'En Camino', 'Entregado'].includes(item.estado_envio)}">Preparando</span>
                      <span :class="{'text-mercadix-purple': ['En Camino', 'Entregado'].includes(item.estado_envio)}">En Camino</span>
                      <span :class="{'text-green-500 font-black': item.estado_envio === 'Entregado'}">Entregado</span>
                    </div>
                  </div>
                </div>

              </div>
            </div>
          </div>
        </div>
      </div>
    </main>

    <!-- ======================= 7. PANTALLA: CHECKOUT ======================= -->
    <main v-if="vistaActual === 'checkout'" class="container mx-auto p-8">
      <div class="max-w-4xl mx-auto bg-mercadix-light p-8 rounded-xl shadow-sm border border-gray-100">
        <h2 class="text-3xl font-bold text-mercadix-dark mb-6">Resumen de tu pedido</h2>
        <div class="space-y-4 mb-8">
            <div v-for="item in carrito" :key="item.id" class="flex justify-between items-center bg-white p-4 rounded-lg border border-gray-100 shadow-sm">
            <div class="flex items-center space-x-4 flex-1">
              <img v-if="item.imagen_url" :src="`${import.meta.env.VITE_API_URL}${item.imagen_url}`" class="w-16 h-16 object-cover rounded-md border border-gray-200 shadow-sm" />
              <div v-else class="w-16 h-16 rounded-md bg-gray-100 flex items-center justify-center text-xs text-gray-400 border border-gray-200">Sin img</div>
              <div><h4 class="font-bold text-lg text-mercadix-dark">{{ item.nombre }}</h4><p class="text-gray-500">${{ item.precio }} c/u</p></div>
            </div>
            <div class="flex items-center space-x-4">
              <div class="flex items-center bg-gray-50 rounded-lg p-1">
                <button @click="disminuirCantidad(item.id)" class="w-8 h-8 rounded bg-white shadow-sm font-bold text-gray-600 hover:text-mercadix-purple">-</button>
                <span class="font-semibold w-8 text-center">{{ item.cantidad }}</span>
                <button @click="aumentarCantidad(item.id)" class="w-8 h-8 rounded bg-white shadow-sm font-bold text-gray-600 hover:text-mercadix-purple">+</button>
              </div>
              <button @click="eliminarDelCarrito(item.id)" class="text-red-400 hover:text-red-600 p-2"><svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg></button>
            </div>
            <div class="w-32 text-right"><span class="font-bold text-mercadix-purple text-xl">${{ item.cantidad * item.precio }}</span></div>
          </div>
        </div>
        <div class="border-t border-gray-200 pt-6">
          <div class="flex justify-end items-center mb-8">
            <span class="text-xl text-gray-600 mr-4">Total a pagar:</span>
            <span class="text-4xl font-bold text-mercadix-purple">${{ costoTotal }}</span>
          </div>
          <div v-if="!mostrarOpcionesPago" class="flex justify-between items-center">
            <button @click="vistaActual = 'catalogo'" class="text-gray-500 font-semibold hover:text-mercadix-dark transition-colors">&larr; Seguir comprando</button>
            <button @click="mostrarOpcionesPago = true" class="bg-mercadix-green text-white px-8 py-3 rounded-lg font-bold text-lg hover:bg-green-700 transition-colors shadow-md">Seleccionar método de pago</button>
          </div>
          <div v-else class="bg-gray-50 p-6 rounded-lg border border-gray-200 animate-fade-in">
            <h3 class="text-lg font-bold text-center text-gray-700 mb-4">¿Cómo deseas pagar?[cite: 1]</h3>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
              <button @click="enviarOrden('tarjeta')" class="bg-white border-2 border-gray-300 p-4 rounded-xl font-bold text-gray-700 hover:border-blue-500 hover:text-blue-600 transition-all flex flex-col items-center"><span class="text-2xl mb-2">💳</span> Tarjeta[cite: 1]</button>
              <button @click="enviarOrden('aplazo')" class="bg-white border-2 border-gray-300 p-4 rounded-xl font-bold text-gray-700 hover:border-purple-500 hover:text-purple-600 transition-all flex flex-col items-center"><span class="text-2xl mb-2">📅</span> Aplazo[cite: 1]</button>
              <button @click="enviarOrden('kueski')" class="bg-white border-2 border-gray-300 p-4 rounded-xl font-bold text-gray-700 hover:border-green-500 hover:text-green-600 transition-all flex flex-col items-center"><span class="text-2xl mb-2">🦉</span> Kueski Pay[cite: 1]</button>
            </div>
            <button @click="mostrarOpcionesPago = false" class="block w-full text-center mt-6 text-sm text-gray-500 hover:underline">Cancelar y volver atrás</button>
          </div>
        </div>
      </div>
    </main>

    <!-- ======================= 8. PANTALLA: BANDEJA DE MENSAJES ======================= -->
    <main v-if="vistaActual === 'inbox'" class="container mx-auto p-8 animate-fade-in">
      <div class="max-w-4xl mx-auto">
        <h2 class="text-3xl font-bold text-mercadix-dark mb-8">Bandeja de Mensajes</h2>

        <div v-if="bandejaMensajes.length === 0" class="bg-white p-8 rounded-xl shadow-sm text-center text-gray-500 border border-gray-100">
          No tienes conversaciones activas.
        </div>

        <div v-else class="space-y-4">
          <div v-for="chat in bandejaMensajes" :key="chat.orden_id + '-' + chat.producto_id" 
               class="bg-white p-4 rounded-xl shadow-sm border border-gray-100 flex justify-between items-center hover:shadow-md transition-shadow cursor-pointer"
               @click="abrirChat(chat.orden_id, chat.producto_id, chat.contacto_id, chat.contacto_nombre)">
            <div class="flex items-center space-x-4">
              <div class="w-12 h-12 bg-mercadix-purple text-white rounded-full flex items-center justify-center font-bold text-xl uppercase">
                {{ chat.contacto_nombre[0] }}
              </div>
              <div class="flex-1">
                <h4 class="font-bold text-mercadix-dark text-lg">{{ chat.contacto_nombre }}</h4>
                <p class="text-xs text-mercadix-purple font-bold mb-1">Orden #{{ chat.orden_id }} - {{ chat.producto_nombre }}</p>
                <p class="text-gray-600 text-sm truncate max-w-sm lg:max-w-md">{{ chat.ultimo_mensaje }}</p>
              </div>
            </div>
            <div class="text-right flex flex-col items-end">
              <span class="text-xs text-gray-400 mb-3">{{ new Date(chat.fecha).toLocaleDateString() }}</span>
              <span class="text-blue-500 text-sm font-bold hover:underline flex items-center">
                Ver chat <svg class="w-4 h-4 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path></svg>
              </span>
            </div>
          </div>
        </div>
      </div>
    </main>

<!-- ======================= MEGA PANTALLA: SUPER ADMIN ======================= -->
    <main v-if="vistaActual === 'superadmin'" class="bg-gray-100 min-h-screen pb-12 animate-fade-in">
      
      <!-- Topbar del Admin -->
      <div class="bg-gray-900 text-white px-8 py-6 shadow-md flex justify-between items-center">
        <div>
          <h2 class="text-3xl font-black tracking-tight flex items-center">
            <span class="text-mercadix-yellow mr-3">⚡</span> Mercadix OS <span class="text-sm font-normal text-gray-400 ml-3">Centro de Comando Global</span>
          </h2>
        </div>
        <div class="flex items-center space-x-4">
          <span class="flex items-center text-sm font-medium bg-gray-800 px-3 py-1 rounded-full text-green-400 border border-green-900">
            <span class="w-2 h-2 bg-green-500 rounded-full mr-2 animate-pulse"></span> Sistema en línea
          </span>
          <button @click="recargarDatosAdmin" class="bg-gray-800 hover:bg-gray-700 p-2 rounded-lg transition-colors" title="Sincronizar">
            🔄
          </button>
        </div>
      </div>

      <div class="container mx-auto px-4 mt-8 flex flex-col md:flex-row gap-8 items-start">
        
        <!-- SIDEBAR DE NAVEGACIÓN -->
        <div class="w-full md:w-64 bg-white rounded-2xl shadow-sm border border-gray-200 p-4 shrink-0 sticky top-24">
          <p class="text-xs font-bold text-gray-400 uppercase tracking-widest mb-4 px-4">Módulos</p>
          <div class="space-y-2">
            <button @click="subPestanaAdmin = 'dashboard'" :class="subPestanaAdmin === 'dashboard' ? 'bg-mercadix-purple text-white shadow-md' : 'text-gray-600 hover:bg-gray-100'" class="w-full flex items-center px-4 py-3 rounded-xl font-bold transition-all text-sm">
              <span class="mr-3 text-lg">📊</span> Panel Principal
            </button>
            <button @click="subPestanaAdmin = 'usuarios'" :class="subPestanaAdmin === 'usuarios' ? 'bg-mercadix-purple text-white shadow-md' : 'text-gray-600 hover:bg-gray-100'" class="w-full flex items-center justify-between px-4 py-3 rounded-xl font-bold transition-all text-sm">
              <div class="flex items-center"><span class="mr-3 text-lg">👥</span> Cuentas</div>
              <span class="bg-gray-200 text-gray-700 px-2 py-0.5 rounded-full text-xs">{{ metricasGlobales.total_usuarios }}</span>
            </button>
            <button @click="subPestanaAdmin = 'productos'" :class="subPestanaAdmin === 'productos' ? 'bg-mercadix-purple text-white shadow-md' : 'text-gray-600 hover:bg-gray-100'" class="w-full flex items-center justify-between px-4 py-3 rounded-xl font-bold transition-all text-sm">
              <div class="flex items-center"><span class="mr-3 text-lg">🛍️</span> Catálogo</div>
              <span class="bg-gray-200 text-gray-700 px-2 py-0.5 rounded-full text-xs">{{ metricasGlobales.total_productos }}</span>
            </button>
          </div>
          
          <div class="mt-8 border-t border-gray-100 pt-6 px-4">
            <button @click="vistaActual = 'catalogo'" class="w-full text-center text-sm font-bold text-gray-500 hover:text-gray-800 flex items-center justify-center">
              &larr; Volver a la Tienda
            </button>
          </div>
        </div>

        <!-- ÁREA CENTRAL DE CONTENIDO -->
        <div class="flex-1 w-full">
          
          <!-- ================= PESTAÑA 1: DASHBOARD ================= -->
          <div v-if="subPestanaAdmin === 'dashboard'" class="animate-fade-in space-y-8">
            
            <!-- Tarjetas de Impacto -->
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div class="bg-white p-6 rounded-2xl shadow-sm border border-gray-100 relative overflow-hidden group hover:border-blue-300 transition-colors">
                <div class="absolute -right-6 -top-6 text-7xl opacity-5 group-hover:scale-110 transition-transform">👥</div>
                <p class="text-xs font-bold text-gray-400 uppercase tracking-widest mb-1">Usuarios Totales</p>
                <p class="text-4xl font-black text-gray-800">{{ metricasGlobales.total_usuarios }}</p>
                <p class="text-xs text-green-500 font-bold mt-2">↑ Activos en plataforma</p>
              </div>
              <div class="bg-white p-6 rounded-2xl shadow-sm border border-gray-100 relative overflow-hidden group hover:border-green-300 transition-colors">
                <div class="absolute -right-6 -top-6 text-7xl opacity-5 group-hover:scale-110 transition-transform">💰</div>
                <p class="text-xs font-bold text-gray-400 uppercase tracking-widest mb-1">Ingresos Netos</p>
                <p class="text-4xl font-black text-gray-800">${{ metricasGlobales.ingresos_totales }}</p>
                <p class="text-xs text-green-500 font-bold mt-2">Pagos procesados</p>
              </div>
              <div class="bg-white p-6 rounded-2xl shadow-sm border border-gray-100 relative overflow-hidden group hover:border-purple-300 transition-colors">
                <div class="absolute -right-6 -top-6 text-7xl opacity-5 group-hover:scale-110 transition-transform">📦</div>
                <p class="text-xs font-bold text-gray-400 uppercase tracking-widest mb-1">Órdenes Exitosas</p>
                <p class="text-4xl font-black text-gray-800">{{ metricasGlobales.total_ordenes }}</p>
                <p class="text-xs text-gray-400 font-medium mt-2">Historial histórico</p>
              </div>
              <div class="bg-white p-6 rounded-2xl shadow-sm border border-gray-100 relative overflow-hidden group hover:border-orange-300 transition-colors">
                <div class="absolute -right-6 -top-6 text-7xl opacity-5 group-hover:scale-110 transition-transform">🏷️</div>
                <p class="text-xs font-bold text-gray-400 uppercase tracking-widest mb-1">Inventario Global</p>
                <p class="text-4xl font-black text-gray-800">{{ metricasGlobales.total_productos }}</p>
                <p class="text-xs text-orange-500 font-bold mt-2">Publicaciones activas</p>
              </div>
            </div>

            <!-- Gráficas y Actividad -->
            <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
              <!-- Actividad Reciente -->
              <div class="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
                <h3 class="font-bold text-lg text-gray-800 mb-6 flex items-center"><span class="w-2 h-2 bg-blue-500 rounded-full mr-3"></span> Actividad Reciente (Últimas Ventas)</h3>
                <div v-if="!metricasGlobales.ultimas_ventas || metricasGlobales.ultimas_ventas.length === 0" class="text-gray-400 text-sm italic">Sin actividad reciente.</div>
                <div v-else class="space-y-4">
                  <div v-for="venta in metricasGlobales.ultimas_ventas" :key="venta.id" class="flex justify-between items-center border-b border-gray-50 pb-4 last:border-0 last:pb-0">
                    <div>
                      <p class="font-bold text-gray-800 text-sm">Orden #{{ venta.id }} procesada</p>
                      <p class="text-xs text-gray-500">Comprador: {{ venta.cliente_nombre }}</p>
                    </div>
                    <div class="text-right">
                      <p class="font-black text-green-600">${{ venta.total }}</p>
                      <p class="text-[10px] text-gray-400">{{ new Date(venta.fecha).toLocaleTimeString() }}</p>
                    </div>
                  </div>
                </div>
              </div>
              
              <!-- Distribución de Roles (Mini Gráfico visual) -->
              <div class="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
                <h3 class="font-bold text-lg text-gray-800 mb-6 flex items-center"><span class="w-2 h-2 bg-purple-500 rounded-full mr-3"></span> Ecosistema de Usuarios</h3>
                <div class="space-y-6">
                  <div v-for="rol in metricasGlobales.distribucion_roles" :key="rol.rol" class="relative">
                    <div class="flex justify-between text-sm font-bold mb-1">
                      <span class="uppercase text-gray-600">{{ rol.rol }}</span>
                      <span class="text-gray-900">{{ rol.cantidad }} cuentas</span>
                    </div>
                    <!-- Barra de progreso simulada -->
                    <div class="w-full bg-gray-100 rounded-full h-2.5">
                      <div class="h-2.5 rounded-full" 
                           :class="{'bg-red-500': rol.rol === 'admin', 'bg-blue-500': rol.rol === 'vendedor', 'bg-gray-400': rol.rol === 'cliente'}" 
                           :style="`width: ${(rol.cantidad / metricasGlobales.total_usuarios) * 100}%`"></div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- ================= PESTAÑA 2: GESTIÓN DE USUARIOS ================= -->
          <div v-if="subPestanaAdmin === 'usuarios'" class="bg-white rounded-2xl shadow-sm border border-gray-200 overflow-hidden animate-fade-in flex flex-col h-full">
            <div class="p-6 border-b border-gray-100 flex flex-col md:flex-row justify-between items-center gap-4 bg-gray-50">
              <h3 class="font-bold text-xl text-gray-800">Directorio Maestro de Usuarios</h3>
              <!-- Buscador Inteligente -->
              <div class="relative w-full md:w-72">
                <input v-model="adminBuscadorUsuarios" type="text" placeholder="Buscar por nombre o correo..." class="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-mercadix-purple outline-none shadow-inner">
                <span class="absolute left-3 top-2.5 text-gray-400">🔍</span>
              </div>
            </div>
            
            <div class="overflow-x-auto flex-1">
              <table class="w-full text-left border-collapse whitespace-nowrap">
                <thead>
                  <tr class="bg-white border-b border-gray-200 text-xs font-bold text-gray-500 uppercase tracking-widest">
                    <th class="p-5">Cuenta</th>
                    <th class="p-5">Contacto</th>
                    <th class="p-5 text-center">Privilegios</th>
                    <th class="p-5 text-right">Ejecución</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-gray-100 text-sm">
                  <tr v-if="usuariosFiltradosAdmin.length === 0">
                    <td colspan="4" class="p-8 text-center text-gray-400">No se encontraron usuarios.</td>
                  </tr>
                  <tr v-for="user in usuariosFiltradosAdmin" :key="user.id" class="hover:bg-gray-50 transition-colors group">
                    <td class="p-5">
                      <div class="flex items-center space-x-3">
                        <div class="w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center font-bold text-gray-600 border border-gray-300">
                          {{ user.nombre[0].toUpperCase() }}
                        </div>
                        <div>
                          <p class="font-bold text-gray-900 text-base">{{ user.nombre }} {{ user.apellidos || '' }}</p>
                          <p class="text-[10px] text-gray-400 font-mono">ID: #{{ user.id }}</p>
                        </div>
                      </div>
                    </td>
                    <td class="p-5">
                      <p class="text-gray-800 font-medium text-xs">{{ user.email }}</p>
                      <p class="text-gray-500 text-xs mt-1">📞 {{ user.telefono || 'Sin registro' }}</p>
                    </td>
                    <td class="p-5 text-center">
                      <span :class="{'bg-red-100 text-red-800 border border-red-200': user.rol === 'admin', 'bg-blue-100 text-blue-800 border border-blue-200': user.rol === 'vendedor', 'bg-gray-100 text-gray-600 border border-gray-200': user.rol === 'cliente'}" class="px-3 py-1.5 rounded-lg text-[10px] font-black uppercase tracking-wider">
                        {{ user.rol }}
                      </span>
                    </td>
                    <td class="p-5 text-right">
                      <button v-if="user.rol !== 'admin'" @click="eliminarUsuarioGlobal(user.id, user.nombre, user.rol)" class="opacity-50 group-hover:opacity-100 text-red-600 bg-red-50 hover:bg-red-600 hover:text-white px-4 py-2 rounded-lg font-bold text-xs transition-all border border-red-200 hover:border-red-600">
                        🗑️ Eliminar
                      </button>
                      <span v-else class="text-xs text-gray-400 italic">Intocable</span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- ================= PESTAÑA 3: AUDITORÍA DE PRODUCTOS ================= -->
          <div v-if="subPestanaAdmin === 'productos'" class="bg-white rounded-2xl shadow-sm border border-gray-200 overflow-hidden animate-fade-in">
            <div class="p-6 border-b border-gray-100 flex flex-col md:flex-row justify-between items-center gap-4 bg-gray-50">
              <h3 class="font-bold text-xl text-gray-800">Auditoría de Catálogo Global</h3>
              <select v-model="adminFiltroStock" class="border border-gray-300 rounded-lg py-2 px-4 text-sm focus:ring-2 focus:ring-mercadix-purple outline-none shadow-sm">
                <option value="Todos">Mostrar Todo el Inventario</option>
                <option value="Disponibles">🟢 Solo Disponibles</option>
                <option value="Agotados">🔴 Solo Agotados</option>
              </select>
            </div>
            
            <div class="overflow-x-auto">
              <table class="w-full text-left border-collapse whitespace-nowrap">
                <thead>
                  <tr class="bg-white border-b border-gray-200 text-xs font-bold text-gray-500 uppercase tracking-widest">
                    <th class="p-5">Producto (ID)</th>
                    <th class="p-5">Estado / Stock</th>
                    <th class="p-5">Vendedor Propietario</th>
                    <th class="p-5 text-right">Acción Forzada</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-gray-100 text-sm">
                  <tr v-if="productosFiltradosAdmin.length === 0">
                    <td colspan="4" class="p-8 text-center text-gray-400">No hay productos que coincidan con el filtro.</td>
                  </tr>
                  <tr v-for="prod in productosFiltradosAdmin" :key="prod.id" class="hover:bg-gray-50 transition-colors group">
                    <td class="p-5">
                      <div class="flex items-center space-x-4">
                        <img v-if="prod.imagen_url" :src="`${import.meta.env.VITE_API_URL}${prod.imagen_url}`" class="w-12 h-12 object-cover rounded-lg shadow-sm border border-gray-200" />
                        <div v-else class="w-12 h-12 bg-gray-100 rounded-lg flex items-center justify-center text-[10px] text-gray-400 border border-gray-200">Sin Img</div>
                        <div>
                          <p class="font-bold text-gray-900 truncate max-w-xs" :title="prod.nombre">{{ prod.nombre }}</p>
                          <p class="text-mercadix-purple font-black mt-1">${{ prod.precio }} <span class="text-gray-400 font-normal text-xs ml-2">ID: #{{ prod.id }}</span></p>
                        </div>
                      </div>
                    </td>
                    <td class="p-5">
                      <span class="px-2 py-1 bg-gray-100 text-gray-600 rounded text-xs font-bold mr-2 border border-gray-200">{{ prod.categoria || 'Sin Categoría' }}</span>
                      <div class="mt-2 flex items-center">
                        <span :class="Number(prod.stock) <= 0 ? 'bg-red-500' : 'bg-green-500'" class="w-2 h-2 rounded-full mr-2"></span>
                        <span :class="Number(prod.stock) <= 0 ? 'text-red-600' : 'text-green-600'" class="text-xs font-bold">
                          {{ prod.stock }} unidades
                        </span>
                      </div>
                    </td>
                    <td class="p-5">
                      <p class="font-bold text-gray-800 text-xs">{{ prod.vendedor_nombre || 'Usuario Eliminado' }}</p>
                      <p class="text-gray-500 text-[10px] mt-1">{{ prod.vendedor_email }}</p>
                    </td>
                    <td class="p-5 text-right space-x-2 flex justify-end items-center">
                      <button @click="verDetalle(prod)" class="text-blue-600 bg-blue-50 hover:bg-blue-600 hover:text-white px-3 py-1.5 rounded-lg font-bold text-xs border border-blue-200 hover:border-blue-600 transition-all">
                        Inspeccionar
                      </button>
                      <button @click="eliminarProductoGlobal(prod.id, prod.nombre)" class="opacity-50 group-hover:opacity-100 text-red-600 bg-red-50 hover:bg-red-600 hover:text-white px-3 py-1.5 rounded-lg font-bold text-xs border border-red-200 hover:border-red-600 transition-all">
                        Dar de Baja
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

        </div>
      </div>
    </main>

    <!-- ======================= MODAL: CARRITO ======================= -->
    <div v-if="mostrarCarrito" @click.self="mostrarCarrito = false" class="fixed inset-0 bg-black bg-opacity-50 flex justify-end z-50">
      <div class="bg-mercadix-light w-full max-w-md h-full p-6 shadow-xl flex flex-col">
        <div class="flex justify-between items-center mb-6">
          <h2 class="text-2xl font-bold text-mercadix-dark">Tu Carrito</h2>
          <button @click="mostrarCarrito = false" class="text-gray-500 hover:text-red-500 text-2xl font-bold">&times;</button>
        </div>
        <div class="flex-1 overflow-y-auto">
          <div v-if="carrito.length === 0" class="text-gray-500 text-center mt-10">Tu carrito está vacío.</div>
          <div v-for="item in carrito" :key="item.id" class="flex justify-between items-center border-b border-gray-200 py-4">
            <div class="flex-1">
              <h4 class="font-bold text-mercadix-dark">{{ item.nombre }}</h4><p class="text-sm text-gray-500">${{ item.precio }} c/u</p>
              <div class="flex items-center space-x-3 mt-2">
                <button @click="disminuirCantidad(item.id)" class="w-7 h-7 bg-gray-100 rounded-full flex items-center justify-center font-bold text-gray-600 hover:bg-gray-200 transition-colors">-</button>
                <span class="font-semibold text-sm w-4 text-center">{{ item.cantidad }}</span>
                <button @click="aumentarCantidad(item.id)" class="w-7 h-7 bg-gray-100 rounded-full flex items-center justify-center font-bold text-gray-600 hover:bg-gray-200 transition-colors">+</button>
                <button @click="eliminarDelCarrito(item.id)" class="text-red-400 hover:text-red-600 ml-4 transition-colors"><svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg></button>
              </div>
            </div>
            <span class="font-bold text-mercadix-purple text-lg ml-4">${{ item.cantidad * item.precio }}</span>
          </div>
        </div>
        <div class="border-t border-gray-200 pt-4 mt-4">
          <div class="flex justify-between items-center mb-6">
            <span class="text-xl font-bold text-mercadix-dark">Total:</span><span class="text-2xl font-bold text-mercadix-purple">${{ costoTotal }}</span>
          </div>
          <button @click="irAlCheckout" :disabled="carrito.length === 0" class="w-full bg-mercadix-purple text-mercadix-light py-3 rounded-md font-bold text-lg hover:bg-opacity-90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed">Ir a Pagar</button>
        </div>
      </div>
    </div>

    <!-- ======================= MODAL: LOGIN ======================= -->
    <div v-if="mostrarLogin" @click.self="mostrarLogin = false" class="fixed inset-0 bg-black bg-opacity-50 flex justify-center items-center z-50">
      <div class="bg-mercadix-light w-full max-w-sm p-8 rounded-xl shadow-2xl relative">
        <button @click="mostrarLogin = false" class="absolute top-4 right-4 text-gray-500 hover:text-red-500 text-2xl font-bold">&times;</button>
        <h2 class="text-2xl font-bold text-mercadix-dark mb-6 text-center">Bienvenido a Mercadix</h2>
        <div v-if="errorLogin" class="bg-red-100 text-red-600 p-3 rounded mb-4 text-sm text-center">{{ errorLogin }}</div>
        <form @submit.prevent="iniciarSesion" class="space-y-4">
          <div><label class="block text-sm font-medium text-gray-700 mb-1">Correo Electrónico</label><input v-model="formLogin.email" type="email" required class="w-full border border-gray-300 px-4 py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-mercadix-purple"></div>
          <div><label class="block text-sm font-medium text-gray-700 mb-1">Contraseña</label><input v-model="formLogin.password" type="password" required class="w-full border border-gray-300 px-4 py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-mercadix-purple"></div>
          <button type="submit" class="w-full bg-mercadix-purple text-mercadix-light py-2 rounded-md font-bold hover:bg-opacity-90 transition-colors mt-4">Entrar</button>
        </form>
        <p class="text-sm text-center mt-6 text-gray-600">
          ¿No tienes cuenta? <button @click.prevent="mostrarLogin = false; vistaActual = 'registro'" class="text-mercadix-purple font-bold hover:underline">Regístrate aquí</button>
        </p>
      </div>
    </div>

    <!-- ======================= MODAL: CHAT ======================= -->
    <div v-if="chatConfig.visible" @click.self="chatConfig.visible = false" class="fixed inset-0 bg-black bg-opacity-50 flex justify-center items-center z-50 p-4">
      <div class="bg-white rounded-xl shadow-2xl w-full max-w-lg flex flex-col h-[600px] overflow-hidden animate-fade-in">
        <div class="bg-mercadix-purple text-white p-4 flex justify-between items-center shadow-md z-10">
          <div><h3 class="font-bold text-lg">Chat del Pedido #{{ chatConfig.orden_id }}</h3><p class="text-xs opacity-80">Conversando con: {{ chatConfig.nombre_contacto }}</p></div>
          <button @click="chatConfig.visible = false" class="text-white hover:text-gray-200 focus:outline-none"><svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg></button>
        </div>
        <div class="flex-1 p-4 overflow-y-auto bg-gray-50 flex flex-col space-y-4">
          <div v-if="mensajesChat.length === 0" class="text-center text-gray-400 mt-10 text-sm">No hay mensajes aún. Escribe algo para iniciar.</div>
          <div v-for="msg in mensajesChat" :key="msg.id" :class="msg.remitente_id === usuarioActual.id ? 'self-end bg-blue-500 text-white' : 'self-start bg-white text-gray-800 border border-gray-200'" class="max-w-[80%] rounded-2xl px-4 py-2 shadow-sm relative">
            <p class="text-sm">{{ msg.contenido }}</p>
            <span :class="msg.remitente_id === usuarioActual.id ? 'text-blue-200' : 'text-gray-400'" class="text-[10px] block text-right mt-1">{{ new Date(msg.fecha).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}) }}</span>
          </div>
        </div>
        <div class="p-4 bg-white border-t border-gray-200">
          <form @submit.prevent="enviarMensajeChat" class="flex space-x-2">
            <input v-model="nuevoMensaje" type="text" placeholder="Escribe un mensaje..." required class="flex-1 border border-gray-300 rounded-full px-4 py-2 focus:outline-none focus:ring-2 focus:ring-mercadix-purple text-sm">
            <button type="submit" class="bg-mercadix-purple text-white rounded-full w-10 h-10 flex items-center justify-center hover:bg-opacity-90 transition-opacity"><svg class="w-5 h-5 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"></path></svg></button>
          </form>
        </div>
      </div>
    </div>

    <!-- ======================= MODAL: CONFIRMACIÓN PELIGROSA ======================= -->
    <div v-if="modalConfirmacion.visible" class="fixed inset-0 bg-gray-900 bg-opacity-75 backdrop-blur-sm flex items-center justify-center z-[100] p-4 animate-fade-in">
      <div class="bg-white rounded-3xl shadow-2xl w-full max-w-md overflow-hidden transform transition-all scale-100">
        
        <div class="p-8 text-center">
          <!-- Icono de Alerta Animado -->
          <div class="w-20 h-20 bg-red-50 rounded-full flex items-center justify-center mx-auto mb-6 border-4 border-red-100">
            <svg class="w-10 h-10 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>
          </div>
          
          <h3 class="text-2xl font-black text-gray-900 mb-3">{{ modalConfirmacion.titulo }}</h3>
          <p class="text-gray-500 text-sm mb-8 leading-relaxed px-4">{{ modalConfirmacion.mensaje }}</p>
          
          <div class="flex space-x-4">
            <button @click="modalConfirmacion.visible = false" class="flex-1 bg-gray-100 text-gray-700 hover:bg-gray-200 py-3.5 rounded-xl font-bold transition-colors">
              Cancelar
            </button>
            <button @click="ejecutarConfirmacion" class="flex-1 bg-red-600 text-white hover:bg-red-700 py-3.5 rounded-xl font-bold transition-all shadow-lg shadow-red-200 active:scale-95">
              Sí, Eliminar
            </button>
          </div>
        </div>
      </div>
    </div>

<!-- ======================= MODAL: ALERTA / ÉXITO ======================= -->
    <div v-if="modalAlerta.visible" class="fixed inset-0 bg-gray-900 bg-opacity-75 backdrop-blur-sm flex items-center justify-center z-[110] p-4 animate-fade-in">
      <div class="bg-white rounded-3xl shadow-2xl w-full max-w-sm overflow-hidden transform transition-all scale-100">
        <div class="p-8 text-center">
          
          <!-- Icono Dinámico (Verde para éxito, Rojo para error) -->
          <div :class="modalAlerta.tipo === 'exito' ? 'bg-green-50 border-green-100 text-green-500' : 'bg-red-50 border-red-100 text-red-500'" class="w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6 border-4">
            <span v-if="modalAlerta.tipo === 'exito'" class="text-4xl font-black">✓</span>
            <span v-else class="text-4xl font-black">!</span>
          </div>
          
          <h3 class="text-2xl font-black text-gray-900 mb-3">{{ modalAlerta.titulo }}</h3>
          <p class="text-gray-500 text-sm mb-8 leading-relaxed px-4">{{ modalAlerta.mensaje }}</p>
          
          <button @click="cerrarAlerta" :class="modalAlerta.tipo === 'exito' ? 'bg-green-500 hover:bg-green-600 shadow-green-200' : 'bg-red-500 hover:bg-red-600 shadow-red-200'" class="w-full text-white py-3.5 rounded-xl font-bold transition-all shadow-lg active:scale-95">
            Entendido
          </button>
        </div>
      </div>
    </div>


  </div>
</template>