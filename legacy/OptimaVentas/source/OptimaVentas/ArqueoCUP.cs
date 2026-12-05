using System;
using System.ComponentModel;
using System.Drawing;
using System.Drawing.Printing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Repository;
using OptimaVentas.Properties;
using RawDataPrint;

namespace OptimaVentas;

public class ArqueoCUP : Form
{
	private decimal EfectivoCaja;

	private int IdVenta;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Label label1;

	private GroupBox groupBox1;

	private TextEdit textEdit7;

	private TextEdit textEdit6;

	private TextEdit textEdit5;

	private TextEdit textEdit4;

	private TextEdit textEdit3;

	private TextEdit textEdit2;

	private TextEdit textEdit1;

	private Label label2;

	private Label labelB1;

	private Label labelB3;

	private Label labelB5;

	private Label labelB10;

	private Label labelB20;

	private Label labelB50;

	private Label labelB100;

	private Label label3;

	private Label labelBTotal;

	private GroupBox groupBox2;

	private Label labelUSDTotal;

	private Label label14;

	private Label label22;

	private Label labelB1000;

	private TextEdit textEdit18;

	private Label labelB500;

	private TextEdit textEdit16;

	private Label labelB200;

	private TextEdit textEdit8;

	private Panel panel1;

	private Button bGuardar;

	private SpinEdit txtB1000Cant;

	private SpinEdit txtB500Cant;

	private SpinEdit txtB200Cant;

	private SpinEdit txtB100Cant;

	private SpinEdit txtB50Cant;

	private SpinEdit txtB20Cant;

	private SpinEdit txtB10Cant;

	private SpinEdit txtB5Cant;

	private SpinEdit txtB3Cant;

	private SpinEdit txtB1Cant;

	private SpinEdit txtUSD_TC;

	private Button bImprimir;

	private Button bLimpiar;

	private Label txtEfectivoCaja;

	private Label txtDiferencia;

	private SpinEdit txtUSDCantidad;

	private Label labelB5000;

	private TextEdit textEdit10;

	private SpinEdit txtB5000Cant;

	private Label labelB2000;

	private TextEdit textEdit9;

	private SpinEdit txtB2000Cant;

	public ArqueoCUP(int IdVentaP, decimal EfectivoCajaP)
	{
		InitializeComponent();
		IdVenta = IdVentaP;
		EfectivoCaja = EfectivoCajaP;
	}

	private void LiquidarCUP_Load(object sender, EventArgs e)
	{
		txtB5000Cant.Properties.MaxValue = 2147483647m;
		txtB2000Cant.Properties.MaxValue = 2147483647m;
		txtB1000Cant.Properties.MaxValue = 2147483647m;
		txtB500Cant.Properties.MaxValue = 2147483647m;
		txtB200Cant.Properties.MaxValue = 2147483647m;
		txtB100Cant.Properties.MaxValue = 2147483647m;
		txtB50Cant.Properties.MaxValue = 2147483647m;
		txtB20Cant.Properties.MaxValue = 2147483647m;
		txtB10Cant.Properties.MaxValue = 2147483647m;
		txtB5Cant.Properties.MaxValue = 2147483647m;
		txtB3Cant.Properties.MaxValue = 2147483647m;
		txtB1Cant.Properties.MaxValue = 2147483647m;
		txtUSDCantidad.Properties.MaxValue = 2147483647m;
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Ventas_BilletesMonedas WHERE IdVenta=" + IdVenta;
		Ado1.Inicializar();
		if (Ado1.CantRegistro > 0)
		{
			((BaseEdit)txtB5000Cant).EditValue = Convert.ToInt32(Ado1.Registro("B5000CUP"));
			((BaseEdit)txtB2000Cant).EditValue = Convert.ToInt32(Ado1.Registro("B2000CUP"));
			((BaseEdit)txtB1000Cant).EditValue = Convert.ToInt32(Ado1.Registro("B1000CUP"));
			((BaseEdit)txtB500Cant).EditValue = Convert.ToInt32(Ado1.Registro("B500CUP"));
			((BaseEdit)txtB200Cant).EditValue = Convert.ToInt32(Ado1.Registro("B200CUP"));
			((BaseEdit)txtB100Cant).EditValue = Convert.ToInt32(Ado1.Registro("B100CUP"));
			((BaseEdit)txtB50Cant).EditValue = Convert.ToInt32(Ado1.Registro("B50CUP"));
			((BaseEdit)txtB20Cant).EditValue = Convert.ToInt32(Ado1.Registro("B20CUP"));
			((BaseEdit)txtB10Cant).EditValue = Convert.ToInt32(Ado1.Registro("B10CUP"));
			((BaseEdit)txtB5Cant).EditValue = Convert.ToInt32(Ado1.Registro("B5CUP"));
			((BaseEdit)txtB3Cant).EditValue = Convert.ToInt32(Ado1.Registro("B3CUP"));
			((BaseEdit)txtB1Cant).EditValue = Convert.ToInt32(Ado1.Registro("B1CUP"));
			((BaseEdit)txtUSDCantidad).EditValue = Convert.ToDecimal(Ado1.Registro("USDCantidad"));
			((BaseEdit)txtUSD_TC).EditValue = Convert.ToDecimal(Ado1.Registro("TC"));
		}
		txtEfectivoCaja.Text = "Efectivo en Caja = " + EfectivoCaja.ToString("c");
		Calcular();
	}

	private void txtB5000Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB5000.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB5000Cant).EditValue) * 5000).ToString("c");
		Calcular();
	}

	private void txtB2000Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB2000.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB2000Cant).EditValue) * 2000).ToString("c");
		Calcular();
	}

	private void txtB1000Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB1000.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB1000Cant).EditValue) * 1000).ToString("c");
		Calcular();
	}

	private void txtB500Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB500.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB500Cant).EditValue) * 500).ToString("c");
		Calcular();
	}

	private void txtB200Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB200.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB200Cant).EditValue) * 200).ToString("c");
		Calcular();
	}

	private void txtB100Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB100.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB100Cant).EditValue) * 100).ToString("c");
		Calcular();
	}

	private void txtB50Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB50.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB50Cant).EditValue) * 50).ToString("c");
		Calcular();
	}

	private void txtB20Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB20.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB20Cant).EditValue) * 20).ToString("c");
		Calcular();
	}

	private void txtB10Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB10.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB10Cant).EditValue) * 10).ToString("c");
		Calcular();
	}

	private void txtB5Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB5.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB5Cant).EditValue) * 5).ToString("c");
		Calcular();
	}

	private void txtB3Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB3.Text = "= " + (Convert.ToInt32(((BaseEdit)txtB3Cant).EditValue) * 3).ToString("c");
		Calcular();
	}

	private void txtB1Cant_EditValueChanged(object sender, EventArgs e)
	{
		labelB1.Text = "= " + Convert.ToInt32(((BaseEdit)txtB1Cant).EditValue).ToString("c");
		Calcular();
	}

	private void txtUSDCantidad_EditValueChanged(object sender, EventArgs e)
	{
		labelUSDTotal.Text = "= " + (Convert.ToDecimal(((BaseEdit)txtUSDCantidad).EditValue) * Convert.ToDecimal(((BaseEdit)txtUSD_TC).EditValue)).ToString("c");
		Calcular();
	}

	private void txtUSD_TC_EditValueChanged(object sender, EventArgs e)
	{
		labelUSDTotal.Text = "= " + (Convert.ToDecimal(((BaseEdit)txtUSDCantidad).EditValue) * Convert.ToDecimal(((BaseEdit)txtUSD_TC).EditValue)).ToString("c");
		Calcular();
	}

	private void Calcular()
	{
		decimal num = Convert.ToInt32(((BaseEdit)txtB5000Cant).EditValue) * 5000 + Convert.ToInt32(((BaseEdit)txtB2000Cant).EditValue) * 2000 + Convert.ToInt32(((BaseEdit)txtB1000Cant).EditValue) * 1000 + Convert.ToInt32(((BaseEdit)txtB500Cant).EditValue) * 500 + Convert.ToInt32(((BaseEdit)txtB200Cant).EditValue) * 200 + Convert.ToInt32(((BaseEdit)txtB100Cant).EditValue) * 100 + Convert.ToInt32(((BaseEdit)txtB50Cant).EditValue) * 50 + Convert.ToInt32(((BaseEdit)txtB20Cant).EditValue) * 20 + Convert.ToInt32(((BaseEdit)txtB10Cant).EditValue) * 10 + Convert.ToInt32(((BaseEdit)txtB5Cant).EditValue) * 5 + Convert.ToInt32(((BaseEdit)txtB3Cant).EditValue) * 3 + Convert.ToInt32(((BaseEdit)txtB1Cant).EditValue);
		labelBTotal.Text = "= " + num.ToString("c");
		decimal num2 = Convert.ToDecimal(((BaseEdit)txtUSDCantidad).EditValue) * Convert.ToDecimal(((BaseEdit)txtUSD_TC).EditValue);
		txtDiferencia.Text = "Diferencia = " + (EfectivoCaja - num - num2).ToString("c");
		if (EfectivoCaja > num + num2)
		{
			txtDiferencia.ForeColor = Color.Red;
		}
		else
		{
			txtDiferencia.ForeColor = Color.Green;
		}
	}

	private void bLimpiar_Click(object sender, EventArgs e)
	{
		((BaseEdit)txtB5000Cant).EditValue = 0;
		((BaseEdit)txtB2000Cant).EditValue = 0;
		((BaseEdit)txtB1000Cant).EditValue = 0;
		((BaseEdit)txtB500Cant).EditValue = 0;
		((BaseEdit)txtB200Cant).EditValue = 0;
		((BaseEdit)txtB100Cant).EditValue = 0;
		((BaseEdit)txtB50Cant).EditValue = 0;
		((BaseEdit)txtB20Cant).EditValue = 0;
		((BaseEdit)txtB10Cant).EditValue = 0;
		((BaseEdit)txtB5Cant).EditValue = 0;
		((BaseEdit)txtB3Cant).EditValue = 0;
		((BaseEdit)txtB1Cant).EditValue = 0;
		((BaseEdit)txtUSDCantidad).EditValue = 0;
	}

	private void bGuardar_Click(object sender, EventArgs e)
	{
		Ado1.SelecionSQL = "DELETE FROM Ventas_BilletesMonedas WHERE IdVenta=" + IdVenta;
		Ado1.Inicializar();
		Ado1.SelecionSQL = "SELECT * FROM Ventas_BilletesMonedas WHERE IdVenta=" + IdVenta;
		Ado1.Inicializar();
		Ado1.Nuevo();
		Ado1.Registro("IdVenta", IdVenta.ToString());
		Ado1.Registro("B5000CUP", ((BaseEdit)txtB5000Cant).EditValue.ToString());
		Ado1.Registro("B2000CUP", ((BaseEdit)txtB2000Cant).EditValue.ToString());
		Ado1.Registro("B1000CUP", ((BaseEdit)txtB1000Cant).EditValue.ToString());
		Ado1.Registro("B500CUP", ((BaseEdit)txtB500Cant).EditValue.ToString());
		Ado1.Registro("B200CUP", ((BaseEdit)txtB200Cant).EditValue.ToString());
		Ado1.Registro("B100CUP", ((BaseEdit)txtB100Cant).EditValue.ToString());
		Ado1.Registro("B50CUP", ((BaseEdit)txtB50Cant).EditValue.ToString());
		Ado1.Registro("B20CUP", ((BaseEdit)txtB20Cant).EditValue.ToString());
		Ado1.Registro("B10CUP", ((BaseEdit)txtB10Cant).EditValue.ToString());
		Ado1.Registro("B5CUP", ((BaseEdit)txtB5Cant).EditValue.ToString());
		Ado1.Registro("B3CUP", ((BaseEdit)txtB3Cant).EditValue.ToString());
		Ado1.Registro("B1CUP", ((BaseEdit)txtB1Cant).EditValue.ToString());
		Ado1.Registro("USDCantidad", ((BaseEdit)txtUSDCantidad).EditValue.ToString());
		Ado1.Registro("TC", ((BaseEdit)txtUSD_TC).EditValue.ToString());
		Ado1.Salvar();
		DialogResult = DialogResult.OK;
	}

	private void bImprimir_Click(object sender, EventArgs e)
	{
		string text = "ARQUEO\nFecha: " + DateTime.Today.ToShortDateString() + "\n\n";
		text += "CUP:\n";
		string text2 = text;
		text = text2 + "5000 * " + ((Control)(object)txtB5000Cant).Text + labelB5000.Text + "\n";
		text2 = text;
		text = text2 + "2000 * " + ((Control)(object)txtB2000Cant).Text + labelB2000.Text + "\n";
		text2 = text;
		text = text2 + "1000 * " + ((Control)(object)txtB1000Cant).Text + labelB1000.Text + "\n";
		text2 = text;
		text = text2 + "500 * " + ((Control)(object)txtB500Cant).Text + labelB500.Text + "\n";
		text2 = text;
		text = text2 + "200 * " + ((Control)(object)txtB200Cant).Text + labelB200.Text + "\n";
		text2 = text;
		text = text2 + "100 * " + ((Control)(object)txtB100Cant).Text + labelB100.Text + "\n";
		text2 = text;
		text = text2 + "50 * " + ((Control)(object)txtB50Cant).Text + labelB50.Text + "\n";
		text2 = text;
		text = text2 + "20 * " + ((Control)(object)txtB20Cant).Text + labelB20.Text + "\n";
		text2 = text;
		text = text2 + "10 * " + ((Control)(object)txtB10Cant).Text + labelB10.Text + "\n";
		text2 = text;
		text = text2 + "5 * " + ((Control)(object)txtB5Cant).Text + labelB5.Text + "\n";
		text2 = text;
		text = text2 + "3 * " + ((Control)(object)txtB3Cant).Text + labelB3.Text + "\n";
		text2 = text;
		text = text2 + "1 * " + ((Control)(object)txtB1Cant).Text + labelB1.Text + "\n";
		text = text + "TOTAL CUP: " + labelBTotal.Text;
		text += "\n\nUSD:\n";
		text = text + "TOTAL USD: " + Convert.ToDecimal(txtUSDCantidad.Value).ToString("c");
		try
		{
			PrinterSettings printerSettings = new PrinterSettings();
			RawPrinterHelper.SendStringToPrinter(printerSettings.PrinterName, text + "\n\n\n\n\n\n\n\n.");
			string text3 = Convert.ToString('\u001d');
			string text4 = Convert.ToString('\u001b');
			string text5 = "";
			text5 = text4 + "@";
			object obj = text5;
			text5 = string.Concat(obj, text3, "V", '\u0001');
			RawPrinterHelper.SendStringToPrinter(printerSettings.PrinterName, text5);
		}
		catch (Exception ex)
		{
			MessageBox.Show(ex.Message, "Error", MessageBoxButtons.OK, MessageBoxIcon.Hand);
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
		//IL_0033: Unknown result type (might be due to invalid IL or missing references)
		//IL_003d: Expected Obj, but got Unknown
		//IL_0049: Unknown result type (might be due to invalid IL or missing references)
		//IL_0053: Expected Obj, but got Unknown
		//IL_005f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0069: Expected Obj, but got Unknown
		//IL_00cd: Unknown result type (might be due to invalid IL or missing references)
		//IL_00d7: Expected Obj, but got Unknown
		//IL_00d8: Unknown result type (might be due to invalid IL or missing references)
		//IL_00e2: Expected Obj, but got Unknown
		//IL_00e3: Unknown result type (might be due to invalid IL or missing references)
		//IL_00ed: Expected Obj, but got Unknown
		//IL_00ee: Unknown result type (might be due to invalid IL or missing references)
		//IL_00f8: Expected Obj, but got Unknown
		//IL_00f9: Unknown result type (might be due to invalid IL or missing references)
		//IL_0103: Expected Obj, but got Unknown
		//IL_0104: Unknown result type (might be due to invalid IL or missing references)
		//IL_010e: Expected Obj, but got Unknown
		//IL_010f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0119: Expected Obj, but got Unknown
		//IL_0125: Unknown result type (might be due to invalid IL or missing references)
		//IL_012f: Expected Obj, but got Unknown
		//IL_0130: Unknown result type (might be due to invalid IL or missing references)
		//IL_013a: Expected Obj, but got Unknown
		//IL_013b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0145: Expected Obj, but got Unknown
		//IL_0146: Unknown result type (might be due to invalid IL or missing references)
		//IL_0150: Expected Obj, but got Unknown
		//IL_0151: Unknown result type (might be due to invalid IL or missing references)
		//IL_015b: Expected Obj, but got Unknown
		//IL_015c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0166: Expected Obj, but got Unknown
		//IL_0167: Unknown result type (might be due to invalid IL or missing references)
		//IL_0171: Expected Obj, but got Unknown
		//IL_0172: Unknown result type (might be due to invalid IL or missing references)
		//IL_017c: Expected Obj, but got Unknown
		//IL_017d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0187: Expected Obj, but got Unknown
		//IL_0188: Unknown result type (might be due to invalid IL or missing references)
		//IL_0192: Expected Obj, but got Unknown
		//IL_01b4: Unknown result type (might be due to invalid IL or missing references)
		//IL_01be: Expected Obj, but got Unknown
		//IL_01e0: Unknown result type (might be due to invalid IL or missing references)
		//IL_01ea: Expected Obj, but got Unknown
		//IL_0222: Unknown result type (might be due to invalid IL or missing references)
		//IL_022c: Expected Obj, but got Unknown
		//IL_022d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0237: Expected Obj, but got Unknown
		//IL_0243: Unknown result type (might be due to invalid IL or missing references)
		//IL_024d: Expected Obj, but got Unknown
		//IL_024e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0258: Expected Obj, but got Unknown
		//IL_15d2: Unknown result type (might be due to invalid IL or missing references)
		//IL_15d8: Expected Obj, but got Unknown
		//IL_16c9: Unknown result type (might be due to invalid IL or missing references)
		//IL_16cf: Expected Obj, but got Unknown
		//IL_17c3: Unknown result type (might be due to invalid IL or missing references)
		//IL_17c9: Expected Obj, but got Unknown
		//IL_18bd: Unknown result type (might be due to invalid IL or missing references)
		//IL_18c3: Expected Obj, but got Unknown
		//IL_19b7: Unknown result type (might be due to invalid IL or missing references)
		//IL_19bd: Expected Obj, but got Unknown
		//IL_1ab2: Unknown result type (might be due to invalid IL or missing references)
		//IL_1ab8: Expected Obj, but got Unknown
		//IL_1bad: Unknown result type (might be due to invalid IL or missing references)
		//IL_1bb3: Expected Obj, but got Unknown
		//IL_1ca8: Unknown result type (might be due to invalid IL or missing references)
		//IL_1cae: Expected Obj, but got Unknown
		//IL_1da3: Unknown result type (might be due to invalid IL or missing references)
		//IL_1da9: Expected Obj, but got Unknown
		//IL_1e9e: Unknown result type (might be due to invalid IL or missing references)
		//IL_1ea4: Expected Obj, but got Unknown
		//IL_218f: Unknown result type (might be due to invalid IL or missing references)
		//IL_2195: Expected Obj, but got Unknown
		//IL_23db: Unknown result type (might be due to invalid IL or missing references)
		//IL_23e1: Expected Obj, but got Unknown
		//IL_2947: Unknown result type (might be due to invalid IL or missing references)
		//IL_294d: Expected Obj, but got Unknown
		//IL_2b59: Unknown result type (might be due to invalid IL or missing references)
		//IL_2b5f: Expected Obj, but got Unknown
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.ArqueoCUP));
		this.label1 = new System.Windows.Forms.Label();
		this.groupBox1 = new System.Windows.Forms.GroupBox();
		this.labelB1000 = new System.Windows.Forms.Label();
		this.textEdit18 = new TextEdit();
		this.labelB500 = new System.Windows.Forms.Label();
		this.textEdit16 = new TextEdit();
		this.labelB200 = new System.Windows.Forms.Label();
		this.textEdit8 = new TextEdit();
		this.labelBTotal = new System.Windows.Forms.Label();
		this.label3 = new System.Windows.Forms.Label();
		this.labelB1 = new System.Windows.Forms.Label();
		this.labelB3 = new System.Windows.Forms.Label();
		this.labelB5 = new System.Windows.Forms.Label();
		this.labelB10 = new System.Windows.Forms.Label();
		this.labelB20 = new System.Windows.Forms.Label();
		this.labelB50 = new System.Windows.Forms.Label();
		this.labelB100 = new System.Windows.Forms.Label();
		this.textEdit7 = new TextEdit();
		this.textEdit6 = new TextEdit();
		this.textEdit5 = new TextEdit();
		this.textEdit4 = new TextEdit();
		this.textEdit3 = new TextEdit();
		this.textEdit2 = new TextEdit();
		this.textEdit1 = new TextEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.txtB1000Cant = new SpinEdit();
		this.txtB500Cant = new SpinEdit();
		this.txtB200Cant = new SpinEdit();
		this.txtB100Cant = new SpinEdit();
		this.txtB50Cant = new SpinEdit();
		this.txtB20Cant = new SpinEdit();
		this.txtB10Cant = new SpinEdit();
		this.txtB5Cant = new SpinEdit();
		this.txtB3Cant = new SpinEdit();
		this.txtB1Cant = new SpinEdit();
		this.txtDiferencia = new System.Windows.Forms.Label();
		this.txtEfectivoCaja = new System.Windows.Forms.Label();
		this.groupBox2 = new System.Windows.Forms.GroupBox();
		this.txtUSDCantidad = new SpinEdit();
		this.labelUSDTotal = new System.Windows.Forms.Label();
		this.label14 = new System.Windows.Forms.Label();
		this.label22 = new System.Windows.Forms.Label();
		this.txtUSD_TC = new SpinEdit();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bLimpiar = new System.Windows.Forms.Button();
		this.bGuardar = new System.Windows.Forms.Button();
		this.bImprimir = new System.Windows.Forms.Button();
		this.labelB2000 = new System.Windows.Forms.Label();
		this.textEdit9 = new TextEdit();
		this.txtB2000Cant = new SpinEdit();
		this.labelB5000 = new System.Windows.Forms.Label();
		this.textEdit10 = new TextEdit();
		this.txtB5000Cant = new SpinEdit();
		this.groupBox1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.textEdit18.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit16.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit8.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit7.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit6.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit5.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit4.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit3.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit2.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit1.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB1000Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB500Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB200Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB100Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB50Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB20Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB10Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB5Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB3Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB1Cant.Properties).BeginInit();
		this.groupBox2.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtUSDCantidad.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtUSD_TC.Properties).BeginInit();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.textEdit9.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB2000Cant.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit10.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtB5000Cant.Properties).BeginInit();
		base.SuspendLayout();
		this.label1.AutoSize = true;
		this.label1.Font = new System.Drawing.Font("Microsoft Sans Serif", 10f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label1.Location = new System.Drawing.Point(12, 9);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(110, 17);
		this.label1.TabIndex = 6;
		this.label1.Text = "Efectivo en Caja";
		this.groupBox1.Controls.Add(this.labelB5000);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit10);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB5000Cant);
		this.groupBox1.Controls.Add(this.labelB2000);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit9);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB2000Cant);
		this.groupBox1.Controls.Add(this.labelB1000);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit18);
		this.groupBox1.Controls.Add(this.labelB500);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit16);
		this.groupBox1.Controls.Add(this.labelB200);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit8);
		this.groupBox1.Controls.Add(this.labelBTotal);
		this.groupBox1.Controls.Add(this.label3);
		this.groupBox1.Controls.Add(this.labelB1);
		this.groupBox1.Controls.Add(this.labelB3);
		this.groupBox1.Controls.Add(this.labelB5);
		this.groupBox1.Controls.Add(this.labelB10);
		this.groupBox1.Controls.Add(this.labelB20);
		this.groupBox1.Controls.Add(this.labelB50);
		this.groupBox1.Controls.Add(this.labelB100);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit7);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit6);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit5);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit4);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit3);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit2);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.textEdit1);
		this.groupBox1.Controls.Add(this.label2);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB1000Cant);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB500Cant);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB200Cant);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB100Cant);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB50Cant);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB20Cant);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB10Cant);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB5Cant);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB3Cant);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtB1Cant);
		this.groupBox1.Location = new System.Drawing.Point(12, 34);
		this.groupBox1.Name = "groupBox1";
		this.groupBox1.Size = new System.Drawing.Size(314, 386);
		this.groupBox1.TabIndex = 0;
		this.groupBox1.TabStop = false;
		this.groupBox1.Text = "CUP";
		this.labelB1000.AutoSize = true;
		this.labelB1000.Location = new System.Drawing.Point(185, 91);
		this.labelB1000.Name = "labelB1000";
		this.labelB1000.Size = new System.Drawing.Size(43, 13);
		this.labelB1000.TabIndex = 52;
		this.labelB1000.Text = "= $0.00";
		((BaseEdit)this.textEdit18).EditValue = "1000";
		((System.Windows.Forms.Control)(object)this.textEdit18).Location = new System.Drawing.Point(26, 88);
		((System.Windows.Forms.Control)(object)this.textEdit18).Name = "textEdit18";
		((RepositoryItem)this.textEdit18.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit18.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit18.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit18).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit18).TabIndex = 50;
		((BaseEdit)this.textEdit18).TabStop = false;
		this.labelB500.AutoSize = true;
		this.labelB500.Location = new System.Drawing.Point(185, 117);
		this.labelB500.Name = "labelB500";
		this.labelB500.Size = new System.Drawing.Size(43, 13);
		this.labelB500.TabIndex = 47;
		this.labelB500.Text = "= $0.00";
		((BaseEdit)this.textEdit16).EditValue = "500";
		((System.Windows.Forms.Control)(object)this.textEdit16).Location = new System.Drawing.Point(26, 114);
		((System.Windows.Forms.Control)(object)this.textEdit16).Name = "textEdit16";
		((RepositoryItem)this.textEdit16.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit16.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit16.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit16).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit16).TabIndex = 45;
		((BaseEdit)this.textEdit16).TabStop = false;
		this.labelB200.AutoSize = true;
		this.labelB200.Location = new System.Drawing.Point(185, 143);
		this.labelB200.Name = "labelB200";
		this.labelB200.Size = new System.Drawing.Size(43, 13);
		this.labelB200.TabIndex = 42;
		this.labelB200.Text = "= $0.00";
		((BaseEdit)this.textEdit8).EditValue = "200";
		((System.Windows.Forms.Control)(object)this.textEdit8).Location = new System.Drawing.Point(26, 140);
		((System.Windows.Forms.Control)(object)this.textEdit8).Name = "textEdit8";
		((RepositoryItem)this.textEdit8.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit8.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit8.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit8).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit8).TabIndex = 40;
		((BaseEdit)this.textEdit8).TabStop = false;
		this.labelBTotal.AutoSize = true;
		this.labelBTotal.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.labelBTotal.Location = new System.Drawing.Point(185, 351);
		this.labelBTotal.Name = "labelBTotal";
		this.labelBTotal.Size = new System.Drawing.Size(50, 13);
		this.labelBTotal.TabIndex = 38;
		this.labelBTotal.Text = "= $0.00";
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(101, 20);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(73, 13);
		this.label3.TabIndex = 22;
		this.label3.Text = "Cantidad Caja";
		this.labelB1.AutoSize = true;
		this.labelB1.Location = new System.Drawing.Point(185, 325);
		this.labelB1.Name = "labelB1";
		this.labelB1.Size = new System.Drawing.Size(43, 13);
		this.labelB1.TabIndex = 21;
		this.labelB1.Text = "= $0.00";
		this.labelB3.AutoSize = true;
		this.labelB3.Location = new System.Drawing.Point(185, 299);
		this.labelB3.Name = "labelB3";
		this.labelB3.Size = new System.Drawing.Size(43, 13);
		this.labelB3.TabIndex = 20;
		this.labelB3.Text = "= $0.00";
		this.labelB5.AutoSize = true;
		this.labelB5.Location = new System.Drawing.Point(185, 273);
		this.labelB5.Name = "labelB5";
		this.labelB5.Size = new System.Drawing.Size(43, 13);
		this.labelB5.TabIndex = 19;
		this.labelB5.Text = "= $0.00";
		this.labelB10.AutoSize = true;
		this.labelB10.Location = new System.Drawing.Point(185, 247);
		this.labelB10.Name = "labelB10";
		this.labelB10.Size = new System.Drawing.Size(43, 13);
		this.labelB10.TabIndex = 18;
		this.labelB10.Text = "= $0.00";
		this.labelB20.AutoSize = true;
		this.labelB20.Location = new System.Drawing.Point(185, 221);
		this.labelB20.Name = "labelB20";
		this.labelB20.Size = new System.Drawing.Size(43, 13);
		this.labelB20.TabIndex = 17;
		this.labelB20.Text = "= $0.00";
		this.labelB50.AutoSize = true;
		this.labelB50.Location = new System.Drawing.Point(185, 195);
		this.labelB50.Name = "labelB50";
		this.labelB50.Size = new System.Drawing.Size(43, 13);
		this.labelB50.TabIndex = 16;
		this.labelB50.Text = "= $0.00";
		this.labelB100.AutoSize = true;
		this.labelB100.Location = new System.Drawing.Point(185, 169);
		this.labelB100.Name = "labelB100";
		this.labelB100.Size = new System.Drawing.Size(43, 13);
		this.labelB100.TabIndex = 15;
		this.labelB100.Text = "= $0.00";
		((BaseEdit)this.textEdit7).EditValue = "1";
		((System.Windows.Forms.Control)(object)this.textEdit7).Location = new System.Drawing.Point(26, 322);
		((System.Windows.Forms.Control)(object)this.textEdit7).Name = "textEdit7";
		((RepositoryItem)this.textEdit7.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit7.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit7.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit7).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit7).TabIndex = 7;
		((BaseEdit)this.textEdit7).TabStop = false;
		((BaseEdit)this.textEdit6).EditValue = "3";
		((System.Windows.Forms.Control)(object)this.textEdit6).Location = new System.Drawing.Point(26, 296);
		((System.Windows.Forms.Control)(object)this.textEdit6).Name = "textEdit6";
		((RepositoryItem)this.textEdit6.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit6.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit6.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit6).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit6).TabIndex = 6;
		((BaseEdit)this.textEdit6).TabStop = false;
		((BaseEdit)this.textEdit5).EditValue = "5";
		((System.Windows.Forms.Control)(object)this.textEdit5).Location = new System.Drawing.Point(26, 270);
		((System.Windows.Forms.Control)(object)this.textEdit5).Name = "textEdit5";
		((RepositoryItem)this.textEdit5.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit5.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit5.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit5).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit5).TabIndex = 5;
		((BaseEdit)this.textEdit5).TabStop = false;
		((BaseEdit)this.textEdit4).EditValue = "10";
		((System.Windows.Forms.Control)(object)this.textEdit4).Location = new System.Drawing.Point(26, 244);
		((System.Windows.Forms.Control)(object)this.textEdit4).Name = "textEdit4";
		((RepositoryItem)this.textEdit4.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit4.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit4.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit4).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit4).TabIndex = 4;
		((BaseEdit)this.textEdit4).TabStop = false;
		((BaseEdit)this.textEdit3).EditValue = "20";
		((System.Windows.Forms.Control)(object)this.textEdit3).Location = new System.Drawing.Point(26, 218);
		((System.Windows.Forms.Control)(object)this.textEdit3).Name = "textEdit3";
		((RepositoryItem)this.textEdit3.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit3.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit3.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit3).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit3).TabIndex = 3;
		((BaseEdit)this.textEdit3).TabStop = false;
		((BaseEdit)this.textEdit2).EditValue = "50";
		((System.Windows.Forms.Control)(object)this.textEdit2).Location = new System.Drawing.Point(26, 192);
		((System.Windows.Forms.Control)(object)this.textEdit2).Name = "textEdit2";
		((RepositoryItem)this.textEdit2.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit2.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit2.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit2).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit2).TabIndex = 2;
		((BaseEdit)this.textEdit2).TabStop = false;
		((BaseEdit)this.textEdit1).EditValue = "100";
		((System.Windows.Forms.Control)(object)this.textEdit1).Location = new System.Drawing.Point(26, 166);
		((System.Windows.Forms.Control)(object)this.textEdit1).Name = "textEdit1";
		((RepositoryItem)this.textEdit1.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit1.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit1.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit1).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit1).TabIndex = 1;
		((BaseEdit)this.textEdit1).TabStop = false;
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(23, 20);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(75, 13);
		this.label2.TabIndex = 0;
		this.label2.Text = "Denominación";
		SpinEdit val = this.txtB1000Cant;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB1000Cant).Location = new System.Drawing.Point(104, 88);
		((System.Windows.Forms.Control)(object)this.txtB1000Cant).Name = "txtB1000Cant";
		((RepositoryItem)this.txtB1000Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB1000Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB1000Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB1000Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB1000Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB1000Cant).TabIndex = 3;
		((BaseEdit)this.txtB1000Cant).EditValueChanged += new System.EventHandler(this.txtB1000Cant_EditValueChanged);
		SpinEdit val2 = this.txtB500Cant;
		bits = new int[4];
		((BaseEdit)val2).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB500Cant).Location = new System.Drawing.Point(104, 114);
		((System.Windows.Forms.Control)(object)this.txtB500Cant).Name = "txtB500Cant";
		((RepositoryItem)this.txtB500Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB500Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB500Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB500Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB500Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB500Cant).TabIndex = 4;
		((BaseEdit)this.txtB500Cant).EditValueChanged += new System.EventHandler(this.txtB500Cant_EditValueChanged);
		SpinEdit val3 = this.txtB200Cant;
		bits = new int[4];
		((BaseEdit)val3).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB200Cant).Location = new System.Drawing.Point(104, 140);
		((System.Windows.Forms.Control)(object)this.txtB200Cant).Name = "txtB200Cant";
		((RepositoryItem)this.txtB200Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB200Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB200Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB200Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB200Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB200Cant).TabIndex = 5;
		((BaseEdit)this.txtB200Cant).EditValueChanged += new System.EventHandler(this.txtB200Cant_EditValueChanged);
		SpinEdit val4 = this.txtB100Cant;
		bits = new int[4];
		((BaseEdit)val4).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB100Cant).Location = new System.Drawing.Point(104, 166);
		((System.Windows.Forms.Control)(object)this.txtB100Cant).Name = "txtB100Cant";
		((RepositoryItem)this.txtB100Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB100Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB100Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB100Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB100Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB100Cant).TabIndex = 6;
		((BaseEdit)this.txtB100Cant).EditValueChanged += new System.EventHandler(this.txtB100Cant_EditValueChanged);
		SpinEdit val5 = this.txtB50Cant;
		bits = new int[4];
		((BaseEdit)val5).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB50Cant).Location = new System.Drawing.Point(104, 192);
		((System.Windows.Forms.Control)(object)this.txtB50Cant).Name = "txtB50Cant";
		((RepositoryItem)this.txtB50Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB50Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB50Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB50Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB50Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB50Cant).TabIndex = 9;
		((BaseEdit)this.txtB50Cant).EditValueChanged += new System.EventHandler(this.txtB50Cant_EditValueChanged);
		SpinEdit val6 = this.txtB20Cant;
		bits = new int[4];
		((BaseEdit)val6).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB20Cant).Location = new System.Drawing.Point(104, 218);
		((System.Windows.Forms.Control)(object)this.txtB20Cant).Name = "txtB20Cant";
		((RepositoryItem)this.txtB20Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB20Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB20Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB20Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB20Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB20Cant).TabIndex = 10;
		((BaseEdit)this.txtB20Cant).EditValueChanged += new System.EventHandler(this.txtB20Cant_EditValueChanged);
		SpinEdit val7 = this.txtB10Cant;
		bits = new int[4];
		((BaseEdit)val7).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB10Cant).Location = new System.Drawing.Point(104, 244);
		((System.Windows.Forms.Control)(object)this.txtB10Cant).Name = "txtB10Cant";
		((RepositoryItem)this.txtB10Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB10Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB10Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB10Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB10Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB10Cant).TabIndex = 11;
		((BaseEdit)this.txtB10Cant).EditValueChanged += new System.EventHandler(this.txtB10Cant_EditValueChanged);
		SpinEdit val8 = this.txtB5Cant;
		bits = new int[4];
		((BaseEdit)val8).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB5Cant).Location = new System.Drawing.Point(104, 270);
		((System.Windows.Forms.Control)(object)this.txtB5Cant).Name = "txtB5Cant";
		((RepositoryItem)this.txtB5Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB5Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB5Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB5Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB5Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB5Cant).TabIndex = 12;
		((BaseEdit)this.txtB5Cant).EditValueChanged += new System.EventHandler(this.txtB5Cant_EditValueChanged);
		SpinEdit val9 = this.txtB3Cant;
		bits = new int[4];
		((BaseEdit)val9).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB3Cant).Location = new System.Drawing.Point(104, 296);
		((System.Windows.Forms.Control)(object)this.txtB3Cant).Name = "txtB3Cant";
		((RepositoryItem)this.txtB3Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB3Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB3Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB3Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB3Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB3Cant).TabIndex = 13;
		((BaseEdit)this.txtB3Cant).EditValueChanged += new System.EventHandler(this.txtB3Cant_EditValueChanged);
		SpinEdit val10 = this.txtB1Cant;
		bits = new int[4];
		((BaseEdit)val10).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB1Cant).Location = new System.Drawing.Point(104, 322);
		((System.Windows.Forms.Control)(object)this.txtB1Cant).Name = "txtB1Cant";
		((RepositoryItem)this.txtB1Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB1Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB1Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB1Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB1Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB1Cant).TabIndex = 14;
		((BaseEdit)this.txtB1Cant).EditValueChanged += new System.EventHandler(this.txtB1Cant_EditValueChanged);
		this.txtDiferencia.AutoSize = true;
		this.txtDiferencia.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtDiferencia.Location = new System.Drawing.Point(534, 207);
		this.txtDiferencia.Name = "txtDiferencia";
		this.txtDiferencia.Size = new System.Drawing.Size(112, 13);
		this.txtDiferencia.TabIndex = 54;
		this.txtDiferencia.Text = "Diferencia = $0.00";
		this.txtEfectivoCaja.AutoSize = true;
		this.txtEfectivoCaja.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtEfectivoCaja.Location = new System.Drawing.Point(498, 181);
		this.txtEfectivoCaja.Name = "txtEfectivoCaja";
		this.txtEfectivoCaja.Size = new System.Drawing.Size(148, 13);
		this.txtEfectivoCaja.TabIndex = 53;
		this.txtEfectivoCaja.Text = "Efectivo en Caja = $0.00";
		this.groupBox2.Controls.Add((System.Windows.Forms.Control)(object)this.txtUSDCantidad);
		this.groupBox2.Controls.Add(this.labelUSDTotal);
		this.groupBox2.Controls.Add(this.label14);
		this.groupBox2.Controls.Add(this.label22);
		this.groupBox2.Controls.Add((System.Windows.Forms.Control)(object)this.txtUSD_TC);
		this.groupBox2.Location = new System.Drawing.Point(332, 34);
		this.groupBox2.Name = "groupBox2";
		this.groupBox2.Size = new System.Drawing.Size(314, 82);
		this.groupBox2.TabIndex = 40;
		this.groupBox2.TabStop = false;
		this.groupBox2.Text = "USD";
		SpinEdit val11 = this.txtUSDCantidad;
		bits = new int[4];
		((BaseEdit)val11).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtUSDCantidad).Location = new System.Drawing.Point(23, 36);
		((System.Windows.Forms.Control)(object)this.txtUSDCantidad).Name = "txtUSDCantidad";
		((RepositoryItem)this.txtUSDCantidad.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtUSDCantidad.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtUSDCantidad.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtUSDCantidad.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtUSDCantidad).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtUSDCantidad).TabIndex = 0;
		((BaseEdit)this.txtUSDCantidad).EditValueChanged += new System.EventHandler(this.txtUSDCantidad_EditValueChanged);
		this.labelUSDTotal.AutoSize = true;
		this.labelUSDTotal.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.labelUSDTotal.Location = new System.Drawing.Point(185, 39);
		this.labelUSDTotal.Name = "labelUSDTotal";
		this.labelUSDTotal.Size = new System.Drawing.Size(50, 13);
		this.labelUSDTotal.TabIndex = 38;
		this.labelUSDTotal.Text = "= $0.00";
		this.label14.AutoSize = true;
		this.label14.Location = new System.Drawing.Point(101, 20);
		this.label14.Name = "label14";
		this.label14.Size = new System.Drawing.Size(69, 13);
		this.label14.TabIndex = 22;
		this.label14.Text = "Tasa Cambio";
		this.label22.AutoSize = true;
		this.label22.Location = new System.Drawing.Point(23, 20);
		this.label22.Name = "label22";
		this.label22.Size = new System.Drawing.Size(49, 13);
		this.label22.TabIndex = 0;
		this.label22.Text = "Cantidad";
		SpinEdit val12 = this.txtUSD_TC;
		bits = new int[4];
		((BaseEdit)val12).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtUSD_TC).Location = new System.Drawing.Point(104, 36);
		((System.Windows.Forms.Control)(object)this.txtUSD_TC).Name = "txtUSD_TC";
		((RepositoryItem)this.txtUSD_TC.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtUSD_TC.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtUSD_TC.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtUSD_TC.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtUSD_TC).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtUSD_TC).TabIndex = 3;
		((BaseEdit)this.txtUSD_TC).EditValueChanged += new System.EventHandler(this.txtUSD_TC_EditValueChanged);
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bLimpiar);
		this.panel1.Controls.Add(this.bGuardar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.panel1.Location = new System.Drawing.Point(0, 432);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(748, 50);
		this.panel1.TabIndex = 45;
		this.bLimpiar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.bLimpiar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bLimpiar.Image = OptimaVentas.Properties.Resources.Edit_UndoHS;
		this.bLimpiar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bLimpiar.Location = new System.Drawing.Point(12, 10);
		this.bLimpiar.Name = "bLimpiar";
		this.bLimpiar.Size = new System.Drawing.Size(81, 28);
		this.bLimpiar.TabIndex = 17;
		this.bLimpiar.TabStop = false;
		this.bLimpiar.Text = "Limipiar";
		this.bLimpiar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bLimpiar.UseVisualStyleBackColor = true;
		this.bLimpiar.Visible = false;
		this.bLimpiar.Click += new System.EventHandler(this.bLimpiar_Click);
		this.bGuardar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bGuardar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bGuardar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bGuardar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bGuardar.Location = new System.Drawing.Point(651, 10);
		this.bGuardar.Name = "bGuardar";
		this.bGuardar.Size = new System.Drawing.Size(85, 28);
		this.bGuardar.TabIndex = 16;
		this.bGuardar.TabStop = false;
		this.bGuardar.Text = "Guardar";
		this.bGuardar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bGuardar.UseVisualStyleBackColor = true;
		this.bGuardar.Click += new System.EventHandler(this.bGuardar_Click);
		this.bImprimir.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bImprimir.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bImprimir.Image = OptimaVentas.Properties.Resources.print;
		this.bImprimir.Location = new System.Drawing.Point(668, 12);
		this.bImprimir.Name = "bImprimir";
		this.bImprimir.Size = new System.Drawing.Size(68, 56);
		this.bImprimir.TabIndex = 46;
		this.bImprimir.TabStop = false;
		this.bImprimir.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bImprimir.UseVisualStyleBackColor = true;
		this.bImprimir.Click += new System.EventHandler(this.bImprimir_Click);
		this.labelB2000.AutoSize = true;
		this.labelB2000.Location = new System.Drawing.Point(185, 65);
		this.labelB2000.Name = "labelB2000";
		this.labelB2000.Size = new System.Drawing.Size(43, 13);
		this.labelB2000.TabIndex = 55;
		this.labelB2000.Text = "= $0.00";
		((BaseEdit)this.textEdit9).EditValue = "2000";
		((System.Windows.Forms.Control)(object)this.textEdit9).Location = new System.Drawing.Point(26, 62);
		((System.Windows.Forms.Control)(object)this.textEdit9).Name = "textEdit9";
		((RepositoryItem)this.textEdit9.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit9.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit9.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit9).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit9).TabIndex = 54;
		((BaseEdit)this.textEdit9).TabStop = false;
		SpinEdit val13 = this.txtB2000Cant;
		bits = new int[4];
		((BaseEdit)val13).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB2000Cant).Location = new System.Drawing.Point(104, 62);
		((System.Windows.Forms.Control)(object)this.txtB2000Cant).Name = "txtB2000Cant";
		((RepositoryItem)this.txtB2000Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB2000Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB2000Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB2000Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB2000Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB2000Cant).TabIndex = 2;
		((BaseEdit)this.txtB2000Cant).EditValueChanged += new System.EventHandler(this.txtB2000Cant_EditValueChanged);
		this.labelB5000.AutoSize = true;
		this.labelB5000.Location = new System.Drawing.Point(185, 39);
		this.labelB5000.Name = "labelB5000";
		this.labelB5000.Size = new System.Drawing.Size(43, 13);
		this.labelB5000.TabIndex = 58;
		this.labelB5000.Text = "= $0.00";
		((BaseEdit)this.textEdit10).EditValue = "5000";
		((System.Windows.Forms.Control)(object)this.textEdit10).Location = new System.Drawing.Point(26, 36);
		((System.Windows.Forms.Control)(object)this.textEdit10).Name = "textEdit10";
		((RepositoryItem)this.textEdit10.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.textEdit10.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)2;
		((RepositoryItem)this.textEdit10.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.textEdit10).Size = new System.Drawing.Size(72, 20);
		((System.Windows.Forms.Control)(object)this.textEdit10).TabIndex = 57;
		((BaseEdit)this.textEdit10).TabStop = false;
		SpinEdit val14 = this.txtB5000Cant;
		bits = new int[4];
		((BaseEdit)val14).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtB5000Cant).Location = new System.Drawing.Point(104, 36);
		((System.Windows.Forms.Control)(object)this.txtB5000Cant).Name = "txtB5000Cant";
		((RepositoryItem)this.txtB5000Cant.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtB5000Cant.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItemButtonEdit)this.txtB5000Cant.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItemTextEdit)this.txtB5000Cant.Properties).Mask.EditMask = "N00";
		((System.Windows.Forms.Control)(object)this.txtB5000Cant).Size = new System.Drawing.Size(75, 20);
		((System.Windows.Forms.Control)(object)this.txtB5000Cant).TabIndex = 1;
		((BaseEdit)this.txtB5000Cant).EditValueChanged += new System.EventHandler(this.txtB5000Cant_EditValueChanged);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(748, 482);
		base.Controls.Add(this.txtDiferencia);
		base.Controls.Add(this.bImprimir);
		base.Controls.Add(this.txtEfectivoCaja);
		base.Controls.Add(this.panel1);
		base.Controls.Add(this.groupBox2);
		base.Controls.Add(this.groupBox1);
		base.Controls.Add(this.label1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.KeyPreview = true;
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "ArqueoCUP";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Arqueo";
		base.Load += new System.EventHandler(this.LiquidarCUP_Load);
		this.groupBox1.ResumeLayout(false);
		this.groupBox1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.textEdit18.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit16.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit8.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit7.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit6.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit5.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit4.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit3.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit2.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit1.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB1000Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB500Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB200Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB100Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB50Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB20Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB10Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB5Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB3Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB1Cant.Properties).EndInit();
		this.groupBox2.ResumeLayout(false);
		this.groupBox2.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtUSDCantidad.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtUSD_TC.Properties).EndInit();
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.textEdit9.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB2000Cant.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.textEdit10.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtB5000Cant.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
