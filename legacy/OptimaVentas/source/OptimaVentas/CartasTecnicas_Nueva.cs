using System;
using System.ComponentModel;
using System.Data;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.DXErrorProvider;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class CartasTecnicas_Nueva : Form
{
	private int IdCT;

	private AdoFacil Ado1 = new AdoFacil();

	private AdoFacil AdoProd = new AdoFacil();

	private bool Editar = true;

	private IContainer components = null;

	private Label label1;

	private Panel panel1;

	private Button bAceptar;

	private Label label2;

	private TextEdit txtTotalCosto;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem agregarProductoToolStripMenuItem;

	private DXErrorProvider dxErrorProvider1;

	private DataGridView dataGridView1;

	private TextEdit txtNombre;

	private Label label3;

	private Label label4;

	private TextEdit txtPVenta;

	private CheckEdit checkEditActivo;

	public LookUpEdit txtFamilia;

	private Label label6;

	private LookUpEdit txtDpto;

	private Label label7;

	private TextEdit txtCodigo;

	private Label label5;

	private Button bImportarCT;

	private Label label9;

	public LookUpEdit txtPrinter;

	private DataGridViewTextBoxColumn Codigo;

	private DataGridViewTextBoxColumn Nombre;

	private DataGridViewTextBoxColumn UM;

	private DataGridViewTextBoxColumn PCosto;

	private DataGridViewTextBoxColumn Cantidad;

	private DataGridViewTextBoxColumn Importe;

	private DataGridViewTextBoxColumn Rebajar;

	private DataGridViewTextBoxColumn IdDpto;

	private GroupBox groupBox1;

	private RadioButton radioButtonPorciento;

	private RadioButton radioButtonUnidad;

	public TextEdit txtSalarioPorciento;

	public TextEdit txtSalarioUnidad;

	private CheckEdit checkEditCocina;

	private Button buttonScan;

	private Button bAsociados;

	public CartasTecnicas_Nueva(int IdCTP)
	{
		InitializeComponent();
		IdCT = IdCTP;
	}

	private void CartasTecnicas_Nueva_Load(object sender, EventArgs e)
	{
		AdoProd.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Departamentos ORDER BY IdDpto";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDpto.Properties).ValueMember = "IdDpto";
		Ado1.SelecionSQL = "SELECT * FROM Familias ORDER BY IdFamilia";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtFamilia.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtFamilia.Properties).DisplayMember = "Familia";
		((RepositoryItemLookUpEditBase)txtFamilia.Properties).ValueMember = "IdFamilia";
		DataTable dataTable = new DataTable("Printer");
		dataTable.Columns.Add("Id");
		dataTable.Columns.Add("Nombre");
		dataTable.Rows.Add("0", "0 - No");
		dataTable.Rows.Add("1", "1 - Pizzeria");
		dataTable.Rows.Add("2", "2 - Cocina");
		((RepositoryItemLookUpEditBase)txtPrinter.Properties).DataSource = dataTable;
		((RepositoryItemLookUpEditBase)txtPrinter.Properties).DisplayMember = "Nombre";
		((RepositoryItemLookUpEditBase)txtPrinter.Properties).ValueMember = "Id";
		Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas WHERE IdCartaTecnica=" + IdCT;
		Ado1.Inicializar();
		if (IdCT == 0)
		{
			((BaseEdit)checkEditActivo).EditValue = true;
			((BaseEdit)txtPrinter).EditValue = "0";
			((BaseEdit)txtDpto).EditValue = 1;
			bAsociados.Enabled = false;
			AdoProd.SelecionSQL = "SELECT MAX(Codigo) AS Ultimo FROM CartasTecnicas";
			AdoProd.Inicializar();
			if (AdoProd.Registro("Ultimo") == "")
			{
				((Control)(object)txtCodigo).Text = "000001";
			}
			else
			{
				((Control)(object)txtCodigo).Text = (Convert.ToInt32(AdoProd.Registro("Ultimo")) + 1).ToString("D6");
			}
			return;
		}
		((Control)(object)txtCodigo).Text = Ado1.Registro("Codigo");
		((BaseEdit)txtDpto).EditValue = Convert.ToInt32(Ado1.Registro("Departamento"));
		((BaseEdit)txtFamilia).EditValue = Convert.ToInt16(Ado1.Registro("Familia"));
		((Control)(object)txtNombre).Text = Ado1.Registro("Nombre");
		((BaseEdit)txtPrinter).EditValue = Ado1.Registro("Printer");
		((BaseEdit)txtPVenta).EditValue = Convert.ToDecimal(Ado1.Registro("PVenta"));
		((BaseEdit)txtSalarioUnidad).EditValue = Convert.ToDecimal(Ado1.Registro("SalarioUnidad"));
		((BaseEdit)txtSalarioPorciento).EditValue = Convert.ToDecimal(Ado1.Registro("SalarioPorciento"));
		((BaseEdit)checkEditActivo).EditValue = Convert.ToBoolean(Ado1.Registro("Activa"));
		((BaseEdit)checkEditCocina).EditValue = Convert.ToBoolean(Ado1.Registro("Cocina"));
		if (Convert.ToDecimal(((BaseEdit)txtSalarioPorciento).EditValue) > 0m)
		{
			radioButtonPorciento.Checked = true;
		}
		AdoProd.SelecionSQL = "SELECT CartasTecnicas_Detalle.Codigo, Productos.Nombre, UM.UM AS Unidad, CartasTecnicas_Detalle.Cantidad, Productos.PCosto, Departamentos.Departamento, CartasTecnicas_Detalle.Departamento AS IdDpto\r\n                                        FROM Departamentos INNER JOIN (UM INNER JOIN (Productos INNER JOIN CartasTecnicas_Detalle ON Productos.Codigo = CartasTecnicas_Detalle.Codigo) ON UM.IdUM = Productos.UM) ON Departamentos.IdDpto = CartasTecnicas_Detalle.Departamento\r\n                                        WHERE (((CartasTecnicas_Detalle.IdCartaTecnica)=" + IdCT + "))";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"], AdoProd.Tabla.Rows[i]["Nombre"], AdoProd.Tabla.Rows[i]["Unidad"], Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Cantidad"]), 0, AdoProd.Tabla.Rows[i]["Departamento"], Convert.ToInt32(AdoProd.Tabla.Rows[i]["IdDpto"]));
		}
		CalcularTotales();
	}

	private void CalcularTotales()
	{
		decimal num = 0m;
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			dataGridView1.Rows[i].Cells["Importe"].Value = Convert.ToDecimal(dataGridView1.Rows[i].Cells["PCosto"].Value) * Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value);
			num += Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value.ToString());
		}
		((BaseEdit)txtTotalCosto).EditValue = num;
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
		bool flag = true;
		if (((BaseEdit)txtCodigo).EditValue == null || ((BaseEdit)txtCodigo).EditValue.ToString().Length < 6)
		{
			dxErrorProvider1.SetError((Control)(object)txtCodigo, "El Código tiene que tener 6 digitos");
			flag = false;
		}
		if (Convert.ToInt32(((BaseEdit)txtDpto).EditValue) == 0)
		{
			dxErrorProvider1.SetError((Control)(object)txtDpto, "Selecione el Departamento en donde se vende esta Carta Técnica");
			flag = false;
		}
		if (Convert.ToInt32(((BaseEdit)txtFamilia).EditValue) == 0)
		{
			dxErrorProvider1.SetError((Control)(object)txtFamilia, "Selecione la Familia a la que pertenece esta Carta Técnica");
			flag = false;
		}
		if (((Control)(object)txtNombre).Text.Trim() == "")
		{
			dxErrorProvider1.SetError((Control)(object)txtNombre, "Teclee el Nombre de esta Carta Técnica");
			flag = false;
		}
		if (Convert.ToDecimal(((BaseEdit)txtPVenta).EditValue) <= 0m)
		{
			dxErrorProvider1.SetError((Control)(object)txtPVenta, "Teclee el Precio de Venta no puede ser menor o igual que cero");
			flag = false;
		}
		if (dataGridView1.Rows.Count == 0)
		{
			MessageBox.Show("No hay Productos que guardar", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
			return;
		}
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			if (Convert.ToDouble(dataGridView1.Rows[i].Cells["Cantidad"].Value) <= 0.0)
			{
				MessageBox.Show("Ningún producto puede tener una cantidad menor o igual que cero", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
				return;
			}
		}
		if (!flag)
		{
			return;
		}
		Ado1.SelecionSQL = "SELECT IdCartaTecnica FROM CartasTecnicas WHERE Codigo='" + ((Control)(object)txtCodigo).Text.Trim() + "' AND IdCartaTecnica<>" + IdCT;
		Ado1.Inicializar();
		if (Ado1.CantRegistro > 0)
		{
			MessageBox.Show("Ya existe una Carta Técnica con este código", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
			return;
		}
		Ado1.SelecionSQL = "SELECT IdCartaTecnica FROM CartasTecnicas_Asociadas WHERE Codigo='" + ((BaseEdit)txtCodigo).EditValue.ToString() + "'";
		Ado1.Inicializar();
		if (Ado1.CantRegistro > 0)
		{
			MessageBox.Show("Este Código ya se usó en un Código Asociado", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
			return;
		}
		Ado1.SelecionSQL = "SELECT Nombre FROM CartasTecnicas WHERE Nombre='" + ((Control)(object)txtNombre).Text.Trim() + "' AND IdCartaTecnica<>" + IdCT;
		Ado1.Inicializar();
		if (Ado1.CantRegistro > 0)
		{
			MessageBox.Show("Este Nombre ya se usó en otra Carta Técnica", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
			return;
		}
		Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas WHERE IdCartaTecnica=" + IdCT;
		Ado1.Inicializar();
		if (IdCT == 0)
		{
			Ado1.Nuevo();
		}
		Ado1.Registro("Codigo", ((Control)(object)txtCodigo).Text.Trim());
		Ado1.Registro("Departamento", ((BaseEdit)txtDpto).EditValue.ToString());
		Ado1.Registro("Familia", ((BaseEdit)txtFamilia).EditValue.ToString());
		Ado1.Registro("Nombre", ((Control)(object)txtNombre).Text.Trim());
		Ado1.Registro("PVenta", ((BaseEdit)txtPVenta).EditValue.ToString());
		Ado1.Registro("Printer", ((BaseEdit)txtPrinter).EditValue.ToString());
		if (radioButtonUnidad.Checked)
		{
			Ado1.Registro("SalarioUnidad", ((BaseEdit)txtSalarioUnidad).EditValue.ToString());
			Ado1.Registro("SalarioPorciento", "0");
		}
		else
		{
			Ado1.Registro("SalarioUnidad", "0");
			Ado1.Registro("SalarioPorciento", ((BaseEdit)txtSalarioPorciento).EditValue.ToString());
		}
		Ado1.Registro("Activa", ((BaseEdit)checkEditActivo).EditValue.ToString());
		Ado1.Registro("Cocina", ((BaseEdit)checkEditCocina).EditValue.ToString());
		Ado1.Salvar();
		if (IdCT == 0)
		{
			Ado1.SelecionSQL = "SELECT MAX(IdCartaTecnica) AS Ultima FROM CartasTecnicas";
			Ado1.Inicializar();
			IdCT = Convert.ToInt32(Ado1.Registro(0));
		}
		Ado1.SelecionSQL = "DELETE FROM CartasTecnicas_Detalle WHERE IdCartaTecnica=" + IdCT;
		Ado1.Inicializar();
		Ado1.SelecionSQL = "SELECT * FROM CartasTecnicas_Detalle WHERE IdCartaTecnica=" + IdCT;
		Ado1.Inicializar_NoKey();
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			Ado1.Nuevo();
			Ado1.Registro("IdCartaTecnica", IdCT.ToString());
			Ado1.Registro("Departamento", dataGridView1.Rows[i].Cells["IdDpto"].Value.ToString());
			Ado1.Registro("Codigo", dataGridView1.Rows[i].Cells["Codigo"].Value.ToString());
			Ado1.Registro("Cantidad", dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
			Ado1.SalvarMemoria();
		}
		Ado1.ActualizarCambios();
		DialogResult = DialogResult.OK;
	}

	private void CartasTecnicas_Nueva_FormClosing(object sender, FormClosingEventArgs e)
	{
		if (IdCT == 0 && dataGridView1.Rows.Count > 0 && MessageBox.Show("¿ Está seguro que desea salir sin guardar la Carta Técnica ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.No)
		{
			e.Cancel = true;
		}
	}

	private void dataGridView1_KeyDown(object sender, KeyEventArgs e)
	{
		if (Editar && e.KeyCode == Keys.Return)
		{
			agregarProductoToolStripMenuItem_Click(sender, e);
		}
	}

	private void agregarProductoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Agregar_Productos agregar_Productos = new Agregar_Productos(DestinoP: true, Convert.ToInt32(((BaseEdit)txtDpto).EditValue));
		if (agregar_Productos.ShowDialog() == DialogResult.OK)
		{
			AdoProd.SelecionSQL = "SELECT UM, PCosto FROM ConsultaProductos WHERE Codigo=" + ((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString();
			AdoProd.Inicializar();
			decimal num = Convert.ToDecimal(AdoProd.Registro("PCosto"));
			dataGridView1.Rows.Add(((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString(), ((Control)(object)agregar_Productos.txtProducto).Text, AdoProd.Registro("UM"), num, Convert.ToDecimal(((BaseEdit)agregar_Productos.txtCantidad).EditValue), 0, ((Control)(object)agregar_Productos.txtDpto).Text, Convert.ToInt32(((BaseEdit)agregar_Productos.txtDpto).EditValue));
			CalcularTotales();
		}
	}

	private void dataGridView1_CellValueChanged(object sender, DataGridViewCellEventArgs e)
	{
		if (dataGridView1.Rows.Count <= 0)
		{
			return;
		}
		if (e.ColumnIndex == 4)
		{
			try
			{
				dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = Math.Round(Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value), 8);
				if (Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value) < 0m)
				{
					dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 0;
				}
			}
			catch
			{
				dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 0;
			}
		}
		dataGridView1.Rows[e.RowIndex].Cells["Importe"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["PCosto"].Value) * Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value);
		CalcularTotales();
	}

	private void dataGridView1_UserDeletedRow(object sender, DataGridViewRowEventArgs e)
	{
		CalcularTotales();
	}

	private void bImportarCT_Click(object sender, EventArgs e)
	{
		Agregar_CartaTecnica agregar_CartaTecnica = new Agregar_CartaTecnica(ImportarP: true);
		if (agregar_CartaTecnica.ShowDialog() == DialogResult.OK)
		{
			AdoProd.SelecionSQL = "SELECT CartasTecnicas_Detalle.Codigo, ConsultaProductos.Nombre, ConsultaProductos.UM AS Unidad, CartasTecnicas_Detalle.Cantidad/1 AS Cant, ConsultaProductos.PCosto, Departamentos.Departamento, CartasTecnicas_Detalle.Departamento AS IdDpto\r\n                                        FROM CartasTecnicas INNER JOIN (Departamentos INNER JOIN (ConsultaProductos INNER JOIN CartasTecnicas_Detalle ON ConsultaProductos.Codigo = CartasTecnicas_Detalle.Codigo) ON Departamentos.IdDpto = CartasTecnicas_Detalle.Departamento) ON CartasTecnicas.IdCartaTecnica = CartasTecnicas_Detalle.IdCartaTecnica\r\n                                        WHERE (((CartasTecnicas.IdCartaTecnica)=" + ((BaseEdit)agregar_CartaTecnica.txtCartaTecnica).EditValue.ToString() + "))";
			AdoProd.Inicializar();
			for (int i = 0; i < AdoProd.CantRegistro; i++)
			{
				dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"], AdoProd.Tabla.Rows[i]["Nombre"], AdoProd.Tabla.Rows[i]["Unidad"], Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Cant"]) * Convert.ToDecimal(((BaseEdit)agregar_CartaTecnica.txtCantidad).EditValue), 0, AdoProd.Tabla.Rows[i]["Departamento"], Convert.ToInt32(AdoProd.Tabla.Rows[i]["IdDpto"]));
			}
			CalcularTotales();
		}
	}

	private void radioButtonUnidad_CheckedChanged(object sender, EventArgs e)
	{
		((Control)(object)txtSalarioUnidad).Enabled = radioButtonUnidad.Checked;
		((Control)(object)txtSalarioPorciento).Enabled = !radioButtonUnidad.Checked;
	}

	private void bAsociados_Click(object sender, EventArgs e)
	{
		CartasTecnicas_Asociadas cartasTecnicas_Asociadas = new CartasTecnicas_Asociadas(IdCT);
		cartasTecnicas_Asociadas.ShowDialog();
	}

	private void buttonScan_Click(object sender, EventArgs e)
	{
		txtCodigo.Properties.Mask.MaskType = (MaskType)0;
		((BaseEdit)txtCodigo).EditValue = null;
		((Control)(object)txtCodigo).Focus();
	}

	private void txtCodigo_KeyDown(object sender, KeyEventArgs e)
	{
		if (e.KeyCode == Keys.Return && ((Control)(object)txtCodigo).Text.Trim() != "")
		{
			string text = ((Control)(object)txtCodigo).Text.Trim();
			if (text.Length > 6)
			{
				((BaseEdit)txtCodigo).EditValue = text.Substring(text.Length - 6, 6);
				txtCodigo.Properties.Mask.MaskType = (MaskType)6;
				txtCodigo.Properties.Mask.EditMask = "999999";
			}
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
		//IL_0071: Unknown result type (might be due to invalid IL or missing references)
		//IL_007b: Expected Obj, but got Unknown
		//IL_0082: Unknown result type (might be due to invalid IL or missing references)
		//IL_008c: Expected Obj, but got Unknown
		//IL_00f0: Unknown result type (might be due to invalid IL or missing references)
		//IL_00fa: Expected Obj, but got Unknown
		//IL_0111: Unknown result type (might be due to invalid IL or missing references)
		//IL_011b: Expected Obj, but got Unknown
		//IL_011c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0126: Expected Obj, but got Unknown
		//IL_0127: Unknown result type (might be due to invalid IL or missing references)
		//IL_0131: Expected Obj, but got Unknown
		//IL_013d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0147: Expected Obj, but got Unknown
		//IL_0153: Unknown result type (might be due to invalid IL or missing references)
		//IL_015d: Expected Obj, but got Unknown
		//IL_017f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0189: Expected Obj, but got Unknown
		//IL_0195: Unknown result type (might be due to invalid IL or missing references)
		//IL_019f: Expected Obj, but got Unknown
		//IL_01a0: Unknown result type (might be due to invalid IL or missing references)
		//IL_01aa: Expected Obj, but got Unknown
		//IL_01c1: Unknown result type (might be due to invalid IL or missing references)
		//IL_01cb: Expected Obj, but got Unknown
		//IL_0f0d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0f13: Expected Obj, but got Unknown
		//IL_0f41: Unknown result type (might be due to invalid IL or missing references)
		//IL_0f47: Expected Obj, but got Unknown
		//IL_0f54: Unknown result type (might be due to invalid IL or missing references)
		//IL_0f5a: Expected Obj, but got Unknown
		//IL_106b: Unknown result type (might be due to invalid IL or missing references)
		//IL_1071: Expected Obj, but got Unknown
		//IL_109e: Unknown result type (might be due to invalid IL or missing references)
		//IL_10a4: Expected Obj, but got Unknown
		//IL_1425: Unknown result type (might be due to invalid IL or missing references)
		//IL_142b: Expected Obj, but got Unknown
		//IL_1458: Unknown result type (might be due to invalid IL or missing references)
		//IL_145e: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle2 = new System.Windows.Forms.DataGridViewCellStyle();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.CartasTecnicas_Nueva));
		this.label1 = new System.Windows.Forms.Label();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.agregarProductoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label2 = new System.Windows.Forms.Label();
		this.txtTotalCosto = new TextEdit();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.dataGridView1 = new System.Windows.Forms.DataGridView();
		this.Codigo = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Nombre = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.UM = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.PCosto = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Cantidad = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Importe = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Rebajar = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.IdDpto = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.txtNombre = new TextEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.label4 = new System.Windows.Forms.Label();
		this.txtPVenta = new TextEdit();
		this.checkEditActivo = new CheckEdit();
		this.txtFamilia = new LookUpEdit();
		this.label6 = new System.Windows.Forms.Label();
		this.txtDpto = new LookUpEdit();
		this.label7 = new System.Windows.Forms.Label();
		this.txtCodigo = new TextEdit();
		this.label5 = new System.Windows.Forms.Label();
		this.bImportarCT = new System.Windows.Forms.Button();
		this.label9 = new System.Windows.Forms.Label();
		this.txtPrinter = new LookUpEdit();
		this.groupBox1 = new System.Windows.Forms.GroupBox();
		this.txtSalarioPorciento = new TextEdit();
		this.txtSalarioUnidad = new TextEdit();
		this.radioButtonPorciento = new System.Windows.Forms.RadioButton();
		this.radioButtonUnidad = new System.Windows.Forms.RadioButton();
		this.checkEditCocina = new CheckEdit();
		this.buttonScan = new System.Windows.Forms.Button();
		this.bAsociados = new System.Windows.Forms.Button();
		this.contextMenuStrip1.SuspendLayout();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtTotalCosto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtNombre.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtPVenta.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditActivo.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFamilia.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtCodigo.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtPrinter.Properties).BeginInit();
		this.groupBox1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtSalarioPorciento.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtSalarioUnidad.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditCocina.Properties).BeginInit();
		base.SuspendLayout();
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(13, 126);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(44, 13);
		this.label1.TabIndex = 7;
		this.label1.Text = "Nombre";
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[1] { this.agregarProductoToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(211, 26);
		this.agregarProductoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.agregarProductoToolStripMenuItem.Name = "agregarProductoToolStripMenuItem";
		this.agregarProductoToolStripMenuItem.ShortcutKeyDisplayString = "[Enter]";
		this.agregarProductoToolStripMenuItem.Size = new System.Drawing.Size(210, 22);
		this.agregarProductoToolStripMenuItem.Text = "Agregar producto";
		this.agregarProductoToolStripMenuItem.Click += new System.EventHandler(this.agregarProductoToolStripMenuItem_Click);
		this.panel1.BackColor = System.Drawing.Color.Silver;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 624);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(954, 47);
		this.panel1.TabIndex = 20;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(857, 9);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(85, 28);
		this.bAceptar.TabIndex = 21;
		this.bAceptar.Text = "Guardar";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.label2.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(782, 565);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(61, 13);
		this.label2.TabIndex = 15;
		this.label2.Text = "Costo Total";
		((System.Windows.Forms.Control)(object)this.txtTotalCosto).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		TextEdit val = this.txtTotalCosto;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtTotalCosto).Location = new System.Drawing.Point(849, 560);
		((System.Windows.Forms.Control)(object)this.txtTotalCosto).Name = "txtTotalCosto";
		((RepositoryItem)this.txtTotalCosto.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtTotalCosto.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtTotalCosto.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtTotalCosto.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtTotalCosto.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtTotalCosto.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		((RepositoryItem)this.txtTotalCosto.Properties).DisplayFormat.FormatString = "c";
		((RepositoryItem)this.txtTotalCosto.Properties).DisplayFormat.FormatType = (FormatType)1;
		((RepositoryItem)this.txtTotalCosto.Properties).EditFormat.FormatString = "c";
		((RepositoryItem)this.txtTotalCosto.Properties).EditFormat.FormatType = (FormatType)1;
		this.txtTotalCosto.Properties.Mask.EditMask = "c";
		this.txtTotalCosto.Properties.Mask.MaskType = (MaskType)3;
		this.txtTotalCosto.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtTotalCosto.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtTotalCosto).Size = new System.Drawing.Size(93, 22);
		((System.Windows.Forms.Control)(object)this.txtTotalCosto).TabIndex = 14;
		((BaseEdit)this.txtTotalCosto).TabStop = false;
		this.dxErrorProvider1.ContainerControl = this;
		this.dataGridView1.AllowUserToAddRows = false;
		this.dataGridView1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.dataGridView1.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
		this.dataGridView1.Columns.AddRange(this.Codigo, this.Nombre, this.UM, this.PCosto, this.Cantidad, this.Importe, this.Rebajar, this.IdDpto);
		this.dataGridView1.ContextMenuStrip = this.contextMenuStrip1;
		this.dataGridView1.EditMode = System.Windows.Forms.DataGridViewEditMode.EditOnEnter;
		this.dataGridView1.Location = new System.Drawing.Point(12, 195);
		this.dataGridView1.Name = "dataGridView1";
		this.dataGridView1.Size = new System.Drawing.Size(930, 359);
		this.dataGridView1.TabIndex = 10;
		this.dataGridView1.CellValueChanged += new System.Windows.Forms.DataGridViewCellEventHandler(this.dataGridView1_CellValueChanged);
		this.dataGridView1.UserDeletedRow += new System.Windows.Forms.DataGridViewRowEventHandler(this.dataGridView1_UserDeletedRow);
		this.dataGridView1.KeyDown += new System.Windows.Forms.KeyEventHandler(this.dataGridView1_KeyDown);
		this.Codigo.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		this.Codigo.HeaderText = "Código";
		this.Codigo.Name = "Codigo";
		this.Codigo.ReadOnly = true;
		this.Codigo.Width = 65;
		this.Nombre.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.Fill;
		this.Nombre.HeaderText = "Descripción";
		this.Nombre.Name = "Nombre";
		this.Nombre.ReadOnly = true;
		this.UM.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		this.UM.HeaderText = "UM";
		this.UM.Name = "UM";
		this.UM.ReadOnly = true;
		this.UM.Width = 49;
		this.PCosto.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle.Format = "c";
		this.PCosto.DefaultCellStyle = dataGridViewCellStyle;
		this.PCosto.HeaderText = "PCosto";
		this.PCosto.Name = "PCosto";
		this.PCosto.ReadOnly = true;
		this.PCosto.Width = 66;
		this.Cantidad.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		this.Cantidad.HeaderText = "Cantidad";
		this.Cantidad.Name = "Cantidad";
		this.Cantidad.Width = 74;
		this.Importe.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle2.Format = "c4";
		this.Importe.DefaultCellStyle = dataGridViewCellStyle2;
		this.Importe.HeaderText = "Importe";
		this.Importe.Name = "Importe";
		this.Importe.ReadOnly = true;
		this.Importe.Width = 67;
		this.Rebajar.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		this.Rebajar.HeaderText = "Rebajar de";
		this.Rebajar.Name = "Rebajar";
		this.Rebajar.ReadOnly = true;
		this.Rebajar.Width = 84;
		this.IdDpto.HeaderText = "IdDpto";
		this.IdDpto.Name = "IdDpto";
		this.IdDpto.ReadOnly = true;
		this.IdDpto.Visible = false;
		((System.Windows.Forms.Control)(object)this.txtNombre).Location = new System.Drawing.Point(12, 142);
		((System.Windows.Forms.Control)(object)this.txtNombre).Name = "txtNombre";
		this.txtNombre.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		((System.Windows.Forms.Control)(object)this.txtNombre).Size = new System.Drawing.Size(369, 20);
		((System.Windows.Forms.Control)(object)this.txtNombre).TabIndex = 5;
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(13, 179);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(140, 13);
		this.label3.TabIndex = 18;
		this.label3.Text = "Productos que la componen";
		this.label4.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(760, 593);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(83, 13);
		this.label4.TabIndex = 20;
		this.label4.Text = "Precio de Venta";
		((System.Windows.Forms.Control)(object)this.txtPVenta).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		TextEdit val2 = this.txtPVenta;
		bits = new int[4];
		((BaseEdit)val2).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtPVenta).Location = new System.Drawing.Point(849, 588);
		((System.Windows.Forms.Control)(object)this.txtPVenta).Name = "txtPVenta";
		((RepositoryItem)this.txtPVenta.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtPVenta.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtPVenta.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtPVenta.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtPVenta.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtPVenta.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtPVenta.Properties.Mask.EditMask = "c";
		this.txtPVenta.Properties.Mask.MaskType = (MaskType)3;
		this.txtPVenta.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtPVenta).Size = new System.Drawing.Size(93, 22);
		((System.Windows.Forms.Control)(object)this.txtPVenta).TabIndex = 15;
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Location = new System.Drawing.Point(880, 12);
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Name = "checkEditActivo";
		this.checkEditActivo.Properties.Caption = "Activa";
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Size = new System.Drawing.Size(60, 19);
		((System.Windows.Forms.Control)(object)this.checkEditActivo).TabIndex = 21;
		((BaseEdit)this.checkEditActivo).TabStop = false;
		((System.Windows.Forms.Control)(object)this.txtFamilia).Location = new System.Drawing.Point(13, 103);
		((System.Windows.Forms.Control)(object)this.txtFamilia).Name = "txtFamilia";
		((RepositoryItemButtonEdit)this.txtFamilia.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtFamilia.Properties.Columns.AddRange(new LookUpColumnInfo[2]
		{
			new LookUpColumnInfo("IdFamilia", 5, "IdFamilia"),
			new LookUpColumnInfo("Familia", "Familia")
		});
		((RepositoryItem)this.txtFamilia.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtFamilia.Properties).ShowFooter = false;
		this.txtFamilia.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtFamilia).Size = new System.Drawing.Size(224, 20);
		((System.Windows.Forms.Control)(object)this.txtFamilia).TabIndex = 3;
		this.label6.AutoSize = true;
		this.label6.Location = new System.Drawing.Point(13, 87);
		this.label6.Name = "label6";
		this.label6.Size = new System.Drawing.Size(39, 13);
		this.label6.TabIndex = 24;
		this.label6.Text = "Familia";
		((System.Windows.Forms.Control)(object)this.txtDpto).Location = new System.Drawing.Point(13, 64);
		((System.Windows.Forms.Control)(object)this.txtDpto).Name = "txtDpto";
		((RepositoryItemButtonEdit)this.txtDpto.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtDpto.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Departamento", "Departamento")
		});
		((RepositoryItem)this.txtDpto.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtDpto.Properties).ShowFooter = false;
		this.txtDpto.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(224, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 1;
		this.label7.AutoSize = true;
		this.label7.Location = new System.Drawing.Point(13, 48);
		this.label7.Name = "label7";
		this.label7.Size = new System.Drawing.Size(74, 13);
		this.label7.TabIndex = 25;
		this.label7.Text = "Departamento";
		((System.Windows.Forms.Control)(object)this.txtCodigo).Location = new System.Drawing.Point(13, 25);
		((System.Windows.Forms.Control)(object)this.txtCodigo).Name = "txtCodigo";
		this.txtCodigo.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		this.txtCodigo.Properties.Mask.EditMask = "999999";
		this.txtCodigo.Properties.Mask.MaskType = (MaskType)6;
		((System.Windows.Forms.Control)(object)this.txtCodigo).Size = new System.Drawing.Size(224, 20);
		((System.Windows.Forms.Control)(object)this.txtCodigo).TabIndex = 0;
		((System.Windows.Forms.Control)(object)this.txtCodigo).KeyDown += new System.Windows.Forms.KeyEventHandler(this.txtCodigo_KeyDown);
		this.label5.AutoSize = true;
		this.label5.Location = new System.Drawing.Point(13, 9);
		this.label5.Name = "label5";
		this.label5.Size = new System.Drawing.Size(40, 13);
		this.label5.TabIndex = 27;
		this.label5.Text = "Código";
		this.bImportarCT.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bImportarCT.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.bImportarCT.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bImportarCT.Location = new System.Drawing.Point(816, 161);
		this.bImportarCT.Name = "bImportarCT";
		this.bImportarCT.Size = new System.Drawing.Size(126, 28);
		this.bImportarCT.TabIndex = 33;
		this.bImportarCT.TabStop = false;
		this.bImportarCT.Text = "Importar Productos";
		this.bImportarCT.UseVisualStyleBackColor = true;
		this.bImportarCT.Click += new System.EventHandler(this.bImportarCT_Click);
		this.label9.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.label9.AutoSize = true;
		this.label9.Location = new System.Drawing.Point(905, 103);
		this.label9.Name = "label9";
		this.label9.Size = new System.Drawing.Size(35, 13);
		this.label9.TabIndex = 45;
		this.label9.Text = "KPrint";
		this.label9.Visible = false;
		((System.Windows.Forms.Control)(object)this.txtPrinter).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.txtPrinter).Location = new System.Drawing.Point(849, 119);
		((System.Windows.Forms.Control)(object)this.txtPrinter).Name = "txtPrinter";
		((RepositoryItemButtonEdit)this.txtPrinter.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtPrinter.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Nombre", "Nombre")
		});
		((RepositoryItem)this.txtPrinter.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtPrinter.Properties).ShowFooter = false;
		this.txtPrinter.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtPrinter).Size = new System.Drawing.Size(93, 20);
		((System.Windows.Forms.Control)(object)this.txtPrinter).TabIndex = 44;
		((BaseEdit)this.txtPrinter).TabStop = false;
		((System.Windows.Forms.Control)(object)this.txtPrinter).Visible = false;
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtSalarioPorciento);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtSalarioUnidad);
		this.groupBox1.Controls.Add(this.radioButtonPorciento);
		this.groupBox1.Controls.Add(this.radioButtonUnidad);
		this.groupBox1.Location = new System.Drawing.Point(467, 12);
		this.groupBox1.Name = "groupBox1";
		this.groupBox1.Size = new System.Drawing.Size(195, 80);
		this.groupBox1.TabIndex = 46;
		this.groupBox1.TabStop = false;
		this.groupBox1.Text = "Configuración de Salario";
		((BaseEdit)this.txtSalarioPorciento).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtSalarioPorciento).Enabled = false;
		((System.Windows.Forms.Control)(object)this.txtSalarioPorciento).Location = new System.Drawing.Point(104, 46);
		((System.Windows.Forms.Control)(object)this.txtSalarioPorciento).Name = "txtSalarioPorciento";
		this.txtSalarioPorciento.Properties.Mask.EditMask = "n2";
		this.txtSalarioPorciento.Properties.Mask.MaskType = (MaskType)3;
		this.txtSalarioPorciento.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtSalarioPorciento).Size = new System.Drawing.Size(77, 20);
		((System.Windows.Forms.Control)(object)this.txtSalarioPorciento).TabIndex = 9;
		((BaseEdit)this.txtSalarioUnidad).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtSalarioUnidad).Location = new System.Drawing.Point(16, 46);
		((System.Windows.Forms.Control)(object)this.txtSalarioUnidad).Name = "txtSalarioUnidad";
		this.txtSalarioUnidad.Properties.Mask.EditMask = "n2";
		this.txtSalarioUnidad.Properties.Mask.MaskType = (MaskType)3;
		this.txtSalarioUnidad.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtSalarioUnidad).Size = new System.Drawing.Size(77, 20);
		((System.Windows.Forms.Control)(object)this.txtSalarioUnidad).TabIndex = 8;
		this.radioButtonPorciento.AutoSize = true;
		this.radioButtonPorciento.Location = new System.Drawing.Point(99, 23);
		this.radioButtonPorciento.Name = "radioButtonPorciento";
		this.radioButtonPorciento.Size = new System.Drawing.Size(88, 17);
		this.radioButtonPorciento.TabIndex = 1;
		this.radioButtonPorciento.Text = "por Porciento";
		this.radioButtonPorciento.UseVisualStyleBackColor = true;
		this.radioButtonUnidad.AutoSize = true;
		this.radioButtonUnidad.Checked = true;
		this.radioButtonUnidad.Location = new System.Drawing.Point(16, 23);
		this.radioButtonUnidad.Name = "radioButtonUnidad";
		this.radioButtonUnidad.Size = new System.Drawing.Size(77, 17);
		this.radioButtonUnidad.TabIndex = 0;
		this.radioButtonUnidad.TabStop = true;
		this.radioButtonUnidad.Text = "por Unidad";
		this.radioButtonUnidad.UseVisualStyleBackColor = true;
		this.radioButtonUnidad.CheckedChanged += new System.EventHandler(this.radioButtonUnidad_CheckedChanged);
		((System.Windows.Forms.Control)(object)this.checkEditCocina).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditCocina).Location = new System.Drawing.Point(836, 37);
		((System.Windows.Forms.Control)(object)this.checkEditCocina).Name = "checkEditCocina";
		this.checkEditCocina.Properties.Caption = "Enviar a Cocina";
		((System.Windows.Forms.Control)(object)this.checkEditCocina).Size = new System.Drawing.Size(101, 19);
		((System.Windows.Forms.Control)(object)this.checkEditCocina).TabIndex = 47;
		((BaseEdit)this.checkEditCocina).TabStop = false;
		((System.Windows.Forms.Control)(object)this.checkEditCocina).Visible = false;
		this.buttonScan.Location = new System.Drawing.Point(243, 23);
		this.buttonScan.Name = "buttonScan";
		this.buttonScan.Size = new System.Drawing.Size(46, 23);
		this.buttonScan.TabIndex = 49;
		this.buttonScan.Text = "scan";
		this.buttonScan.UseVisualStyleBackColor = true;
		this.buttonScan.Click += new System.EventHandler(this.buttonScan_Click);
		this.bAsociados.Location = new System.Drawing.Point(672, 140);
		this.bAsociados.Name = "bAsociados";
		this.bAsociados.Size = new System.Drawing.Size(67, 23);
		this.bAsociados.TabIndex = 48;
		this.bAsociados.TabStop = false;
		this.bAsociados.Text = "Asociados";
		this.bAsociados.UseVisualStyleBackColor = true;
		this.bAsociados.Visible = false;
		this.bAsociados.Click += new System.EventHandler(this.bAsociados_Click);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(954, 671);
		base.Controls.Add(this.buttonScan);
		base.Controls.Add(this.bAsociados);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditCocina);
		base.Controls.Add(this.groupBox1);
		base.Controls.Add(this.label9);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtPrinter);
		base.Controls.Add(this.bImportarCT);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCodigo);
		base.Controls.Add(this.label5);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		base.Controls.Add(this.label7);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtFamilia);
		base.Controls.Add(this.label6);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditActivo);
		base.Controls.Add(this.label4);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtPVenta);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtNombre);
		base.Controls.Add(this.dataGridView1);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtTotalCosto);
		base.Controls.Add(this.panel1);
		base.Controls.Add(this.label1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "CartasTecnicas_Nueva";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Cartas Técnicas - Nueva";
		base.FormClosing += new System.Windows.Forms.FormClosingEventHandler(this.CartasTecnicas_Nueva_FormClosing);
		base.Load += new System.EventHandler(this.CartasTecnicas_Nueva_Load);
		this.contextMenuStrip1.ResumeLayout(false);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtTotalCosto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtNombre.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtPVenta.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditActivo.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFamilia.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtCodigo.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtPrinter.Properties).EndInit();
		this.groupBox1.ResumeLayout(false);
		this.groupBox1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtSalarioPorciento.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtSalarioUnidad.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditCocina.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
