import 'dart:convert';
import 'dart:math';

import 'package:crypto/crypto.dart';

import '../database/database_helper.dart';

class LocalAuthService {
  // ==========================================
  // VERIFICAR SI EXISTE UN USUARIO LOCAL
  // ==========================================

  static Future<bool> existeAdministrador() async {
    final db = await DatabaseHelper.instance.database;

    final resultado = await db.query(
      'usuarios_local',
      columns: ['id'],
      limit: 1,
    );

    return resultado.isNotEmpty;
  }

  // ==========================================
  // GENERAR SAL ALEATORIA
  // ==========================================

  static String _generarSalt() {
    final random = Random.secure();

    final bytes = List<int>.generate(32, (_) => random.nextInt(256));

    return base64Encode(bytes);
  }

  // ==========================================
  // GENERAR HASH DE CONTRASEÑA
  // ==========================================

  static String _generarHash(String password, String salt) {
    final contenido = '$salt:$password';

    return sha256.convert(utf8.encode(contenido)).toString();
  }

  // ==========================================
  // CREAR ADMINISTRADOR LOCAL
  // ==========================================

  static Future<void> crearAdministrador({
    required String username,
    required String password,
  }) async {
    final db = await DatabaseHelper.instance.database;

    final existe = await existeAdministrador();

    if (existe) {
      throw Exception('Ya existe un usuario local.');
    }

    if (username.trim().isEmpty || password.length < 8) {
      throw Exception(
        'Ingrese un usuario y una contraseña de al menos 8 caracteres.',
      );
    }

    final salt = _generarSalt();
    final hash = _generarHash(password, salt);

    await db.insert('usuarios_local', {
      'username': username.trim(),
      'password_hash': hash,
      'salt': salt,
      'rol': 'ADMIN',
      'activo': 1,
      'fecha_registro': DateTime.now().toIso8601String(),
    });
  }

  // ==========================================
  // VALIDAR INICIO DE SESIÓN LOCAL
  // ==========================================

  static Future<bool> login({
    required String username,
    required String password,
  }) async {
    final db = await DatabaseHelper.instance.database;

    final resultado = await db.query(
      'usuarios_local',
      where: 'username = ? AND activo = 1',
      whereArgs: [username.trim()],
      limit: 1,
    );

    if (resultado.isEmpty) {
      return false;
    }

    final usuario = resultado.first;

    final salt = usuario['salt'] as String;
    final hashGuardado = usuario['password_hash'] as String;

    final hashIngresado = _generarHash(password, salt);

    return hashGuardado == hashIngresado;
  }
}
