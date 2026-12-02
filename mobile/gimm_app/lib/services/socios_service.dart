import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:sqflite/sqflite.dart';

import '../config/api_config.dart';
import '../database/database_helper.dart';
import '../models/socio.dart';
import 'connection_service.dart';

class SociosService {
  final String token;
  final ConnectionMode mode;

  SociosService({required this.token, this.mode = ConnectionMode.server});

  // =====================================
  // CABECERAS DE AUTENTICACIÓN
  // =====================================

  Map<String, String> get headers => {
    'Content-Type': 'application/json',
    'Authorization': 'Token $token',
  };

  // =====================================
  // REGISTRO DE OPERACIONES PENDIENTES
  // =====================================

  Future<void> _registrarPendiente({
    required int registroId,
    required String operacion,
    required Map<String, dynamic> datos,
  }) async {
    final db = await DatabaseHelper.instance.database;

    await db.insert('sincronizacion_pendiente', {
      'entidad': 'socios',
      'registro_local_id': registroId,
      'operacion': operacion,
      'datos_json': jsonEncode(datos),
      'fecha_registro': DateTime.now().toIso8601String(),
      'intentos': 0,
    });
  }

  // =====================================
  // LISTAR SOCIOS
  // =====================================

  Future<List<Socio>> listarSocios() async {
    if (mode == ConnectionMode.local) {
      final db = await DatabaseHelper.instance.database;

      final List<Map<String, dynamic>> datos = await db.query(
        'socios',
        orderBy: 'apellidos ASC, nombres ASC',
      );

      return datos.map((item) {
        return Socio(
          id: item['id'] as int,
          nombres: item['nombres'] ?? '',
          apellidos: item['apellidos'] ?? '',
          cedula: item['cedula'] ?? '',
          telefono: item['telefono'] ?? '',
          email: item['email'] ?? '',
          fechaNacimiento: item['fecha_nacimiento'],
          activo: (item['activo'] as int) == 1,
        );
      }).toList();
    }

    final baseUrl = await ApiConfig.sociosUrl;

    final response = await http.get(Uri.parse(baseUrl), headers: headers);

    if (response.statusCode == 200) {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));

      final List datos = decoded is List ? decoded : decoded['results'];

      return datos.map((item) => Socio.fromJson(item)).toList();
    }

    throw Exception('Error al consultar socios: ${response.statusCode}');
  }

  // =====================================
  // REGISTRAR SOCIO
  // =====================================

  Future<void> crearSocio(Socio socio) async {
    if (mode == ConnectionMode.local) {
      final db = await DatabaseHelper.instance.database;

      final datos = socio.toJson();

      final id = await db.insert('socios', {
        'nombres': socio.nombres,
        'apellidos': socio.apellidos,
        'cedula': socio.cedula,
        'telefono': socio.telefono,
        'email': socio.email,
        'fecha_nacimiento': socio.fechaNacimiento,
        'fecha_registro': DateTime.now().toIso8601String(),
        'activo': socio.activo ? 1 : 0,
        'pendiente_sync': 1,
        'fecha_actualizacion': DateTime.now().toIso8601String(),
      }, conflictAlgorithm: ConflictAlgorithm.abort);

      await _registrarPendiente(
        registroId: id,
        operacion: 'crear',
        datos: datos,
      );

      return;
    }

    final baseUrl = await ApiConfig.sociosUrl;

    final response = await http.post(
      Uri.parse(baseUrl),
      headers: headers,
      body: jsonEncode(socio.toJson()),
    );

    if (response.statusCode != 201) {
      throw Exception('No se pudo registrar el socio: ${response.body}');
    }
  }

  // =====================================
  // EDITAR SOCIO
  // =====================================

  Future<void> editarSocio(Socio socio) async {
    if (mode == ConnectionMode.local) {
      if (socio.id == null) {
        throw Exception('No se encontró el identificador del socio.');
      }

      final db = await DatabaseHelper.instance.database;

      final datos = socio.toJson();

      await db.update(
        'socios',
        {
          'nombres': socio.nombres,
          'apellidos': socio.apellidos,
          'cedula': socio.cedula,
          'telefono': socio.telefono,
          'email': socio.email,
          'fecha_nacimiento': socio.fechaNacimiento,
          'activo': socio.activo ? 1 : 0,
          'pendiente_sync': 1,
          'fecha_actualizacion': DateTime.now().toIso8601String(),
        },
        where: 'id = ?',
        whereArgs: [socio.id],
      );

      await _registrarPendiente(
        registroId: socio.id!,
        operacion: 'actualizar',
        datos: datos,
      );

      return;
    }

    final baseUrl = await ApiConfig.sociosUrl;

    final url = '$baseUrl${socio.id}/';

    final response = await http.put(
      Uri.parse(url),
      headers: headers,
      body: jsonEncode(socio.toJson()),
    );

    if (response.statusCode != 200) {
      throw Exception('No se pudo actualizar el socio: ${response.body}');
    }
  }

  // =====================================
  // ACTIVAR / DESACTIVAR SOCIO
  // =====================================

  Future<void> cambiarEstado(int id, bool activo) async {
    if (mode == ConnectionMode.local) {
      final db = await DatabaseHelper.instance.database;

      final datos = await db.query(
        'socios',
        where: 'id = ?',
        whereArgs: [id],
        limit: 1,
      );

      if (datos.isEmpty) {
        throw Exception('No se encontró el socio.');
      }

      await db.update(
        'socios',
        {
          'activo': activo ? 1 : 0,
          'pendiente_sync': 1,
          'fecha_actualizacion': DateTime.now().toIso8601String(),
        },
        where: 'id = ?',
        whereArgs: [id],
      );

      final socio = {
        'nombres': datos.first['nombres'],
        'apellidos': datos.first['apellidos'],
        'cedula': datos.first['cedula'],
        'telefono': datos.first['telefono'],
        'email': datos.first['email'],
        'fecha_nacimiento': datos.first['fecha_nacimiento'],
        'activo': activo,
      };

      await _registrarPendiente(
        registroId: id,
        operacion: 'actualizar',
        datos: socio,
      );

      return;
    }

    final baseUrl = await ApiConfig.sociosUrl;

    final url = '$baseUrl$id/';

    final response = await http.patch(
      Uri.parse(url),
      headers: headers,
      body: jsonEncode({'activo': activo}),
    );

    if (response.statusCode != 200) {
      throw Exception(
        'No se pudo cambiar el estado del socio: ${response.body}',
      );
    }
  }
}
