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


if __name__ == "__main__":
    unittest.main()
