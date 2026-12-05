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

public class Recepciones_Nueva : Form
{
	private int IdRecepcion;

	private AdoFacil Ado1 = new AdoFacil();

	private AdoFacil AdoProd = new AdoFacil();

	private bool Editar = true;

	private IContainer components = null;

	private DateEdit txtFecha;

	private Label label1;

	private Label txtNo;

	private DataGridView dataGridView1;

	private Panel panel1;

	private Button bAceptar;

	private Label label2;

	private TextEdit txtImporteTotal;

	private Button bImprimir;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem agregarProductoToolStripMenuItem;

	private CheckEdit checkEditInventariada;

	private ToolStripSeparator toolStripMenuItem1;

	private ToolStripMenuItem agregarTODOSToolStripMenuItem;

	private ToolStripMenuItem agregarSoloLosQueTienenExistencia0ToolStripMenuItem;

	private TabControl tabControl1;

	private TabPage tabPage1;

	private TabPage tabPage2;

	private MemoEdit txtObservaciones;

	private DXErrorProvider dxErrorProvider1;

	private Label label3;

	private LookUpEdit txtDpto;

	private ComboBoxEdit txtProveedor;

	private Label label4;

	private ToolStripMenuItem agregarCAJAToolStripMenuItem;

	private DataGridViewTextBoxColumn Codigo;

	private DataGridViewTextBoxColumn Nombre;

	private DataGridViewTextBoxColumn UM;

	private DataGridViewTextBoxColumn Existencia;

	private DataGridViewTextBoxColumn PCosto;

	private DataGridViewTextBoxColumn Cantidad;

	private DataGridViewTextBoxColumn Importe;

	public Recepciones_Nueva(int IdRecepcionP)
	{
		InitializeComponent();
		IdRecepcion = IdRecepcionP;
	}

	private void Recepciones_Nueva_Load(object sender, EventArgs e)
	{
		AdoProd.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Departamentos ORDER BY IdDpto";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDpto.Properties).ValueMember = "IdDpto";
		Ado1.SelecionSQL = "SELECT DISTINCT Proveedor FROM Recepciones WHERE Proveedor IS NOT NULL ORDER BY Proveedor";
		Ado1.Inicializar();
		for (int i = 0; i < Ado1.CantRegistro; i++)
		{
			txtProveedor.Properties.Items.Add((object)Ado1.Tabla.Rows[i]["Proveedor"].ToString());
		}
		Ado1.SelecionSQL = "SELECT * FROM Recepciones WHERE IdRecepcion=" + IdRecepcion;
		Ado1.Inicializar();
		if (IdRecepcion == 0)
		{
			txtFecha.DateTime = DateTime.Today;
			((BaseEdit)txtDpto).EditValue = 1;
			return;
		}
		txtNo.Text = "No. " + Ado1.Registro("IdRecepcion");
		((BaseEdit)txtDpto).EditValue = Convert.ToInt32(Ado1.Registro("Departamento"));
		txtFecha.DateTime = Convert.ToDateTime(Ado1.Registro("Fecha"));
		checkEditInventariada.Checked = Convert.ToBoolean(Ado1.Registro("Inventariada"));
		((Control)(object)txtObservaciones).Text = Ado1.Registro("Observaciones");
		((Control)(object)txtProveedor).Text = Ado1.Registro("Proveedor");
		AdoProd.SelecionSQL = "SELECT Recepciones_Detalle.Codigo, Productos.Nombre, UM.UM AS Unidad, ConsultaExistencias.Saldo, Recepciones_Detalle.PCosto, Recepciones_Detalle.Cantidad\r\n                                        FROM ConsultaExistencias INNER JOIN (Recepciones INNER JOIN (UM INNER JOIN (Productos INNER JOIN Recepciones_Detalle ON Productos.Codigo = Recepciones_Detalle.Codigo) ON UM.IdUM = Productos.UM) ON Recepciones.IdRecepcion = Recepciones_Detalle.IdRecepcion) ON (ConsultaExistencias.Codigo = Recepciones_Detalle.Codigo) AND (ConsultaExistencias.Departamento = Recepciones.Departamento)\r\n                                        WHERE (((Recepciones_Detalle.IdRecepcion)=" + IdRecepcion + ")) ORDER BY Recepciones_Detalle.Codigo;";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"], AdoProd.Tabla.Rows[i]["Nombre"], AdoProd.Tabla.Rows[i]["Unidad"], Convert.ToDouble(AdoProd.Tabla.Rows[i]["Saldo"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), Convert.ToDouble(AdoProd.Tabla.Rows[i]["Cantidad"]), 0);
		}
		CalcularTotales();
		if (checkEditInventariada.Checked)
		{
			Text = "Recepciones - Ver";
			((RepositoryItem)txtFecha.Properties).ReadOnly = true;
			((RepositoryItem)txtDpto.Properties).ReadOnly = true;
			((RepositoryItem)checkEditInventariada.Properties).ReadOnly = true;
			bAceptar.Enabled = false;
			dataGridView1.Columns["Existencia"].Visible = false;
			dataGridView1.ReadOnly = true;
			dataGridView1.AllowUserToDeleteRows = false;
			dataGridView1.ContextMenuStrip = null;
			((RepositoryItem)txtObservaciones.Properties).ReadOnly = true;
			Editar = false;
		}
		else
		{
			Text = "Recepciones - Modificar";
		}
	}

	private void txtDpto_EditValueChanged(object sender, EventArgs e)
	{
		if (Editar && ((BaseEdit)txtDpto).EditValue != null)
		{
			dataGridView1.Rows.Clear();
		}
	}

	private void CalcularTotales()
	{
		decimal num = 0m;
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			dataGridView1.Rows[i].Cells["Importe"].Value = Convert.ToDecimal(dataGridView1.Rows[i].Cells["PCosto"].Value) * Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value);
			num += Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value.ToString());
		}
		((BaseEdit)txtImporteTotal).EditValue = num;
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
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
		if (!checkEditInventariada.Checked || MessageBox.Show("¿ Está seguro que desea guardar esta Recepción como ''Inventariada'' ?\nYa no podrá modificarla", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.No)
		{
			if (IdRecepcion == 0)
			{
				Ado1.Nuevo();
			}
			Ado1.Registro("Fecha", txtFecha.DateTime.ToShortDateString());
			Ado1.Registro("Inventariada", ((BaseEdit)checkEditInventariada).EditValue.ToString());
			Ado1.Registro("Departamento", ((BaseEdit)txtDpto).EditValue.ToString());
			Ado1.Registro("Observaciones", ((Control)(object)txtObservaciones).Text.Trim());
			Ado1.Registro("Proveedor", ((Control)(object)txtProveedor).Text.Trim());
			Ado1.Salvar();
			if (IdRecepcion == 0)
			{
				Ado1.SelecionSQL = "SELECT MAX(IdRecepcion) AS Ultima FROM Recepciones";
				Ado1.Inicializar();
				IdRecepcion = Convert.ToInt32(Ado1.Registro(0));
			}
			Ado1.SelecionSQL = "DELETE FROM Recepciones_Detalle WHERE IdRecepcion=" + IdRecepcion;
			Ado1.Inicializar();
			Ado1.SelecionSQL = "SELECT * FROM Recepciones_Detalle WHERE IdRecepcion=" + IdRecepcion;
			Ado1.Inicializar_NoKey();
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("IdRecepcion", IdRecepcion.ToString());
				Ado1.Registro("Codigo", dataGridView1.Rows[i].Cells["Codigo"].Value.ToString());
				Ado1.Registro("PCosto", dataGridView1.Rows[i].Cells["PCosto"].Value.ToString());
				Ado1.Registro("Cantidad", dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				Ado1.SelecionSQL = "UPDATE Productos SET Productos.PCosto = " + dataGridView1.Rows[i].Cells["PCosto"].Value.ToString() + " WHERE (((Productos.Codigo)=" + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() + "));";
				Ado1.Inicializar();
			}
			DialogResult = DialogResult.OK;
		}
	}

	private void Recepciones_Nueva_FormClosing(object sender, FormClosingEventArgs e)
	{
		if (IdRecepcion == 0 && dataGridView1.Rows.Count > 0 && MessageBox.Show("¿ Está seguro que desea salir sin guardar la Recepción ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.No)
		{
			e.Cancel = true;
		}
	}

	private void bImprimir_Click(object sender, EventArgs e)
	{
		//IL_0021: Unknown result type (might be due to invalid IL or missing references)
		//IL_0027: Expected Obj, but got Unknown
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
			((_Application)val).Selection.InsertAfter("RECEPCIÓN - " + txtNo.Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("FECHA: " + txtFecha.DateTime.ToLongDateString().ToUpper() + "\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("DEPARTAMENTO: " + ((Control)(object)txtDpto).Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("PROVEEDOR: " + ((Control)(object)txtProveedor).Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			string text = "Código*Descripción*U.M.*P. Costo*Cantidad*Importe\n";
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				string text2 = text;
				text = text2 + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() + "*" + dataGridView1.Rows[i].Cells["Nombre"].Value.ToString().Replace("*", "") + "*" + dataGridView1.Rows[i].Cells["UM"].Value.ToString().Replace("*", "") + "*" + Convert.ToDecimal(dataGridView1.Rows[i].Cells["PCosto"].Value).ToString("c") + "*" + dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString() + "*" + Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value).ToString("c") + "\n";
			}
			text = text + "***TOTAL*" + ((Control)(object)txtImporteTotal).Text;
			((_Application)val).Selection.InsertAfter(text);
			object obj6 = "*";
			((_Application)val).Selection.ConvertToTable(ref obj6, ref missing, ref missing, ref missing, ref missing, ref missing, ref missing, ref missing, ref missing, ref obj, ref missing, ref missing, ref missing, ref missing, ref missing, ref obj);
			((_Application)val).Selection.Start = 0;
			((_Application)val).Selection.End = 0;
			((_Application)val).PrintPreview = true;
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
		Agregar_Productos agregar_Productos = new Agregar_Productos(DestinoP: false, 0);
		if (agregar_Productos.ShowDialog() != DialogResult.OK)
		{
			return;
		}
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			if (dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() == ((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString())
			{
				MessageBox.Show("Ya agregó ese Producto a la Recepción", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
				return;
			}
		}
		AdoProd.SelecionSQL = "SELECT UM, PCosto, Saldo FROM ConsultaExistencias WHERE Departamento=" + ((BaseEdit)txtDpto).EditValue.ToString() + " AND Codigo=" + ((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString();
		AdoProd.Inicializar();
		decimal num = 0m;
		double num2 = 0.0;
		if (AdoProd.CantRegistro > 0)
		{
			num = Convert.ToDecimal(AdoProd.Registro("PCosto"));
			num2 = Convert.ToDouble(AdoProd.Registro("Saldo"));
		}
		dataGridView1.Rows.Add(((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString(), ((Control)(object)agregar_Productos.txtProducto).Text, AdoProd.Registro("UM"), num2, num, Convert.ToDouble(((BaseEdit)agregar_Productos.txtCantidad).EditValue), 0);
		CalcularTotales();
	}

	private void agregarCAJAToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Agregar_Caja agregar_Caja = new Agregar_Caja();
		if (agregar_Caja.ShowDialog() != DialogResult.OK)
		{
			return;
		}
		AdoProd.SelecionSQL = "SELECT ConsultaExistencias.Codigo, ConsultaExistencias.Nombre, ConsultaExistencias.UM, ConsultaExistencias.Saldo, ConsultaExistencias.PCosto, CartasTecnicas_Detalle.Cantidad\r\n                                        FROM ConsultaExistencias INNER JOIN CartasTecnicas_Detalle ON ConsultaExistencias.Codigo = CartasTecnicas_Detalle.Codigo\r\n                                        WHERE (((CartasTecnicas_Detalle.IdCartaTecnica)=" + ((BaseEdit)agregar_Caja.txtProducto).EditValue.ToString() + ") AND ((ConsultaExistencias.Departamento)=" + ((BaseEdit)txtDpto).EditValue.ToString() + "));";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			string text = AdoProd.Tabla.Rows[i]["Codigo"].ToString();
			for (int j = 0; j < dataGridView1.Rows.Count; j++)
			{
				if (dataGridView1.Rows[j].Cells["Codigo"].Value.ToString() == text)
				{
					MessageBox.Show("Ya agregó ese Producto a la Recepción", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
					return;
				}
			}
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"].ToString(), AdoProd.Tabla.Rows[i]["Nombre"].ToString(), AdoProd.Tabla.Rows[i]["UM"].ToString(), Convert.ToDouble(AdoProd.Tabla.Rows[i]["Saldo"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), Convert.ToDouble(AdoProd.Tabla.Rows[i]["Cantidad"].ToString()) * Convert.ToDouble(((BaseEdit)agregar_Caja.txtCantidad).EditValue), 0);
		}
		CalcularTotales();
	}

	private void agregarTODOSToolStripMenuItem_Click(object sender, EventArgs e)
	{
		AdoProd.SelecionSQL = "SELECT Codigo, Nombre, UM, PCosto, Saldo FROM ConsultaExistencias WHERE Departamento=" + ((BaseEdit)txtDpto).EditValue.ToString() + " AND Activo=True";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"].ToString(), AdoProd.Tabla.Rows[i]["Nombre"].ToString(), AdoProd.Tabla.Rows[i]["UM"].ToString(), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Saldo"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), 0, 0);
		}
	}

	private void agregarSoloLosQueTienenExistencia0ToolStripMenuItem_Click(object sender, EventArgs e)
	{
		AdoProd.SelecionSQL = "SELECT Codigo, Nombre, UM, PCosto, Saldo FROM ConsultaExistencias WHERE Departamento=" + ((BaseEdit)txtDpto).EditValue.ToString() + " AND Saldo=0 AND Activo=True";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"].ToString(), AdoProd.Tabla.Rows[i]["Nombre"].ToString(), AdoProd.Tabla.Rows[i]["UM"].ToString(), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Saldo"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), 0, 0);
		}
	}

	private void contextMenuStrip1_Opening(object sender, CancelEventArgs e)
	{
		agregarTODOSToolStripMenuItem.Enabled = dataGridView1.Rows.Count == 0;
		agregarSoloLosQueTienenExistencia0ToolStripMenuItem.Enabled = dataGridView1.Rows.Count == 0;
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
				dataGridView1.Rows[e.RowIndex].Cells["PCosto"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["PCosto"].Value);
				if (Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["PCosto"].Value) < 0m)
				{
					dataGridView1.Rows[e.RowIndex].Cells["PCosto"].Value = 0;
				}
			}
			catch
			{
				dataGridView1.Rows[e.RowIndex].Cells["PCosto"].Value = 0;
			}
		}
		if (e.ColumnIndex == 5)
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
		//IL_0029: Unknown result type (might be due to invalid IL or missing references)
		//IL_0033: Expected Obj, but got Unknown
		//IL_00be: Unknown result type (might be due to invalid IL or missing references)
		//IL_00c8: Expected Obj, but got Unknown
		//IL_00c9: Unknown result type (might be due to invalid IL or missing references)
		//IL_00d3: Expected Obj, but got Unknown
		//IL_00f5: Unknown result type (might be due to invalid IL or missing references)
		//IL_00ff: Expected Obj, but got Unknown
		//IL_0106: Unknown result type (might be due to invalid IL or missing references)
		//IL_0110: Expected Obj, but got Unknown
		//IL_011c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0126: Expected Obj, but got Unknown
		//IL_0127: Unknown result type (might be due to invalid IL or missing references)
		//IL_0131: Expected Obj, but got Unknown
		//IL_02cb: Unknown result type (might be due to invalid IL or missing references)
		//IL_02d1: Expected Obj, but got Unknown
		//IL_02f6: Unknown result type (might be due to invalid IL or missing references)
		//IL_02fc: Expected Obj, but got Unknown
		//IL_0ede: Unknown result type (might be due to invalid IL or missing references)
		//IL_0ee4: Expected Obj, but got Unknown
		//IL_0f10: Unknown result type (might be due to invalid IL or missing references)
		//IL_0f16: Expected Obj, but got Unknown
		//IL_0fda: Unknown result type (might be due to invalid IL or missing references)
		//IL_0fe0: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle2 = new System.Windows.Forms.DataGridViewCellStyle();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Recepciones_Nueva));
		this.txtFecha = new DateEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.txtNo = new System.Windows.Forms.Label();
		this.dataGridView1 = new System.Windows.Forms.DataGridView();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.agregarProductoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.agregarCAJAToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.agregarTODOSToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label2 = new System.Windows.Forms.Label();
		this.txtImporteTotal = new TextEdit();
		this.checkEditInventariada = new CheckEdit();
		this.tabControl1 = new System.Windows.Forms.TabControl();
		this.tabPage1 = new System.Windows.Forms.TabPage();
		this.tabPage2 = new System.Windows.Forms.TabPage();
		this.txtObservaciones = new MemoEdit();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.label3 = new System.Windows.Forms.Label();
		this.txtDpto = new LookUpEdit();
		this.txtProveedor = new ComboBoxEdit();
		this.label4 = new System.Windows.Forms.Label();
		this.bImprimir = new System.Windows.Forms.Button();
		this.Codigo = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Nombre = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.UM = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Existencia = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.PCosto = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Cantidad = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Importe = new System.Windows.Forms.DataGridViewTextBoxColumn();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).BeginInit();
		this.tabControl1.SuspendLayout();
		this.tabPage1.SuspendLayout();
		this.tabPage2.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtProveedor.Properties).BeginInit();
		base.SuspendLayout();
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
		((System.Windows.Forms.Control)(object)this.txtFecha).TabIndex = 8;
		((BaseEdit)this.txtFecha).TabStop = false;
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(9, 32);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(37, 13);
		this.label1.TabIndex = 7;
		this.label1.Text = "Fecha";
		this.txtNo.AutoSize = true;
		this.txtNo.Font = new System.Drawing.Font("Microsoft Sans Serif", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.txtNo.Location = new System.Drawing.Point(9, 9);
		this.txtNo.Name = "txtNo";
		this.txtNo.Size = new System.Drawing.Size(80, 16);
		this.txtNo.TabIndex = 6;
		this.txtNo.Text = "No. [Nueva]";
		this.dataGridView1.AllowUserToAddRows = false;
		this.dataGridView1.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
		this.dataGridView1.Columns.AddRange(this.Codigo, this.Nombre, this.UM, this.Existencia, this.PCosto, this.Cantidad, this.Importe);
		this.dataGridView1.ContextMenuStrip = this.contextMenuStrip1;
		this.dataGridView1.Dock = System.Windows.Forms.DockStyle.Fill;
		this.dataGridView1.EditMode = System.Windows.Forms.DataGridViewEditMode.EditOnEnter;
		this.dataGridView1.Location = new System.Drawing.Point(3, 3);
		this.dataGridView1.Name = "dataGridView1";
		this.dataGridView1.Size = new System.Drawing.Size(916, 479);
		this.dataGridView1.TabIndex = 9;
		this.dataGridView1.CellValueChanged += new System.Windows.Forms.DataGridViewCellEventHandler(this.dataGridView1_CellValueChanged);
		this.dataGridView1.UserDeletedRow += new System.Windows.Forms.DataGridViewRowEventHandler(this.dataGridView1_UserDeletedRow);
		this.dataGridView1.KeyDown += new System.Windows.Forms.KeyEventHandler(this.dataGridView1_KeyDown);
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[5] { this.agregarProductoToolStripMenuItem, this.agregarCAJAToolStripMenuItem, this.toolStripMenuItem1, this.agregarTODOSToolStripMenuItem, this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(288, 98);
		this.contextMenuStrip1.Opening += new System.ComponentModel.CancelEventHandler(this.contextMenuStrip1_Opening);
		this.agregarProductoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.agregarProductoToolStripMenuItem.Name = "agregarProductoToolStripMenuItem";
		this.agregarProductoToolStripMenuItem.ShortcutKeyDisplayString = "[Enter]";
		this.agregarProductoToolStripMenuItem.Size = new System.Drawing.Size(287, 22);
		this.agregarProductoToolStripMenuItem.Text = "Agregar producto";
		this.agregarProductoToolStripMenuItem.Click += new System.EventHandler(this.agregarProductoToolStripMenuItem_Click);
		this.agregarCAJAToolStripMenuItem.Image = OptimaVentas.Properties.Resources.caja1;
		this.agregarCAJAToolStripMenuItem.Name = "agregarCAJAToolStripMenuItem";
		this.agregarCAJAToolStripMenuItem.Size = new System.Drawing.Size(287, 22);
		this.agregarCAJAToolStripMenuItem.Text = "Agregar CAJA";
		this.agregarCAJAToolStripMenuItem.Click += new System.EventHandler(this.agregarCAJAToolStripMenuItem_Click);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(284, 6);
		this.agregarTODOSToolStripMenuItem.Name = "agregarTODOSToolStripMenuItem";
		this.agregarTODOSToolStripMenuItem.Size = new System.Drawing.Size(287, 22);
		this.agregarTODOSToolStripMenuItem.Text = "Agregar TODOS los productos";
		this.agregarTODOSToolStripMenuItem.Click += new System.EventHandler(this.agregarTODOSToolStripMenuItem_Click);
		this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem.Name = "agregarSoloLosQueTienenExistencia0ToolStripMenuItem";
		this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem.Size = new System.Drawing.Size(287, 22);
		this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem.Text = "Agregar solo los que tienen Existencia=0";
		this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem.Click += new System.EventHandler(this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem_Click);
		this.panel1.BackColor = System.Drawing.Color.Silver;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 624);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(954, 47);
		this.panel1.TabIndex = 10;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(857, 9);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(85, 28);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.Text = "Guardar";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.label2.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(767, 596);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(69, 13);
		this.label2.TabIndex = 15;
		this.label2.Text = "Importe Total";
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		TextEdit val = this.txtImporteTotal;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Location = new System.Drawing.Point(842, 591);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Name = "txtImporteTotal";
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtImporteTotal.Properties.Mask.EditMask = "c";
		this.txtImporteTotal.Properties.Mask.MaskType = (MaskType)3;
		this.txtImporteTotal.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtImporteTotal.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Size = new System.Drawing.Size(93, 22);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).TabIndex = 14;
		((BaseEdit)this.txtImporteTotal).TabStop = false;
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Location = new System.Drawing.Point(773, 24);
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Name = "checkEditInventariada";
		((RepositoryItem)this.checkEditInventariada.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.checkEditInventariada.Properties).Appearance.Options.UseFont = true;
		this.checkEditInventariada.Properties.Caption = "Inventariada";
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Size = new System.Drawing.Size(118, 24);
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).TabIndex = 18;
		((BaseEdit)this.checkEditInventariada).TabStop = false;
		this.tabControl1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.tabControl1.Controls.Add(this.tabPage1);
		this.tabControl1.Controls.Add(this.tabPage2);
		this.tabControl1.Location = new System.Drawing.Point(12, 74);
		this.tabControl1.Name = "tabControl1";
		this.tabControl1.SelectedIndex = 0;
		this.tabControl1.Size = new System.Drawing.Size(930, 511);
		this.tabControl1.TabIndex = 19;
		this.tabPage1.Controls.Add(this.dataGridView1);
		this.tabPage1.Location = new System.Drawing.Point(4, 22);
		this.tabPage1.Name = "tabPage1";
		this.tabPage1.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage1.Size = new System.Drawing.Size(922, 485);
		this.tabPage1.TabIndex = 0;
		this.tabPage1.Text = "Productos";
		this.tabPage1.UseVisualStyleBackColor = true;
		this.tabPage2.Controls.Add((System.Windows.Forms.Control)(object)this.txtObservaciones);
		this.tabPage2.Location = new System.Drawing.Point(4, 22);
		this.tabPage2.Name = "tabPage2";
		this.tabPage2.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage2.Size = new System.Drawing.Size(922, 485);
		this.tabPage2.TabIndex = 1;
		this.tabPage2.Text = "Observaciones";
		this.tabPage2.UseVisualStyleBackColor = true;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Location = new System.Drawing.Point(3, 3);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Name = "txtObservaciones";
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Options.UseFont = true;
		((RepositoryItemTextEdit)this.txtObservaciones.Properties).CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Size = new System.Drawing.Size(916, 479);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).TabIndex = 0;
		this.dxErrorProvider1.ContainerControl = this;
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(118, 32);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(74, 13);
		this.label3.TabIndex = 23;
		this.label3.Text = "Departamento";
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
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(290, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 22;
		((BaseEdit)this.txtDpto).EditValueChanged += new System.EventHandler(this.txtDpto_EditValueChanged);
		((System.Windows.Forms.Control)(object)this.txtProveedor).Location = new System.Drawing.Point(417, 48);
		((System.Windows.Forms.Control)(object)this.txtProveedor).Name = "txtProveedor";
		((RepositoryItemButtonEdit)this.txtProveedor.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemTextEdit)this.txtProveedor.Properties).MaxLength = 100;
		((System.Windows.Forms.Control)(object)this.txtProveedor).Size = new System.Drawing.Size(307, 20);
		((System.Windows.Forms.Control)(object)this.txtProveedor).TabIndex = 24;
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(414, 32);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(56, 13);
		this.label4.TabIndex = 25;
		this.label4.Text = "Proveedor";
		this.bImprimir.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bImprimir.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bImprimir.Image = OptimaVentas.Properties.Resources.print;
		this.bImprimir.Location = new System.Drawing.Point(897, 20);
		this.bImprimir.Name = "bImprimir";
		this.bImprimir.Size = new System.Drawing.Size(45, 36);
		this.bImprimir.TabIndex = 17;
		this.bImprimir.TabStop = false;
		this.bImprimir.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bImprimir.UseVisualStyleBackColor = true;
		this.bImprimir.Click += new System.EventHandler(this.bImprimir_Click);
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
		this.Existencia.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		this.Existencia.HeaderText = "Existencia";
		this.Existencia.Name = "Existencia";
		this.Existencia.ReadOnly = true;
		this.Existencia.Width = 80;
		this.PCosto.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle.Format = "c";
		this.PCosto.DefaultCellStyle = dataGridViewCellStyle;
		this.PCosto.HeaderText = "PCosto";
		this.PCosto.Name = "PCosto";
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
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(954, 671);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtProveedor);
		base.Controls.Add(this.label4);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		base.Controls.Add(this.tabControl1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditInventariada);
		base.Controls.Add(this.bImprimir);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtImporteTotal);
		base.Controls.Add(this.panel1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.txtNo);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Recepciones_Nueva";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Recepciones - Nueva";
		base.FormClosing += new System.Windows.Forms.FormClosingEventHandler(this.Recepciones_Nueva_FormClosing);
		base.Load += new System.EventHandler(this.Recepciones_Nueva_Load);
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).EndInit();
		this.tabControl1.ResumeLayout(false);
		this.tabPage1.ResumeLayout(false);
		this.tabPage2.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtProveedor.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
