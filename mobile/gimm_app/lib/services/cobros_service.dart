import 'dart:convert';

import 'package:http/http.dart' as http;

import '../config/api_config.dart';
import '../database/database_helper.dart';
import '../models/cobro.dart';
import 'connection_service.dart';

class CobrosService {
  final String token;
  final ConnectionMode mode;

  CobrosService({required this.token, required this.mode});

  Map<String, String> get headers => {
    'Content-Type': 'application/json',
    'Authorization': 'Token $token',
  };

  // =====================================
  // LISTAR COBROS
  // =====================================

  Future<List<Cobro>> listarCobros({
    int? socioId,
    String? estado,
    String? metodoPago,
    String? fechaDesde,
    String? fechaHasta,
  }) async {
    if (mode == ConnectionMode.local) {
      return _listarCobrosLocal(
        socioId: socioId,
        estado: estado,
        metodoPago: metodoPago,
        fechaDesde: fechaDesde,
        fechaHasta: fechaHasta,
      );
    }

    return _listarCobrosServidor(
      socioId: socioId,
      estado: estado,
      metodoPago: metodoPago,
      fechaDesde: fechaDesde,
      fechaHasta: fechaHasta,
    );
  }

  // =====================================
  // LISTAR DESDE SQLITE
  // =====================================

  Future<List<Cobro>> _listarCobrosLocal({
    int? socioId,
    String? estado,
    String? metodoPago,
    String? fechaDesde,
    String? fechaHasta,
  }) async {
    final db = await DatabaseHelper.instance.database;

    final condiciones = <String>[];
    final argumentos = <Object?>[];

    if (socioId != null) {
      condiciones.add('c.socio_id = ?');
      argumentos.add(socioId);
    }

    if (estado != null && estado.isNotEmpty) {
      condiciones.add('c.estado = ?');
      argumentos.add(estado);
    }

    if (metodoPago != null && metodoPago.isNotEmpty) {
      condiciones.add('c.metodo_pago = ?');
      argumentos.add(metodoPago);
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

    final resultados = await db.rawQuery('''
      SELECT
        c.id,
        c.socio_id,
        c.concepto,
        c.fecha,
        c.fecha_vencimiento,
        c.monto,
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

    return resultados.map((fila) {
      return Cobro(
        id: fila['id'] as int,
        socio: fila['socio_id'] as int,
        socioNombre: fila['socio_nombre']?.toString(),
        socioCedula: fila['socio_cedula']?.toString(),
        concepto: fila['concepto']?.toString() ?? '',
        fechaCobro: fila['fecha']?.toString(),
        fechaVencimiento: fila['fecha_vencimiento']?.toString(),
        valor: double.tryParse(fila['monto']?.toString() ?? '0') ?? 0,
        metodoPago: fila['metodo_pago']?.toString() ?? 'EFECTIVO',
        estado: fila['estado']?.toString() ?? 'PAGADO',
        observacion: fila['observacion']?.toString() ?? '',
      );
    }).toList();
  }

  // =====================================
  // LISTAR DESDE DJANGO
  // =====================================

  Future<List<Cobro>> _listarCobrosServidor({
    int? socioId,
    String? estado,
    String? metodoPago,
    String? fechaDesde,
    String? fechaHasta,
  }) async {
    final url = await ApiConfig.cobrosUrl;

    final response = await http.get(Uri.parse(url), headers: headers);

    if (response.statusCode != 200) {
      throw Exception('Error al consultar cobros: ${response.statusCode}');
    }

    final decoded = jsonDecode(utf8.decode(response.bodyBytes));

    final List datos = decoded is List ? decoded : decoded['results'] ?? [];

    var cobros = datos.map((item) => Cobro.fromJson(item)).toList();

    if (socioId != null) {
      cobros = cobros.where((c) => c.socio == socioId).toList();
    }

    if (estado != null && estado.isNotEmpty) {
      cobros = cobros.where((c) => c.estado == estado).toList();
    }

    if (metodoPago != null && metodoPago.isNotEmpty) {
      cobros = cobros.where((c) => c.metodoPago == metodoPago).toList();
    }

    if (fechaDesde != null && fechaDesde.isNotEmpty) {
      cobros = cobros
          .where((c) => (c.fechaCobro ?? '').compareTo(fechaDesde) >= 0)
          .toList();
    }

    if (fechaHasta != null && fechaHasta.isNotEmpty) {
      cobros = cobros
          .where((c) => (c.fechaCobro ?? '').compareTo(fechaHasta) <= 0)
          .toList();
    }

    return cobros;
  }

  // =====================================
  // REGISTRAR COBRO
  // =====================================

  Future<void> crearCobro(Cobro cobro) async {
    if (cobro.valor <= 0 || !cobro.valor.isFinite) {
      throw Exception('El valor debe ser mayor que cero.');
    }

    if (cobro.concepto.trim().isEmpty) {
      throw Exception('El concepto es obligatorio.');
    }

    if (cobro.socio <= 0) {
      throw Exception('Debe seleccionar un socio válido.');
    }

    if (mode == ConnectionMode.local) {
      await _crearCobroLocal(cobro);
    } else {
      await _crearCobroServidor(cobro);
    }
  }

  // =====================================
  // GUARDAR COBRO EN SQLITE
  // =====================================

  Future<void> _crearCobroLocal(Cobro cobro) async {
    final db = await DatabaseHelper.instance.database;

    await db.transaction((txn) async {
      final socio = await txn.query(
        'socios',
        columns: ['id', 'servidor_id'],
        where: 'id = ?',
        whereArgs: [cobro.socio],
        limit: 1,
      );

      if (socio.isEmpty) {
        throw Exception('El socio seleccionado no existe.');
      }

      final socioServidorId = socio.first['servidor_id'];

      final fecha =
          cobro.fechaCobro ?? DateTime.now().toIso8601String().substring(0, 10);

      final datos = {
        'socio': socioServidorId,
        'socio_local_id': cobro.socio,
        'concepto': cobro.concepto,
        'fecha_vencimiento': cobro.fechaVencimiento,
        'valor': cobro.valor.toStringAsFixed(2),
        'metodo_pago': cobro.metodoPago,
        'estado': cobro.estado,
        'observacion': cobro.observacion,
      };

      final idLocal = await txn.insert('cobros', {
        'socio_id': cobro.socio,
        'servidor_socio_id': socioServidorId,
        'monto': cobro.valor,
        'fecha': fecha,
        'concepto': cobro.concepto,
        'fecha_vencimiento': cobro.fechaVencimiento,
        'metodo_pago': cobro.metodoPago,
        'estado': cobro.estado,
        'observacion': cobro.observacion,
        'pendiente_sync': 1,
        'fecha_actualizacion': DateTime.now().toIso8601String(),
      });

      await txn.insert('sincronizacion_pendiente', {
        'entidad': 'cobro',
        'registro_local_id': idLocal,
        'operacion': 'CREAR',
        'datos_json': jsonEncode(datos),
        'fecha_registro': DateTime.now().toIso8601String(),
        'intentos': 0,
      });
    });
  }

  // =====================================
  // GUARDAR COBRO EN DJANGO
  // =====================================

  Future<void> _crearCobroServidor(Cobro cobro) async {
    final url = await ApiConfig.cobrosUrl;

    final response = await http.post(
      Uri.parse(url),
      headers: headers,
      body: jsonEncode(cobro.toJson()),
    );

    if (response.statusCode != 201) {
      throw Exception('No se pudo registrar el cobro: ${response.body}');
    }
  }

  // =====================================
  // ACTUALIZAR COBRO
  // =====================================

  Future<void> actualizarCobro(Cobro cobro) async {
    if (cobro.id == null || cobro.id! <= 0) {
      throw Exception('El cobro no tiene un identificador válido.');
    }

    if (cobro.valor <= 0 || !cobro.valor.isFinite) {
      throw Exception('El valor debe ser mayor que cero.');
    }

    if (cobro.concepto.trim().isEmpty) {
      throw Exception('El concepto es obligatorio.');
    }

    if (cobro.socio <= 0) {
      throw Exception('Debe seleccionar un socio válido.');
    }

    if (mode == ConnectionMode.local) {
      await _actualizarCobroLocal(cobro);
    } else {
      await _actualizarCobroServidor(cobro);
    }
  }

  // =====================================
  // ACTUALIZAR COBRO EN SQLITE
  // =====================================

  Future<void> _actualizarCobroLocal(Cobro cobro) async {
    final db = await DatabaseHelper.instance.database;

    await db.transaction((txn) async {
      final existente = await txn.query(
        'cobros',
        columns: ['id', 'servidor_id'],
        where: 'id = ?',
        whereArgs: [cobro.id],
        limit: 1,
      );

      if (existente.isEmpty) {
        throw Exception('El cobro que intenta editar ya no existe.');
      }

      final socio = await txn.query(
        'socios',
        columns: ['id', 'servidor_id'],
        where: 'id = ?',
        whereArgs: [cobro.socio],
        limit: 1,
      );

      if (socio.isEmpty) {
        throw Exception('El socio seleccionado no existe.');
      }

      final socioServidorId = socio.first['servidor_id'];
      final servidorId = existente.first['servidor_id'];

      final datos = {
        'socio': socioServidorId,
        'socio_local_id': cobro.socio,
        'concepto': cobro.concepto.trim(),
        'fecha_vencimiento': cobro.fechaVencimiento,
        'valor': cobro.valor.toStringAsFixed(2),
        'metodo_pago': cobro.metodoPago,
        'estado': cobro.estado,
        'observacion': cobro.observacion,
      };

      await txn.update(
        'cobros',
        {
          'socio_id': cobro.socio,
          'servidor_socio_id': socioServidorId,
          'monto': cobro.valor,
          'concepto': cobro.concepto.trim(),
          'fecha_vencimiento': cobro.fechaVencimiento,
          'metodo_pago': cobro.metodoPago,
          'estado': cobro.estado,
          'observacion': cobro.observacion,
          'pendiente_sync': 1,
          'fecha_actualizacion': DateTime.now().toIso8601String(),
        },
        where: 'id = ?',
        whereArgs: [cobro.id],
      );

      // Cobro nuevo que todavía no se ha enviado al servidor.
      // Se modifica el contenido de su operación CREAR.
      final pendienteCrear = await txn.query(
        'sincronizacion_pendiente',
        where: '''
          entidad = ?
          AND registro_local_id = ?
          AND operacion = ?
        ''',
        whereArgs: ['cobro', cobro.id, 'CREAR'],
        limit: 1,
      );

      if (pendienteCrear.isNotEmpty && servidorId == null) {
        await txn.update(
          'sincronizacion_pendiente',
          {'datos_json': jsonEncode(datos)},
          where: 'id = ?',
          whereArgs: [pendienteCrear.first['id']],
        );

        return;
      }

      // Cobro que ya tiene identificador en Django.
      if (servidorId != null) {
        final pendienteActualizar = await txn.query(
          'sincronizacion_pendiente',
          where: '''
            entidad = ?
            AND registro_local_id = ?
            AND operacion = ?
          ''',
          whereArgs: ['cobro', cobro.id, 'ACTUALIZAR'],
          limit: 1,
        );

        if (pendienteActualizar.isNotEmpty) {
          await txn.update(
            'sincronizacion_pendiente',
            {'datos_json': jsonEncode(datos)},
            where: 'id = ?',
            whereArgs: [pendienteActualizar.first['id']],
          );
        } else {
          await txn.insert('sincronizacion_pendiente', {
            'entidad': 'cobro',
            'registro_local_id': cobro.id,
            'operacion': 'ACTUALIZAR',
            'datos_json': jsonEncode(datos),
            'fecha_registro': DateTime.now().toIso8601String(),
            'intentos': 0,
          });
        }

        return;
      }

      throw Exception(
        'No se encontró una operación pendiente para este cobro local.',
      );
    });
  }

  // =====================================
  // ACTUALIZAR COBRO EN DJANGO
  // =====================================

  Future<void> _actualizarCobroServidor(Cobro cobro) async {
    final url = await ApiConfig.cobrosUrl;

    final response = await http.patch(
      Uri.parse('$url${cobro.id}/'),
      headers: headers,
      body: jsonEncode(cobro.toJson()),
    );

    if (response.statusCode != 200) {
      throw Exception('No se pudo actualizar el cobro: ${response.body}');
    }
  }

  // =====================================
  // RESUMEN DE COBROS LOCALES
  // =====================================

  Future<Map<String, dynamic>> resumenLocal() async {
    final db = await DatabaseHelper.instance.database;

    final resultado = await db.rawQuery('''
      SELECT
        COUNT(*) AS cantidad,
        COALESCE(SUM(monto), 0) AS total,
        COALESCE(SUM(
          CASE WHEN estado = 'PAGADO' THEN monto ELSE 0 END
        ), 0) AS total_pagado,
        COALESCE(SUM(
          CASE WHEN estado = 'PENDIENTE' THEN monto ELSE 0 END
        ), 0) AS total_pendiente,
        COALESCE(SUM(
          CASE WHEN estado = 'ANULADO' THEN monto ELSE 0 END
        ), 0) AS total_anulado
      FROM cobros
    ''');

    return resultado.first;
  }
}
