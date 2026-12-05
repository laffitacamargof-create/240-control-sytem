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

public class Ajustes_Nueva : Form
{
	private int IdCuentaCasa;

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

	private LookUpEdit txtDpto;

	private Label label3;

	private CheckEdit checkEditInventariada;

	private TabControl tabControl1;

	private TabPage tabPage1;

	private TabPage tabPage2;

	private MemoEdit txtObservaciones;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem agregarProductoToolStripMenuItem;

	private Label label4;

	private DataGridViewTextBoxColumn IdCartaTecnica;

	private DataGridViewTextBoxColumn Codigo;

	private DataGridViewTextBoxColumn Nombre;

	private DataGridViewTextBoxColumn PVenta;

	private DataGridViewTextBoxColumn Cantidad;

	private DataGridViewTextBoxColumn Importe;

	public Ajustes_Nueva(int IdCuentaCasaP)
	{
		InitializeComponent();
		IdCuentaCasa = IdCuentaCasaP;
	}

	private void Ventas_Nueva_Load(object sender, EventArgs e)
	{
		AdoProd.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Departamentos ORDER BY Departamento";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDpto.Properties).ValueMember = "IdDpto";
		Ado1.SelecionSQL = "SELECT * FROM CuentasCasa WHERE IdCuentaCasa=" + IdCuentaCasa;
		Ado1.Inicializar();
		if (IdCuentaCasa == 0)
		{
			txtFecha.DateTime = DateTime.Today;
			((BaseEdit)txtDpto).EditValue = 2;
			return;
		}
		txtNo.Text = "No. " + Ado1.Registro("IdCuentaCasa");
		txtFecha.DateTime = Convert.ToDateTime(Ado1.Registro("Fecha"));
		((BaseEdit)txtDpto).EditValue = Convert.ToInt32(Ado1.Registro("Departamento"));
		checkEditInventariada.Checked = Convert.ToBoolean(Ado1.Registro("Inventariada"));
		((Control)(object)txtObservaciones).Text = Ado1.Registro("Observaciones");
		AdoProd.SelecionSQL = "SELECT CuentasCasa_Detalle.IdCartaTecnica, CartasTecnicas.Codigo, CartasTecnicas.Nombre, CuentasCasa_Detalle.PVenta, CuentasCasa_Detalle.Cantidad\r\n                                        FROM CartasTecnicas INNER JOIN CuentasCasa_Detalle ON CartasTecnicas.IdCartaTecnica = CuentasCasa_Detalle.IdCartaTecnica\r\n                                        WHERE (((CuentasCasa_Detalle.IdCuentaCasa)=" + IdCuentaCasa + ")) ORDER BY CartasTecnicas.IdCartaTecnica;";
		AdoProd.Inicializar();
		for (int i = 0; i < AdoProd.CantRegistro; i++)
		{
			dataGridView1.Rows.Add(AdoProd.Tabla.Rows[i]["IdCartaTecnica"].ToString(), AdoProd.Tabla.Rows[i]["Codigo"].ToString(), AdoProd.Tabla.Rows[i]["Nombre"].ToString(), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["PVenta"]), Convert.ToDecimal(AdoProd.Tabla.Rows[i]["Cantidad"]), 0);
		}
		CalcularTotales();
		if (checkEditInventariada.Checked)
		{
			Text = "Ajustes - Ver";
			Editar = false;
			((RepositoryItem)txtFecha.Properties).ReadOnly = true;
			((RepositoryItem)txtDpto.Properties).ReadOnly = true;
			((RepositoryItem)checkEditInventariada.Properties).ReadOnly = true;
			bAceptar.Enabled = false;
			dataGridView1.ReadOnly = true;
			dataGridView1.AllowUserToDeleteRows = false;
			dataGridView1.ContextMenuStrip = null;
			((RepositoryItem)txtObservaciones.Properties).ReadOnly = true;
		}
		else
		{
			Text = "Cuentas Casa - Modificar";
		}
	}

	private void txtDpto_EditValueChanged(object sender, EventArgs e)
	{
		if (((BaseEdit)txtDpto).EditValue != null && Editar)
		{
			dataGridView1.Rows.Clear();
		}
	}

	private void CalcularTotales()
	{
		decimal num = 0m;
		for (int i = 0; i < dataGridView1.Rows.Count; i++)
		{
			dataGridView1.Rows[i].Cells["Importe"].Value = Convert.ToDecimal(dataGridView1.Rows[i].Cells["PVenta"].Value) * Convert.ToDecimal(dataGridView1.Rows[i].Cells["Cantidad"].Value);
			num += Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value.ToString());
		}
		((BaseEdit)txtImporteTotal).EditValue = num;
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		if (dataGridView1.Rows.Count == 0)
		{
			MessageBox.Show("No hay Cartas Tecnicas que guardar, agregue alguna primeramente", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
		}
		else if (!checkEditInventariada.Checked || MessageBox.Show("¿ Está seguro que desea guardar este Ajuste como ''Inventariado'' ?\nYa no podrá modificarlo", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.No)
		{
			if (IdCuentaCasa == 0)
			{
				Ado1.Nuevo();
			}
			Ado1.Registro("Fecha", txtFecha.DateTime.ToShortDateString());
			Ado1.Registro("Departamento", ((BaseEdit)txtDpto).EditValue.ToString());
			Ado1.Registro("Inventariada", ((BaseEdit)checkEditInventariada).EditValue.ToString());
			Ado1.Registro("Observaciones", ((Control)(object)txtObservaciones).Text.Trim());
			Ado1.Salvar();
			if (IdCuentaCasa == 0)
			{
				Ado1.SelecionSQL = "SELECT MAX(IdCuentaCasa) AS Ultima FROM CuentasCasa";
				Ado1.Inicializar();
				IdCuentaCasa = Convert.ToInt32(Ado1.Registro(0));
			}
			Ado1.SelecionSQL = "DELETE FROM CuentasCasa_Detalle WHERE IdCuentaCasa=" + IdCuentaCasa;
			Ado1.Inicializar_NoKey();
			Ado1.SelecionSQL = "SELECT * FROM CuentasCasa_Detalle WHERE IdCuentaCasa=" + IdCuentaCasa;
			Ado1.Inicializar_NoKey();
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				Ado1.Nuevo();
				Ado1.Registro("IdCuentaCasa", IdCuentaCasa.ToString());
				Ado1.Registro("IdCartaTecnica", dataGridView1.Rows[i].Cells["IdCartaTecnica"].Value.ToString());
				Ado1.Registro("PVenta", dataGridView1.Rows[i].Cells["PVenta"].Value.ToString());
				Ado1.Registro("Cantidad", dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString());
				Ado1.SalvarMemoria();
			}
			Ado1.ActualizarCambios();
			if (checkEditInventariada.Checked)
			{
				AdoProd.SelecionSQL = "DELETE FROM CuentasCasa_Detalle_Codigos WHERE IdCuentaCasa=" + IdCuentaCasa;
				AdoProd.Inicializar();
				AdoProd.SelecionSQL = "INSERT INTO CuentasCasa_Detalle_Codigos ( IdCuentaCasa, IdCartaTecnica, Departamento, Codigo, Cantidad )\r\n                                        SELECT CuentasCasa_Detalle.IdCuentaCasa, CuentasCasa_Detalle.IdCartaTecnica, CartasTecnicas_Detalle.Departamento, CartasTecnicas_Detalle.Codigo, CartasTecnicas_Detalle.Cantidad\r\n                                        FROM CartasTecnicas_Detalle INNER JOIN CuentasCasa_Detalle ON CartasTecnicas_Detalle.IdCartaTecnica = CuentasCasa_Detalle.IdCartaTecnica\r\n                                        WHERE (((CuentasCasa_Detalle.IdCuentaCasa)=" + IdCuentaCasa + "));";
				AdoProd.Inicializar();
			}
			DialogResult = DialogResult.OK;
		}
	}

	private void Ventas_Nueva_FormClosing(object sender, FormClosingEventArgs e)
	{
		if (IdCuentaCasa == 0 && dataGridView1.Rows.Count > 0 && MessageBox.Show("¿ Está seguro que desea salir sin guardar el Ajuste ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) == DialogResult.No)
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
			((_Application)val).Selection.InsertAfter("AJUSTE - " + txtNo.Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("FECHA: " + txtFecha.DateTime.ToLongDateString().ToUpper() + "\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			((_Application)val).Selection.InsertAfter("DEPARTAMENTO: " + ((Control)(object)txtDpto).Text + "\n\n");
			((_Application)val).Selection.Start = ((_Application)val).Selection.End + 1;
			string text = "Código*Descripción*P. Venta*Cantidad*Importe\n";
			for (int i = 0; i < dataGridView1.Rows.Count; i++)
			{
				string text2 = text;
				text = text2 + dataGridView1.Rows[i].Cells["Codigo"].Value.ToString() + "*" + dataGridView1.Rows[i].Cells["Nombre"].Value.ToString().Replace("*", "") + "*" + Convert.ToDecimal(dataGridView1.Rows[i].Cells["PVenta"].Value).ToString("c") + "*" + dataGridView1.Rows[i].Cells["Cantidad"].Value.ToString() + "*" + Convert.ToDecimal(dataGridView1.Rows[i].Cells["Importe"].Value).ToString("c") + "\n";
			}
			text = text + "***TOTAL*" + ((Control)(object)txtImporteTotal).Text + "\n";
			((_Application)val).Selection.InsertAfter(text);
			object obj6 = "*";
			((_Application)val).Selection.ConvertToTable(ref obj6, ref missing, ref missing, ref missing, ref missing, ref missing, ref missing, ref missing, ref missing, ref obj, ref missing, ref missing, ref missing, ref missing, ref missing, ref obj);
			((_Application)val).Selection.Start = 0;
			((_Application)val).Selection.End = 0;
			((_Application)val).PrintPreview = true;
		}
	}

	private void dataGridView1_CellValueChanged(object sender, DataGridViewCellEventArgs e)
	{
		if (dataGridView1.Rows.Count <= 0)
		{
			return;
		}
		if (e.ColumnIndex == 3)
		{
			try
			{
				dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value.ToString().Replace("$", ""));
				if (Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value) < 0m)
				{
					dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value = 0;
				}
			}
			catch
			{
				dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value = 0;
			}
		}
		if (e.ColumnIndex == 4)
		{
			try
			{
				dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = Math.Round(Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value), 8);
			}
			catch
			{
				dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value = 0;
			}
		}
		dataGridView1.Rows[e.RowIndex].Cells["Importe"].Value = Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["PVenta"].Value) * Convert.ToDecimal(dataGridView1.Rows[e.RowIndex].Cells["Cantidad"].Value);
		CalcularTotales();
	}

	private void dataGridView1_UserDeletedRow(object sender, DataGridViewRowEventArgs e)
	{
		CalcularTotales();
	}

	private void agregarProductoToolStripMenuItem_Click(object sender, EventArgs e)
	{
		Agregar_CartaTecnica agregar_CartaTecnica = new Agregar_CartaTecnica(ImportarP: false);
		if (agregar_CartaTecnica.ShowDialog() == DialogResult.OK)
		{
			AdoProd.SelecionSQL = "SELECT PVenta FROM CartasTecnicas WHERE IdCartaTecnica=" + ((BaseEdit)agregar_CartaTecnica.txtCartaTecnica).EditValue.ToString();
			AdoProd.Inicializar();
			dataGridView1.Rows.Add(((BaseEdit)agregar_CartaTecnica.txtCartaTecnica).EditValue.ToString(), agregar_CartaTecnica.txtCartaTecnica.GetColumnValue("Codigo"), ((Control)(object)agregar_CartaTecnica.txtCartaTecnica).Text, Convert.ToDecimal(AdoProd.Registro("PVenta")), Convert.ToDecimal(((BaseEdit)agregar_CartaTecnica.txtCantidad).EditValue), 0);
			CalcularTotales();
		}
	}

	private void dataGridView1_KeyDown(object sender, KeyEventArgs e)
	{
		if (Editar && e.KeyCode == Keys.Return)
		{
			agregarProductoToolStripMenuItem_Click(sender, e);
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
		//IL_002f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0039: Expected Obj, but got Unknown
		//IL_0098: Unknown result type (might be due to invalid IL or missing references)
		//IL_00a2: Expected Obj, but got Unknown
		//IL_00a3: Unknown result type (might be due to invalid IL or missing references)
		//IL_00ad: Expected Obj, but got Unknown
		//IL_00b9: Unknown result type (might be due to invalid IL or missing references)
		//IL_00c3: Expected Obj, but got Unknown
		//IL_00e5: Unknown result type (might be due to invalid IL or missing references)
		//IL_00ef: Expected Obj, but got Unknown
		//IL_0263: Unknown result type (might be due to invalid IL or missing references)
		//IL_0269: Expected Obj, but got Unknown
		//IL_0291: Unknown result type (might be due to invalid IL or missing references)
		//IL_0297: Expected Obj, but got Unknown
		//IL_0976: Unknown result type (might be due to invalid IL or missing references)
		//IL_097c: Expected Obj, but got Unknown
		//IL_09a9: Unknown result type (might be due to invalid IL or missing references)
		//IL_09af: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle2 = new System.Windows.Forms.DataGridViewCellStyle();
		System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle3 = new System.Windows.Forms.DataGridViewCellStyle();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Ajustes_Nueva));
		this.txtFecha = new DateEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.txtNo = new System.Windows.Forms.Label();
		this.dataGridView1 = new System.Windows.Forms.DataGridView();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.agregarProductoToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label2 = new System.Windows.Forms.Label();
		this.txtImporteTotal = new TextEdit();
		this.txtDpto = new LookUpEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.checkEditInventariada = new CheckEdit();
		this.tabControl1 = new System.Windows.Forms.TabControl();
		this.tabPage1 = new System.Windows.Forms.TabPage();
		this.tabPage2 = new System.Windows.Forms.TabPage();
		this.txtObservaciones = new MemoEdit();
		this.bImprimir = new System.Windows.Forms.Button();
		this.label4 = new System.Windows.Forms.Label();
		this.IdCartaTecnica = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Codigo = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Nombre = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.PVenta = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Cantidad = new System.Windows.Forms.DataGridViewTextBoxColumn();
		this.Importe = new System.Windows.Forms.DataGridViewTextBoxColumn();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).BeginInit();
		this.tabControl1.SuspendLayout();
		this.tabPage1.SuspendLayout();
		this.tabPage2.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).BeginInit();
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
		this.dataGridView1.Columns.AddRange(this.IdCartaTecnica, this.Codigo, this.Nombre, this.PVenta, this.Cantidad, this.Importe);
		this.dataGridView1.ContextMenuStrip = this.contextMenuStrip1;
		this.dataGridView1.Dock = System.Windows.Forms.DockStyle.Fill;
		this.dataGridView1.EditMode = System.Windows.Forms.DataGridViewEditMode.EditOnEnter;
		this.dataGridView1.Location = new System.Drawing.Point(3, 3);
		this.dataGridView1.Name = "dataGridView1";
		this.dataGridView1.Size = new System.Drawing.Size(916, 475);
		this.dataGridView1.TabIndex = 9;
		this.dataGridView1.CellValueChanged += new System.Windows.Forms.DataGridViewCellEventHandler(this.dataGridView1_CellValueChanged);
		this.dataGridView1.UserDeletedRow += new System.Windows.Forms.DataGridViewRowEventHandler(this.dataGridView1_UserDeletedRow);
		this.dataGridView1.KeyDown += new System.Windows.Forms.KeyEventHandler(this.dataGridView1_KeyDown);
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[1] { this.agregarProductoToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(232, 26);
		this.agregarProductoToolStripMenuItem.Image = OptimaVentas.Properties.Resources.Add;
		this.agregarProductoToolStripMenuItem.Name = "agregarProductoToolStripMenuItem";
		this.agregarProductoToolStripMenuItem.ShortcutKeyDisplayString = "[Enter]";
		this.agregarProductoToolStripMenuItem.Size = new System.Drawing.Size(231, 22);
		this.agregarProductoToolStripMenuItem.Text = "Agregar Carta Técnica";
		this.agregarProductoToolStripMenuItem.Click += new System.EventHandler(this.agregarProductoToolStripMenuItem_Click);
		this.panel1.BackColor = System.Drawing.Color.Silver;
		this.panel1.Controls.Add(this.label4);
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
		this.label2.Location = new System.Drawing.Point(758, 592);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(69, 13);
		this.label2.TabIndex = 15;
		this.label2.Text = "Importe Total";
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		TextEdit val = this.txtImporteTotal;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Location = new System.Drawing.Point(833, 587);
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
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Size = new System.Drawing.Size(109, 22);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).TabIndex = 14;
		((BaseEdit)this.txtImporteTotal).TabStop = false;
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
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(292, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 9;
		((BaseEdit)this.txtDpto).EditValueChanged += new System.EventHandler(this.txtDpto_EditValueChanged);
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(118, 32);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(74, 13);
		this.label3.TabIndex = 19;
		this.label3.Text = "Departamento";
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
		this.tabControl1.Size = new System.Drawing.Size(930, 507);
		this.tabControl1.TabIndex = 21;
		this.tabPage1.Controls.Add(this.dataGridView1);
		this.tabPage1.Location = new System.Drawing.Point(4, 22);
		this.tabPage1.Name = "tabPage1";
		this.tabPage1.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage1.Size = new System.Drawing.Size(922, 481);
		this.tabPage1.TabIndex = 0;
		this.tabPage1.Text = "Productos";
		this.tabPage1.UseVisualStyleBackColor = true;
		this.tabPage2.Controls.Add((System.Windows.Forms.Control)(object)this.txtObservaciones);
		this.tabPage2.Location = new System.Drawing.Point(4, 22);
		this.tabPage2.Name = "tabPage2";
		this.tabPage2.Padding = new System.Windows.Forms.Padding(3);
		this.tabPage2.Size = new System.Drawing.Size(922, 481);
		this.tabPage2.TabIndex = 1;
		this.tabPage2.Text = "Observaciones";
		this.tabPage2.UseVisualStyleBackColor = true;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Location = new System.Drawing.Point(3, 3);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Name = "txtObservaciones";
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtObservaciones.Properties).Appearance.Options.UseFont = true;
		((RepositoryItemTextEdit)this.txtObservaciones.Properties).CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Size = new System.Drawing.Size(916, 475);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).TabIndex = 0;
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
		this.label4.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.label4.AutoSize = true;
		this.label4.Font = new System.Drawing.Font("Microsoft Sans Serif", 10f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label4.Location = new System.Drawing.Point(9, 22);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(670, 17);
		this.label4.TabIndex = 16;
		this.label4.Text = "Nota: Los ajustes pueden ser positivos (incrementan el inventario) o negativos (disminuuen el inventario)";
		this.IdCartaTecnica.HeaderText = "IdCartaTecnica";
		this.IdCartaTecnica.Name = "IdCartaTecnica";
		this.IdCartaTecnica.ReadOnly = true;
		this.IdCartaTecnica.Visible = false;
		this.Codigo.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		this.Codigo.HeaderText = "Código";
		this.Codigo.Name = "Codigo";
		this.Codigo.ReadOnly = true;
		this.Codigo.Width = 65;
		this.Nombre.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.Fill;
		this.Nombre.HeaderText = "Descripción";
		this.Nombre.Name = "Nombre";
		this.Nombre.ReadOnly = true;
		this.PVenta.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle.Format = "c";
		this.PVenta.DefaultCellStyle = dataGridViewCellStyle;
		this.PVenta.HeaderText = "PVenta";
		this.PVenta.Name = "PVenta";
		this.PVenta.Width = 67;
		this.Cantidad.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle2.Format = "n4";
		this.Cantidad.DefaultCellStyle = dataGridViewCellStyle2;
		this.Cantidad.HeaderText = "Cantidad";
		this.Cantidad.Name = "Cantidad";
		this.Cantidad.Width = 74;
		this.Importe.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.AllCells;
		dataGridViewCellStyle3.Format = "c";
		this.Importe.DefaultCellStyle = dataGridViewCellStyle3;
		this.Importe.HeaderText = "Importe";
		this.Importe.Name = "Importe";
		this.Importe.ReadOnly = true;
		this.Importe.Width = 67;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(954, 671);
		base.Controls.Add(this.tabControl1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditInventariada);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		base.Controls.Add(this.bImprimir);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtImporteTotal);
		base.Controls.Add(this.panel1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.txtNo);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Ajustes_Nueva";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Ajustes - Nuevo";
		base.FormClosing += new System.Windows.Forms.FormClosingEventHandler(this.Ventas_Nueva_FormClosing);
		base.Load += new System.EventHandler(this.Ventas_Nueva_Load);
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dataGridView1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		this.panel1.ResumeLayout(false);
		this.panel1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditInventariada.Properties).EndInit();
		this.tabControl1.ResumeLayout(false);
		this.tabPage1.ResumeLayout(false);
		this.tabPage2.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
