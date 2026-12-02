import 'package:http/http.dart' as http;
import 'package:network_info_plus/network_info_plus.dart';
import 'package:shared_preferences/shared_preferences.dart';

class ApiConfig {
  static const int port = 8000;

  static const String _keyServidor = 'gimm_servidor_guardado';

  static String? _servidorEncontrado;

  // =====================================
  // COMPROBAR SI UNA DIRECCIÓN ES GIMM
  // =====================================

  static Future<bool> comprobarServidor(String servidor) async {
    try {
      final respuesta = await http
          .get(Uri.parse('$servidor/api/token/'))
          .timeout(const Duration(seconds: 2));

      // El endpoint de autenticación acepta POST.
      // Una petición GET debe responder 405.
      return respuesta.statusCode == 405;
    } catch (_) {
      return false;
    }
  }

  // =====================================
  // GUARDAR SERVIDOR EN EL CELULAR
  // =====================================

  static Future<void> _guardarServidor(String servidor) async {
    final prefs = await SharedPreferences.getInstance();

    await prefs.setString(_keyServidor, servidor);

    _servidorEncontrado = servidor;
  }

  // =====================================
  // CONFIGURAR SERVIDOR MANUALMENTE
  // =====================================

  static Future<void> configurarServidorManual(String direccion) async {
    String servidor = direccion.trim();

    if (servidor.isEmpty) {
      throw Exception('Debes ingresar la dirección del servidor.');
    }

    if (!servidor.startsWith('http://') && !servidor.startsWith('https://')) {
      servidor = 'http://$servidor';
    }

    servidor = servidor.replaceAll(RegExp(r'/+$'), '');

    final uri = Uri.tryParse(servidor);

    if (uri == null || uri.host.isEmpty) {
      throw Exception('La dirección del servidor no es válida.');
    }

    if (uri.hasQuery || uri.hasFragment || uri.path.isNotEmpty) {
      throw Exception(
        'Ingresa solamente la IP y el puerto, por ejemplo 192.168.1.105:8000.',
      );
    }

    if (!await comprobarServidor(servidor)) {
      throw Exception('No se pudo encontrar GIMM en la dirección indicada.');
    }

    await _guardarServidor(servidor);
  }

  // =====================================
  // ELIMINAR SERVIDOR GUARDADO
  // =====================================

  static Future<void> olvidarServidor() async {
    final prefs = await SharedPreferences.getInstance();

    await prefs.remove(_keyServidor);

    _servidorEncontrado = null;
  }

  // =====================================
  // BUSCAR SERVIDOR AUTOMÁTICAMENTE
  // =====================================

  static Future<String> buscarServidor({bool forzarBusqueda = false}) async {
    if (!forzarBusqueda && _servidorEncontrado != null) {
      if (await comprobarServidor(_servidorEncontrado!)) {
        return _servidorEncontrado!;
      }

      _servidorEncontrado = null;
    }

    final prefs = await SharedPreferences.getInstance();

    // Primero probar la última dirección guardada.
    if (!forzarBusqueda) {
      final guardado = prefs.getString(_keyServidor);

      if (guardado != null && guardado.isNotEmpty) {
        if (await comprobarServidor(guardado)) {
          _servidorEncontrado = guardado;
          return guardado;
        }
      }
    }

    // Obtener la IP Wi-Fi del teléfono.
    final info = NetworkInfo();

    final ipTelefono = await info.getWifiIP();

    if (ipTelefono == null || ipTelefono.isEmpty) {
      throw Exception(
        'No se pudo obtener la dirección Wi-Fi del teléfono. '
        'Comprueba que esté conectado a una red Wi-Fi.',
      );
    }

    final partes = ipTelefono.split('.');

    if (partes.length != 4) {
      throw Exception('La dirección Wi-Fi del teléfono no es válida.');
    }

    // Identificar el segmento de red.
    // Ejemplo: 192.168.1.25 -> 192.168.1.
    final segmentoRed = '${partes[0]}.${partes[1]}.${partes[2]}.';

    final ipPropia = int.tryParse(partes[3]);

    if (ipPropia == null) {
      throw Exception('No se pudo interpretar la IP del teléfono.');
    }

    // Buscar en bloques para evitar demasiadas
    // conexiones simultáneas.
    for (int inicio = 1; inicio <= 254; inicio += 32) {
      final fin = (inicio + 31).clamp(1, 254);

      final direcciones = <Future<String?>>[];

      for (int numero = inicio; numero <= fin; numero++) {
        if (numero == ipPropia) {
          continue;
        }

        final servidor = 'http://$segmentoRed$numero:$port';

        direcciones.add(_probarDireccion(servidor));
      }

      final resultados = await Future.wait(direcciones);

      for (final servidor in resultados) {
        if (servidor != null) {
          await _guardarServidor(servidor);
          return servidor;
        }
      }
    }

    throw Exception(
      'No se encontró GIMM en la red $segmentoRed'
      '1-254:$port. Comprueba que la computadora esté encendida '
      'y que Django esté ejecutándose.',
    );
  }

  // =====================================
  // PROBAR UNA DIRECCIÓN
  // =====================================

  static Future<String?> _probarDireccion(String servidor) async {
    if (await comprobarServidor(servidor)) {
      return servidor;
    }

    return null;
  }

  // =====================================
  // AUTENTICACIÓN
  // =====================================

  static Future<String> get tokenUrl async {
    return '${await buscarServidor()}/api/token/';
  }

  // =====================================
  // SOCIOS
  // =====================================

  static Future<String> get sociosUrl async {
    return '${await buscarServidor()}/api/socios/';
  }

  // =====================================
  // COBROS
  // =====================================

  static Future<String> get cobrosUrl async {
    return '${await buscarServidor()}/api/cobros/';
  }

  // =====================================
  // REPORTE DE USUARIOS
  // =====================================

  static Future<String> get reporteUsuariosUrl async {
    return '${await buscarServidor()}/api/reportes/usuarios/';
  }
  // =====================================
  // REPORTE DE SOCIOS
  // =====================================

  static Future<String> get reporteSociosUrl async {
    return '${await buscarServidor()}/api/reportes/socios/';
  }

  // =====================================
  // REPORTE DE COBROS
  // =====================================

  static Future<String> get reporteCobrosUrl async {
    return '${await buscarServidor()}/api/reportes/cobros/';
  }
  // =====================================
  // REPORTE DE INVENTARIOS
  // =====================================

  static Future<String> get reporteInventariosUrl async {
    return '${await buscarServidor()}/api/reportes/inventarios/';
  }
} // cierre final de TODO.
