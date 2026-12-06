import sqlite3
import unittest

from space.app.schema_adapter import inspect_business_schema, resolve_column, build_database_playbook, resolve_master_entity
from space.app.original_cash import cash_register_reconciliation


class BusinessSchemaDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row

    def tearDown(self):
        self.db.close()

    def test_discovers_original_legacy_tables_and_fields(self):
        self.db.executescript("""
            CREATE TABLE legacy__POS(IdVenta TEXT, Fecha TEXT, TotalEfectivo TEXT, TotalTransferencia TEXT);
            CREATE TABLE legacy__POS_Devolucion(IdVenta TEXT, Fecha TEXT, TotalEfectivo TEXT, TotalTransferencia TEXT);
            CREATE TABLE legacy__POS_Detalle(IdVenta TEXT, Codigo TEXT, Cantidad TEXT);
        """)
        schema = inspect_business_schema(self.db)
        self.assertEqual(schema["entities"]["pos_sales"]["table"], "legacy__POS")
        self.assertEqual(resolve_column(schema["entities"]["pos_sales"], "cash"), "TotalEfectivo")
        self.assertTrue(schema["capabilities"]["point_of_sale"])

    def test_discovers_equivalent_physical_names_without_fixed_record_values(self):
        self.db.executescript("""
            CREATE TABLE PointOfSale(SaleId TEXT, Date TEXT, CashTotal TEXT, TransferTotal TEXT);
            CREATE TABLE PointOfSaleReturns(SaleId TEXT, Date TEXT, CashTotal TEXT, TransferTotal TEXT);
            CREATE TABLE PointOfSaleLines(SaleId TEXT, ProductCode TEXT, Quantity TEXT, UnitPrice TEXT);
            CREATE TABLE Recipes(ProductCode TEXT, ProductName TEXT);
            INSERT INTO PointOfSale VALUES('A-900','2026-12-01','120,50','30');
            INSERT INTO PointOfSaleReturns VALUES('R-7','2026-12-01','10','5');
            INSERT INTO PointOfSaleLines VALUES('A-900','P-22','2','15.25');
            INSERT INTO Recipes VALUES('P-22','Artículo de prueba');
        """)
        result = cash_register_reconciliation(self.db, "2026-12-01", "2026-12-01")
        self.assertEqual(result["counts"]["sales"], 1)
        self.assertEqual(result["counts"]["returns"], 1)
        self.assertEqual(result["sales"]["gross"], 150.5)
        self.assertEqual(result["net"]["total"], 135.5)
        self.assertEqual(result["counts"]["detail_lines"], 1)
        self.assertEqual(result["source"]["sales_table"], "PointOfSale")
        self.assertEqual(result["counts"]["transfer_vouchers"], 1)
        self.assertEqual(result["voucher_rows"][0]["name"], "Artículo de prueba")
        self.assertEqual(result["voucher_rows"][0]["amount"], 30.5)
        self.assertEqual(result["product_totals"][0]["quantity"], 2.0)

    def test_playbook_reports_capabilities_from_each_database_without_seed_data(self):
        self.db.executescript("""
            CREATE TABLE legacy__Departamentos(IdDpto TEXT, Departamento TEXT);
            CREATE TABLE legacy__Productos(Codigo TEXT, Nombre TEXT, UM TEXT, PCosto TEXT, StockMin TEXT, Activo TEXT, IdFamilia TEXT);
            CREATE TABLE legacy__UM(IdUM TEXT, UM TEXT);
            CREATE TABLE legacy__Familias(IdFamilia TEXT, Familia TEXT);
            CREATE TABLE legacy__Recepciones(IdRecepcion TEXT, Fecha TEXT, Inventariada TEXT, Departamento TEXT);
            CREATE TABLE legacy__Recepciones_Detalle(IdRecepcion TEXT, Codigo TEXT, Cantidad TEXT);
            CREATE TABLE legacy__Transferencias(IdTransferencia TEXT, Origen TEXT, Departamento TEXT, Fecha TEXT, Inventariada TEXT);
            CREATE TABLE legacy__Transferencias_Detalle(IdTransferencia TEXT, Codigo TEXT, Cantidad TEXT);
        """)
        guide = build_database_playbook(self.db)
        self.assertTrue(guide["procedures"]["inventory_balance"]["ready"])
        self.assertTrue(guide["procedures"]["transfers"]["ready"])
        self.assertEqual(guide["database"]["table_count"], 8)
        self.assertIn("recipe_waste", guide["database"]["unresolved_entities"])
        self.assertTrue(any(x["header"] == "transfers" and x["available"]
                            for x in guide["procedures"]["inventory_balance"]["movement_sources"]))

    def test_missing_optional_tables_are_reported_not_fabricated(self):
        self.db.execute("CREATE TABLE legacy__POS(IdVenta TEXT, Fecha TEXT, TotalEfectivo TEXT)")
        result = cash_register_reconciliation(self.db)
        self.assertEqual(result["counts"]["sales"], 0)
        self.assertIsNone(result["source"]["returns_table"])
        self.assertTrue(result["schema_warnings"])

    def test_master_catalogs_resolve_compound_english_column_names(self):
        from space.app.schema_adapter import resolve_master_entity
        self.db.executescript("""
            CREATE TABLE legacy__Department(DepartmentID TEXT, DepartmentName TEXT);
            CREATE TABLE legacy__Family(FamilyID TEXT, FamilyName TEXT);
            INSERT INTO legacy__Department VALUES('11','Cocina');
            INSERT INTO legacy__Family VALUES('4','Bebidas');
        """)
        department = resolve_master_entity(self.db, "departamentos")
        family = resolve_master_entity(self.db, "familias")
        self.assertEqual(department[0], "legacy__Department")
        self.assertEqual(department[1:], ("DepartmentID", "DepartmentName"))
        self.assertEqual(family[0], "legacy__Family")
        self.assertEqual(family[1:], ("FamilyID", "FamilyName"))

    def test_classifier_replacement_updates_only_three_catalogs_atomically(self):
        from space.app.original_operations import replace_classifier_catalogs
        target = sqlite3.connect(":memory:")
        source = sqlite3.connect(":memory:")
        try:
            for connection in (target, source):
                connection.executescript("""
                    CREATE TABLE legacy__UM(IdUM TEXT, UM TEXT);
                    CREATE TABLE legacy__Familias(IdFamilia TEXT, Familia TEXT);
                    CREATE TABLE legacy__Productos(Codigo TEXT, Nombre TEXT, UM TEXT, PCosto TEXT,
                        StockMin TEXT, Activo TEXT, IdFamilia TEXT);
                """)
            target.executescript("""
                INSERT INTO legacy__UM VALUES('1','Unidad antigua');
                INSERT INTO legacy__Familias VALUES('1','Familia antigua');
                INSERT INTO legacy__Productos VALUES('1','Producto antiguo','1','2','0','True','1');
            """)
            source.executescript("""
                INSERT INTO legacy__UM VALUES('3','Kilogramo');
                INSERT INTO legacy__Familias VALUES('8','Bebidas');
                INSERT INTO legacy__Productos VALUES('42','Agua','3','12','2','True','8');
            """)
            result = replace_classifier_catalogs(target, source)
            self.assertEqual(result["imported"], {"UM": 1, "Familias": 1, "Productos": 1})
            self.assertEqual(target.execute("SELECT Codigo,Nombre,UM,IdFamilia FROM legacy__Productos").fetchone(),
                             ("42", "Agua", "3", "8"))
            self.assertEqual(target.execute("SELECT Familia FROM legacy__Familias").fetchone()[0], "Bebidas")
        finally:
            target.close()
            source.close()

    def test_classifier_replacement_rejects_broken_family_references_without_deleting_catalogs(self):
        from space.app.original_operations import replace_classifier_catalogs
        target = sqlite3.connect(":memory:")
        source = sqlite3.connect(":memory:")
        try:
            for connection in (target, source):
                connection.executescript("""
                    CREATE TABLE legacy__UM(IdUM TEXT, UM TEXT);
                    CREATE TABLE legacy__Familias(IdFamilia TEXT, Familia TEXT);
                    CREATE TABLE legacy__Productos(Codigo TEXT, Nombre TEXT, UM TEXT, PCosto TEXT,
                        StockMin TEXT, Activo TEXT, IdFamilia TEXT);
                """)
            target.executescript("""
                INSERT INTO legacy__UM VALUES('1','Unidad');
                INSERT INTO legacy__Familias VALUES('1','Existente');
                INSERT INTO legacy__Productos VALUES('1','Conservar','1','2','0','True','1');
            """)
            source.executescript("""
                INSERT INTO legacy__UM VALUES('3','Kilogramo');
                INSERT INTO legacy__Familias VALUES('8','Bebidas');
                INSERT INTO legacy__Productos VALUES('42','Agua','3','12','2','True','99');
            """)
            with self.assertRaisesRegex(ValueError, "familia inexistente"):
                replace_classifier_catalogs(target, source)
            self.assertEqual(target.execute("SELECT Nombre FROM legacy__Productos").fetchone()[0], "Conservar")
        finally:
            target.close()
            source.close()

    def test_original_sales_support_extractions_consignments_and_draft_lifecycle(self):
        from space.app.original_operations import create_sale, update_sale, delete_sale
        self.db.executescript("""
            CREATE TABLE legacy__Departamentos(IdDpto TEXT, Departamento TEXT);
            CREATE TABLE legacy__CartasTecnicas(
                IdCartaTecnica TEXT, Codigo TEXT, Nombre TEXT, PVenta TEXT,
                SalarioUnidad TEXT, SalarioPorciento TEXT, Activa TEXT
            );
            CREATE TABLE legacy__Ventas(
                IdVenta TEXT, Departamento TEXT, Fecha TEXT, Inventariada TEXT,
                Observaciones TEXT, TotalEfectivo TEXT, TotalTransferencia TEXT,
                Consignacion TEXT, Pagado TEXT, Cliente TEXT, Entregado TEXT, Cajero TEXT
            );
            CREATE TABLE legacy__Ventas_Detalle(
                IdVenta TEXT, IdCartaTecnica TEXT, PVenta TEXT, Cantidad TEXT, Salario TEXT
            );
            CREATE TABLE legacy__Ventas_Extracciones(
                IdVenta TEXT, Fecha TEXT, Tipo TEXT, Cantidad TEXT, Observaciones TEXT
            );
            INSERT INTO legacy__Departamentos VALUES('1','Cocina');
            INSERT INTO legacy__CartasTecnicas VALUES('7','R-7','Plato',20,'2','5','True');
        """)
        sale_id = create_sale(
            self.db, department_id=1, doc_date="2026-12-06", notes="",
            total_cash=15, total_transfer=5, consignment=False,
            client="", delivered_to="", cashier="cajero",
            items=[{"recipe_id":7,"quantity":2,"unit_price":20}],
            extractions=[{"type":"Caja","amount":3,"notes":"Compra menor"}],
        )
        detail = self.db.execute(
            "SELECT PVenta,Cantidad,Salario FROM legacy__Ventas_Detalle WHERE IdVenta=?",
            (str(sale_id),)
        ).fetchone()
        extraction = self.db.execute(
            "SELECT Tipo,Cantidad,Observaciones FROM legacy__Ventas_Extracciones WHERE IdVenta=?",
            (str(sale_id),)
        ).fetchone()
        self.assertEqual(float(detail["Salario"]), 4.0)
        self.assertEqual(extraction["Tipo"], "Caja")
        self.assertEqual(float(extraction["Cantidad"]), 3.0)
        update_sale(
            self.db, sale_id, department_id=1, doc_date="2026-12-07", notes="Modificada",
            total_cash=10, total_transfer=10, consignment=True,
            client="Cliente", delivered_to="Receptor", cashier="cajero",
            items=[{"recipe_id":7,"quantity":1,"unit_price":25}],
            extractions=[{"type":"Ajuste","amount":2,"notes":""}],
        )
        header = self.db.execute("SELECT * FROM legacy__Ventas WHERE IdVenta=?",(str(sale_id),)).fetchone()
        self.assertEqual(header["Cliente"], "Cliente")
        self.assertEqual(header["Fecha"], "2026-12-07")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM legacy__Ventas_Detalle WHERE IdVenta=?",(str(sale_id),)).fetchone()[0],1)
        delete_sale(self.db, sale_id)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM legacy__Ventas WHERE IdVenta=?",(str(sale_id),)).fetchone()[0],0)


if __name__ == "__main__":
    unittest.main()
