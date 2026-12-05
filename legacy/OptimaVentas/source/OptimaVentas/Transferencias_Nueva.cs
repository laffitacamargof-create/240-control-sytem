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

public class Transferencias_Nueva : Form
{
	private int IdTransferencia;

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

	private LookUpEdit txtDestino;

	private Label label3;

	private CheckEdit checkEditInventariada;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem agregarProductoToolStripMenuItem;

	private ToolStripSeparator toolStripMenuItem1;

	private ToolStripMenuItem agregarSoloLosQueTienenExistencia0ToolStripMenuItem;

	private TabControl tabControl1;

	private TabPage tabPage1;

	private TabPage tabPage2;

	private MemoEdit txtObservaciones;

	private Label label4;

	private LookUpEdit txtOrigen;

	private DXErrorProvider dxErrorProvider1;

	private DataGridViewTextBoxColumn Codigo;

	private DataGridViewTextBoxColumn Nombre;

	private DataGridViewTextBoxColumn Existencia;

	private DataGridViewTextBoxColumn PCosto;

	private DataGridViewTextBoxColumn Cantidad;

	private DataGridViewTextBoxColumn Importe;

	public Transferencias_Nueva(int IdTransferenciaP)
	{
		InitializeComponent();
		IdTransferencia = IdTransferenciaP;
	}

	private void Transferencias_Nueva_Load(object sender, EventArgs e)
	{
		AdoProd.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Departamentos ORDER BY IdDpto";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtOrigen.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtOrigen.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtOrigen.Properties).ValueMember = "IdDpto";
		((RepositoryItemLookUpEditBase)txtDestino.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDestino.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDestino.Properties).ValueMember = "IdDpto";
		Ado1.SelecionSQL = "SELECT * FROM Transferencias WHERE IdTransferencia=" + IdTransferencia;
		Ado1.Inicializar();
		if (IdTransferencia == 0)
		{
			txtFecha.DateTime = DateTime.Today;
			((BaseEdit)txtOrigen).EditValue = 1;
			return;
		}
		txtNo.Text = "No. " + Ado1.Registro("IdTransferencia");
		txtFecha.DateTime = Convert.ToDateTime(Ado1.Registro("Fecha"));
		((BaseEdit)txtOrigen).EditValue = Convert.ToInt32(Ado1.Registro("Origen"));
		((BaseEdit)txtDestino).EditValue = Convert.ToInt32(Ado1.Registro("Departamento"));
		checkEditInventariada.Checked = Convert.ToBoolean(Ado1.Registro("Inventariada"));
		((Control)(object)txtObservaciones).Text = Ado1.Registro("Observaciones");
		AdoProd.SelecionSQL = "SELECT Transferencias_Detalle.Codigo, Productos.Nombre, ConsultaExistencias.Saldo, Transferencias_Detalle.PCosto, Transferencias_Detalle.Cantidad\r\n                                        FROM Transferencias INNER JOIN (ConsultaExistencias INNER JOIN (Productos INNER JOIN Transferencias_Detalle ON Productos.Codigo = Transferencias_Detalle.Codigo) ON ConsultaExistencias.Codigo = Transferencias_Detalle.Codigo) ON (ConsultaExistencias.Departamento = Transferencias.Origen) AND (Transferencias.IdTransferencia = Transferencias_Detalle.IdTransferencia)\r\n                                        WHERE (((Transferencias_Detalle.IdTransferencia)=" + IdTransferencia + ")) ORDER BY Transferencias_Detalle.Codigo;";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"].ToString(), AdoProd.Tabla.Rows[i]["Nombre"], Convert.ToDouble(AdoProd.Tabla.Rows[i]["Saldo"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), Convert.ToDouble(AdoProd.Tabla.Rows[i]["Cantidad"]), 0);
		}
		CalcularTotales();
		if (checkEditInventariada.Checked)
		{
			Text = "Transferencias - Ver";
			((RepositoryItem)txtFecha.Properties).ReadOnly = true;
			((RepositoryItem)txtOrigen.Properties).ReadOnly = true;
			((RepositoryItem)txtDestino.Properties).ReadOnly = true;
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
			Text = "Transferencias - Modificar";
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

	private void txtOrigen_EditValueChanged(object sender, EventArgs e)
	{
		dataGridView1.Rows.Clear();
		dxErrorProvider1.ClearErrors();
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
		if (Convert.ToInt32(((BaseEdit)txtDestino).EditValue) == 0)
		{
			dxErrorProvider1.SetError((Control)(object)txtDestino, "selecione el Destino");
			return;
		}
		if (Convert.ToInt32(((BaseEdit)txtOrigen).EditValue) == Convert.ToInt32(((BaseEdit)txtDestino).EditValue))
		{
			dxErrorProvider1.SetError((Control)(object)txtDestino, "el Origen y el Destino no pueden ser el mismo");
			return;
		}
		if (dataGridView1.Rows.Count == 0)
		{
			MessageBox.Show("No hay Productos que guardar en la Transferencia", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
			return;
		}
		string text = "";
		bool flag = false;
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			if (Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value) <= 0m)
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
			MessageBox.Show("Está intentando transferir una Cantida mayor que la Existencia de:\n" + text, "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
		}
		else if (!checkEditInventariada.Checked || MessageBox.Show("¿ Está seguro que desea guardar esta Transfrencia como ''Inventariada'' ?\nYa no podrá modificarla", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.No)
		{
			if (IdTransferencia == 0)
			{
				Ado1.Nuevo();
			}
			Ado1.Registro("Fecha", txtFecha.DateTime.ToShortDateString());
			Ado1.Registro("Origen", ((BaseEdit)txtOrigen).EditValue.ToString());
			Ado1.Registro("Departamento", ((BaseEdit)txtDestino).EditValue.ToString());
			Ado1.Registro("Inventariada", ((BaseEdit)checkEditInventariada).EditValue.ToString());
			Ado1.Registro("Observaciones", ((Control)(object)txtObservaciones).Text.Trim());
			Ado1.Salvar();
			if (IdTransferencia == 0)
			{
				Ado1.SelecionSQL = "SELECT MAX(IdTransferencia) AS Ultima FROM Transferencias";
				Ado1.Inicializar();
				IdTransferencia = Convert.ToInt32(Ado1.Registro(0));
			}
			Ado1.SelecionSQL = "DELETE FROM Transferencias_Detalle WHERE IdTransferencia=" + IdTransferencia;
			Ado1.Inicializar_NoKey();
			Ado1.SelecionSQL = "SELECT * FROM Transferencias_Detalle WHERE IdTransferencia=" + IdTransferencia;
			Ado1.Inicializar_NoKey();
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("IdTransferencia", IdTransferencia.ToString());
				Ado1.Registro("Codigo", dataGridView1.Rows[i].Cells["Codigo"].Value.ToString());
				Ado1.Registro("PCosto", dataGridView1.Rows[i].Cells["PCosto"].Value.ToString());
				Ado1.Registro("Cantidad", dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			DialogResult = DialogResult.OK;
		}
	}

	private void Transferencias_Nueva_FormClosing(object sender, FormClosingEventArgs e)
	{
		if (IdTransferencia == 0 && dataGridView1.Rows.Count > 0 && MessageBox.Show("¿ Está seguro que desea salir sin guardar la Transferencia ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.No)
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
			((_Application)val).Selection.InsertAfter("TRANSFERENCIA - " + txtNo.Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("FECHA: " + txtFecha.DateTime.ToLongDateString().ToUpper() + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("ORIGEN: " + ((Control)(object)txtOrigen).Text + "\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("DESTINO: " + ((Control)(object)txtDestino).Text + "\n\n");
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
				MessageBox.Show("Ya agregó ese Producto a la Transferencia", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
				return;
			}
		}
		AdoProd.SelecionSQL = "SELECT PCosto, Saldo FROM ConsultaExistencias WHERE Departamento=" + ((BaseEdit)txtOrigen).EditValue.ToString() + " AND Codigo=" + ((BaseEdit)agregar_Productos.txtProducto).EditValue.ToString();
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
				MessageBox.Show("No hay existencia de " + ((Control)(object)agregar_Productos.txtProducto).Text + " en " + ((Control)(object)txtOrigen).Text, "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
			}
		}
		else
		{
			MessageBox.Show("No hay existencia de " + ((Control)(object)agregar_Productos.txtProducto).Text + " en " + ((Control)(object)txtOrigen).Text, "Atención", MessageBoxButtons.OK, MessageBoxIcon.Asterisk);
		}
	}

	private void agregarSoloLosQueTienenExistencia0ToolStripMenuItem_Click(object sender, EventArgs e)
	{
		AdoProd.SelecionSQL = "SELECT Codigo, Nombre, PCosto, Saldo FROM ConsultaExistencias WHERE Departamento=" + ((BaseEdit)txtOrigen).EditValue.ToString() + " AND Saldo>0 AND Activo=True";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["Codigo"].ToString(), AdoProd.Tabla.Rows[i]["Nombre"].ToString(), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Saldo"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PCosto"]), 0, 0);
		}
	}

	private void contextMenuStrip1_Opening(object sender, CancelEventArgs e)
	{
		agregarSoloLosQueTienenExistencia0ToolStripMenuItem.Enabled = dataGridView1.Rows.Count == 0;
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
		//IL_00ea: Unknown result type (might be due to invalid IL or missing references)
		//IL_00f4: Expected Obj, but got Unknown
		//IL_0100: Unknown result type (might be due to invalid IL or missing references)
		//IL_010a: Expected Obj, but got Unknown
		//IL_0116: Unknown result type (might be due to invalid IL or missing references)
		//IL_0120: Expected Obj, but got Unknown
		//IL_0142: Unknown result type (might be due to invalid IL or missing references)
		//IL_014c: Expected Obj, but got Unknown
		//IL_0158: Unknown result type (might be due to invalid IL or missing references)
		//IL_0162: Expected Obj, but got Unknown
		//IL_0169: Unknown result type (might be due to invalid IL or missing references)
		//IL_0173: Expected Obj, but got Unknown
		//IL_02aa: Unknown result type (might be due to invalid IL or missing references)
		//IL_02b0: Expected Obj, but got Unknown
		//IL_02d5: Unknown result type (might be due to invalid IL or missing references)
		//IL_02db: Expected Obj, but got Unknown
		//IL_0ce6: Unknown result type (might be due to invalid IL or missing references)
		//IL_0cec: Expected Obj, but got Unknown
		//IL_0d18: Unknown result type (might be due to invalid IL or missing references)
		//IL_0d1e: Expected Obj, but got Unknown
		//IL_11c8: Unknown result type (might be due to invalid IL or missing references)
		//IL_11ce: Expected Obj, but got Unknown
		//IL_11fa: Unknown result type (might be due to invalid IL or missing references)
		//IL_1200: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle2 = new System.Windows.Forms.DataGridViewCellStyle();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Transferencias_Nueva));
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
		this.toolStripMenuItem1 = new System.Windows.Forms.ToolStripSeparator();
		this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label2 = new System.Windows.Forms.Label();
		this.txtImporteTotal = new TextEdit();
		this.bImprimir = new System.Windows.Forms.Button();
		this.txtDestino = new LookUpEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.checkEditInventariada = new CheckEdit();
		this.tabControl1 = new System.Windows.Forms.TabControl();
		this.tabPage1 = new System.Windows.Forms.TabPage();
		this.tabPage2 = new System.Windows.Forms.TabPage();
		this.txtObservaciones = new MemoEdit();
		this.label4 = new System.Windows.Forms.Label();
		this.txtOrigen = new LookUpEdit();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDestino.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).BeginInit();
		this.tabControl1.SuspendLayout();
		this.tabPage1.SuspendLayout();
		this.tabPage2.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtOrigen.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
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
		((System.Windows.Forms.Control)(object)this.txtFecha).TabIndex = 5;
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
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[3] { this.agregarProductoToolStripMenuItem, this.toolStripMenuItem1, this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(288, 54);
		this.contextMenuStrip1.Opening += new System.ComponentModel.CancelEventHandler(this.contextMenuStrip1_Opening);
		this.agregarProductoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.agregarProductoToolStripMenuItem.Name = "agregarProductoToolStripMenuItem";
		this.agregarProductoToolStripMenuItem.ShortcutKeyDisplayString = "[Enter]";
		this.agregarProductoToolStripMenuItem.Size = new System.Drawing.Size(287, 22);
		this.agregarProductoToolStripMenuItem.Text = "Agregar producto";
		this.agregarProductoToolStripMenuItem.Click += new System.EventHandler(this.agregarProductoToolStripMenuItem_Click);
		this.toolStripMenuItem1.Name = "toolStripMenuItem1";
		this.toolStripMenuItem1.Size = new System.Drawing.Size(284, 6);
		this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem.Name = "agregarSoloLosQueTienenExistencia0ToolStripMenuItem";
		this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem.Size = new System.Drawing.Size(287, 22);
		this.agregarSoloLosQueTienenExistencia0ToolStripMenuItem.Text = "Agregar solo los que tienen Existencia>0";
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
		((System.Windows.Forms.Control)(object)this.txtDestino).Location = new System.Drawing.Point(307, 48);
		((System.Windows.Forms.Control)(object)this.txtDestino).Name = "txtDestino";
		((RepositoryItemButtonEdit)this.txtDestino.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtDestino.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Departamento", "Departamento")
		});
		((RepositoryItem)this.txtDestino.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtDestino.Properties).ShowFooter = false;
		this.txtDestino.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtDestino).Size = new System.Drawing.Size(180, 20);
		((System.Windows.Forms.Control)(object)this.txtDestino).TabIndex = 9;
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(304, 32);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(43, 13);
		this.label3.TabIndex = 19;
		this.label3.Text = "Destino";
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Location = new System.Drawing.Point(773, 24);
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Name = "checkEditInventariada";
		((RepositoryItem)this.checkEditInventariada.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 12f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.checkEditInventariada.Properties).Appearance.Options.UseFont = true;
		this.checkEditInventariada.Properties.Caption = "Inventariada";
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).Size = new System.Drawing.Size(118, 24);
		((System.Windows.Forms.Control)(object)this.checkEditInventariada).TabIndex = 20;
		((BaseEdit)this.checkEditInventariada).TabStop = false;
		this.tabControl1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.tabControl1.Controls.Add(this.tabPage1);
		this.tabControl1.Controls.Add(this.tabPage2);
		this.tabControl1.Location = new System.Drawing.Point(12, 74);
		this.tabControl1.Name = "tabControl1";
		this.tabControl1.SelectedIndex = 0;
		this.tabControl1.Size = new System.Drawing.Size(930, 511);
		this.tabControl1.TabIndex = 21;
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
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(118, 32);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(38, 13);
		this.label4.TabIndex = 23;
		this.label4.Text = "Origen";
		((System.Windows.Forms.Control)(object)this.txtOrigen).Location = new System.Drawing.Point(121, 48);
		((System.Windows.Forms.Control)(object)this.txtOrigen).Name = "txtOrigen";
		((RepositoryItemButtonEdit)this.txtOrigen.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtOrigen.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Departamento", "Departamento")
		});
		((RepositoryItem)this.txtOrigen.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtOrigen.Properties).ShowFooter = false;
		this.txtOrigen.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtOrigen).Size = new System.Drawing.Size(180, 20);
		((System.Windows.Forms.Control)(object)this.txtOrigen).TabIndex = 7;
		((BaseEdit)this.txtOrigen).EditValueChanged += new System.EventHandler(this.txtOrigen_EditValueChanged);
		this.dxErrorProvider1.ContainerControl = this;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(954, 671);
		base.Controls.Add(this.label4);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtOrigen);
		base.Controls.Add(this.tabControl1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditInventariada);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtDestino);
		base.Controls.Add(this.bImprimir);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtImporteTotal);
		base.Controls.Add(this.panel1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.txtNo);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Transferencias_Nueva";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Transferencias - Nueva";
		base.FormClosing += new System.Windows.Forms.FormClosingEventHandler(this.Transferencias_Nueva_FormClosing);
		base.Load += new System.EventHandler(this.Transferencias_Nueva_Load);
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtDestino.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).EndInit();
		this.tabControl1.ResumeLayout(false);
		this.tabPage1.ResumeLayout(false);
		this.tabPage2.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtOrigen.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
