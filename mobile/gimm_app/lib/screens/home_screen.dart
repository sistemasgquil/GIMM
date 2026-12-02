import 'package:flutter/material.dart';

import '../services/connection_service.dart';
import 'socios_screen.dart';
import 'cobros_screen.dart';
import 'usuarios_screen.dart';
import 'reportes_screen.dart';

class HomeScreen extends StatelessWidget {
  final String token;
  final ConnectionMode mode;

  const HomeScreen({super.key, required this.token, required this.mode});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF4F6FA),

      appBar: AppBar(
        title: const Text(
          'GIMM - Panel principal',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 15),
            child: Center(
              child: Text(
                mode == ConnectionMode.local ? 'LOCAL' : 'CONECTADO',
                style: const TextStyle(
                  fontWeight: FontWeight.bold,
                  fontSize: 12,
                ),
              ),
            ),
          ),
        ],
        backgroundColor: const Color(0xFF1565C0),
        foregroundColor: Colors.white,
        elevation: 2,
      ),

      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),

        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,

          children: [
            const Text(
              '¡Bienvenido a GIMM!',
              style: TextStyle(fontSize: 25, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 8),

            const Text(
              'Sistema de gestión integral de gimnasio.',
              style: TextStyle(fontSize: 15, color: Colors.grey),
            ),

            const SizedBox(height: 25),

            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(22),

              decoration: BoxDecoration(
                color: const Color(0xFF1565C0),
                borderRadius: BorderRadius.circular(18),
              ),

              child: const Column(
                crossAxisAlignment: CrossAxisAlignment.start,

                children: [
                  Icon(Icons.fitness_center, color: Colors.white, size: 40),

                  SizedBox(height: 15),

                  Text(
                    'GIMM MÓVIL',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 23,
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  SizedBox(height: 5),

                  Text(
                    'Administración y control de tu gimnasio.',
                    style: TextStyle(color: Colors.white, fontSize: 14),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 30),

            const Text(
              'MANTENIMIENTOS',
              style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 15),

            // MANTENIMIENTO DE SOCIOS
            _modulo(
              context,
              Icons.people,
              'Mantenimiento de Socios',
              'Registrar, consultar y editar socios',
              () {
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) =>
                        SociosScreen(token: token, mode: mode),
                  ),
                );
              },
            ),

            // MANTENIMIENTO DE COBROS
            _modulo(
              context,
              Icons.payments,
              'Mantenimiento de Cobros',
              'Pagos e historial de cobros',
              () {
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) =>
                        CobrosScreen(token: token, mode: mode),
                  ),
                );
              },
            ),

            // MANTENIMIENTO DE INVENTARIO
            _modulo(
              context,
              Icons.inventory,
              'Mantenimiento de Inventario',
              'Productos y existencias',
              () => _proximamente(context, 'Inventario'),
            ),

            const SizedBox(height: 25),

            const Text(
              'REPORTES',
              style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 15),

            // REPORTES
            _modulo(
              context,
              Icons.bar_chart,
              'Reportes',
              'Reportes de socios, cobros e inventario',
              () {
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) =>
                        ReportesScreen(token: token, mode: mode),
                  ),
                );
              },
            ),

            const SizedBox(height: 25),

            const Text(
              'ADMINISTRACIÓN',
              style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 15),

            // USUARIOS
            _modulo(
              context,
              Icons.manage_accounts,
              'Usuarios',
              'Administración de usuarios',
              () {
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) => UsuariosScreen(token: token),
                  ),
                );
              },
            ),

            const SizedBox(height: 25),

            const Center(
              child: Column(
                children: [
                  Text(
                    'GIMM © 2026',
                    style: TextStyle(color: Colors.grey, fontSize: 12),
                  ),
                  SizedBox(height: 5),
                  Text(
                    'Diseñado por Andrés Cueva 0964074430',
                    style: TextStyle(
                      color: Colors.grey,
                      fontSize: 11,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  // TARJETAS DE LOS MÓDULOS

  Widget _modulo(
    BuildContext context,
    IconData icono,
    String nombre,
    String descripcion,
    VoidCallback accion,
  ) {
    return Card(
      elevation: 2,
      margin: const EdgeInsets.only(bottom: 12),

      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),

      child: ListTile(
        contentPadding: const EdgeInsets.all(15),

        leading: CircleAvatar(
          backgroundColor: const Color(0xFFE3F2FD),
          child: Icon(icono, color: const Color(0xFF1565C0)),
        ),

        title: Text(
          nombre,
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),

        subtitle: Text(descripcion),

        trailing: const Icon(Icons.arrow_forward_ios, size: 17),

        onTap: accion,
      ),
    );
  }

  // MÓDULOS PENDIENTES

  void _proximamente(BuildContext context, String modulo) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('El módulo $modulo está pendiente de desarrollo.'),
      ),
    );
  }
}
