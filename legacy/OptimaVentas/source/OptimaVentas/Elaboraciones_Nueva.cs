using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.DXErrorProvider;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;
using OptimaVentas.Properties;
using Word;

namespace OptimaVentas;

public class Elaboraciones_Nueva : Form
{
	private int IdEH;

	private AdoFacil Ado1 = new AdoFacil();

	private AdoFacil AdoProd = new AdoFacil();

	private int IdElaboracion = 0;

	private bool Editar = true;

	private IContainer components = null;

	private Label label1;

	private Panel panel1;

	private Button bAceptar;

	private Label label2;

	private TextEdit txtPCostoTotal;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem agregarProductoToolStripMenuItem;

	private DXErrorProvider dxErrorProvider1;

	private LookUpEdit txtDpto;

	private Label label7;

	public LookUpEdit txtProducto;

	private Button bProductos;

	private Label label5;

	private TextEdit txtUM;

	private Label label4;

	private TextEdit txtCantidadElaborar;

	private CheckEdit checkEditInventariada;

	private Button bImprimir;

	private DateEdit txtFecha;

	private Label label8;

	private Label txtNo;

	private TabControl tabControl1;

	private TabPage tabPage1;

	private DataGridView dataGridView1;

	private TabPage tabPage2;

	private MemoEdit txtObservaciones;

	private DataGridViewTextBoxColumn Codigo;

	private DataGridViewTextBoxColumn Nombre;

	private DataGridViewTextBoxColumn UM;

	private DataGridViewTextBoxColumn PCosto;

	private DataGridViewTextBoxColumn Cantidad;

	private DataGridViewTextBoxColumn Importe;

	private DataGridViewTextBoxColumn Rebajar;

	private DataGridViewTextBoxColumn IdDpto;

	public Elaboraciones_Nueva(int IdEHP)
	{
		InitializeComponent();
		IdEH = IdEHP;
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
		CargarProductos();
		if (IdEH == 0)
		{
			txtFecha.DateTime = DateTime.Today;
			return;
		}
		Ado1.SelecionSQL = "SELECT * FROM Elaboraciones_Hechas WHERE IdEH=" + IdEH;
		Ado1.Inicializar();
		txtNo.Text = "No. " + Ado1.Registro("IdEH");
		txtFecha.DateTime = Convert.ToDateTime(Ado1.Registro("Fecha"));
		((BaseEdit)txtDpto).EditValue = Convert.ToInt32(Ado1.Registro("Departamento"));
		((BaseEdit)txtProducto).EditValue = Convert.ToInt32(Ado1.Registro("Codigo"));
		((Control)(object)txtUM).Text = txtProducto.GetColumnValue("UM").ToString();
		((BaseEdit)txtCantidadElaborar).EditValue = Convert.ToDecimal(Ado1.Registro("Cantidad"));
		checkEditInventariada.Checked = Convert.ToBoolean(Ado1.Registro("Inventariada"));
		dataGridView1.Rows.Clear();
		AdoProd.SelecionSQL = "SELECT Productos.Codigo, Productos.Nombre, UM.UM, Productos.PCosto, Elaboraciones_Hechas_Detalle.Cantidad, Productos.PCosto*Elaboraciones_Hechas_Detalle.Cantidad AS Importe, Departamentos.Departamento, Departamentos.IdDpto\r\n                                        FROM Departamentos INNER JOIN ((UM INNER JOIN Productos ON UM.IdUM = Productos.UM) INNER JOIN Elaboraciones_Hechas_Detalle ON Productos.Codigo = Elaboraciones_Hechas_Detalle.Codigo) ON Departamentos.IdDpto = Elaboraciones_Hechas_Detalle.Departamento\r\n                                        WHERE (((Elaboraciones_Hechas_Detalle.IdEH)=" + IdEH + ")) ORDER BY Productos.Codigo;";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"], AdoProd.Tabla.Rows[i]["Nombre"], AdoProd.Tabla.Rows[i]["UM"], Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Cantidad"]), 0, AdoProd.Tabla.Rows[i]["Departamento"], Convert.ToInt32(AdoProd.Tabla.Rows[i]["IdDpto"]));
		}
		CalcularTotales();
		if (checkEditInventariada.Checked)
		{
			Text = "Elaboraciones - Ver";
			((RepositoryItem)txtFecha.Properties).ReadOnly = true;
			((RepositoryItem)txtDpto.Properties).ReadOnly = true;
			((RepositoryItem)txtProducto.Properties).ReadOnly = true;
			((RepositoryItem)txtCantidadElaborar.Properties).ReadOnly = true;
			((RepositoryItem)checkEditInventariada.Properties).ReadOnly = true;
			bProductos.Enabled = false;
			bAceptar.Enabled = false;
			dataGridView1.ReadOnly = true;
			dataGridView1.AllowUserToDeleteRows = false;
			dataGridView1.ContextMenuStrip = null;
			((RepositoryItem)txtObservaciones.Properties).ReadOnly = true;
			Editar = false;
		}
		else
		{
			Text = "Elaboraciones - Modificar";
		}
	}

	private void CargarProductos()
	{
		Ado1.SelecionSQL = "SELECT Codigo, Nombre, UM FROM ConsultaProductos WHERE Activo<>0 ORDER BY Codigo";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DisplayMember = "Nombre";
		((RepositoryItemLookUpEditBase)txtProducto.Properties).ValueMember = "Codigo";
	}

	private void CalcularTotales()
	{
		decimal num = 0m;
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			dataGridView1.Rows[i].Cells["Importe"].Value = Convert.ToDecimal(dataGridView1.Rows[i].Cells["PCosto"].Value) * Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value);
			num += Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value.ToString());
		}
		((BaseEdit)txtPCostoTotal).EditValue = num;
	}

	private void txtDpto_EditValueChanged(object sender, EventArgs e)
	{
		if (((BaseEdit)txtDpto).EditValue != null)
		{
			dataGridView1.ContextMenuStrip = contextMenuStrip1;
		}
	}

	private void txtProducto_EditValueChanged(object sender, EventArgs e)
	{
		if (((BaseEdit)txtProducto).EditValue == null || IdEH != 0)
		{
			return;
		}
		dataGridView1.Rows.Clear();
		((Control)(object)txtUM).Text = txtProducto.GetColumnValue("UM").ToString();
		AdoProd.SelecionSQL = "SELECT Elaboraciones_Detalle.Codigo, Productos.Nombre, UM.UM AS Unidad, Productos.PCosto, Elaboraciones_Detalle.Cantidad, Departamentos.Departamento, Elaboraciones_Detalle.Departamento AS IdDpto\r\n                                        FROM Elaboraciones INNER JOIN ((UM INNER JOIN Productos ON UM.IdUM = Productos.UM) INNER JOIN (Departamentos INNER JOIN Elaboraciones_Detalle ON Departamentos.IdDpto = Elaboraciones_Detalle.Departamento) ON Productos.Codigo = Elaboraciones_Detalle.Codigo) ON Elaboraciones.IdElaboracion = Elaboraciones_Detalle.IdElaboracion\r\n                                        WHERE (((Elaboraciones.Codigo)=" + ((BaseEdit)txtProducto).EditValue.ToString() + ")) ORDER BY Elaboraciones_Detalle.Codigo;";
		AdoProd.Inicializar();
		if (AdoProd.CantRegistro > 0)
		{
			for (int i = 0; i < AdoProd.CantRegistro; i++)
			{
				dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"], AdoProd.Tabla.Rows[i]["Nombre"], AdoProd.Tabla.Rows[i]["Unidad"], Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Cantidad"]), 0, AdoProd.Tabla.Rows[i]["Departamento"], Convert.ToInt32(AdoProd.Tabla.Rows[i]["IdDpto"]));
			}
			CalcularTotales();
		}
		else
		{
			IdElaboracion = 0;
		}
	}

	private void bProductos_Click(object sender, EventArgs e)
	{
		Productos productos = new Productos();
		productos.ShowDialog();
		CargarProductos();
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
		bool flag = true;
		if (Convert.ToInt32(((BaseEdit)txtDpto).EditValue) == 0)
		{
			dxErrorProvider1.SetError((Control)(object)txtDpto, "Selecione el Departamento en donde se incrementará la existencia de este Producto");
			flag = false;
		}
		if (Convert.ToInt32(((BaseEdit)txtProducto).EditValue) == 0)
		{
			dxErrorProvider1.SetError((Control)(object)txtProducto, "Selecione el Producto que se Elaborará, si no existe aún, créele primero");
			flag = false;
		}
		if (Convert.ToDecimal(((BaseEdit)txtCantidadElaborar).EditValue) == 0m)
		{
			dxErrorProvider1.SetError((Control)(object)txtCantidadElaborar, "La cantidad a Elaborar no puede ser igual a cero");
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
				MessageBox.Show("Ningún producto puede tener una cantidad menor o igual a cero", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
				return;
			}
		}
		if ((!checkEditInventariada.Checked || MessageBox.Show("¿ Está seguro que desea Iventariar y Elaborar " + Convert.ToDouble(((BaseEdit)txtCantidadElaborar).EditValue).ToString("n4") + " (" + ((Control)(object)txtUM).Text + ") de " + ((Control)(object)txtProducto).Text + " ?\nYa no podrá modificarla", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.No) && flag)
		{
			AdoProd.SelecionSQL = "SELECT IdElaboracion FROM Elaboraciones WHERE Codigo=" + ((BaseEdit)txtProducto).EditValue.ToString();
			AdoProd.Inicializar();
			if (AdoProd.CantRegistro > 0)
			{
				IdElaboracion = Convert.ToInt32(AdoProd.Registro("IdElaboracion"));
			}
			Ado1.SelecionSQL = "SELECT * FROM Elaboraciones WHERE IdElaboracion=" + IdElaboracion;
			Ado1.Inicializar();
			if (IdElaboracion == 0)
			{
				Ado1.Nuevo();
			}
			Ado1.Registro("Departamento", ((BaseEdit)txtDpto).EditValue.ToString());
			Ado1.Registro("Codigo", ((BaseEdit)txtProducto).EditValue.ToString());
			Ado1.Salvar();
			if (IdElaboracion == 0)
			{
				Ado1.SelecionSQL = "SELECT MAX(IdElaboracion) AS Ultima FROM Elaboraciones";
				Ado1.Inicializar();
				IdElaboracion = Convert.ToInt32(Ado1.Registro(0));
			}
			Ado1.SelecionSQL = "DELETE FROM Elaboraciones_Detalle WHERE IdElaboracion=" + IdElaboracion;
			Ado1.Inicializar();
			Ado1.SelecionSQL = "SELECT * FROM Elaboraciones_Detalle WHERE IdElaboracion=" + IdElaboracion;
			Ado1.Inicializar_NoKey();
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("IdElaboracion", IdElaboracion.ToString());
				Ado1.Registro("Departamento", dataGridView1.Rows[i].Cells["IdDpto"].Value.ToString());
				Ado1.Registro("Codigo", dataGridView1.Rows[i].Cells["Codigo"].Value.ToString());
				Ado1.Registro("Cantidad", dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			Ado1.SelecionSQL = "SELECT * FROM Elaboraciones_Hechas WHERE IdEH=" + IdEH;
			Ado1.Inicializar();
			if (IdEH == 0)
			{
				Ado1.Nuevo();
			}
			Ado1.Registro("Fecha", txtFecha.DateTime.ToShortDateString());
			Ado1.Registro("Departamento", ((BaseEdit)txtDpto).EditValue.ToString());
			Ado1.Registro("Codigo", ((BaseEdit)txtProducto).EditValue.ToString());
			Ado1.Registro("Cantidad", ((BaseEdit)txtCantidadElaborar).EditValue.ToString());
			Ado1.Registro("Observaciones", ((Control)(object)txtObservaciones).Text.Trim());
			Ado1.Registro("Inventariada", ((BaseEdit)checkEditInventariada).EditValue.ToString());
			Ado1.Salvar();
			if (IdEH == 0)
			{
				Ado1.SelecionSQL = "SELECT MAX(IdEH) AS Ultima FROM Elaboraciones_Hechas";
				Ado1.Inicializar();
				IdEH = Convert.ToInt32(Ado1.Registro(0));
			}
			Ado1.SelecionSQL = "DELETE FROM Elaboraciones_Hechas_Detalle WHERE IdEH=" + IdEH;
			Ado1.Inicializar();
			Ado1.SelecionSQL = "SELECT * FROM Elaboraciones_Hechas_Detalle WHERE IdEH=" + IdEH;
			Ado1.Inicializar_NoKey();
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("IdEH", IdEH.ToString());
				Ado1.Registro("Departamento", dataGridView1.Rows[i].Cells["IdDpto"].Value.ToString());
				Ado1.Registro("Codigo", dataGridView1.Rows[i].Cells["Codigo"].Value.ToString());
				Ado1.Registro("Cantidad", dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			Ado1.SelecionSQL = "SELECT * FROM Productos WHERE Codigo=" + ((BaseEdit)txtProducto).EditValue.ToString();
			Ado1.Inicializar();
			Ado1.Registro("PCosto", ((BaseEdit)txtPCostoTotal).EditValue.ToString());
			Ado1.Salvar();
			DialogResult = DialogResult.OK;
		}
	}

	private void CartasTecnicas_Nueva_FormClosing(object sender, FormClosingEventArgs e)
	{
		if (IdEH == 0 && dataGridView1.Rows.Count > 0 && MessageBox.Show("¿ Está seguro que desea salir sin salvar la Elaboración ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.No)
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
		if (agregar_Productos.ShowDialog() != DialogResult.OK)
		{
			return;
		}
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			if (dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() == ((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString())
			{
				MessageBox.Show("Ya agregó ese Producto a la Elaboración", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
				return;
			}
		}
		AdoProd.SelecionSQL = "SELECT UM, PCosto FROM ConsultaProductos WHERE Codigo=" + ((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString();
		AdoProd.Inicializar();
		decimal num = Convert.ToDecimal(AdoProd.Registro("PCosto"));
		dataGridView1.Rows.Add(((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString(), ((Control)(object)agregar_Productos.txtProducto).Text, AdoProd.Registro("UM"), num, Convert.ToDecimal(((BaseEdit)agregar_Productos.txtCantidad).EditValue), 0, ((Control)(object)agregar_Productos.txtDpto).Text, Convert.ToInt32(((BaseEdit)agregar_Productos.txtDpto).EditValue));
		CalcularTotales();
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

	private void bImprimir_Click(object sender, EventArgs e)
	{
		//IL_001f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0025: Expected Obj, but got Unknown
		if (dataGridView1.Rows.Count > 0)
		{
			Application val = (Application)new ApplicationClass();
			object missing = Type.Missing;
			object obj = true;
			Documents documents = ((_Application)val).Documents;
			object obj2 = missing;
			object obj3 = missing;
			object obj4 = missing;
			object obj5 = missing;
			documents.Add(ref obj2, ref obj3, ref obj4, ref obj5);
			((_Application)val).Visible = true;
			((_Application)val).Selection.InsertAfter("ELABORACIÓN - " + txtNo.Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("FECHA: " + txtFecha.DateTime.ToLongDateString().ToUpper() + "\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("DEPARTAMENTO: " + ((Control)(object)txtDpto).Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("PRODUCTO: " + ((Control)(object)txtProducto).Text + " = " + ((Control)(object)txtCantidadElaborar).Text + " (" + ((Control)(object)txtUM).Text + ")");
			((_Application)val).Selection.Start = 0;
			((_Application)val).Selection.End = 0;
			((_Application)val).PrintPreview = true;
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
		//IL_008d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0097: Expected Obj, but got Unknown
		//IL_00a3: Unknown result type (might be due to invalid IL or missing references)
		//IL_00ad: Expected Obj, but got Unknown
		//IL_00c4: Unknown result type (might be due to invalid IL or missing references)
		//IL_00ce: Expected Obj, but got Unknown
		//IL_00da: Unknown result type (might be due to invalid IL or missing references)
		//IL_00e4: Expected Obj, but got Unknown
		//IL_00e5: Unknown result type (might be due to invalid IL or missing references)
		//IL_00ef: Expected Obj, but got Unknown
		//IL_00fb: Unknown result type (might be due to invalid IL or missing references)
		//IL_0105: Expected Obj, but got Unknown
		//IL_0148: Unknown result type (might be due to invalid IL or missing references)
		//IL_0152: Expected Obj, but got Unknown
		//IL_0789: Unknown result type (might be due to invalid IL or missing references)
		//IL_078f: Expected Obj, but got Unknown
		//IL_07bc: Unknown result type (might be due to invalid IL or missing references)
		//IL_07c2: Expected Obj, but got Unknown
		//IL_08eb: Unknown result type (might be due to invalid IL or missing references)
		//IL_08f1: Expected Obj, but got Unknown
		//IL_0920: Unknown result type (might be due to invalid IL or missing references)
		//IL_0926: Expected Obj, but got Unknown
		//IL_0935: Unknown result type (might be due to invalid IL or missing references)
		//IL_093b: Expected Obj, but got Unknown
		//IL_094a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0950: Expected Obj, but got Unknown
		//IL_0f3c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0f42: Expected Obj, but got Unknown
		//IL_0f6a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0f70: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle2 = new System.Windows.Forms.DataGridViewCellStyle();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Elaboraciones_Nueva));
		this.label1 = new System.Windows.Forms.Label();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.agregarProductoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label2 = new System.Windows.Forms.Label();
		this.txtPCostoTotal = new TextEdit();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.txtDpto = new LookUpEdit();
		this.label7 = new System.Windows.Forms.Label();
		this.txtProducto = new LookUpEdit();
		this.bProductos = new System.Windows.Forms.Button();
		this.label5 = new System.Windows.Forms.Label();
		this.txtUM = new TextEdit();
		this.label4 = new System.Windows.Forms.Label();
		this.txtCantidadElaborar = new TextEdit();
		this.checkEditInventariada = new CheckEdit();
		this.bImprimir = new System.Windows.Forms.Button();
		this.txtFecha = new DateEdit();
		this.label8 = new System.Windows.Forms.Label();
		this.txtNo = new System.Windows.Forms.Label();
		this.tabControl1 = new System.Windows.Forms.TabControl();
		this.tabPage1 = new System.Windows.Forms.TabPage();
		this.dataGridView1 = new System.Windows.Forms.DataGridView();
		this.tabPage2 = new System.Windows.Forms.TabPage();
		this.txtObservaciones = new MemoEdit();
		this.Codigo = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Nombre = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.UM = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.PCosto = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Cantidad = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Importe = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Rebajar = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.IdDpto = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.contextMenuStrip1.SuspendLayout();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtPCostoTotal.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtUM.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidadElaborar.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).BeginInit();
		this.tabControl1.SuspendLayout();
		this.tabPage1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).BeginInit();
		this.tabPage2.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).BeginInit();
		base.SuspendLayout();
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(9, 71);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(101, 13);
		this.label1.TabIndex = 7;
		this.label1.Text = "Producto a Elaborar";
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
		this.label2.Location = new System.Drawing.Point(769, 568);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(67, 13);
		this.label2.TabIndex = 15;
		this.label2.Text = "Precio Costo";
		((System.Windows.Forms.Control)(object)this.txtPCostoTotal).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		TextEdit val = this.txtPCostoTotal;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtPCostoTotal).Location = new System.Drawing.Point(842, 563);
		((System.Windows.Forms.Control)(object)this.txtPCostoTotal).Name = "txtPCostoTotal";
		((RepositoryItem)this.txtPCostoTotal.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtPCostoTotal.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtPCostoTotal.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtPCostoTotal.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtPCostoTotal.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtPCostoTotal.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtPCostoTotal.Properties.Mask.EditMask = "c";
		this.txtPCostoTotal.Properties.Mask.MaskType = (MaskType)3;
		this.txtPCostoTotal.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtPCostoTotal.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtPCostoTotal).Size = new System.Drawing.Size(93, 22);
		((System.Windows.Forms.Control)(object)this.txtPCostoTotal).TabIndex = 14;
		((BaseEdit)this.txtPCostoTotal).TabStop = false;
		this.dxErrorProvider1.ContainerControl = this;
		((System.Windows.Forms.Control)(object)this.txtDpto).Location = new System.Drawing.Point(121, 48);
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
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(225, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 0;
		((BaseEdit)this.txtDpto).EditValueChanged += new System.EventHandler(this.txtDpto_EditValueChanged);
		this.label7.AutoSize = true;
		this.label7.Location = new System.Drawing.Point(118, 32);
		this.label7.Name = "label7";
		this.label7.Size = new System.Drawing.Size(74, 13);
		this.label7.TabIndex = 25;
		this.label7.Text = "Departamento";
		((System.Windows.Forms.Control)(object)this.txtProducto).Location = new System.Drawing.Point(12, 87);
		((System.Windows.Forms.Control)(object)this.txtProducto).Name = "txtProducto";
		((RepositoryItemButtonEdit)this.txtProducto.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtProducto.Properties.Columns.AddRange(new LookUpColumnInfo[3]
		{
			new LookUpColumnInfo("Codigo", 10, "Código"),
			new LookUpColumnInfo("Nombre", 25, "Descripción"),
			new LookUpColumnInfo("UM", 10, "UM")
		});
		((RepositoryItem)this.txtProducto.Properties).NullText = "";
		((System.Windows.Forms.Control)(object)this.txtProducto).Size = new System.Drawing.Size(481, 20);
		((System.Windows.Forms.Control)(object)this.txtProducto).TabIndex = 3;
		((BaseEdit)this.txtProducto).EditValueChanged += new System.EventHandler(this.txtProducto_EditValueChanged);
		this.bProductos.Location = new System.Drawing.Point(499, 86);
		this.bProductos.Name = "bProductos";
		this.bProductos.Size = new System.Drawing.Size(27, 21);
		this.bProductos.TabIndex = 29;
		this.bProductos.TabStop = false;
		this.bProductos.Text = "...";
		this.bProductos.UseVisualStyleBackColor = true;
		this.bProductos.Click += new System.EventHandler(this.bProductos_Click);
		this.label5.AutoSize = true;
		this.label5.Location = new System.Drawing.Point(529, 71);
		this.label5.Name = "label5";
		this.label5.Size = new System.Drawing.Size(30, 13);
		this.label5.TabIndex = 28;
		this.label5.Text = "U.M.";
		((System.Windows.Forms.Control)(object)this.txtUM).Location = new System.Drawing.Point(532, 87);
		((System.Windows.Forms.Control)(object)this.txtUM).Name = "txtUM";
		((RepositoryItem)this.txtUM.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtUM.Properties).Appearance.Options.UseBackColor = true;
		this.txtUM.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		this.txtUM.Properties.MaxLength = 50;
		((RepositoryItem)this.txtUM.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtUM).Size = new System.Drawing.Size(85, 20);
		((System.Windows.Forms.Control)(object)this.txtUM).TabIndex = 30;
		((BaseEdit)this.txtUM).TabStop = false;
		this.label4.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(736, 596);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(100, 13);
		this.label4.TabIndex = 32;
		this.label4.Text = "Cantidad a Elaborar";
		((System.Windows.Forms.Control)(object)this.txtCantidadElaborar).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		((BaseEdit)this.txtCantidadElaborar).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtCantidadElaborar).Location = new System.Drawing.Point(842, 591);
		((System.Windows.Forms.Control)(object)this.txtCantidadElaborar).Name = "txtCantidadElaborar";
		((RepositoryItem)this.txtCantidadElaborar.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtCantidadElaborar.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtCantidadElaborar.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtCantidadElaborar.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtCantidadElaborar.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtCantidadElaborar.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtCantidadElaborar.Properties.Mask.EditMask = "n4";
		this.txtCantidadElaborar.Properties.Mask.MaskType = (MaskType)3;
		this.txtCantidadElaborar.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtCantidadElaborar).Size = new System.Drawing.Size(93, 22);
		((System.Windows.Forms.Control)(object)this.txtCantidadElaborar).TabIndex = 12;
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Location = new System.Drawing.Point(773, 16);
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Name = "checkEditInventariada";
		((RepositoryItem)this.checkEditInventariada.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.checkEditInventariada.Properties).Appearance.Options.UseFont = true;
		this.checkEditInventariada.Properties.Caption = "Inventariada";
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Size = new System.Drawing.Size(118, 24);
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).TabIndex = 36;
		((BaseEdit)this.checkEditInventariada).TabStop = false;
		this.bImprimir.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bImprimir.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bImprimir.Image = OptimaVentas.Properties.Resources.print;
		this.bImprimir.Location = new System.Drawing.Point(897, 12);
		this.bImprimir.Name = "bImprimir";
		this.bImprimir.Size = new System.Drawing.Size(45, 36);
		this.bImprimir.TabIndex = 35;
		this.bImprimir.TabStop = false;
		this.bImprimir.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bImprimir.UseVisualStyleBackColor = true;
		this.bImprimir.Click += new System.EventHandler(this.bImprimir_Click);
		((BaseEdit)this.txtFecha).EditValue = null;
		((System.Windows.Forms.Control)(object)this.txtFecha).Location = new System.Drawing.Point(12, 48);
		((System.Windows.Forms.Control)(object)this.txtFecha).Name = "txtFecha";
		((RepositoryItemTextEdit)this.txtFecha.Properties).AllowNullInput = (DefaultBoolean)1;
		((RepositoryItemButtonEdit)this.txtFecha.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemButtonEdit)this.txtFecha.Properties.VistaTimeProperties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((System.Windows.Forms.Control)(object)this.txtFecha).Size = new System.Drawing.Size(103, 20);
		((System.Windows.Forms.Control)(object)this.txtFecha).TabIndex = 38;
		((BaseEdit)this.txtFecha).TabStop = false;
		this.label8.AutoSize = true;
		this.label8.Location = new System.Drawing.Point(9, 32);
		this.label8.Name = "label8";
		this.label8.Size = new System.Drawing.Size(37, 13);
		this.label8.TabIndex = 37;
		this.label8.Text = "Fecha";
		this.txtNo.AutoSize = true;
		this.txtNo.Font = new System.Drawing.Font("Microsoft Sans Serif", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.txtNo.Location = new System.Drawing.Point(9, 9);
		this.txtNo.Name = "txtNo";
		this.txtNo.Size = new System.Drawing.Size(80, 16);
		this.txtNo.TabIndex = 39;
		this.txtNo.Text = "No. [Nueva]";
		this.tabControl1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.tabControl1.Controls.Add(this.tabPage1);
		this.tabControl1.Controls.Add(this.tabPage2);
		this.tabControl1.Location = new System.Drawing.Point(12, 113);
		this.tabControl1.Name = "tabControl1";
		this.tabControl1.SelectedIndex = 0;
		this.tabControl1.Size = new System.Drawing.Size(930, 444);
		this.tabControl1.TabIndex = 40;
		this.tabPage1.Controls.Add(this.dataGridView1);
		this.tabPage1.Location = new System.Drawing.Point(4, 22);
		this.tabPage1.Name = "tabPage1";
		this.tabPage1.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage1.Size = new System.Drawing.Size(922, 418);
		this.tabPage1.TabIndex = 0;
		this.tabPage1.Text = "Productos (que componen UNA unidad)";
		this.tabPage1.UseVisualStyleBackColor = true;
		this.dataGridView1.AllowUserToAddRows = false;
		this.dataGridView1.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
		this.dataGridView1.Columns.AddRange(this.Codigo, this.Nombre, this.UM, this.PCosto, this.Cantidad, this.Importe, this.Rebajar, this.IdDpto);
		this.dataGridView1.Dock = System.Windows.Forms.DockStyle.Fill;
		this.dataGridView1.EditMode = System.Windows.Forms.DataGridViewEditMode.EditOnEnter;
		this.dataGridView1.Location = new System.Drawing.Point(3, 3);
		this.dataGridView1.Name = "dataGridView1";
		this.dataGridView1.Size = new System.Drawing.Size(916, 412);
		this.dataGridView1.TabIndex = 11;
		this.dataGridView1.CellValueChanged += new System.Windows.Forms.DataGridViewCellEventHandler(this.dataGridView1_CellValueChanged);
		this.dataGridView1.UserDeletedRow += new System.Windows.Forms.DataGridViewRowEventHandler(this.dataGridView1_UserDeletedRow);
		this.dataGridView1.KeyDown += new System.Windows.Forms.KeyEventHandler(this.dataGridView1_KeyDown);
		this.tabPage2.Controls.Add((System.Windows.Forms.Control)(object)this.txtObservaciones);
		this.tabPage2.Location = new System.Drawing.Point(4, 22);
		this.tabPage2.Name = "tabPage2";
		this.tabPage2.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage2.Size = new System.Drawing.Size(922, 418);
		this.tabPage2.TabIndex = 1;
		this.tabPage2.Text = "Observaciones";
		this.tabPage2.UseVisualStyleBackColor = true;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Location = new System.Drawing.Point(3, 3);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Name = "txtObservaciones";
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Options.UseFont = true;
		((RepositoryItemTextEdit)this.txtObservaciones.Properties).CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Size = new System.Drawing.Size(916, 412);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).TabIndex = 0;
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
		dataGridViewCellStyle2.Format = "c";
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
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(954, 671);
		base.Controls.Add(this.tabControl1);
		base.Controls.Add(this.txtNo);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha);
		base.Controls.Add(this.label8);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditInventariada);
		base.Controls.Add(this.bImprimir);
		base.Controls.Add(this.label4);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCantidadElaborar);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtUM);
		base.Controls.Add(this.bProductos);
		base.Controls.Add(this.label5);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtProducto);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		base.Controls.Add(this.label7);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtPCostoTotal);
		base.Controls.Add(this.panel1);
		base.Controls.Add(this.label1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Elaboraciones_Nueva";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Elaboraciones - Nueva";
		base.FormClosing += new System.Windows.Forms.FormClosingEventHandler(this.CartasTecnicas_Nueva_FormClosing);
		base.Load += new System.EventHandler(this.CartasTecnicas_Nueva_Load);
		this.contextMenuStrip1.ResumeLayout(false);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtPCostoTotal.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtUM.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidadElaborar.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).EndInit();
		this.tabControl1.ResumeLayout(false);
		this.tabPage1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).EndInit();
		this.tabPage2.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
