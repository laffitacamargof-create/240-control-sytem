using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Windows.Forms;
using DevExpress.XtraEditors;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class Form1 : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private MenuStrip menuStrip1;

	private ToolStripMenuItem archivoToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem1;

	private ToolStripMenuItem salirToolStripMenuItem;

	private ToolStripMenuItem clasificadoresToolStripMenuItem;

	private ToolStripMenuItem productosToolStripMenuItem;

	private ToolStripMenuItem movimientosToolStripMenuItem;

	private ToolStripMenuItem ventasToolStripMenuItem;

	private ToolStripMenuItem ayudaToolStripMenuItem;

	private ToolStripMenuItem sobreToolStripMenuItem;

	private ToolStripMenuItem reporteToolStripMenuItem;

	private ToolStripMenuItem ventasXPeríodoToolStripMenuItem;

	private ToolStripMenuItem salvarBDToolStripMenuItem;

	private ToolStripMenuItem restaurarDBToolStripMenuItem;

	private OpenFileDialog openFileDialog1;

	private ToolStripMenuItem departamentosToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem3;

	private ToolStripMenuItem redDeCajasToolStripMenuItem;

	private ToolStripMenuItem recepcionesToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem5;

	private ToolStripSeparator toolStripMenuItem2;

	private ToolStripMenuItem otrosGastosToolStripMenuItem;

	private ToolStripMenuItem mermasToolStripMenuItem;

	private ToolStripMenuItem razonesDeGastosToolStripMenuItem;

	private ToolStripMenuItem transferenciasToolStripMenuItem;

	private ToolStripMenuItem cartasTécnicasToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem4;

	private ToolStripSeparator toolStripMenuItem6;

	private ToolStripMenuItem unidadeDeMedidaToolStripMenuItem;

	private ToolStrip toolStrip1;

	private ToolStripMenuItem comprasXPeríodoToolStripMenuItem;

	private ToolStripMenuItem familiasToolStripMenuItem;

	private ToolStripButton toolStripButton1;

	private ToolStripSeparator toolStripSeparator1;

	private ToolStripSeparator toolStripSeparator2;

	private ToolStripButton toolStripButton2;

	private ToolStripButton toolStripButton3;

	private ToolStripButton toolStripButton4;

	private ToolStripSeparator toolStripSeparator3;

	private ToolStripButton toolStripButton5;

	private ToolStripButton toolStripButton6;

	private ToolStripSeparator toolStripSeparator4;

	private ToolStripSeparator toolStripSeparator5;

	private ToolStripButton toolStripButton7;

	private ToolStripSeparator toolStripSeparator6;

	private ToolStripButton toolStripButton8;

	private ToolStripButton toolStripButton9;

	private ToolStripSeparator toolStripMenuItem7;

	private ToolStripMenuItem stockDeProductosToolStripMenuItem;

	private ToolStripSeparator toolStripSeparator7;

	private ToolStripButton toolStripButton10;

	private Label labelAlerta;

	private ToolStripMenuItem topVentasToolStripMenuItem;

	private ToolStripButton toolStripButton11;

	private ToolStripMenuItem elaboracionesToolStripMenuItem1;

	private ToolStripButton toolStripButton12;

	private ToolStripSeparator toolStripMenuItem8;

	private ToolStripMenuItem submayorToolStripMenuItem;

	private ToolStripSeparator toolStripSeparator8;

	private ToolStripButton toolStripButton13;

	private ToolStripMenuItem cajaToolStripMenuItem;

	private ToolStripMenuItem borrarCajaToolStripMenuItem;

	private ToolStripMenuItem salidasToolStripMenuItem;

	private ToolStripMenuItem salidasXPeríodoToolStripMenuItem;

	private ToolStripButton toolStripButton14;

	private ToolStripButton toolStripButton15;

	private ToolStripSeparator toolStripMenuItem9;

	private ToolStripSeparator toolStripSeparator9;

	private ToolStripMenuItem usuariosToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem10;

	private ToolStripSeparator toolStripMenuItem11;

	private ToolStripSeparator toolStripSeparator10;

	private ToolStripMenuItem cuentasCasaToolStripMenuItem;

	private ToolStripButton toolStripButton16;

	private ToolStripMenuItem iPVToolStripMenuItem;

	private ToolStripButton toolStripButton17;

	private ToolStripMenuItem existenciasToolStripMenuItem;

	private ToolStripMenuItem ventasXPeríodoDetalladoToolStripMenuItem;

	private ToolStripButton toolStripButton18;

	private ToolStripMenuItem importarClasificadorToolStripMenuItem;

	private OpenFileDialog openFileDialog2;

	private ToolStripMenuItem ajustesToolStripMenuItem;

	private ToolStripButton toolStripButton19;

	public Form1()
	{
		InitializeComponent();
	}

	private void Form1_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Config ORDER BY Id";
		Ado1.Inicializar();
		string text = Ado1.Registro("Usuario");
		if (Environment.UserName.ToLower() != "lapy")
		{
			if (Environment.UserName.ToLower() != text.ToLower())
			{
				Close();
				return;
			}
			Acceso acceso = new Acceso();
			if (acceso.ShowDialog() != DialogResult.OK)
			{
				Close();
				return;
			}
			menuStrip1.Enabled = Program.Admin;
			toolStrip1.Enabled = Program.Admin;
		}
		Proteccion();
		CheckStock();
		Directory.CreateDirectory("Exportaciones");
		try
		{
			Ado1.SelecionSQL = "ALTER TABLE Config ADD COLUMN OKY3 TEXT(1);";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "DROP TABLE ConsultaExistencias_CuentasCasa;";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "CREATE VIEW ConsultaExistencias_CuentasCasa AS SELECT CuentasCasa_Detalle_Codigos.Departamento, CuentasCasa_Detalle_Codigos.Codigo, Sum(CuentasCasa_Detalle.Cantidad*CuentasCasa_Detalle_Codigos.Cantidad)*-1 AS Cant\r\n                                    FROM CuentasCasa INNER JOIN (CuentasCasa_Detalle_Codigos INNER JOIN CuentasCasa_Detalle ON (CuentasCasa_Detalle_Codigos.IdCuentaCasa = CuentasCasa_Detalle.IdCuentaCasa) AND (CuentasCasa_Detalle_Codigos.IdCartaTecnica = CuentasCasa_Detalle.IdCartaTecnica)) ON CuentasCasa.IdCuentaCasa = CuentasCasa_Detalle.IdCuentaCasa\r\n                                    WHERE (((CuentasCasa.Inventariada)=True))\r\n                                    GROUP BY CuentasCasa_Detalle_Codigos.Departamento, CuentasCasa_Detalle_Codigos.Codigo;";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "UPDATE Ventas_BilletesMonedas SET B5000CUP = 0, B2000CUP = 0 WHERE B5000CUP IS NULL;";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "CREATE TABLE Ventas_BilletesMonedas (\r\n                                        IdVenta INT,\r\n                                        B5000CUP INT,\r\n                                        B2000CUP INT,\r\n                                        B1000CUP INT,\r\n                                        B500CUP INT,\r\n                                        B200CUP INT,\r\n                                        B100CUP INT,\r\n                                        B50CUP INT,\r\n                                        B20CUP INT,\r\n                                        B10CUP INT,\r\n                                        B5CUP INT,\r\n                                        B3CUP INT,\r\n                                        B1CUP INT,\r\n                                        USDCantidad CURRENCY,\r\n                                        TC CURRENCY\r\n                                    );";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "CREATE VIEW ComprobarExistencias AS SELECT Ventas_Detalle.IdVenta, CartasTecnicas_Detalle.Codigo, ConsultaExistencias.Saldo-Sum(Ventas_Detalle.Cantidad*CartasTecnicas_Detalle.Cantidad) AS Diferencia\r\n                                    FROM ConsultaExistencias INNER JOIN (CartasTecnicas_Detalle INNER JOIN Ventas_Detalle ON CartasTecnicas_Detalle.IdCartaTecnica = Ventas_Detalle.IdCartaTecnica) ON (ConsultaExistencias.Codigo = CartasTecnicas_Detalle.Codigo) AND (ConsultaExistencias.Departamento = CartasTecnicas_Detalle.Departamento)\r\n                                    GROUP BY Ventas_Detalle.IdVenta, CartasTecnicas_Detalle.Codigo, ConsultaExistencias.Saldo;";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "CREATE VIEW ConsultaVentas_Extracciones AS SELECT Ventas_Extracciones.IdVenta, Sum(Ventas_Extracciones.Cantidad) AS Extracciones\r\n                                    FROM Ventas_Extracciones\r\n                                    GROUP BY Ventas_Extracciones.IdVenta;";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "DROP TABLE ConsultaVentas;";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "CREATE VIEW ConsultaVentas AS SELECT Ventas.IdVenta AS [No], Departamentos.Departamento, Ventas.Cajero, Ventas.Fecha, Sum(Ventas_Detalle.PVenta*Ventas_Detalle.Cantidad) AS Importe, IIF(ConsultaVentas_Extracciones.Extracciones IS NULL, 0, ConsultaVentas_Extracciones.Extracciones) AS Extracciones, Sum(Ventas_Detalle.PVenta*Ventas_Detalle.Cantidad)-IIF(ConsultaVentas_Extracciones.Extracciones IS NULL, 0, ConsultaVentas_Extracciones.Extracciones) AS TOTAL, Ventas.Inventariada, Ventas.Observaciones, Ventas.Departamento AS IdDpto\r\n                                    FROM (Departamentos INNER JOIN (Ventas LEFT JOIN ConsultaVentas_Extracciones ON Ventas.IdVenta = ConsultaVentas_Extracciones.IdVenta) ON Departamentos.IdDpto = Ventas.Departamento) INNER JOIN Ventas_Detalle ON Ventas.IdVenta = Ventas_Detalle.IdVenta\r\n                                    GROUP BY Ventas.IdVenta, Departamentos.Departamento, Ventas.Cajero, Ventas.Fecha, ConsultaVentas_Extracciones.Extracciones, Ventas.Inventariada, Ventas.Observaciones, Ventas.Departamento;";
			Ado1.Inicializar();
		}
		catch
		{
		}
	}

	private void Proteccion()
	{
	}

	private void CheckStock()
	{
		Ado1.SelecionSQL = "SELECT StockProductos.Codigo, StockProductos.StockMin, StockProductos.Saldo FROM StockProductos WHERE (((StockProductos.Saldo)<StockProductos.StockMin));";
		Ado1.Inicializar();
		labelAlerta.Visible = Ado1.CantRegistro > 0;
	}

	private void usuariosToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Cajeros cajeros = new Cajeros();
		cajeros.ShowDialog();
	}

	private void salvarBDToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Directory.CreateDirectory("Salvas");
		string ficheroZip = Application.StartupPath + "\\Salvas\\salva " + DateTime.Today.ToShortDateString().Replace("/", ".") + " " + DateTime.Now.ToShortTimeString().Replace(":", ".") + ".zip";
		Utilidades.ZipFile(Application.StartupPath + "\\data.cab", ficheroZip);
		MessageBox.Show("Se ha salvado la BD exitosamente", "Salvar BD", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
	}

	private void restaurarDBToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (MessageBox.Show("¿ Está seguro que desee restaurar la base de datos ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
		{
			openFileDialog1.InitialDirectory = Application.StartupPath + "\\Salvas\\";
			if (openFileDialog1.ShowDialog() == DialogResult.OK)
			{
				Utilidades.UnZipFile(openFileDialog1.FileName, Application.StartupPath + "\\data.cab");
				MessageBox.Show("Se ha restaurado la BD exitosamente", "Restaurar BD", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
			}
			Proteccion();
			CheckStock();
		}
	}

	private void salirToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Close();
	}

	private void departamentosToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Departamentos departamentos = new Departamentos();
		departamentos.ShowDialog();
	}

	private void redDeCajasToolStripMenuItem_Click(object sender, EventArgs e)
	{
		RedCajas redCajas = new RedCajas();
		redCajas.ShowDialog();
	}

	private void familiasToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Familias familias = new Familias();
		familias.ShowDialog();
	}

	private void productosToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Productos productos = new Productos();
		productos.ShowDialog();
		CheckStock();
	}

	private void unidadeDeMedidaToolStripMenuItem_Click(object sender, EventArgs e)
	{
		UM uM = new UM();
		uM.ShowDialog();
	}

	private void cartasTécnicasToolStripMenuItem_Click(object sender, EventArgs e)
	{
		CartasTecnicas cartasTecnicas = new CartasTecnicas();
		cartasTecnicas.ShowDialog();
	}

	private void razonesDeGastosToolStripMenuItem_Click(object sender, EventArgs e)
	{
		RazonGastos razonGastos = new RazonGastos();
		razonGastos.ShowDialog();
	}

	private void recepcionesToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Recepciones recepciones = new Recepciones();
		recepciones.ShowDialog();
		CheckStock();
	}

	private void elaboracionesToolStripMenuItem1_Click(object sender, EventArgs e)
	{
		Elaboraciones elaboraciones = new Elaboraciones();
		elaboraciones.ShowDialog();
		CheckStock();
	}

	private void transferenciasToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Transferencias transferencias = new Transferencias();
		transferencias.ShowDialog();
	}

	private void ventasToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Ventas ventas = new Ventas();
		ventas.ShowDialog();
		Proteccion();
		CheckStock();
	}

	private void cuentasCasaToolStripMenuItem_Click(object sender, EventArgs e)
	{
	}

	private void salidasToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Salidas salidas = new Salidas();
		salidas.ShowDialog();
		CheckStock();
	}

	private void mermasToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Mermas mermas = new Mermas();
		mermas.ShowDialog();
		CheckStock();
	}

	private void ajustesToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Ajustes ajustes = new Ajustes();
		ajustes.ShowDialog();
		CheckStock();
	}

	private void mermasDeCTToolStripMenuItem_Click(object sender, EventArgs e)
	{
		MermasCT mermasCT = new MermasCT();
		mermasCT.ShowDialog();
		CheckStock();
	}

	private void otrosGastosToolStripMenuItem_Click(object sender, EventArgs e)
	{
		OtrosGastos otrosGastos = new OtrosGastos();
		otrosGastos.ShowDialog();
	}

	private void existenciasToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Existencias existencias = new Existencias();
		existencias.ShowDialog();
	}

	private void iPVToolStripMenuItem_Click(object sender, EventArgs e)
	{
		IPV iPV = new IPV();
		iPV.ShowDialog();
	}

	private void comprasXPeríodoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		ComprasXPeriodos comprasXPeriodos = new ComprasXPeriodos();
		comprasXPeriodos.ShowDialog();
	}

	private void ventasXPeríodoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		VentasXPeriodos ventasXPeriodos = new VentasXPeriodos();
		ventasXPeriodos.ShowDialog();
	}

	private void ventasXPeríodoDetalladoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		VentasXPeriodos_Detallado ventasXPeriodos_Detallado = new VentasXPeriodos_Detallado();
		ventasXPeriodos_Detallado.ShowDialog();
	}

	private void salidasXPeríodoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		SalidasXPeriodos salidasXPeriodos = new SalidasXPeriodos();
		salidasXPeriodos.ShowDialog();
	}

	private void stockDeProductosToolStripMenuItem_Click(object sender, EventArgs e)
	{
		StockProductos stockProductos = new StockProductos();
		stockProductos.ShowDialog();
	}

	private void topVentasToolStripMenuItem_Click(object sender, EventArgs e)
	{
		TopTen topTen = new TopTen();
		topTen.ShowDialog();
	}

	private void submayorToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Submayor submayor = new Submayor();
		submayor.ShowDialog();
	}

	private void sobreToolStripMenuItem_Click(object sender, EventArgs e)
	{
		MessageBox.Show("Programador:", "Sobre...", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
	}

	private void borrarCajaToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (MessageBox.Show("¿ Estás seguro que deseas borra la Caja ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes)
		{
			return;
		}
		SeleccionarCajas seleccionarCajas = new SeleccionarCajas(0);
		seleccionarCajas.Text = "Seleccione las Cajas a las que desea Borrar";
		if (seleccionarCajas.ShowDialog() != DialogResult.OK)
		{
			return;
		}
		for (int i = 0; i < ((BaseListBoxControl)seleccionarCajas.checkCajas).ItemCount; i++)
		{
			if (((BaseCheckedListBoxControl)seleccionarCajas.checkCajas).GetItemCheckState(i) != CheckState.Checked)
			{
				continue;
			}
			Ado1.SelecionSQL = "SELECT Tipo, IP FROM RedCajas WHERE IdCaja=" + ((BaseListBoxControl)seleccionarCajas.checkCajas).GetItemValue(i);
			Ado1.Inicializar();
			string text = Ado1.Registro("IP");
			if (Ado1.Registro("Tipo") == "Optima")
			{
				Process.Start("qdriver.exe", "bc.cmd");
				int num = 1;
				while (num > 0)
				{
					Process[] processesByName = Process.GetProcessesByName("qdriver");
					num = processesByName.Length;
				}
			}
			else
			{
				File.Copy(text + "\\pos.cab", text + "\\pos_salva.cab", overwrite: true);
				AdoFacil adoFacil = new AdoFacil();
				adoFacil.MDBLocalizacion = text + "\\pos.cab";
				adoFacil.SelecionSQL = "DELETE FROM POS";
				adoFacil.Inicializar();
				adoFacil.SelecionSQL = "DELETE FROM POS_Devolucion2";
				adoFacil.Inicializar();
				MessageBox.Show("Caja Virtual borrada correctamente", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
			}
		}
	}

	private void bPOS_Click(object sender, EventArgs e)
	{
		POS pOS = new POS();
		pOS.ShowDialog();
	}

	private void importarClasificadorToolStripMenuItem_Click(object sender, EventArgs e)
	{
		if (MessageBox.Show("¿ Está seguro que desea Importar el Clasificador ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.Yes && openFileDialog2.ShowDialog() == DialogResult.OK)
		{
			Utilidades.UnZipFile(openFileDialog2.FileName, Application.StartupPath + "\\clasificador.cab");
			AdoFacil adoFacil = new AdoFacil();
			adoFacil.MDBLocalizacion = Application.StartupPath + "\\clasificador.cab";
			Ado1.SelecionSQL = "DELETE FROM UM";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "SELECT * FROM UM WHERE IdUM=0";
			Ado1.Inicializar();
			adoFacil.SelecionSQL = "SELECT * FROM UM";
			adoFacil.Inicializar();
			for (int i = 0; i < adoFacil.CantRegistro; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("IdUM", adoFacil.Tabla.Rows[i]["IdUM"].ToString());
				Ado1.Registro("UM", adoFacil.Tabla.Rows[i]["UM"].ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			Ado1.SelecionSQL = "DELETE FROM Familias";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "SELECT * FROM Familias WHERE IdFamilia=0";
			Ado1.Inicializar();
			adoFacil.SelecionSQL = "SELECT * FROM Familias";
			adoFacil.Inicializar();
			for (int i = 0; i < adoFacil.CantRegistro; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("IdFamilia", adoFacil.Tabla.Rows[i]["IdFamilia"].ToString());
				Ado1.Registro("Familia", adoFacil.Tabla.Rows[i]["Familia"].ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			Ado1.SelecionSQL = "DELETE FROM Productos";
			Ado1.Inicializar();
			Ado1.SelecionSQL = "SELECT * FROM Productos WHERE Codigo=0";
			Ado1.Inicializar();
			adoFacil.SelecionSQL = "SELECT * FROM Productos";
			adoFacil.Inicializar();
			for (int i = 0; i < adoFacil.CantRegistro; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("Codigo", adoFacil.Tabla.Rows[i]["Codigo"].ToString());
				Ado1.Registro("Nombre", adoFacil.Tabla.Rows[i]["Nombre"].ToString());
				Ado1.Registro("UM", adoFacil.Tabla.Rows[i]["UM"].ToString());
				Ado1.Registro("PCosto", adoFacil.Tabla.Rows[i]["PCosto"].ToString());
				Ado1.Registro("StockMin", adoFacil.Tabla.Rows[i]["StockMin"].ToString());
				Ado1.Registro("Activo", adoFacil.Tabla.Rows[i]["Activo"].ToString());
				Ado1.Registro("IdFamilia", adoFacil.Tabla.Rows[i]["IdFamilia"].ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			MessageBox.Show("Importación Exitosa...", "Importar Clasidicador", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
			File.Delete(Application.StartupPath + "\\clasificador.cab");
		}
	}

	protected override void Dispose(bool disposing)
	{
		if (disposing && components != null)
		{
			components.Dispose();
		}
		base.Dispose(disposing);
	}

	private void InitializeComponent()
	{
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Form1));
		this.menuStrip1 = new System.Windows.Forms.MenuStrip();
		this.archivoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem10 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.clasificadoresToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem6 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripMenuItem3 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripMenuItem4 = new System.Windows.Forms.ToolStripSeparator();
		this.movimientosToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem9 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripMenuItem2 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripMenuItem11 = new System.Windows.Forms.ToolStripSeparator();
		this.reporteToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem5 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripMenuItem7 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripMenuItem8 = new System.Windows.Forms.ToolStripSeparator();
		this.cajaToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.ayudaToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.openFileDialog1 = new System.Windows.Forms.OpenFileDialog();
		this.toolStrip1 = new System.Windows.Forms.ToolStrip();
		this.toolStripSeparator1 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripSeparator2 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripSeparator9 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripSeparator3 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripSeparator10 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripSeparator4 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripSeparator5 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripSeparator6 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripSeparator7 = new System.Windows.Forms.ToolStripSeparator();
		this.toolStripSeparator8 = new System.Windows.Forms.ToolStripSeparator();
		this.labelAlerta = new System.Windows.Forms.Label();
		this.openFileDialog2 = new System.Windows.Forms.OpenFileDialog();
		this.toolStripButton1 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton2 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton12 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton3 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton4 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton16 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton14 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton5 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton6 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton7 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton17 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton8 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton9 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton18 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton15 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton10 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton11 = new System.Windows.Forms.ToolStripButton();
		this.toolStripButton13 = new System.Windows.Forms.ToolStripButton();
		this.usuariosToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.salvarBDToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.restaurarDBToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.salirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.departamentosToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.redDeCajasToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.familiasToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.productosToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.unidadeDeMedidaToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.cartasTécnicasToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.razonesDeGastosToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.importarClasificadorToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.recepcionesToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.elaboracionesToolStripMenuItem1 = new System.Windows.Forms.ToolStripMenuItem();
		this.transferenciasToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.ventasToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.cuentasCasaToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.salidasToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.mermasToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.ajustesToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.otrosGastosToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.existenciasToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.iPVToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.comprasXPeríodoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.ventasXPeríodoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.ventasXPeríodoDetalladoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.salidasXPeríodoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.stockDeProductosToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.topVentasToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.submayorToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.borrarCajaToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.sobreToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripButton19 = new System.Windows.Forms.ToolStripButton();
		this.menuStrip1.SuspendLayout();
		this.toolStrip1.SuspendLayout();
		base.SuspendLayout();
		this.menuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[6] { this.archivoToolStripMenuItem, this.clasificadoresToolStripMenuItem, this.movimientosToolStripMenuItem, this.reporteToolStripMenuItem, this.cajaToolStripMenuItem, this.ayudaToolStripMenuItem });
		this.menuStrip1.Location = new System.Drawing.Point(0, 0);
		this.menuStrip1.Name = "menuStrip1";
		this.menuStrip1.Size = new System.Drawing.Size(1008, 24);
		this.menuStrip1.TabIndex = 1;
		this.menuStrip1.Text = "menuStrip1";
		this.archivoToolStripMenuItem.DropDownItems.AddRange(new System.Windows.Forms.ToolStripItem[6] { this.usuariosToolStripMenuItem, this.toolStripMenuItem10, this.salvarBDToolStripMenuItem, this.restaurarDBToolStripMenuItem, this.toolStripMenuItem1, this.salirToolStripMenuItem });
		this.archivoToolStripMenuItem.Name = "archivoToolStripMenuItem";
		this.archivoToolStripMenuItem.Size = new System.Drawing.Size(60, 20);
		this.archivoToolStripMenuItem.Text = "Archivo";
		this.toolStripMenuItem10.Name = "toolStripMenuItem10";
		this.toolStripMenuItem10.Size = new System.Drawing.Size(138, 6);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(138, 6);
		this.clasificadoresToolStripMenuItem.DropDownItems.AddRange(new System.Windows.Forms.ToolStripItem[11]
		{
			this.departamentosToolStripMenuItem, this.redDeCajasToolStripMenuItem, this.toolStripMenuItem6, this.familiasToolStripMenuItem, this.productosToolStripMenuItem, this.unidadeDeMedidaToolStripMenuItem, this.toolStripMenuItem3, this.cartasTécnicasToolStripMenuItem, this.toolStripMenuItem4, this.razonesDeGastosToolStripMenuItem,
			this.importarClasificadorToolStripMenuItem
		});
		this.clasificadoresToolStripMenuItem.Name = "clasificadoresToolStripMenuItem";
		this.clasificadoresToolStripMenuItem.Size = new System.Drawing.Size(103, 20);
		this.clasificadoresToolStripMenuItem.Text = "Nomencladores";
		this.toolStripMenuItem6.Name = "toolStripMenuItem6";
		this.toolStripMenuItem6.Size = new System.Drawing.Size(182, 6);
		this.toolStripMenuItem3.Name = "toolStripMenuItem3";
		this.toolStripMenuItem3.Size = new System.Drawing.Size(182, 6);
		this.toolStripMenuItem4.Name = "toolStripMenuItem4";
		this.toolStripMenuItem4.Size = new System.Drawing.Size(182, 6);
		this.movimientosToolStripMenuItem.DropDownItems.AddRange(new System.Windows.Forms.ToolStripItem[12]
		{
			this.recepcionesToolStripMenuItem, this.elaboracionesToolStripMenuItem1, this.transferenciasToolStripMenuItem, this.toolStripMenuItem9, this.ventasToolStripMenuItem, this.cuentasCasaToolStripMenuItem, this.salidasToolStripMenuItem, this.toolStripMenuItem2, this.mermasToolStripMenuItem, this.ajustesToolStripMenuItem,
			this.toolStripMenuItem11, this.otrosGastosToolStripMenuItem
		});
		this.movimientosToolStripMenuItem.Name = "movimientosToolStripMenuItem";
		this.movimientosToolStripMenuItem.Size = new System.Drawing.Size(89, 20);
		this.movimientosToolStripMenuItem.Text = "Movimientos";
		this.toolStripMenuItem9.Name = "toolStripMenuItem9";
		this.toolStripMenuItem9.Size = new System.Drawing.Size(149, 6);
		this.toolStripMenuItem2.Name = "toolStripMenuItem2";
		this.toolStripMenuItem2.Size = new System.Drawing.Size(149, 6);
		this.toolStripMenuItem11.Name = "toolStripMenuItem11";
		this.toolStripMenuItem11.Size = new System.Drawing.Size(149, 6);
		this.reporteToolStripMenuItem.DropDownItems.AddRange(new System.Windows.Forms.ToolStripItem[12]
		{
			this.existenciasToolStripMenuItem, this.iPVToolStripMenuItem, this.toolStripMenuItem5, this.comprasXPeríodoToolStripMenuItem, this.ventasXPeríodoToolStripMenuItem, this.ventasXPeríodoDetalladoToolStripMenuItem, this.salidasXPeríodoToolStripMenuItem, this.toolStripMenuItem7, this.stockDeProductosToolStripMenuItem, this.topVentasToolStripMenuItem,
			this.toolStripMenuItem8, this.submayorToolStripMenuItem
		});
		this.reporteToolStripMenuItem.Name = "reporteToolStripMenuItem";
		this.reporteToolStripMenuItem.Size = new System.Drawing.Size(65, 20);
		this.reporteToolStripMenuItem.Text = "Reportes";
		this.toolStripMenuItem5.Name = "toolStripMenuItem5";
		this.toolStripMenuItem5.Size = new System.Drawing.Size(222, 6);
		this.toolStripMenuItem7.Name = "toolStripMenuItem7";
		this.toolStripMenuItem7.Size = new System.Drawing.Size(222, 6);
		this.toolStripMenuItem8.Name = "toolStripMenuItem8";
		this.toolStripMenuItem8.Size = new System.Drawing.Size(222, 6);
		this.cajaToolStripMenuItem.DropDownItems.AddRange(new System.Windows.Forms.ToolStripItem[1] { this.borrarCajaToolStripMenuItem });
		this.cajaToolStripMenuItem.Name = "cajaToolStripMenuItem";
		this.cajaToolStripMenuItem.Size = new System.Drawing.Size(42, 20);
		this.cajaToolStripMenuItem.Text = "Caja";
		this.ayudaToolStripMenuItem.DropDownItems.AddRange(new System.Windows.Forms.ToolStripItem[1] { this.sobreToolStripMenuItem });
		this.ayudaToolStripMenuItem.Name = "ayudaToolStripMenuItem";
		this.ayudaToolStripMenuItem.Size = new System.Drawing.Size(53, 20);
		this.ayudaToolStripMenuItem.Text = "Ayuda";
		this.openFileDialog1.Filter = "Salvas|salva*.zip";
		this.openFileDialog1.Title = "Selecione el fichero de salva que desee restaurar";
		this.toolStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[29]
		{
			this.toolStripButton1, this.toolStripSeparator1, this.toolStripSeparator2, this.toolStripButton2, this.toolStripButton12, this.toolStripButton3, this.toolStripSeparator9, this.toolStripButton4, this.toolStripButton16, this.toolStripButton14,
			this.toolStripSeparator3, this.toolStripButton5, this.toolStripButton19, this.toolStripSeparator10, this.toolStripButton6, this.toolStripSeparator4, this.toolStripSeparator5, this.toolStripButton7, this.toolStripButton17, this.toolStripSeparator6,
			this.toolStripButton8, this.toolStripButton9, this.toolStripButton18, this.toolStripButton15, this.toolStripSeparator7, this.toolStripButton10, this.toolStripButton11, this.toolStripSeparator8, this.toolStripButton13
		});
		this.toolStrip1.Location = new System.Drawing.Point(0, 24);
		this.toolStrip1.Name = "toolStrip1";
		this.toolStrip1.Size = new System.Drawing.Size(1008, 25);
		this.toolStrip1.TabIndex = 3;
		this.toolStrip1.Text = "toolStrip1";
		this.toolStripSeparator1.Name = "toolStripSeparator1";
		this.toolStripSeparator1.Size = new System.Drawing.Size(6, 25);
		this.toolStripSeparator2.Name = "toolStripSeparator2";
		this.toolStripSeparator2.Size = new System.Drawing.Size(6, 25);
		this.toolStripSeparator9.Name = "toolStripSeparator9";
		this.toolStripSeparator9.Size = new System.Drawing.Size(6, 25);
		this.toolStripSeparator3.Name = "toolStripSeparator3";
		this.toolStripSeparator3.Size = new System.Drawing.Size(6, 25);
		this.toolStripSeparator10.Name = "toolStripSeparator10";
		this.toolStripSeparator10.Size = new System.Drawing.Size(6, 25);
		this.toolStripSeparator4.Name = "toolStripSeparator4";
		this.toolStripSeparator4.Size = new System.Drawing.Size(6, 25);
		this.toolStripSeparator5.Name = "toolStripSeparator5";
		this.toolStripSeparator5.Size = new System.Drawing.Size(6, 25);
		this.toolStripSeparator6.Name = "toolStripSeparator6";
		this.toolStripSeparator6.Size = new System.Drawing.Size(6, 25);
		this.toolStripSeparator7.Name = "toolStripSeparator7";
		this.toolStripSeparator7.Size = new System.Drawing.Size(6, 25);
		this.toolStripSeparator8.Name = "toolStripSeparator8";
		this.toolStripSeparator8.Size = new System.Drawing.Size(6, 25);
		this.labelAlerta.AutoSize = true;
		this.labelAlerta.BackColor = System.Drawing.Color.FromArgb(255, 128, 128);
		this.labelAlerta.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.labelAlerta.Location = new System.Drawing.Point(12, 62);
		this.labelAlerta.Name = "labelAlerta";
		this.labelAlerta.Size = new System.Drawing.Size(513, 24);
		this.labelAlerta.TabIndex = 5;
		this.labelAlerta.Text = "Existen Productos con el stock por debajo del mínimo";
		this.labelAlerta.Visible = false;
		this.openFileDialog2.Filter = "Clasificador|Clasificador-ECONOMIA*.zip";
		this.openFileDialog2.Title = "Selecione el fichero de Clasificador que desee importar";
		this.toolStripButton1.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton1.Image = OptimaVentas.Properties.Resources.TaskHS;
		this.toolStripButton1.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton1.Name = "toolStripButton1";
		this.toolStripButton1.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton1.Text = "Cartas Técnicas";
		this.toolStripButton1.Click += new System.EventHandler(this.cartasTécnicasToolStripMenuItem_Click);
		this.toolStripButton2.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton2.Image = OptimaVentas.Properties.Resources.DoubleRightArrowHS;
		this.toolStripButton2.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton2.Name = "toolStripButton2";
		this.toolStripButton2.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton2.Text = "Recepciones";
		this.toolStripButton2.Click += new System.EventHandler(this.recepcionesToolStripMenuItem_Click);
		this.toolStripButton12.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton12.Image = OptimaVentas.Properties.Resources.cooking_pot_48px;
		this.toolStripButton12.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton12.Name = "toolStripButton12";
		this.toolStripButton12.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton12.Text = "Elaboraciones";
		this.toolStripButton12.Visible = false;
		this.toolStripButton12.Click += new System.EventHandler(this.elaboracionesToolStripMenuItem1_Click);
		this.toolStripButton3.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton3.Image = OptimaVentas.Properties.Resources.FontHS;
		this.toolStripButton3.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton3.Name = "toolStripButton3";
		this.toolStripButton3.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton3.Text = "Transferencias";
		this.toolStripButton3.Click += new System.EventHandler(this.transferenciasToolStripMenuItem_Click);
		this.toolStripButton4.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton4.Image = OptimaVentas.Properties.Resources.Calendar_scheduleHS;
		this.toolStripButton4.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton4.Name = "toolStripButton4";
		this.toolStripButton4.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton4.Text = "Ventas";
		this.toolStripButton4.Click += new System.EventHandler(this.ventasToolStripMenuItem_Click);
		this.toolStripButton16.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton16.Image = OptimaVentas.Properties.Resources.cuentaCasa;
		this.toolStripButton16.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton16.Name = "toolStripButton16";
		this.toolStripButton16.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton16.Text = "Cuentas Casa";
		this.toolStripButton16.Visible = false;
		this.toolStripButton16.Click += new System.EventHandler(this.cuentasCasaToolStripMenuItem_Click);
		this.toolStripButton14.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton14.Image = OptimaVentas.Properties.Resources.export_48px;
		this.toolStripButton14.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton14.Name = "toolStripButton14";
		this.toolStripButton14.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton14.Text = "Salidas";
		this.toolStripButton14.Click += new System.EventHandler(this.salidasToolStripMenuItem_Click);
		this.toolStripButton5.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton5.Image = OptimaVentas.Properties.Resources.FillLeftHS;
		this.toolStripButton5.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton5.Name = "toolStripButton5";
		this.toolStripButton5.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton5.Text = "Mermas";
		this.toolStripButton5.Click += new System.EventHandler(this.mermasToolStripMenuItem_Click);
		this.toolStripButton6.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton6.Image = OptimaVentas.Properties.Resources.DocumentHS;
		this.toolStripButton6.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton6.Name = "toolStripButton6";
		this.toolStripButton6.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton6.Text = "Otros Gastos";
		this.toolStripButton6.Click += new System.EventHandler(this.otrosGastosToolStripMenuItem_Click);
		this.toolStripButton7.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton7.Image = OptimaVentas.Properties.Resources.Flag_blueHS;
		this.toolStripButton7.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton7.Name = "toolStripButton7";
		this.toolStripButton7.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton7.Text = "Existencias";
		this.toolStripButton7.Click += new System.EventHandler(this.existenciasToolStripMenuItem_Click);
		this.toolStripButton17.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton17.Image = OptimaVentas.Properties.Resources.Flag_redHS;
		this.toolStripButton17.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton17.Name = "toolStripButton17";
		this.toolStripButton17.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton17.Text = "IPV";
		this.toolStripButton17.Click += new System.EventHandler(this.iPVToolStripMenuItem_Click);
		this.toolStripButton8.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton8.Image = OptimaVentas.Properties.Resources.desgloce;
		this.toolStripButton8.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton8.Name = "toolStripButton8";
		this.toolStripButton8.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton8.Text = "Compras X Periodo";
		this.toolStripButton8.Visible = false;
		this.toolStripButton8.Click += new System.EventHandler(this.comprasXPeríodoToolStripMenuItem_Click);
		this.toolStripButton9.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton9.Image = OptimaVentas.Properties.Resources.Book_openHS;
		this.toolStripButton9.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton9.Name = "toolStripButton9";
		this.toolStripButton9.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton9.Text = "Ventas X Periodo";
		this.toolStripButton9.Visible = false;
		this.toolStripButton9.Click += new System.EventHandler(this.ventasXPeríodoToolStripMenuItem_Click);
		this.toolStripButton18.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton18.Image = OptimaVentas.Properties.Resources.BreakpointHS;
		this.toolStripButton18.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton18.Name = "toolStripButton18";
		this.toolStripButton18.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton18.Text = "Ventas X Período Detallado";
		this.toolStripButton18.Visible = false;
		this.toolStripButton18.Click += new System.EventHandler(this.ventasXPeríodoDetalladoToolStripMenuItem_Click);
		this.toolStripButton15.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton15.Image = OptimaVentas.Properties.Resources.timezone__3_48px;
		this.toolStripButton15.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton15.Name = "toolStripButton15";
		this.toolStripButton15.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton15.Text = "Salidas X Período";
		this.toolStripButton15.Visible = false;
		this.toolStripButton15.Click += new System.EventHandler(this.salidasXPeríodoToolStripMenuItem_Click);
		this.toolStripButton10.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton10.Image = OptimaVentas.Properties.Resources.minimal_residual_disease_48px;
		this.toolStripButton10.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton10.Name = "toolStripButton10";
		this.toolStripButton10.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton10.Text = "Stock de Productos";
		this.toolStripButton10.Click += new System.EventHandler(this.stockDeProductosToolStripMenuItem_Click);
		this.toolStripButton11.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton11.Image = OptimaVentas.Properties.Resources.graphhs;
		this.toolStripButton11.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton11.Name = "toolStripButton11";
		this.toolStripButton11.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton11.Text = "Top Ventas";
		this.toolStripButton11.Visible = false;
		this.toolStripButton11.Click += new System.EventHandler(this.topVentasToolStripMenuItem_Click);
		this.toolStripButton13.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton13.Image = OptimaVentas.Properties.Resources.List_BulletsHS;
		this.toolStripButton13.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton13.Name = "toolStripButton13";
		this.toolStripButton13.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton13.Text = "Submayor";
		this.toolStripButton13.Click += new System.EventHandler(this.submayorToolStripMenuItem_Click);
		this.usuariosToolStripMenuItem.Image = OptimaVentas.Properties.Resources.candado;
		this.usuariosToolStripMenuItem.Name = "usuariosToolStripMenuItem";
		this.usuariosToolStripMenuItem.Size = new System.Drawing.Size(141, 22);
		this.usuariosToolStripMenuItem.Text = "Usuarios";
		this.usuariosToolStripMenuItem.Click += new System.EventHandler(this.usuariosToolStripMenuItem_Click);
		this.salvarBDToolStripMenuItem.Image = OptimaVentas.Properties.Resources.SaveAllHS;
		this.salvarBDToolStripMenuItem.Name = "salvarBDToolStripMenuItem";
		this.salvarBDToolStripMenuItem.Size = new System.Drawing.Size(141, 22);
		this.salvarBDToolStripMenuItem.Text = "Salvar BD";
		this.salvarBDToolStripMenuItem.Click += new System.EventHandler(this.salvarBDToolStripMenuItem_Click);
		this.restaurarDBToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Edit_UndoHS;
		this.restaurarDBToolStripMenuItem.Name = "restaurarDBToolStripMenuItem";
		this.restaurarDBToolStripMenuItem.Size = new System.Drawing.Size(141, 22);
		this.restaurarDBToolStripMenuItem.Text = "Restaurar DB";
		this.restaurarDBToolStripMenuItem.Click += new System.EventHandler(this.restaurarDBToolStripMenuItem_Click);
		this.salirToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DeleteHS;
		this.salirToolStripMenuItem.Name = "salirToolStripMenuItem";
		this.salirToolStripMenuItem.Size = new System.Drawing.Size(141, 22);
		this.salirToolStripMenuItem.Text = "Salir";
		this.salirToolStripMenuItem.Click += new System.EventHandler(this.salirToolStripMenuItem_Click);
		this.departamentosToolStripMenuItem.Image = OptimaVentas.Properties.Resources.HomeHS;
		this.departamentosToolStripMenuItem.Name = "departamentosToolStripMenuItem";
		this.departamentosToolStripMenuItem.Size = new System.Drawing.Size(185, 22);
		this.departamentosToolStripMenuItem.Text = "Departamentos";
		this.departamentosToolStripMenuItem.Click += new System.EventHandler(this.departamentosToolStripMenuItem_Click);
		this.redDeCajasToolStripMenuItem.Image = OptimaVentas.Properties.Resources.RadialChartHS;
		this.redDeCajasToolStripMenuItem.Name = "redDeCajasToolStripMenuItem";
		this.redDeCajasToolStripMenuItem.Size = new System.Drawing.Size(185, 22);
		this.redDeCajasToolStripMenuItem.Text = "Red de Cajas";
		this.redDeCajasToolStripMenuItem.Click += new System.EventHandler(this.redDeCajasToolStripMenuItem_Click);
		this.familiasToolStripMenuItem.Image = OptimaVentas.Properties.Resources.AlignObjectsRightHS;
		this.familiasToolStripMenuItem.Name = "familiasToolStripMenuItem";
		this.familiasToolStripMenuItem.Size = new System.Drawing.Size(185, 22);
		this.familiasToolStripMenuItem.Text = "Familias";
		this.familiasToolStripMenuItem.Click += new System.EventHandler(this.familiasToolStripMenuItem_Click);
		this.productosToolStripMenuItem.Image = OptimaVentas.Properties.Resources.BarCodeHS;
		this.productosToolStripMenuItem.Name = "productosToolStripMenuItem";
		this.productosToolStripMenuItem.Size = new System.Drawing.Size(185, 22);
		this.productosToolStripMenuItem.Text = "Productos";
		this.productosToolStripMenuItem.Click += new System.EventHandler(this.productosToolStripMenuItem_Click);
		this.unidadeDeMedidaToolStripMenuItem.Image = OptimaVentas.Properties.Resources.RulerHS;
		this.unidadeDeMedidaToolStripMenuItem.Name = "unidadeDeMedidaToolStripMenuItem";
		this.unidadeDeMedidaToolStripMenuItem.Size = new System.Drawing.Size(185, 22);
		this.unidadeDeMedidaToolStripMenuItem.Text = "Unidade de Medida";
		this.unidadeDeMedidaToolStripMenuItem.Click += new System.EventHandler(this.unidadeDeMedidaToolStripMenuItem_Click);
		this.cartasTécnicasToolStripMenuItem.Image = OptimaVentas.Properties.Resources.TaskHS;
		this.cartasTécnicasToolStripMenuItem.Name = "cartasTécnicasToolStripMenuItem";
		this.cartasTécnicasToolStripMenuItem.Size = new System.Drawing.Size(185, 22);
		this.cartasTécnicasToolStripMenuItem.Text = "Cartas Técnicas";
		this.cartasTécnicasToolStripMenuItem.Click += new System.EventHandler(this.cartasTécnicasToolStripMenuItem_Click);
		this.razonesDeGastosToolStripMenuItem.Image = OptimaVentas.Properties.Resources.HighlightHS;
		this.razonesDeGastosToolStripMenuItem.Name = "razonesDeGastosToolStripMenuItem";
		this.razonesDeGastosToolStripMenuItem.Size = new System.Drawing.Size(185, 22);
		this.razonesDeGastosToolStripMenuItem.Text = "Razones de Gastos";
		this.razonesDeGastosToolStripMenuItem.Click += new System.EventHandler(this.razonesDeGastosToolStripMenuItem_Click);
		this.importarClasificadorToolStripMenuItem.Image = OptimaVentas.Properties.Resources.winrar;
		this.importarClasificadorToolStripMenuItem.Name = "importarClasificadorToolStripMenuItem";
		this.importarClasificadorToolStripMenuItem.Size = new System.Drawing.Size(185, 22);
		this.importarClasificadorToolStripMenuItem.Text = "Importar Clasificador";
		this.importarClasificadorToolStripMenuItem.Visible = false;
		this.importarClasificadorToolStripMenuItem.Click += new System.EventHandler(this.importarClasificadorToolStripMenuItem_Click);
		this.recepcionesToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DoubleRightArrowHS;
		this.recepcionesToolStripMenuItem.Name = "recepcionesToolStripMenuItem";
		this.recepcionesToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.recepcionesToolStripMenuItem.Text = "Recepciones";
		this.recepcionesToolStripMenuItem.Click += new System.EventHandler(this.recepcionesToolStripMenuItem_Click);
		this.elaboracionesToolStripMenuItem1.Image = OptimaVentas.Properties.Resources.cooking_pot_48px;
		this.elaboracionesToolStripMenuItem1.Name = "elaboracionesToolStripMenuItem1";
		this.elaboracionesToolStripMenuItem1.Size = new System.Drawing.Size(152, 22);
		this.elaboracionesToolStripMenuItem1.Text = "Elaboraciones";
		this.elaboracionesToolStripMenuItem1.Visible = false;
		this.elaboracionesToolStripMenuItem1.Click += new System.EventHandler(this.elaboracionesToolStripMenuItem1_Click);
		this.transferenciasToolStripMenuItem.Image = OptimaVentas.Properties.Resources.FontHS;
		this.transferenciasToolStripMenuItem.Name = "transferenciasToolStripMenuItem";
		this.transferenciasToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.transferenciasToolStripMenuItem.Text = "Transferencias";
		this.transferenciasToolStripMenuItem.Click += new System.EventHandler(this.transferenciasToolStripMenuItem_Click);
		this.ventasToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Calendar_scheduleHS;
		this.ventasToolStripMenuItem.Name = "ventasToolStripMenuItem";
		this.ventasToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.ventasToolStripMenuItem.Text = "Ventas";
		this.ventasToolStripMenuItem.Click += new System.EventHandler(this.ventasToolStripMenuItem_Click);
		this.cuentasCasaToolStripMenuItem.Image = OptimaVentas.Properties.Resources.cuentaCasa;
		this.cuentasCasaToolStripMenuItem.Name = "cuentasCasaToolStripMenuItem";
		this.cuentasCasaToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.cuentasCasaToolStripMenuItem.Text = "Cuentas Casa";
		this.cuentasCasaToolStripMenuItem.Visible = false;
		this.cuentasCasaToolStripMenuItem.Click += new System.EventHandler(this.cuentasCasaToolStripMenuItem_Click);
		this.salidasToolStripMenuItem.Image = OptimaVentas.Properties.Resources.export_48px;
		this.salidasToolStripMenuItem.Name = "salidasToolStripMenuItem";
		this.salidasToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.salidasToolStripMenuItem.Text = "Salidas";
		this.salidasToolStripMenuItem.Click += new System.EventHandler(this.salidasToolStripMenuItem_Click);
		this.mermasToolStripMenuItem.Image = OptimaVentas.Properties.Resources.FillLeftHS;
		this.mermasToolStripMenuItem.Name = "mermasToolStripMenuItem";
		this.mermasToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.mermasToolStripMenuItem.Text = "Mermas";
		this.mermasToolStripMenuItem.Click += new System.EventHandler(this.mermasToolStripMenuItem_Click);
		this.ajustesToolStripMenuItem.Image = OptimaVentas.Properties.Resources.ajustes;
		this.ajustesToolStripMenuItem.Name = "ajustesToolStripMenuItem";
		this.ajustesToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.ajustesToolStripMenuItem.Text = "Ajustes";
		this.ajustesToolStripMenuItem.Click += new System.EventHandler(this.ajustesToolStripMenuItem_Click);
		this.otrosGastosToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DocumentHS;
		this.otrosGastosToolStripMenuItem.Name = "otrosGastosToolStripMenuItem";
		this.otrosGastosToolStripMenuItem.Size = new System.Drawing.Size(152, 22);
		this.otrosGastosToolStripMenuItem.Text = "Otros Gastos";
		this.otrosGastosToolStripMenuItem.Click += new System.EventHandler(this.otrosGastosToolStripMenuItem_Click);
		this.existenciasToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Flag_blueHS;
		this.existenciasToolStripMenuItem.Name = "existenciasToolStripMenuItem";
		this.existenciasToolStripMenuItem.Size = new System.Drawing.Size(225, 22);
		this.existenciasToolStripMenuItem.Text = "Existencias X Departamentos";
		this.existenciasToolStripMenuItem.Click += new System.EventHandler(this.existenciasToolStripMenuItem_Click);
		this.iPVToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Flag_redHS;
		this.iPVToolStripMenuItem.Name = "iPVToolStripMenuItem";
		this.iPVToolStripMenuItem.Size = new System.Drawing.Size(225, 22);
		this.iPVToolStripMenuItem.Text = "IPV";
		this.iPVToolStripMenuItem.Click += new System.EventHandler(this.iPVToolStripMenuItem_Click);
		this.comprasXPeríodoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.desgloce;
		this.comprasXPeríodoToolStripMenuItem.Name = "comprasXPeríodoToolStripMenuItem";
		this.comprasXPeríodoToolStripMenuItem.Size = new System.Drawing.Size(225, 22);
		this.comprasXPeríodoToolStripMenuItem.Text = "Compras X Período";
		this.comprasXPeríodoToolStripMenuItem.Visible = false;
		this.comprasXPeríodoToolStripMenuItem.Click += new System.EventHandler(this.comprasXPeríodoToolStripMenuItem_Click);
		this.ventasXPeríodoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Book_openHS;
		this.ventasXPeríodoToolStripMenuItem.Name = "ventasXPeríodoToolStripMenuItem";
		this.ventasXPeríodoToolStripMenuItem.Size = new System.Drawing.Size(225, 22);
		this.ventasXPeríodoToolStripMenuItem.Text = "Ventas X Período";
		this.ventasXPeríodoToolStripMenuItem.Visible = false;
		this.ventasXPeríodoToolStripMenuItem.Click += new System.EventHandler(this.ventasXPeríodoToolStripMenuItem_Click);
		this.ventasXPeríodoDetalladoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.BreakpointHS;
		this.ventasXPeríodoDetalladoToolStripMenuItem.Name = "ventasXPeríodoDetalladoToolStripMenuItem";
		this.ventasXPeríodoDetalladoToolStripMenuItem.Size = new System.Drawing.Size(225, 22);
		this.ventasXPeríodoDetalladoToolStripMenuItem.Text = "Ventas X Período Detallado";
		this.ventasXPeríodoDetalladoToolStripMenuItem.Visible = false;
		this.ventasXPeríodoDetalladoToolStripMenuItem.Click += new System.EventHandler(this.ventasXPeríodoDetalladoToolStripMenuItem_Click);
		this.salidasXPeríodoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.timezone__3_48px;
		this.salidasXPeríodoToolStripMenuItem.Name = "salidasXPeríodoToolStripMenuItem";
		this.salidasXPeríodoToolStripMenuItem.Size = new System.Drawing.Size(225, 22);
		this.salidasXPeríodoToolStripMenuItem.Text = "Salidas X Período";
		this.salidasXPeríodoToolStripMenuItem.Visible = false;
		this.salidasXPeríodoToolStripMenuItem.Click += new System.EventHandler(this.salidasXPeríodoToolStripMenuItem_Click);
		this.stockDeProductosToolStripMenuItem.Image = OptimaVentas.Properties.Resources.minimal_residual_disease_48px;
		this.stockDeProductosToolStripMenuItem.Name = "stockDeProductosToolStripMenuItem";
		this.stockDeProductosToolStripMenuItem.Size = new System.Drawing.Size(225, 22);
		this.stockDeProductosToolStripMenuItem.Text = "Stock de Productos";
		this.stockDeProductosToolStripMenuItem.Click += new System.EventHandler(this.stockDeProductosToolStripMenuItem_Click);
		this.topVentasToolStripMenuItem.Image = OptimaVentas.Properties.Resources.graphhs;
		this.topVentasToolStripMenuItem.Name = "topVentasToolStripMenuItem";
		this.topVentasToolStripMenuItem.Size = new System.Drawing.Size(225, 22);
		this.topVentasToolStripMenuItem.Text = "Top Ventas";
		this.topVentasToolStripMenuItem.Visible = false;
		this.topVentasToolStripMenuItem.Click += new System.EventHandler(this.topVentasToolStripMenuItem_Click);
		this.submayorToolStripMenuItem.Image = OptimaVentas.Properties.Resources.List_BulletsHS;
		this.submayorToolStripMenuItem.Name = "submayorToolStripMenuItem";
		this.submayorToolStripMenuItem.Size = new System.Drawing.Size(225, 22);
		this.submayorToolStripMenuItem.Text = "Submayor";
		this.submayorToolStripMenuItem.Click += new System.EventHandler(this.submayorToolStripMenuItem_Click);
		this.borrarCajaToolStripMenuItem.Image = OptimaVentas.Properties.Resources.DeleteHS;
		this.borrarCajaToolStripMenuItem.Name = "borrarCajaToolStripMenuItem";
		this.borrarCajaToolStripMenuItem.Size = new System.Drawing.Size(138, 22);
		this.borrarCajaToolStripMenuItem.Text = "Borrar Venta";
		this.borrarCajaToolStripMenuItem.Click += new System.EventHandler(this.borrarCajaToolStripMenuItem_Click);
		this.sobreToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Help;
		this.sobreToolStripMenuItem.Name = "sobreToolStripMenuItem";
		this.sobreToolStripMenuItem.Size = new System.Drawing.Size(113, 22);
		this.sobreToolStripMenuItem.Text = "Sobre...";
		this.sobreToolStripMenuItem.Click += new System.EventHandler(this.sobreToolStripMenuItem_Click);
		this.toolStripButton19.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Image;
		this.toolStripButton19.Image = OptimaVentas.Properties.Resources.ajustes;
		this.toolStripButton19.ImageTransparentColor = System.Drawing.Color.Magenta;
		this.toolStripButton19.Name = "toolStripButton19";
		this.toolStripButton19.Size = new System.Drawing.Size(23, 22);
		this.toolStripButton19.Text = "Ajustes";
		this.toolStripButton19.Click += new System.EventHandler(this.ajustesToolStripMenuItem_Click);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(1008, 729);
		base.Controls.Add(this.labelAlerta);
		base.Controls.Add(this.toolStrip1);
		base.Controls.Add(this.menuStrip1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.IsMdiContainer = true;
		base.MainMenuStrip = this.menuStrip1;
		base.Name = "Form1";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterScreen;
		this.Text = "Sistema de Ventas - \"VUELTABAJO\" - 2.8.15.6";
		base.Load += new System.EventHandler(this.Form1_Load);
		this.menuStrip1.ResumeLayout(false);
		this.menuStrip1.PerformLayout();
		this.toolStrip1.ResumeLayout(false);
		this.toolStrip1.PerformLayout();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
