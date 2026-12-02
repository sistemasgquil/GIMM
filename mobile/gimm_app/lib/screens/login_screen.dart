import 'package:flutter/material.dart';

import '../services/api_service.dart';
import '../services/connection_service.dart';
import '../services/local_auth_service.dart';
import 'home_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();

  final TextEditingController _usernameController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();

  ConnectionMode _mode = ConnectionMode.local;

  bool _loading = false;
  bool _obscurePassword = true;
  bool _inicializado = false;
  bool _administradorExiste = false;

  @override
  void initState() {
    super.initState();
    _cargarConfiguracion();
  }

  // ==========================================
  // CARGAR MODALIDAD Y CONFIGURACIÓN
  // ==========================================

  Future<void> _cargarConfiguracion() async {
    final mode = await ConnectionService.getMode();
    final existe = await LocalAuthService.existeAdministrador();

    if (!mounted) return;

    setState(() {
      _mode = mode;
      _administradorExiste = existe;
      _inicializado = true;
    });
  }

  // ==========================================
  // CAMBIAR MODALIDAD
  // ==========================================

  Future<void> _cambiarModo(ConnectionMode mode) async {
    await ConnectionService.setMode(mode);

    if (!mounted) return;

    setState(() {
      _mode = mode;
    });
  }

  // ==========================================
  // CREAR ADMINISTRADOR LOCAL
  // ==========================================

  Future<void> _crearAdministrador() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _loading = true);

    try {
      await LocalAuthService.crearAdministrador(
        username: _usernameController.text,
        password: _passwordController.text,
      );

      if (!mounted) return;

      setState(() {
        _administradorExiste = true;
        _passwordController.clear();
      });

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Administrador local creado correctamente.'),
          backgroundColor: Colors.green,
        ),
      );
    } catch (e) {
      _mostrarError(e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  // ==========================================
  // INICIAR SESIÓN
  // ==========================================

  Future<void> _iniciarSesion() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _loading = true);

    try {
      String token = '';

      if (_mode == ConnectionMode.local) {
        final valido = await LocalAuthService.login(
          username: _usernameController.text,
          password: _passwordController.text,
        );

        if (!valido) {
          throw Exception('Usuario o contraseña incorrectos.');
        }
      } else {
        token = await ApiService.login(
          _usernameController.text.trim(),
          _passwordController.text,
        );
      }

      if (!mounted) return;

      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (context) => HomeScreen(token: token, mode: _mode),
        ),
      );
    } catch (e) {
      _mostrarError(e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _mostrarError(String mensaje) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(mensaje.replaceFirst('Exception: ', '')),
        backgroundColor: Colors.red,
      ),
    );
  }

  @override
  void dispose() {
    _usernameController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  // ==========================================
  // INTERFAZ
  // ==========================================

  @override
  Widget build(BuildContext context) {
    if (!_inicializado) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    final modoLocal = _mode == ConnectionMode.local;

    return Scaffold(
      backgroundColor: const Color(0xFFF3F5F9),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Card(
                elevation: 4,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(18),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(28),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        const Icon(
                          Icons.fitness_center,
                          size: 65,
                          color: Color(0xFF1565C0),
                        ),

                        const SizedBox(height: 15),

                        const Text(
                          'GIMM',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 32,
                            fontWeight: FontWeight.bold,
                            color: Color(0xFF1565C0),
                          ),
                        ),

                        const SizedBox(height: 6),

                        const Text(
                          'Sistema de Gestión Integral de Gimnasios',
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 13, color: Colors.grey),
                        ),

                        const SizedBox(height: 30),

                        const Text(
                          'MODALIDAD DE CONEXIÓN',
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.bold,
                          ),
                        ),

                        const SizedBox(height: 12),

                        SegmentedButton<ConnectionMode>(
                          segments: const [
                            ButtonSegment(
                              value: ConnectionMode.local,
                              icon: Icon(Icons.phone_android),
                              label: Text('Local'),
                            ),
                            ButtonSegment(
                              value: ConnectionMode.server,
                              icon: Icon(Icons.computer),
                              label: Text('Computador'),
                            ),
                          ],
                          selected: {_mode},
                          onSelectionChanged: (selection) {
                            _cambiarModo(selection.first);
                          },
                        ),

                        const SizedBox(height: 12),

                        Container(
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: const Color(0xFFE3F2FD),
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Text(
                            modoLocal
                                ? 'Modo local: GIMM utilizará la base de datos del celular.'
                                : 'Modo conectado: GIMM utilizará Django y PostgreSQL.',
                            style: const TextStyle(fontSize: 13),
                          ),
                        ),

                        const SizedBox(height: 25),

                        Text(
                          modoLocal && !_administradorExiste
                              ? 'Crear administrador local'
                              : 'Iniciar sesión',
                          style: const TextStyle(
                            fontSize: 22,
                            fontWeight: FontWeight.bold,
                          ),
                        ),

                        const SizedBox(height: 22),

                        TextFormField(
                          controller: _usernameController,
                          decoration: const InputDecoration(
                            labelText: 'Usuario',
                            prefixIcon: Icon(Icons.person),
                            border: OutlineInputBorder(),
                          ),
                          validator: (value) {
                            if (value == null || value.trim().isEmpty) {
                              return 'Ingrese su usuario';
                            }
                            return null;
                          },
                        ),

                        const SizedBox(height: 18),

                        TextFormField(
                          controller: _passwordController,
                          obscureText: _obscurePassword,
                          decoration: InputDecoration(
                            labelText: 'Contraseña',
                            prefixIcon: const Icon(Icons.lock),
                            suffixIcon: IconButton(
                              icon: Icon(
                                _obscurePassword
                                    ? Icons.visibility
                                    : Icons.visibility_off,
                              ),
                              onPressed: () {
                                setState(() {
                                  _obscurePassword = !_obscurePassword;
                                });
                              },
                            ),
                            border: const OutlineInputBorder(),
                          ),
                          validator: (value) {
                            if (value == null || value.isEmpty) {
                              return 'Ingrese su contraseña';
                            }

                            if (modoLocal &&
                                !_administradorExiste &&
                                value.length < 8) {
                              return 'Use al menos 8 caracteres';
                            }

                            return null;
                          },
                          onFieldSubmitted: (_) {
                            if (!modoLocal || _administradorExiste) {
                              _iniciarSesion();
                            }
                          },
                        ),

                        const SizedBox(height: 28),

                        SizedBox(
                          height: 50,
                          child: ElevatedButton(
                            onPressed: _loading
                                ? null
                                : modoLocal && !_administradorExiste
                                ? _crearAdministrador
                                : _iniciarSesion,
                            style: ElevatedButton.styleFrom(
                              backgroundColor: const Color(0xFF1565C0),
                              foregroundColor: Colors.white,
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(10),
                              ),
                            ),
                            child: _loading
                                ? const CircularProgressIndicator(
                                    color: Colors.white,
                                  )
                                : Text(
                                    modoLocal && !_administradorExiste
                                        ? 'CREAR ADMINISTRADOR'
                                        : 'INGRESAR',
                                    style: const TextStyle(
                                      fontWeight: FontWeight.bold,
                                      fontSize: 15,
                                    ),
                                  ),
                          ),
                        ),

                        const SizedBox(height: 25),

                        const Text(
                          'GIMM © 2026',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: Colors.grey, fontSize: 12),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
