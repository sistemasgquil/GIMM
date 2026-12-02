import 'package:path/path.dart';
import 'package:sqflite/sqflite.dart';

class DatabaseHelper {
  static final DatabaseHelper instance = DatabaseHelper._init();

  static Database? _database;

  DatabaseHelper._init();

  Future<Database> get database async {
    if (_database != null) return _database!;

    _database = await _initDB('gimm_local.db');

    return _database!;
  }

  // ==========================================
  // INICIALIZAR BASE DE DATOS
  // ==========================================

  Future<Database> _initDB(String filePath) async {
    final dbPath = await getDatabasesPath();
    final pathDB = join(dbPath, filePath);

    return await openDatabase(
      pathDB,
      version: 3,
      onCreate: _createDB,
      onUpgrade: _upgradeDB,
      onOpen: _asegurarColumnasCobros,
    );
  }

  // ==========================================
  // CREAR TABLAS
  // ==========================================

  Future<void> _createDB(Database db, int version) async {
    await db.execute('''
      CREATE TABLE usuarios_local (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        rol TEXT NOT NULL DEFAULT 'ADMIN',
        activo INTEGER NOT NULL DEFAULT 1,
        fecha_registro TEXT NOT NULL
      )
    ''');

    await db.execute('''
      CREATE TABLE socios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        servidor_id INTEGER,
        nombres TEXT NOT NULL,
        apellidos TEXT NOT NULL,
        cedula TEXT NOT NULL,
        telefono TEXT,
        email TEXT,
        fecha_nacimiento TEXT,
        fecha_registro TEXT,
        activo INTEGER NOT NULL DEFAULT 1,
        pendiente_sync INTEGER NOT NULL DEFAULT 1,
        fecha_actualizacion TEXT
      )
    ''');

    await db.execute('''
      CREATE TABLE cobros (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        servidor_id INTEGER,
        socio_id INTEGER NOT NULL,
        servidor_socio_id INTEGER,
        monto REAL NOT NULL,
        fecha TEXT NOT NULL,
        concepto TEXT NOT NULL DEFAULT '',
        fecha_vencimiento TEXT,
        metodo_pago TEXT NOT NULL DEFAULT 'EFECTIVO',
        estado TEXT NOT NULL DEFAULT 'PAGADO',
        observacion TEXT,
        pendiente_sync INTEGER NOT NULL DEFAULT 1,
        fecha_actualizacion TEXT
      )
    ''');

    await db.execute('''
      CREATE TABLE sincronizacion_pendiente (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entidad TEXT NOT NULL,
        registro_local_id INTEGER NOT NULL,
        operacion TEXT NOT NULL,
        datos_json TEXT NOT NULL,
        fecha_registro TEXT NOT NULL,
        intentos INTEGER NOT NULL DEFAULT 0,
        ultimo_error TEXT
      )
    ''');

    await db.execute('''
      CREATE TABLE configuracion (
        clave TEXT PRIMARY KEY,
        valor TEXT
      )
    ''');

    // Copia de consulta del inventario del servidor.
    await _crearTablaInventarioCache(db);

    await db.execute('''
      CREATE UNIQUE INDEX idx_socios_cedula
      ON socios(cedula)
    ''');

    await db.execute('''
      CREATE INDEX idx_cobros_socio
      ON cobros(socio_id)
    ''');

    await db.execute('''
      CREATE INDEX idx_sync_pendiente
      ON sincronizacion_pendiente(entidad, registro_local_id)
    ''');
  }

  // ==========================================
  // COPIA LOCAL DEL INVENTARIO WEB
  // ==========================================

  Future<void> _crearTablaInventarioCache(Database db) async {
    await db.execute('''
      CREATE TABLE IF NOT EXISTS inventario_cache (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        servidor_id INTEGER NOT NULL UNIQUE,
        codigo TEXT,
        nombre TEXT NOT NULL,
        tipo TEXT,
        categoria TEXT,
        proveedor TEXT,
        precio_compra REAL NOT NULL DEFAULT 0,
        precio_venta REAL NOT NULL DEFAULT 0,
        stock REAL NOT NULL DEFAULT 0,
        stock_minimo REAL NOT NULL DEFAULT 0,
        unidad_medida TEXT,
        activo INTEGER NOT NULL DEFAULT 1,
        fecha_sincronizacion TEXT NOT NULL
      )
    ''');

    await db.execute('''
      CREATE INDEX IF NOT EXISTS idx_inventario_cache_nombre
      ON inventario_cache(nombre)
    ''');
  }

  // ==========================================
  // ACTUALIZAR BASE DE DATOS
  // ==========================================

  Future<void> _upgradeDB(Database db, int oldVersion, int newVersion) async {
    if (oldVersion < 2) {
      await _asegurarColumnasCobros(db);
    }

    if (oldVersion < 3) {
      await _crearTablaInventarioCache(db);
    }
  }

  // ==========================================
  // ASEGURAR COLUMNAS DE COBROS
  // ==========================================

  Future<void> _asegurarColumnasCobros(Database db) async {
    final resultado = await db.rawQuery('PRAGMA table_info(cobros)');

    final columnas = resultado
        .map((columna) => columna['name'].toString())
        .toSet();

    if (!columnas.contains('concepto')) {
      await db.execute(
        "ALTER TABLE cobros ADD COLUMN concepto TEXT NOT NULL DEFAULT ''",
      );
    }

    if (!columnas.contains('fecha_vencimiento')) {
      await db.execute('ALTER TABLE cobros ADD COLUMN fecha_vencimiento TEXT');
    }

    if (!columnas.contains('metodo_pago')) {
      await db.execute(
        "ALTER TABLE cobros ADD COLUMN metodo_pago TEXT NOT NULL DEFAULT 'EFECTIVO'",
      );
    }

    if (!columnas.contains('estado')) {
      await db.execute(
        "ALTER TABLE cobros ADD COLUMN estado TEXT NOT NULL DEFAULT 'PAGADO'",
      );
    }
  }

  // ==========================================
  // CERRAR BASE DE DATOS
  // ==========================================

  Future<void> close() async {
    final db = await instance.database;

    await db.close();

    _database = null;
  }
}
