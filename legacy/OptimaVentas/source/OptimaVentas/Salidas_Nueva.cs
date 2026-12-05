using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;
using OptimaVentas.Properties;
using Word;

namespace OptimaVentas;

public class Salidas_Nueva : Form
{
	private int IdSalida;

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

	private TabControl tabControl1;

	private TabPage tabPage1;

	private TabPage tabPage2;

	private MemoEdit txtObservaciones;

	private Label label3;

	private LookUpEdit txtDpto;

	private DataGridViewTextBoxColumn Codigo;

	private DataGridViewTextBoxColumn Nombre;

	private DataGridViewTextBoxColumn Existencia;

	private DataGridViewTextBoxColumn PCosto;

	private DataGridViewTextBoxColumn Cantidad;

	private DataGridViewTextBoxColumn Importe;

	private Label label4;

	private ComboBoxEdit txtCliente;

	private ToolStripMenuItem agregarCajaToolStripMenuItem;

	public Salidas_Nueva(int IdSalidaP)
	{
		InitializeComponent();
		IdSalida = IdSalidaP;
	}

	private void Mermas_Nueva_Load(object sender, EventArgs e)
	{
		AdoProd.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Departamentos ORDER BY IdDpto";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDpto.Properties).ValueMember = "IdDpto";
		Ado1.SelecionSQL = "SELECT DISTINCT Cliente FROM Salidas WHERE Cliente IS NOT NULL ORDER BY Cliente";
		Ado1.Inicializar();
		for (int i = 0; i < Ado1.CantRegistro; i++)
		{
			txtCliente.Properties.Items.Add((object)Ado1.Tabla.Rows[i]["Cliente"].ToString());
		}
		Ado1.SelecionSQL = "SELECT * FROM Salidas WHERE IdSalida=" + IdSalida;
		Ado1.Inicializar();
		if (IdSalida == 0)
		{
			txtFecha.DateTime = DateTime.Today;
			return;
		}
		txtNo.Text = "No. " + Ado1.Registro("IdSalida");
		((BaseEdit)txtDpto).EditValue = Convert.ToInt32(Ado1.Registro("Departamento"));
		((Control)(object)txtCliente).Text = Ado1.Registro("Cliente");
		txtFecha.DateTime = Convert.ToDateTime(Ado1.Registro("Fecha"));
		checkEditInventariada.Checked = Convert.ToBoolean(Ado1.Registro("Inventariada"));
		((Control)(object)txtObservaciones).Text = Ado1.Registro("Observaciones");
		AdoProd.SelecionSQL = "SELECT Salidas_Detalle.Codigo, Productos.Nombre, ConsultaExistencias.Saldo, Salidas_Detalle.PCosto, Salidas_Detalle.Cantidad\r\n                                        FROM ConsultaExistencias INNER JOIN (Salidas INNER JOIN (Productos INNER JOIN Salidas_Detalle ON Productos.Codigo = Salidas_Detalle.Codigo) ON Salidas.IdSalida = Salidas_Detalle.IdSalida) ON (ConsultaExistencias.Codigo = Salidas_Detalle.Codigo) AND (ConsultaExistencias.Departamento = Salidas.Departamento)\r\n                                        WHERE (((Salidas_Detalle.IdSalida)=" + IdSalida + ")) ORDER BY Salidas_Detalle.Codigo;";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"], AdoProd.Tabla.Rows[i]["Nombre"], Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Saldo"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), Convert.ToDouble(AdoProd.Tabla.Rows[i]["Cantidad"]), 0);
		}
		CalcularTotales();
		if (checkEditInventariada.Checked)
		{
			Text = "Salidas - Ver";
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
			Text = "Salidas - Modificar";
		}
	}

	private void txtDpto_EditValueChanged(object sender, EventArgs e)
	{
		if (((BaseEdit)txtDpto).EditValue != null)
		{
			dataGridView1.Rows.Clear();
			dataGridView1.ContextMenuStrip = contextMenuStrip1;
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
		if (dataGridView1.Rows.Count == 0)
		{
			MessageBox.Show("No hay Productos que guardar", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
			return;
		}
		string text = "";
		bool flag = false;
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			if (Convert.ToDouble(dataGridView1.Rows[i].Cells["Cantidad"].Value) <= 0.0)
			{
				MessageBox.Show("Ningún producto puede tener una cantidad menor o igual a cero", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
				return;
			}
			if (Convert.ToDouble(dataGridView1.Rows[i].Cells["Cantidad"].Value) > Convert.ToDouble(dataGridView1.Rows[i].Cells["Existencia"].Value))
			{
				string text2 = text;
				text = text2 + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() + " - " + dataGridView1.Rows[i].Cells["Nombre"].Value.ToString() + "\n";
				flag = true;
			}
		}
		if (flag)
		{
			MessageBox.Show("Está intentando destruir una Cantida mayor que la Existencia de:\n" + text, "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
		}
		else if (!checkEditInventariada.Checked || MessageBox.Show("¿ Está seguro que desea guardar esta Merma como ''Inventariada'' ?\nYa no podrá modificarla", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.No)
		{
			if (IdSalida == 0)
			{
				Ado1.Nuevo();
			}
			Ado1.Registro("Departamento", ((BaseEdit)txtDpto).EditValue.ToString());
			Ado1.Registro("Cliente", ((Control)(object)txtCliente).Text.Trim());
			Ado1.Registro("Fecha", txtFecha.DateTime.ToShortDateString());
			Ado1.Registro("Inventariada", ((BaseEdit)checkEditInventariada).EditValue.ToString());
			Ado1.Registro("Observaciones", ((Control)(object)txtObservaciones).Text.Trim());
			Ado1.Salvar();
			if (IdSalida == 0)
			{
				Ado1.SelecionSQL = "SELECT MAX(IdSalida) AS Ultima FROM Salidas";
				Ado1.Inicializar();
				IdSalida = Convert.ToInt32(Ado1.Registro(0));
			}
			Ado1.SelecionSQL = "DELETE FROM Salidas_Detalle WHERE IdSalida=" + IdSalida;
			Ado1.Inicializar();
			Ado1.SelecionSQL = "SELECT * FROM Salidas_Detalle WHERE IdSalida=" + IdSalida;
			Ado1.Inicializar_NoKey();
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("IdSalida", IdSalida.ToString());
				Ado1.Registro("Codigo", dataGridView1.Rows[i].Cells["Codigo"].Value.ToString());
				Ado1.Registro("PCosto", dataGridView1.Rows[i].Cells["PCosto"].Value.ToString());
				Ado1.Registro("Cantidad", dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			DialogResult = DialogResult.OK;
		}
	}

	private void Mermas_Nueva_FormClosing(object sender, FormClosingEventArgs e)
	{
		if (IdSalida == 0 && dataGridView1.Rows.Count > 0 && MessageBox.Show("¿ Está seguro que desea salir sin guardar la Salida ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.No)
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
			((_Application)val).Selection.InsertAfter("SALIDA - " + txtNo.Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("FECHA: " + txtFecha.DateTime.ToLongDateString().ToUpper() + "\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("DEPARTAMENTO: " + ((Control)(object)txtDpto).Text + "\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("CLIENTE: " + ((Control)(object)txtCliente).Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			string text = "Código*Descripción*P. Costo*Cantidad*Importe\n";
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				string text2 = text;
				text = text2 + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() + "*" + dataGridView1.Rows[i].Cells["Nombre"].Value.ToString().Replace("*", "") + "*" + Convert.ToDecimal(dataGridView1.Rows[i].Cells["PCosto"].Value).ToString("c") + "*" + dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString() + "*" + Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value).ToString("c") + "\n";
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
		if (Editar && ((BaseEdit)txtDpto).EditValue != null && e.KeyCode == Keys.Return)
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
				MessageBox.Show("Ya agregó ese Producto a la Salida", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
				return;
			}
		}
		AdoProd.SelecionSQL = "SELECT PCosto, Saldo FROM ConsultaExistencias WHERE Departamento=" + ((BaseEdit)txtDpto).EditValue.ToString() + " AND Codigo=" + ((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString();
		AdoProd.Inicializar();
		if (AdoProd.CantRegistro > 0)
		{
			decimal num = Convert.ToDecimal(AdoProd.Registro("PCosto"));
			double num2 = Convert.ToDouble(AdoProd.Registro("Saldo"));
			if (num2 > 0.0)
			{
				dataGridView1.Rows.Add(((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString(), ((Control)(object)agregar_Productos.txtProducto).Text, num2, num, Convert.ToDouble(((BaseEdit)agregar_Productos.txtCantidad).EditValue), 0);
				CalcularTotales();
			}
			else
			{
				MessageBox.Show("No hay existencia de " + ((Control)(object)agregar_Productos.txtProducto).Text + " en este Departamento", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
			}
		}
		else
		{
			MessageBox.Show("No hay existencia de " + ((Control)(object)agregar_Productos.txtProducto).Text + " en este Departamento", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
		}
	}

	private void agregarCajaToolStripMenuItem_Click(object sender, EventArgs e)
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
					MessageBox.Show("Ya agregó ese Producto a la Salida", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
					return;
				}
			}
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"].ToString(), AdoProd.Tabla.Rows[i]["Nombre"].ToString(), Convert.ToDouble(AdoProd.Tabla.Rows[i]["Saldo"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), Convert.ToDouble(AdoProd.Tabla.Rows[i]["Cantidad"].ToString()) * Convert.ToDouble(((BaseEdit)agregar_Caja.txtCantidad).EditValue), 0);
		}
		CalcularTotales();
	}

	private void dataGridView1_CellValueChanged(object sender, DataGridViewCellEventArgs e)
	{
		if (dataGridView1.Rows.Count <= 0)
		{
			return;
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
		//IL_00d4: Unknown result type (might be due to invalid IL or missing references)
		//IL_00de: Expected Obj, but got Unknown
		//IL_00ea: Unknown result type (might be due to invalid IL or missing references)
		//IL_00f4: Expected Obj, but got Unknown
		//IL_0116: Unknown result type (might be due to invalid IL or missing references)
		//IL_0120: Expected Obj, but got Unknown
		//IL_012c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0136: Expected Obj, but got Unknown
		//IL_0142: Unknown result type (might be due to invalid IL or missing references)
		//IL_014c: Expected Obj, but got Unknown
		//IL_0282: Unknown result type (might be due to invalid IL or missing references)
		//IL_0288: Expected Obj, but got Unknown
		//IL_02ad: Unknown result type (might be due to invalid IL or missing references)
		//IL_02b3: Expected Obj, but got Unknown
		//IL_0fa4: Unknown result type (might be due to invalid IL or missing references)
		//IL_0faa: Expected Obj, but got Unknown
		//IL_0fd6: Unknown result type (might be due to invalid IL or missing references)
		//IL_0fdc: Expected Obj, but got Unknown
		//IL_110a: Unknown result type (might be due to invalid IL or missing references)
		//IL_1110: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle2 = new System.Windows.Forms.DataGridViewCellStyle();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Salidas_Nueva));
		this.txtFecha = new DateEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.txtNo = new System.Windows.Forms.Label();
		this.dataGridView1 = new System.Windows.Forms.DataGridView();
		this.Codigo = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Nombre = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Existencia = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.PCosto = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Cantidad = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Importe = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.agregarProductoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label2 = new System.Windows.Forms.Label();
		this.txtImporteTotal = new TextEdit();
		this.bImprimir = new System.Windows.Forms.Button();
		this.checkEditInventariada = new CheckEdit();
		this.tabControl1 = new System.Windows.Forms.TabControl();
		this.tabPage1 = new System.Windows.Forms.TabPage();
		this.tabPage2 = new System.Windows.Forms.TabPage();
		this.txtObservaciones = new MemoEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.txtDpto = new LookUpEdit();
		this.label4 = new System.Windows.Forms.Label();
		this.txtCliente = new ComboBoxEdit();
		this.agregarCajaToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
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
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtCliente.Properties).BeginInit();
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
		this.dataGridView1.Columns.AddRange(this.Codigo, this.Nombre, this.Existencia, this.PCosto, this.Cantidad, this.Importe);
		this.dataGridView1.Dock = System.Windows.Forms.DockStyle.Fill;
		this.dataGridView1.EditMode = System.Windows.Forms.DataGridViewEditMode.EditOnEnter;
		this.dataGridView1.Location = new System.Drawing.Point(3, 3);
		this.dataGridView1.Name = "dataGridView1";
		this.dataGridView1.Size = new System.Drawing.Size(916, 480);
		this.dataGridView1.TabIndex = 9;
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
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[2] { this.agregarProductoToolStripMenuItem, this.agregarCajaToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(211, 70);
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
		this.label2.Location = new System.Drawing.Point(770, 597);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(69, 13);
		this.label2.TabIndex = 15;
		this.label2.Text = "Importe Total";
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		TextEdit val = this.txtImporteTotal;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Location = new System.Drawing.Point(845, 592);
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
		this.tabControl1.Size = new System.Drawing.Size(930, 512);
		this.tabControl1.TabIndex = 19;
		this.tabPage1.Controls.Add(this.dataGridView1);
		this.tabPage1.Location = new System.Drawing.Point(4, 22);
		this.tabPage1.Name = "tabPage1";
		this.tabPage1.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage1.Size = new System.Drawing.Size(922, 486);
		this.tabPage1.TabIndex = 0;
		this.tabPage1.Text = "Productos";
		this.tabPage1.UseVisualStyleBackColor = true;
		this.tabPage2.Controls.Add((System.Windows.Forms.Control)(object)this.txtObservaciones);
		this.tabPage2.Location = new System.Drawing.Point(4, 22);
		this.tabPage2.Name = "tabPage2";
		this.tabPage2.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage2.Size = new System.Drawing.Size(922, 486);
		this.tabPage2.TabIndex = 1;
		this.tabPage2.Text = "Observaciones";
		this.tabPage2.UseVisualStyleBackColor = true;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Location = new System.Drawing.Point(3, 3);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Name = "txtObservaciones";
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Options.UseFont = true;
		((RepositoryItemTextEdit)this.txtObservaciones.Properties).CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Size = new System.Drawing.Size(916, 480);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).TabIndex = 0;
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(118, 32);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(74, 13);
		this.label3.TabIndex = 21;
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
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 9;
		((BaseEdit)this.txtDpto).EditValueChanged += new System.EventHandler(this.txtDpto_EditValueChanged);
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(414, 32);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(39, 13);
		this.label4.TabIndex = 22;
		this.label4.Text = "Cliente";
		((System.Windows.Forms.Control)(object)this.txtCliente).Location = new System.Drawing.Point(417, 48);
		((System.Windows.Forms.Control)(object)this.txtCliente).Name = "txtCliente";
		((RepositoryItemButtonEdit)this.txtCliente.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemTextEdit)this.txtCliente.Properties).MaxLength = 150;
		((System.Windows.Forms.Control)(object)this.txtCliente).Size = new System.Drawing.Size(307, 20);
		((System.Windows.Forms.Control)(object)this.txtCliente).TabIndex = 10;
		this.agregarCajaToolStripMenuItem.Image = OptimaVentas.Properties.Resources.caja1;
		this.agregarCajaToolStripMenuItem.Name = "agregarCajaToolStripMenuItem";
		this.agregarCajaToolStripMenuItem.Size = new System.Drawing.Size(210, 22);
		this.agregarCajaToolStripMenuItem.Text = "Agregar Caja";
		this.agregarCajaToolStripMenuItem.Click += new System.EventHandler(this.agregarCajaToolStripMenuItem_Click);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(954, 671);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCliente);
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
		base.Name = "Salidas_Nueva";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Salidas - Nueva";
		base.FormClosing += new System.Windows.Forms.FormClosingEventHandler(this.Mermas_Nueva_FormClosing);
		base.Load += new System.EventHandler(this.Mermas_Nueva_Load);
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
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtCliente.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
