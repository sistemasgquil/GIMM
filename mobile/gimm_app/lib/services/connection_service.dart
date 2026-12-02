import 'package:shared_preferences/shared_preferences.dart';

enum ConnectionMode {
  local,
  server,
}

class ConnectionService {
  static const String _key = 'gimm_connection_mode';

  // Obtener modalidad guardada
  static Future<ConnectionMode> getMode() async {
    final prefs = await SharedPreferences.getInstance();

    final mode = prefs.getString(_key);

    if (mode == 'server') {
      return ConnectionMode.server;
    }

    return ConnectionMode.local;
  }

  // Guardar modalidad seleccionada
  static Future<void> setMode(ConnectionMode mode) async {
    final prefs = await SharedPreferences.getInstance();

    await prefs.setString(
      _key,
      mode == ConnectionMode.local ? 'local' : 'server',
    );
  }

  // Descripción de la modalidad
  static String getModeName(ConnectionMode mode) {
    return mode == ConnectionMode.local
        ? 'Modo local (celular)'
        : 'Modo conectado (computador)';
  }
}
