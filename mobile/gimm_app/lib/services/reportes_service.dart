import 'dart:convert';

import 'package:http/http.dart' as http;

import '../config/api_config.dart';
import '../database/database_helper.dart';
import 'connection_service.dart';

// =====================================================
// SERVICIO GENERAL DE REPORTES
// =====================================================

class ReportesService {
  final String token;
  final ConnectionMode mode;

  ReportesService({required this.token, required this.mode});

  Map<String, String> get headers => {
    'Content-Type': 'application/json',
    'Authorization': 'Token $token',
  };

  // =====================================================
  // REPORTE DE SOCIOS
  // =====================================================

  Future<ReporteSocios> obtenerReporteSocios({
    String buscar = '',
    String? estado,
  }) async {
    if (mode == ConnectionMode.local) {
      return _reporteSociosLocal(buscar: buscar, estado: estado);
    }

    final url = await ApiConfig.reporteSociosUrl;

    final uri = Uri.parse(url).replace(
      queryParameters: {
        if (buscar.trim().isNotEmpty) 'buscar': buscar.trim(),
        if (estado != null && estado.isNotEmpty) 'estado': estado,
      },
    );

    final response = await http
        .get(uri, headers: headers)
        .timeout(const Duration(seconds: 15));

    if (response.statusCode == 200) {
      final decoded = _decodificar(response);

      final List datos = decoded['socios'] ?? [];

      final socios = datos
          .map((item) => Map<String, dynamic>.from(item))
          .toList();

      return ReporteSocios(
        totalSocios: _numero(decoded['total_socios']),
        sociosActivos: _numero(decoded['socios_activos']),
        sociosInactivos: _numero(decoded['socios_inactivos']),
        socios: socios,
      );
    }

    _manejarError(response);
    throw Exception('No se pudo obtener el reporte de socios.');
  }

  Future<ReporteSocios> _reporteSociosLocal({
    required String buscar,
    String? estado,
  }) async {
    final db = await DatabaseHelper.instance.database;

    final condiciones = <String>[];
    final argumentos = <Object?>[];

    if (buscar.trim().isNotEmpty) {
      condiciones.add('''
        (
          nombres LIKE ?
          OR apellidos LIKE ?
          OR cedula LIKE ?
          OR telefono LIKE ?
          OR email LIKE ?
        )
      ''');

      final termino = '%${buscar.trim()}%';

      argumentos.addAll([termino, termino, termino, termino, termino]);
    }

    if (estado == 'ACTIVO') {
      condiciones.add('activo = 1');
    } else if (estado == 'INACTIVO') {
      condiciones.add('activo = 0');
    }

    final where = condiciones.isEmpty
        ? ''
        : 'WHERE ${condiciones.join(' AND ')}';

    final socios = await db.rawQuery('''
      SELECT *
      FROM socios
      $where
      ORDER BY apellidos ASC, nombres ASC
    ''', argumentos);

    final resumen = await db.rawQuery('''
      SELECT
        COUNT(*) AS total,
        COALESCE(SUM(CASE WHEN activo = 1 THEN 1 ELSE 0 END), 0)
          AS activos,
        COALESCE(SUM(CASE WHEN activo = 0 THEN 1 ELSE 0 END), 0)
          AS inactivos
      FROM socios
    ''');

    return ReporteSocios(
      totalSocios: _numero(resumen.first['total']),
      sociosActivos: _numero(resumen.first['activos']),
      sociosInactivos: _numero(resumen.first['inactivos']),
      socios: socios,
    );
  }

  // =====================================================
  // REPORTE DE COBROS
  // =====================================================

  Future<ReporteCobros> obtenerReporteCobros({
    String buscar = '',
    String? estado,
    String? fechaDesde,
    String? fechaHasta,
  }) async {
    if (mode == ConnectionMode.local) {
      return _reporteCobrosLocal(
        buscar: buscar,
        estado: estado,
        fechaDesde: fechaDesde,
        fechaHasta: fechaHasta,
      );
    }

    final url = await ApiConfig.reporteCobrosUrl;

    final uri = Uri.parse(url).replace(
      queryParameters: {
        if (buscar.trim().isNotEmpty) 'buscar': buscar.trim(),
        if (estado != null && estado.isNotEmpty) 'estado': estado,
        if (fechaDesde != null && fechaDesde.isNotEmpty)
          'fecha_desde': fechaDesde,
        if (fechaHasta != null && fechaHasta.isNotEmpty)
          'fecha_hasta': fechaHasta,
      },
    );

    final response = await http
        .get(uri, headers: headers)
        .timeout(const Duration(seconds: 15));

    if (response.statusCode == 200) {
      final decoded = _decodificar(response);

      final List datos = decoded['cobros'] ?? [];

      final cobros = datos
          .map((item) => Map<String, dynamic>.from(item))
          .toList();

      return ReporteCobros(
        totalCobros: _numero(decoded['total_cobros']),
        totalPagado: _decimal(decoded['total_pagado']),
        totalPendiente: _decimal(decoded['total_pendiente']),
        totalAnulado: _decimal(decoded['total_anulado']),
        cobros: cobros,
      );
    }

    _manejarError(response);
    throw Exception('No se pudo obtener el reporte de cobros.');
  }

  Future<ReporteCobros> _reporteCobrosLocal({
    required String buscar,
    String? estado,
    String? fechaDesde,
    String? fechaHasta,
  }) async {
    final db = await DatabaseHelper.instance.database;

    final condiciones = <String>[];
    final argumentos = <Object?>[];

    if (buscar.trim().isNotEmpty) {
      condiciones.add('''
        (
          s.nombres LIKE ?
          OR s.apellidos LIKE ?
          OR s.cedula LIKE ?
          OR c.concepto LIKE ?
        )
      ''');

      final termino = '%${buscar.trim()}%';

      argumentos.addAll([termino, termino, termino, termino]);
    }

    if (estado != null && estado.isNotEmpty) {
      condiciones.add('c.estado = ?');
      argumentos.add(estado);
    }

    if (fechaDesde != null && fechaDesde.isNotEmpty) {
      condiciones.add('c.fecha >= ?');
      argumentos.add(fechaDesde);
    }

    if (fechaHasta != null && fechaHasta.isNotEmpty) {
      condiciones.add('c.fecha <= ?');
      argumentos.add(fechaHasta);
    }

    final where = condiciones.isEmpty
        ? ''
        : 'WHERE ${condiciones.join(' AND ')}';

    final cobros = await db.rawQuery('''
      SELECT
        c.id,
        c.socio_id,
        c.concepto,
        c.fecha AS fecha_cobro,
        c.fecha_vencimiento,
        c.monto AS valor,
        c.metodo_pago,
        c.estado,
        c.observacion,
        s.nombres || ' ' || s.apellidos AS socio_nombre,
        s.cedula AS socio_cedula
      FROM cobros c
      INNER JOIN socios s ON s.id = c.socio_id
      $where
      ORDER BY c.id DESC
    ''', argumentos);

    final resumen = await db.rawQuery('''
      SELECT
        COUNT(*) AS cantidad,
        COALESCE(SUM(
          CASE WHEN c.estado = 'PAGADO' THEN c.monto ELSE 0 END
        ), 0) AS pagado,
        COALESCE(SUM(
          CASE WHEN c.estado = 'PENDIENTE' THEN c.monto ELSE 0 END
        ), 0) AS pendiente,
        COALESCE(SUM(
          CASE WHEN c.estado = 'ANULADO' THEN c.monto ELSE 0 END
        ), 0) AS anulado
      FROM cobros c
      INNER JOIN socios s ON s.id = c.socio_id
      $where
    ''', argumentos);

    return ReporteCobros(
      totalCobros: _numero(resumen.first['cantidad']),
      totalPagado: _decimal(resumen.first['pagado']),
      totalPendiente: _decimal(resumen.first['pendiente']),
      totalAnulado: _decimal(resumen.first['anulado']),
      cobros: cobros,
    );
  }

  // =====================================================
  // REPORTE DE INVENTARIOS
  // =====================================================

  Future<ReporteInventarios> obtenerReporteInventarios({
    String buscar = '',
  }) async {
    if (mode == ConnectionMode.local) {
      return _reporteInventariosLocal(buscar: buscar);
    }

    String? errorConexion;

    try {
      final url = await ApiConfig.reporteInventariosUrl;

      final uri = Uri.parse(url).replace(
        queryParameters: {
          if (buscar.trim().isNotEmpty) 'buscar': buscar.trim(),
        },
      );

      final response = await http
          .get(uri, headers: headers)
          .timeout(const Duration(seconds: 15));

      if (response.statusCode == 200) {
        final decoded = _decodificar(response);

        final List datos = decoded['productos'] ?? [];

        final productos = datos
            .map((item) => Map<String, dynamic>.from(item))
            .toList();

        // Guardamos la respuesta completa para conservar
        // una copia local del inventario del servidor.
        await _guardarInventarioCache(productos);

        return ReporteInventarios(
          totalProductos: _numero(decoded['total_productos']),
          totalStock: _decimal(decoded['total_stock']),
          productos: productos,
          ultimaSincronizacion: DateTime.now().toIso8601String(),
          desdeCache: false,
        );
      }

      if (response.statusCode == 401 || response.statusCode == 403) {
        _manejarError(response);
      }

      errorConexion = 'El servidor respondió ${response.statusCode}.';
    } catch (e) {
      if (e.toString().contains('Sesión no válida') ||
          e.toString().contains('Acceso denegado')) {
        rethrow;
      }

      errorConexion = e.toString();
    }

    // Si no hay conexión, utilizamos la última copia disponible.
    final reporteLocal = await _reporteInventariosLocal(buscar: buscar);

    if (reporteLocal.productos.isEmpty) {
      throw Exception(
        'No se pudo consultar el inventario del servidor y '
        'todavía no existe una copia local sincronizada. '
        'Conecta el teléfono a la computadora para descargar '
        'el inventario. $errorConexion',
      );
    }

    return ReporteInventarios(
      totalProductos: reporteLocal.totalProductos,
      totalStock: reporteLocal.totalStock,
      productos: reporteLocal.productos,
      ultimaSincronizacion: reporteLocal.ultimaSincronizacion,
      desdeCache: true,
    );
  }

  // =====================================================
  // GUARDAR COPIA DEL INVENTARIO EN SQLITE
  // =====================================================

  Future<void> _guardarInventarioCache(
    List<Map<String, dynamic>> productos,
  ) async {
    final db = await DatabaseHelper.instance.database;

    final fechaSincronizacion = DateTime.now().toIso8601String();

    await db.transaction((txn) async {
      // La respuesta del servidor reemplaza la copia anterior.
      await txn.delete('inventario_cache');

      final batch = txn.batch();

      for (final producto in productos) {
        final servidorId = _numero(producto['id']);

        if (servidorId <= 0) continue;

        batch.insert('inventario_cache', {
          'servidor_id': servidorId,
          'codigo': producto['codigo']?.toString() ?? '',
          'nombre': producto['nombre']?.toString() ?? '',
          'tipo': producto['tipo']?.toString(),
          'categoria': producto['categoria']?.toString(),
          'proveedor': producto['proveedor']?.toString(),
          'precio_compra': _decimal(producto['precio_compra']),
          'precio_venta': _decimal(producto['precio_venta']),
          'stock': _decimal(producto['stock']),
          'stock_minimo': _decimal(producto['stock_minimo']),
          'unidad_medida':
              producto['unidad_medida']?.toString() ??
              producto['unidad']?.toString() ??
              'UNIDAD',
          'activo': _booleanoAEntero(producto['activo']),
          'fecha_sincronizacion': fechaSincronizacion,
        });
      }

      await batch.commit(noResult: true);
    });
  }

  // =====================================================
  // CONSULTAR COPIA LOCAL DEL INVENTARIO
  // =====================================================

  Future<ReporteInventarios> _reporteInventariosLocal({
    required String buscar,
  }) async {
    final db = await DatabaseHelper.instance.database;

    final condiciones = <String>[];
    final argumentos = <Object?>[];

    if (buscar.trim().isNotEmpty) {
      condiciones.add('''
        (
          nombre LIKE ?
          OR codigo LIKE ?
          OR categoria LIKE ?
          OR proveedor LIKE ?
        )
      ''');

      final termino = '%${buscar.trim()}%';

      argumentos.addAll([termino, termino, termino, termino]);
    }

    final where = condiciones.isEmpty
        ? ''
        : 'WHERE ${condiciones.join(' AND ')}';

    final productos = await db.rawQuery('''
      SELECT
        servidor_id AS id,
        codigo,
        nombre,
        tipo,
        categoria,
        proveedor,
        precio_compra,
        precio_venta,
        stock,
        stock_minimo,
        unidad_medida AS unidad,
        unidad_medida,
        activo
      FROM inventario_cache
      $where
      ORDER BY nombre ASC
    ''', argumentos);

    final resumen = await db.rawQuery('''
      SELECT
        COUNT(*) AS total,
        COALESCE(SUM(stock), 0) AS stock_total,
        MAX(fecha_sincronizacion) AS ultima_sincronizacion
      FROM inventario_cache
    ''');

    final datos = resumen.first;

    return ReporteInventarios(
      totalProductos: _numero(datos['total']),
      totalStock: _decimal(datos['stock_total']),
      productos: productos,
      ultimaSincronizacion: datos['ultima_sincronizacion']?.toString(),
      desdeCache: true,
    );
  }

  // =====================================================
  // UTILIDADES
  // =====================================================

  Map<String, dynamic> _decodificar(http.Response response) {
    final decoded = jsonDecode(utf8.decode(response.bodyBytes));

    if (decoded is! Map<String, dynamic>) {
      throw Exception('Respuesta inválida del servidor.');
    }

    if (decoded['success'] != true) {
      throw Exception(decoded['mensaje'] ?? 'No se pudo obtener el reporte.');
    }

    return decoded;
  }

  void _manejarError(http.Response response) {
    if (response.statusCode == 401) {
      throw Exception('Sesión no válida. Inicie sesión nuevamente.');
    }

    if (response.statusCode == 403) {
      throw Exception(
        'Acceso denegado. Este reporte requiere permisos de administrador.',
      );
    }

    throw Exception('Error del servidor: ${response.statusCode}');
  }

  int _numero(dynamic valor) {
    return int.tryParse(valor?.toString() ?? '') ?? 0;
  }

  double _decimal(dynamic valor) {
    return double.tryParse(valor?.toString() ?? '') ?? 0;
  }

  int _booleanoAEntero(dynamic valor) {
    if (valor == true || valor == 1 || valor == '1') {
      return 1;
    }

    return 0;
  }
}

// =====================================================
// MODELO DEL REPORTE DE SOCIOS
// =====================================================

class ReporteSocios {
  final int totalSocios;
  final int sociosActivos;
  final int sociosInactivos;
  final List<Map<String, dynamic>> socios;

  ReporteSocios({
    required this.totalSocios,
    required this.sociosActivos,
    required this.sociosInactivos,
    required this.socios,
  });
}

// =====================================================
// MODELO DEL REPORTE DE COBROS
// =====================================================

class ReporteCobros {
  final int totalCobros;
  final double totalPagado;
  final double totalPendiente;
  final double totalAnulado;
  final List<Map<String, dynamic>> cobros;

  ReporteCobros({
    required this.totalCobros,
    required this.totalPagado,
    required this.totalPendiente,
    required this.totalAnulado,
    required this.cobros,
  });
}

// =====================================================
// MODELO DEL REPORTE DE INVENTARIOS
// =====================================================

class ReporteInventarios {
  final int totalProductos;
  final double totalStock;
  final List<Map<String, dynamic>> productos;
  final String? ultimaSincronizacion;
  final bool desdeCache;

  ReporteInventarios({
    required this.totalProductos,
    required this.totalStock,
    required this.productos,
    required this.ultimaSincronizacion,
    required this.desdeCache,
  });
}
