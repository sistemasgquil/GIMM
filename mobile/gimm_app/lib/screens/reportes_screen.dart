import 'package:flutter/material.dart';

import '../services/reportes_service.dart';
import '../services/connection_service.dart';

class ReportesScreen extends StatefulWidget {
  final String token;
  final ConnectionMode mode;

  const ReportesScreen({super.key, required this.token, required this.mode});

  @override
  State<ReportesScreen> createState() => _ReportesScreenState();
}

class _ReportesScreenState extends State<ReportesScreen> {
  late final ReportesService _service;

  int _pestana = 0;
  bool _cargando = false;
  String? _error;

  ReporteSocios? _reporteSocios;
  ReporteCobros? _reporteCobros;
  ReporteInventarios? _reporteInventarios;

  final TextEditingController _buscar = TextEditingController();

  String _estado = '';

  DateTime? _fechaDesde;
  DateTime? _fechaHasta;

  bool get _esLocal => widget.mode == ConnectionMode.local;

  @override
  void initState() {
    super.initState();

    _service = ReportesService(token: widget.token, mode: widget.mode);

    _cargarReporte();
  }

  @override
  void dispose() {
    _buscar.dispose();
    super.dispose();
  }

  Future<void> _cargarReporte() async {
    setState(() {
      _cargando = true;
      _error = null;
    });

    try {
      if (_pestana == 0) {
        _reporteSocios = await _service.obtenerReporteSocios(
          buscar: _buscar.text,
          estado: _estado.isEmpty ? null : _estado,
        );
      } else if (_pestana == 1) {
        _reporteCobros = await _service.obtenerReporteCobros(
          buscar: _buscar.text,
          estado: _estado.isEmpty ? null : _estado,
          fechaDesde: _fechaDesde == null
              ? null
              : _formatearFecha(_fechaDesde!),
          fechaHasta: _fechaHasta == null
              ? null
              : _formatearFecha(_fechaHasta!),
        );
      } else if (_pestana == 2) {
        _reporteInventarios = await _service.obtenerReporteInventarios(
          buscar: _buscar.text,
        );
      }
    } catch (e) {
      _error = e.toString().replaceFirst('Exception: ', '');
    }

    if (mounted) {
      setState(() {
        _cargando = false;
      });
    }
  }

  String _formatearFecha(DateTime fecha) {
    return '${fecha.year.toString().padLeft(4, '0')}-'
        '${fecha.month.toString().padLeft(2, '0')}-'
        '${fecha.day.toString().padLeft(2, '0')}';
  }

  Future<void> _seleccionarFecha(bool desde) async {
    final fecha = await showDatePicker(
      context: context,
      initialDate: desde
          ? (_fechaDesde ?? DateTime.now())
          : (_fechaHasta ?? DateTime.now()),
      firstDate: DateTime(2020),
      lastDate: DateTime(2100),
    );

    if (fecha == null) return;

    setState(() {
      if (desde) {
        _fechaDesde = fecha;
      } else {
        _fechaHasta = fecha;
      }
    });

    _cargarReporte();
  }

  void _cambiarPestana(int indice) {
    setState(() {
      _pestana = indice;
      _estado = '';
      _buscar.clear();
      _fechaDesde = null;
      _fechaHasta = null;
    });

    _cargarReporte();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF4F6FA),
      appBar: AppBar(
        title: const Text('Reportes GIMM'),
        backgroundColor: const Color(0xFF1565C0),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _cargando ? null : _cargarReporte,
            tooltip: 'Actualizar',
          ),
        ],
      ),
      body: Column(
        children: [
          _construirSelector(),
          Expanded(
            child: _cargando
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                ? _construirError()
                : RefreshIndicator(
                    onRefresh: _cargarReporte,
                    child: _construirContenido(),
                  ),
          ),
        ],
      ),
    );
  }

  Widget _construirSelector() {
    return Container(
      color: Colors.white,
      padding: const EdgeInsets.all(12),
      child: Row(
        children: [
          _botonPestana('Socios', 0, Icons.people),
          const SizedBox(width: 8),
          _botonPestana('Cobros', 1, Icons.payments),
          const SizedBox(width: 8),
          _botonPestana('Inventarios', 2, Icons.inventory_2),
        ],
      ),
    );
  }

  Widget _botonPestana(String titulo, int indice, IconData icono) {
    final seleccionado = _pestana == indice;

    return Expanded(
      child: ElevatedButton.icon(
        onPressed: () => _cambiarPestana(indice),
        icon: Icon(icono, size: 18),
        label: Text(titulo, style: const TextStyle(fontSize: 12)),
        style: ElevatedButton.styleFrom(
          elevation: 0,
          backgroundColor: seleccionado
              ? const Color(0xFF1565C0)
              : const Color(0xFFE8EEF7),
          foregroundColor: seleccionado
              ? Colors.white
              : const Color(0xFF334155),
          padding: const EdgeInsets.symmetric(vertical: 12),
        ),
      ),
    );
  }

  Widget _construirError() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.error_outline, size: 55, color: Colors.red),
            const SizedBox(height: 12),
            Text(_error!, textAlign: TextAlign.center),
            const SizedBox(height: 18),
            ElevatedButton.icon(
              onPressed: _cargarReporte,
              icon: const Icon(Icons.refresh),
              label: const Text('Reintentar'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _construirContenido() {
    if (_pestana == 0) return _construirSocios();
    if (_pestana == 1) return _construirCobros();

    return _construirInventarios();
  }

  // ==========================================
  // REPORTE DE SOCIOS
  // ==========================================

  Widget _construirSocios() {
    final reporte = _reporteSocios;

    if (reporte == null) {
      return const Center(child: Text('No hay información disponible.'));
    }

    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.all(16),
      children: [
        _titulo('Reporte de socios'),
        _indicadores([
          _tarjeta('Total', reporte.totalSocios, Icons.people, Colors.blue),
          _tarjeta(
            'Activos',
            reporte.sociosActivos,
            Icons.check_circle,
            Colors.green,
          ),
          _tarjeta(
            'Inactivos',
            reporte.sociosInactivos,
            Icons.cancel,
            Colors.red,
          ),
        ]),
        _campoBusqueda(),
        _filtroEstado(),
        const SizedBox(height: 12),
        Text(
          '${reporte.socios.length} socios encontrados',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 8),
        ...reporte.socios.map(_tarjetaSocio),
      ],
    );
  }

  // ==========================================
  // REPORTE DE COBROS
  // ==========================================

  Widget _construirCobros() {
    final reporte = _reporteCobros;

    if (reporte == null) {
      return const Center(child: Text('No hay información disponible.'));
    }

    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.all(16),
      children: [
        _titulo('Reporte de cobros'),
        _indicadores([
          _tarjeta('Cantidad', reporte.totalCobros, Icons.receipt, Colors.blue),
          _tarjeta(
            'Pagado',
            reporte.totalPagado,
            Icons.check_circle,
            Colors.green,
            moneda: true,
          ),
          _tarjeta(
            'Pendiente',
            reporte.totalPendiente,
            Icons.pending,
            Colors.orange,
            moneda: true,
          ),
          _tarjeta(
            'Anulado',
            reporte.totalAnulado,
            Icons.cancel,
            Colors.red,
            moneda: true,
          ),
        ]),
        _campoBusqueda(),
        _filtroEstado(),
        Row(
          children: [
            Expanded(
              child: OutlinedButton(
                onPressed: () => _seleccionarFecha(true),
                child: Text(
                  _fechaDesde == null
                      ? 'Fecha desde'
                      : _formatearFecha(_fechaDesde!),
                ),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: OutlinedButton(
                onPressed: () => _seleccionarFecha(false),
                child: Text(
                  _fechaHasta == null
                      ? 'Fecha hasta'
                      : _formatearFecha(_fechaHasta!),
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Text(
          '${reporte.cobros.length} cobros encontrados',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 8),
        ...reporte.cobros.map(_tarjetaCobro),
      ],
    );
  }

  // ==========================================
  // REPORTE DE INVENTARIOS
  // ==========================================

  Widget _construirInventarios() {
    final reporte = _reporteInventarios;

    if (reporte == null) {
      return const Center(child: Text('No hay información disponible.'));
    }

    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.all(16),
      children: [
        _titulo('Reporte de inventarios'),
        _indicadores([
          _tarjeta(
            'Productos',
            reporte.totalProductos,
            Icons.inventory_2,
            Colors.blue,
          ),
          _tarjeta(
            'Existencias',
            reporte.totalStock,
            Icons.stacked_bar_chart,
            Colors.green,
          ),
        ]),
        _campoBusqueda(),
        const SizedBox(height: 12),
        Text(
          '${reporte.productos.length} productos encontrados',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 8),
        if (reporte.productos.isEmpty)
          const Padding(
            padding: EdgeInsets.all(24),
            child: Center(child: Text('No hay productos para mostrar.')),
          ),
        ...reporte.productos.map(_tarjetaProducto),
        const SizedBox(height: 12),
        Text(
          _esLocal
              ? 'Mostrando la última información sincronizada.'
              : 'Información obtenida del inventario del computador.',
          textAlign: TextAlign.center,
          style: const TextStyle(fontSize: 12, color: Colors.grey),
        ),
      ],
    );
  }

  Widget _tarjetaProducto(Map<String, dynamic> producto) {
    final nombre = producto['nombre']?.toString() ?? 'Producto';
    final codigo = producto['codigo']?.toString() ?? '';
    final tipo = producto['tipo']?.toString() ?? '';
    final categoria = producto['categoria']?.toString() ?? '';
    final proveedor = producto['proveedor']?.toString() ?? '';
    final unidad =
        producto['unidad_medida']?.toString() ??
        producto['unidad']?.toString() ??
        'UNIDAD';

    final stock = _convertirNumero(producto['stock']);
    final stockMinimo = _convertirNumero(producto['stock_minimo']);
    final precioCompra = _convertirNumero(producto['precio_compra']);
    final precioVenta = _convertirNumero(producto['precio_venta']);

    final activo =
        producto['activo'] == true ||
        producto['activo'] == 1 ||
        producto['activo']?.toString().toLowerCase() == 'true';

    final stockBajo = stock <= stockMinimo;

    return Card(
      elevation: 1,
      margin: const EdgeInsets.only(bottom: 10),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                CircleAvatar(
                  backgroundColor: stockBajo
                      ? Colors.orange.shade100
                      : Colors.blue.shade100,
                  child: Icon(
                    Icons.inventory_2,
                    color: stockBajo ? Colors.orange : Colors.blue,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        nombre,
                        style: const TextStyle(
                          fontWeight: FontWeight.bold,
                          fontSize: 15,
                        ),
                      ),
                      if (codigo.isNotEmpty)
                        Text(
                          'Código: $codigo',
                          style: const TextStyle(
                            color: Colors.grey,
                            fontSize: 12,
                          ),
                        ),
                    ],
                  ),
                ),
                Icon(
                  activo ? Icons.check_circle : Icons.cancel,
                  color: activo ? Colors.green : Colors.red,
                ),
              ],
            ),
            const Divider(height: 20),
            Row(
              children: [
                Expanded(
                  child: _datoProducto(
                    'Existencia',
                    '${stock.toStringAsFixed(2)} $unidad',
                    stockBajo ? Colors.orange : Colors.green,
                  ),
                ),
                Expanded(
                  child: _datoProducto(
                    'Stock mínimo',
                    '${stockMinimo.toStringAsFixed(2)} $unidad',
                    Colors.blueGrey,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: _datoProducto(
                    'Precio compra',
                    '\$${precioCompra.toStringAsFixed(2)}',
                    Colors.blueGrey,
                  ),
                ),
                Expanded(
                  child: _datoProducto(
                    'Precio venta',
                    '\$${precioVenta.toStringAsFixed(2)}',
                    Colors.blue,
                  ),
                ),
              ],
            ),
            if (tipo.isNotEmpty ||
                categoria.isNotEmpty ||
                proveedor.isNotEmpty) ...[
              const SizedBox(height: 10),
              if (tipo.isNotEmpty) _textoDetalle('Tipo', tipo),
              if (categoria.isNotEmpty) _textoDetalle('Categoría', categoria),
              if (proveedor.isNotEmpty) _textoDetalle('Proveedor', proveedor),
            ],
            if (stockBajo) ...[
              const SizedBox(height: 10),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: Colors.orange.shade50,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: const Row(
                  children: [
                    Icon(Icons.warning_amber, color: Colors.orange, size: 18),
                    SizedBox(width: 6),
                    Text(
                      'Existencia igual o inferior al stock mínimo',
                      style: TextStyle(
                        color: Colors.deepOrange,
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _datoProducto(String titulo, String valor, Color color) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(titulo, style: const TextStyle(color: Colors.grey, fontSize: 11)),
        const SizedBox(height: 3),
        Text(
          valor,
          style: TextStyle(
            fontWeight: FontWeight.bold,
            color: color,
            fontSize: 13,
          ),
        ),
      ],
    );
  }

  Widget _textoDetalle(String titulo, String valor) {
    return Padding(
      padding: const EdgeInsets.only(top: 3),
      child: Text(
        '$titulo: $valor',
        style: const TextStyle(fontSize: 12, color: Colors.black87),
      ),
    );
  }

  double _convertirNumero(dynamic valor) {
    if (valor == null) return 0;

    if (valor is num) return valor.toDouble();

    return double.tryParse(valor.toString().replaceAll(',', '.')) ?? 0;
  }

  // ==========================================
  // COMPONENTES GENERALES
  // ==========================================

  Widget _titulo(String texto) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Text(
        texto,
        style: const TextStyle(
          fontSize: 21,
          fontWeight: FontWeight.bold,
          color: Color(0xFF263238),
        ),
      ),
    );
  }

  Widget _indicadores(List<Widget> tarjetas) {
    return GridView.count(
      crossAxisCount: 2,
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      childAspectRatio: 1.65,
      crossAxisSpacing: 8,
      mainAxisSpacing: 8,
      children: tarjetas,
    );
  }

  Widget _tarjeta(
    String titulo,
    num valor,
    IconData icono,
    Color color, {
    bool moneda = false,
  }) {
    return Card(
      elevation: 1,
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icono, color: color, size: 24),
            const SizedBox(height: 5),
            Text(
              moneda ? '\$${valor.toStringAsFixed(2)}' : valor.toString(),
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: color,
              ),
            ),
            Text(titulo, style: const TextStyle(fontSize: 12)),
          ],
        ),
      ),
    );
  }

  Widget _campoBusqueda() {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: TextField(
        controller: _buscar,
        onSubmitted: (_) => _cargarReporte(),
        decoration: InputDecoration(
          hintText: 'Buscar...',
          prefixIcon: const Icon(Icons.search),
          suffixIcon: IconButton(
            icon: const Icon(Icons.search),
            onPressed: _cargarReporte,
          ),
          filled: true,
          fillColor: Colors.white,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
        ),
      ),
    );
  }

  Widget _filtroEstado() {
    final estados = _pestana == 0
        ? ['', 'ACTIVO', 'INACTIVO']
        : ['', 'PAGADO', 'PENDIENTE', 'ANULADO'];

    return DropdownButtonFormField<String>(
      initialValue: _estado,
      decoration: InputDecoration(
        labelText: 'Filtrar por estado',
        filled: true,
        fillColor: Colors.white,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
      ),
      items: estados.map((estado) {
        return DropdownMenuItem(
          value: estado,
          child: Text(estado.isEmpty ? 'Todos' : estado),
        );
      }).toList(),
      onChanged: (valor) {
        setState(() => _estado = valor ?? '');
        _cargarReporte();
      },
    );
  }

  Widget _tarjetaSocio(Map<String, dynamic> socio) {
    final activo =
        socio['activo'] == true ||
        socio['activo'] == 1 ||
        socio['estado'] == 'ACTIVO';

    return Card(
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: activo ? Colors.green.shade100 : Colors.red.shade100,
          child: Icon(Icons.person, color: activo ? Colors.green : Colors.red),
        ),
        title: Text('${socio['nombres'] ?? ''} ${socio['apellidos'] ?? ''}'),
        subtitle: Text(
          'Cédula: ${socio['cedula'] ?? ''}\n'
          'Teléfono: ${socio['telefono'] ?? ''}\n'
          'Correo: ${socio['email'] ?? ''}',
        ),
        trailing: Icon(
          activo ? Icons.check_circle : Icons.cancel,
          color: activo ? Colors.green : Colors.red,
        ),
        isThreeLine: true,
      ),
    );
  }

  Widget _tarjetaCobro(Map<String, dynamic> cobro) {
    final estado = cobro['estado']?.toString() ?? '';

    final color = estado == 'PAGADO'
        ? Colors.green
        : estado == 'PENDIENTE'
        ? Colors.orange
        : Colors.red;

    return Card(
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: color.withValues(alpha: 0.12),
          child: Icon(Icons.receipt, color: color),
        ),
        title: Text(cobro['socio_nombre']?.toString() ?? 'Socio'),
        subtitle: Text(
          '${cobro['concepto'] ?? ''}\n'
          'Fecha: ${cobro['fecha_cobro'] ?? ''}\n'
          'Estado: $estado',
        ),
        trailing: Text(
          '\$${cobro['valor'] ?? 0}',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        isThreeLine: true,
      ),
    );
  }
}
