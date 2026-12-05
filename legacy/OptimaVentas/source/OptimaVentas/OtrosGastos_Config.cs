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

namespace OptimaVentas;

public class OtrosGastos_Config : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private decimal TC = 0m;

	private IContainer components = null;

	private Panel panel1;

	private DXErrorProvider dxErrorProvider1;

	private Button bAceptar;

	private GroupBox groupBox1;

	private CheckEdit checkEdit7;

	private CheckEdit checkEdit6;

	private CheckEdit checkEdit5;

	private CheckEdit checkEdit4;

	private CheckEdit checkEdit3;

	private CheckEdit checkEdit2;

	private CheckEdit checkEdit1;

	private CheckEdit checkEditActivo;

	private TextEdit txtMontoUSD;

	private Label label5;

	private Label label3;

	private TextEdit txtMonto;

	private Label label4;

	private Label label2;

	private LookUpEdit txtRazon;

	private DateEdit txtFechaInicial;

	private Label label1;

	private GroupBox groupBox2;

	private CheckEdit checkEditActivo2;

	private Label label8;

	private Label label9;

	private LookUpEdit txtRazon2;

	private Label label6;

	private SpinEdit txtPorciento2;

	public OtrosGastos_Config()
	{
		InitializeComponent();
	}

	private void OtrosGastos_Config_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT CambioMoneda FROM Config";
		Ado1.Inicializar();
		TC = Convert.ToDecimal(Ado1.Registro("CambioMoneda"));
		Ado1.SelecionSQL = "SELECT IdRazon, Razon FROM RazonGastos ORDER BY IdRazon";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtRazon.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtRazon.Properties).DisplayMember = "Razon";
		((RepositoryItemLookUpEditBase)txtRazon.Properties).ValueMember = "IdRazon";
		((RepositoryItemLookUpEditBase)txtRazon2.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtRazon2.Properties).DisplayMember = "Razon";
		((RepositoryItemLookUpEditBase)txtRazon2.Properties).ValueMember = "IdRazon";
		Ado1.SelecionSQL = "SELECT * FROM ConfigGastosAuto";
		Ado1.Inicializar();
		((BaseEdit)txtRazon).EditValue = Convert.ToInt32(Ado1.Registro("IdRazon"));
		((BaseEdit)txtMonto).EditValue = Convert.ToDecimal(Ado1.Registro("Monto"));
		checkEdit1.Checked = Convert.ToBoolean(Ado1.Registro("Lunes"));
		checkEdit2.Checked = Convert.ToBoolean(Ado1.Registro("Martes"));
		checkEdit3.Checked = Convert.ToBoolean(Ado1.Registro("Miercoles"));
		checkEdit4.Checked = Convert.ToBoolean(Ado1.Registro("Jueves"));
		checkEdit5.Checked = Convert.ToBoolean(Ado1.Registro("Viernes"));
		checkEdit6.Checked = Convert.ToBoolean(Ado1.Registro("Sabado"));
		checkEdit7.Checked = Convert.ToBoolean(Ado1.Registro("Domingo"));
		((BaseEdit)txtRazon2).EditValue = Convert.ToInt32(Ado1.Registro("IdRazon2"));
		((BaseEdit)txtPorciento2).EditValue = Convert.ToDecimal(Ado1.Registro("Porciento2"));
		checkEditActivo2.Checked = Convert.ToBoolean(Ado1.Registro("Activo2"));
		if (Convert.ToBoolean(Ado1.Registro("Activo")))
		{
			txtFechaInicial.DateTime = Convert.ToDateTime(Ado1.Registro("FechaInicial"));
			checkEditActivo.Checked = true;
		}
		else
		{
			txtFechaInicial.DateTime = DateTime.Today;
		}
	}

	private void txtMonto_EditValueChanged(object sender, EventArgs e)
	{
		((BaseEdit)txtMontoUSD).EditValue = Convert.ToDecimal(((BaseEdit)txtMonto).EditValue) / TC;
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
		bool flag = true;
		if (Convert.ToInt32(((BaseEdit)txtRazon).EditValue) == 0)
		{
			dxErrorProvider1.SetError((Control)(object)txtRazon, "Selecione una Razón de Gasto");
			flag = false;
		}
		if (Convert.ToDecimal(((BaseEdit)txtMonto).EditValue) <= 0m)
		{
			dxErrorProvider1.SetError((Control)(object)txtMonto, "el Monto no puede ser menor ni igual a cero");
			flag = false;
		}
		if (!flag)
		{
			return;
		}
		Ado1.SelecionSQL = "SELECT * FROM ConfigGastosAuto";
		Ado1.Inicializar();
		if (checkEditActivo.Checked)
		{
			if (MessageBox.Show("¿ Está seguro que dese ACTIVAR los Gastos Automáticos diarios ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
			{
				Ado1.Registro("FechaInicial", txtFechaInicial.DateTime.ToShortDateString());
				Ado1.Registro("IdRazon", ((BaseEdit)txtRazon).EditValue.ToString());
				Ado1.Registro("Monto", ((BaseEdit)txtMonto).EditValue.ToString());
				Ado1.Registro("Lunes", checkEdit1.Checked.ToString());
				Ado1.Registro("Martes", checkEdit2.Checked.ToString());
				Ado1.Registro("Miercoles", checkEdit3.Checked.ToString());
				Ado1.Registro("Jueves", checkEdit4.Checked.ToString());
				Ado1.Registro("Viernes", checkEdit5.Checked.ToString());
				Ado1.Registro("Sabado", checkEdit6.Checked.ToString());
				Ado1.Registro("Domingo", checkEdit7.Checked.ToString());
				Ado1.Registro("Activo", checkEditActivo.Checked.ToString());
				Ado1.Registro("IdRazon2", ((BaseEdit)txtRazon2).EditValue.ToString());
				Ado1.Registro("Porciento2", ((BaseEdit)txtPorciento2).EditValue.ToString());
				Ado1.Registro("Activo2", checkEditActivo2.Checked.ToString());
				Ado1.Salvar();
				DialogResult = DialogResult.OK;
			}
		}
		else
		{
			Ado1.Registro("Activo", checkEditActivo.Checked.ToString());
			Ado1.Salvar();
			MessageBox.Show("Gastos Automáticos DESACTIVADOS", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
			DialogResult = DialogResult.Cancel;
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
		//IL_0039: Unknown result type (might be due to invalid IL or missing references)
		//IL_0043: Expected Obj, but got Unknown
		//IL_004f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0059: Expected Obj, but got Unknown
		//IL_005a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0064: Expected Obj, but got Unknown
		//IL_0065: Unknown result type (might be due to invalid IL or missing references)
		//IL_006f: Expected Obj, but got Unknown
		//IL_0070: Unknown result type (might be due to invalid IL or missing references)
		//IL_007a: Expected Obj, but got Unknown
		//IL_007b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0085: Expected Obj, but got Unknown
		//IL_0086: Unknown result type (might be due to invalid IL or missing references)
		//IL_0090: Expected Obj, but got Unknown
		//IL_0091: Unknown result type (might be due to invalid IL or missing references)
		//IL_009b: Expected Obj, but got Unknown
		//IL_009c: Unknown result type (might be due to invalid IL or missing references)
		//IL_00a6: Expected Obj, but got Unknown
		//IL_00a7: Unknown result type (might be due to invalid IL or missing references)
		//IL_00b1: Expected Obj, but got Unknown
		//IL_00c8: Unknown result type (might be due to invalid IL or missing references)
		//IL_00d2: Expected Obj, but got Unknown
		//IL_00e9: Unknown result type (might be due to invalid IL or missing references)
		//IL_00f3: Expected Obj, but got Unknown
		//IL_00f4: Unknown result type (might be due to invalid IL or missing references)
		//IL_00fe: Expected Obj, but got Unknown
		//IL_0120: Unknown result type (might be due to invalid IL or missing references)
		//IL_012a: Expected Obj, but got Unknown
		//IL_012b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0135: Expected Obj, but got Unknown
		//IL_014c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0156: Expected Obj, but got Unknown
		//IL_0cda: Unknown result type (might be due to invalid IL or missing references)
		//IL_0ce0: Expected Obj, but got Unknown
		//IL_0d0a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0d10: Expected Obj, but got Unknown
		//IL_0dd7: Unknown result type (might be due to invalid IL or missing references)
		//IL_0ddd: Expected Obj, but got Unknown
		//IL_0e02: Unknown result type (might be due to invalid IL or missing references)
		//IL_0e08: Expected Obj, but got Unknown
		//IL_1052: Unknown result type (might be due to invalid IL or missing references)
		//IL_1058: Expected Obj, but got Unknown
		//IL_120e: Unknown result type (might be due to invalid IL or missing references)
		//IL_1214: Expected Obj, but got Unknown
		//IL_123e: Unknown result type (might be due to invalid IL or missing references)
		//IL_1244: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.OtrosGastos_Config));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.groupBox1 = new System.Windows.Forms.GroupBox();
		this.checkEdit7 = new CheckEdit();
		this.checkEdit6 = new CheckEdit();
		this.checkEdit5 = new CheckEdit();
		this.checkEdit4 = new CheckEdit();
		this.checkEdit3 = new CheckEdit();
		this.checkEdit2 = new CheckEdit();
		this.checkEdit1 = new CheckEdit();
		this.checkEditActivo = new CheckEdit();
		this.txtMontoUSD = new TextEdit();
		this.label5 = new System.Windows.Forms.Label();
		this.label3 = new System.Windows.Forms.Label();
		this.txtMonto = new TextEdit();
		this.label4 = new System.Windows.Forms.Label();
		this.label2 = new System.Windows.Forms.Label();
		this.txtRazon = new LookUpEdit();
		this.txtFechaInicial = new DateEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.groupBox2 = new System.Windows.Forms.GroupBox();
		this.label6 = new System.Windows.Forms.Label();
		this.txtPorciento2 = new SpinEdit();
		this.checkEditActivo2 = new CheckEdit();
		this.label8 = new System.Windows.Forms.Label();
		this.label9 = new System.Windows.Forms.Label();
		this.txtRazon2 = new LookUpEdit();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		this.groupBox1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.checkEdit7.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit6.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit5.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit4.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit3.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit2.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit1.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditActivo.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtMontoUSD.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtMonto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtRazon.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFechaInicial.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFechaInicial.Properties).BeginInit();
		this.groupBox2.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtPorciento2.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditActivo2.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtRazon2.Properties).BeginInit();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 386);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(502, 50);
		this.panel1.TabIndex = 2;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(408, 10);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(85, 28);
		this.bAceptar.TabIndex = 1;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Guardar";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.dxErrorProvider1.ContainerControl = this;
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.checkEdit7);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.checkEdit6);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.checkEdit5);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.checkEdit4);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.checkEdit3);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.checkEdit2);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.checkEdit1);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditActivo);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtMontoUSD);
		this.groupBox1.Controls.Add(this.label5);
		this.groupBox1.Controls.Add(this.label3);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtMonto);
		this.groupBox1.Controls.Add(this.label4);
		this.groupBox1.Controls.Add(this.label2);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtRazon);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtFechaInicial);
		this.groupBox1.Controls.Add(this.label1);
		this.groupBox1.Location = new System.Drawing.Point(12, 12);
		this.groupBox1.Name = "groupBox1";
		this.groupBox1.Size = new System.Drawing.Size(478, 237);
		this.groupBox1.TabIndex = 29;
		this.groupBox1.TabStop = false;
		this.groupBox1.Text = "Gastos Diarios";
		((System.Windows.Forms.Control)(object)this.checkEdit7).Location = new System.Drawing.Point(184, 180);
		((System.Windows.Forms.Control)(object)this.checkEdit7).Name = "checkEdit7";
		this.checkEdit7.Properties.Caption = "Domingo";
		((System.Windows.Forms.Control)(object)this.checkEdit7).Size = new System.Drawing.Size(75, 19);
		((System.Windows.Forms.Control)(object)this.checkEdit7).TabIndex = 44;
		((System.Windows.Forms.Control)(object)this.checkEdit6).Location = new System.Drawing.Point(184, 155);
		((System.Windows.Forms.Control)(object)this.checkEdit6).Name = "checkEdit6";
		this.checkEdit6.Properties.Caption = "Sábado";
		((System.Windows.Forms.Control)(object)this.checkEdit6).Size = new System.Drawing.Size(75, 19);
		((System.Windows.Forms.Control)(object)this.checkEdit6).TabIndex = 43;
		((BaseEdit)this.checkEdit5).EditValue = true;
		((System.Windows.Forms.Control)(object)this.checkEdit5).Location = new System.Drawing.Point(94, 180);
		((System.Windows.Forms.Control)(object)this.checkEdit5).Name = "checkEdit5";
		this.checkEdit5.Properties.Caption = "Viernes";
		((System.Windows.Forms.Control)(object)this.checkEdit5).Size = new System.Drawing.Size(75, 19);
		((System.Windows.Forms.Control)(object)this.checkEdit5).TabIndex = 42;
		((BaseEdit)this.checkEdit4).EditValue = true;
		((System.Windows.Forms.Control)(object)this.checkEdit4).Location = new System.Drawing.Point(94, 155);
		((System.Windows.Forms.Control)(object)this.checkEdit4).Name = "checkEdit4";
		this.checkEdit4.Properties.Caption = "Jueves";
		((System.Windows.Forms.Control)(object)this.checkEdit4).Size = new System.Drawing.Size(75, 19);
		((System.Windows.Forms.Control)(object)this.checkEdit4).TabIndex = 41;
		((BaseEdit)this.checkEdit3).EditValue = true;
		((System.Windows.Forms.Control)(object)this.checkEdit3).Location = new System.Drawing.Point(9, 205);
		((System.Windows.Forms.Control)(object)this.checkEdit3).Name = "checkEdit3";
		this.checkEdit3.Properties.Caption = "Miércoles";
		((System.Windows.Forms.Control)(object)this.checkEdit3).Size = new System.Drawing.Size(75, 19);
		((System.Windows.Forms.Control)(object)this.checkEdit3).TabIndex = 40;
		((BaseEdit)this.checkEdit2).EditValue = true;
		((System.Windows.Forms.Control)(object)this.checkEdit2).Location = new System.Drawing.Point(9, 180);
		((System.Windows.Forms.Control)(object)this.checkEdit2).Name = "checkEdit2";
		this.checkEdit2.Properties.Caption = "Martes";
		((System.Windows.Forms.Control)(object)this.checkEdit2).Size = new System.Drawing.Size(75, 19);
		((System.Windows.Forms.Control)(object)this.checkEdit2).TabIndex = 39;
		((BaseEdit)this.checkEdit1).EditValue = true;
		((System.Windows.Forms.Control)(object)this.checkEdit1).Location = new System.Drawing.Point(9, 155);
		((System.Windows.Forms.Control)(object)this.checkEdit1).Name = "checkEdit1";
		this.checkEdit1.Properties.Caption = "Lunes";
		((System.Windows.Forms.Control)(object)this.checkEdit1).Size = new System.Drawing.Size(75, 19);
		((System.Windows.Forms.Control)(object)this.checkEdit1).TabIndex = 38;
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Location = new System.Drawing.Point(412, 16);
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Name = "checkEditActivo";
		this.checkEditActivo.Properties.Caption = "Activar";
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Size = new System.Drawing.Size(60, 19);
		((System.Windows.Forms.Control)(object)this.checkEditActivo).TabIndex = 45;
		((BaseEdit)this.txtMontoUSD).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtMontoUSD).Location = new System.Drawing.Point(96, 116);
		((System.Windows.Forms.Control)(object)this.txtMontoUSD).Name = "txtMontoUSD";
		this.txtMontoUSD.Properties.Mask.EditMask = "c";
		this.txtMontoUSD.Properties.Mask.MaskType = (MaskType)3;
		this.txtMontoUSD.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtMontoUSD.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtMontoUSD).Size = new System.Drawing.Size(79, 20);
		((System.Windows.Forms.Control)(object)this.txtMontoUSD).TabIndex = 36;
		((BaseEdit)this.txtMontoUSD).TabStop = false;
		this.label5.AutoSize = true;
		this.label5.Location = new System.Drawing.Point(93, 100);
		this.label5.Name = "label5";
		this.label5.Size = new System.Drawing.Size(63, 13);
		this.label5.TabIndex = 37;
		this.label5.Text = "Monto USD";
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(8, 139);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(30, 13);
		this.label3.TabIndex = 35;
		this.label3.Text = "Días";
		((BaseEdit)this.txtMonto).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtMonto).Location = new System.Drawing.Point(11, 116);
		((System.Windows.Forms.Control)(object)this.txtMonto).Name = "txtMonto";
		this.txtMonto.Properties.Mask.EditMask = "c";
		this.txtMonto.Properties.Mask.MaskType = (MaskType)3;
		this.txtMonto.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtMonto).Size = new System.Drawing.Size(79, 20);
		((System.Windows.Forms.Control)(object)this.txtMonto).TabIndex = 32;
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(8, 100);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(62, 13);
		this.label4.TabIndex = 34;
		this.label4.Text = "Monto CUP";
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(8, 61);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(86, 13);
		this.label2.TabIndex = 33;
		this.label2.Text = "Razón del Gasto";
		((System.Windows.Forms.Control)(object)this.txtRazon).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.txtRazon).Location = new System.Drawing.Point(11, 77);
		((System.Windows.Forms.Control)(object)this.txtRazon).Name = "txtRazon";
		((RepositoryItemButtonEdit)this.txtRazon.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtRazon.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Razon", "Razon")
		});
		((RepositoryItem)this.txtRazon.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtRazon.Properties).ShowFooter = false;
		this.txtRazon.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtRazon).Size = new System.Drawing.Size(457, 20);
		((System.Windows.Forms.Control)(object)this.txtRazon).TabIndex = 30;
		((BaseEdit)this.txtFechaInicial).EditValue = null;
		((System.Windows.Forms.Control)(object)this.txtFechaInicial).Location = new System.Drawing.Point(11, 38);
		((System.Windows.Forms.Control)(object)this.txtFechaInicial).Name = "txtFechaInicial";
		((RepositoryItemTextEdit)this.txtFechaInicial.Properties).AllowNullInput = (DefaultBoolean)1;
		((RepositoryItemButtonEdit)this.txtFechaInicial.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemButtonEdit)this.txtFechaInicial.Properties.VistaTimeProperties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((System.Windows.Forms.Control)(object)this.txtFechaInicial).Size = new System.Drawing.Size(103, 20);
		((System.Windows.Forms.Control)(object)this.txtFechaInicial).TabIndex = 29;
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(8, 22);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(67, 13);
		this.label1.TabIndex = 31;
		this.label1.Text = "Fecha Inicial";
		this.groupBox2.Controls.Add(this.label6);
		this.groupBox2.Controls.Add((System.Windows.Forms.Control)(object)this.txtPorciento2);
		this.groupBox2.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditActivo2);
		this.groupBox2.Controls.Add(this.label8);
		this.groupBox2.Controls.Add(this.label9);
		this.groupBox2.Controls.Add((System.Windows.Forms.Control)(object)this.txtRazon2);
		this.groupBox2.Location = new System.Drawing.Point(12, 255);
		this.groupBox2.Name = "groupBox2";
		this.groupBox2.Size = new System.Drawing.Size(478, 118);
		this.groupBox2.TabIndex = 46;
		this.groupBox2.TabStop = false;
		this.groupBox2.Text = "Gastos por descuentos de % en las Ventas";
		this.label6.AutoSize = true;
		this.label6.Location = new System.Drawing.Point(8, 70);
		this.label6.Name = "label6";
		this.label6.Size = new System.Drawing.Size(111, 13);
		this.label6.TabIndex = 47;
		this.label6.Text = "Porciento a descontar";
		SpinEdit val = this.txtPorciento2;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtPorciento2).Location = new System.Drawing.Point(11, 86);
		((System.Windows.Forms.Control)(object)this.txtPorciento2).Name = "txtPorciento2";
		((RepositoryItemButtonEdit)this.txtPorciento2.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((System.Windows.Forms.Control)(object)this.txtPorciento2).Size = new System.Drawing.Size(79, 20);
		((System.Windows.Forms.Control)(object)this.txtPorciento2).TabIndex = 46;
		((System.Windows.Forms.Control)(object)this.checkEditActivo2).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditActivo2).Location = new System.Drawing.Point(412, 16);
		((System.Windows.Forms.Control)(object)this.checkEditActivo2).Name = "checkEditActivo2";
		this.checkEditActivo2.Properties.Caption = "Activar";
		((System.Windows.Forms.Control)(object)this.checkEditActivo2).Size = new System.Drawing.Size(60, 19);
		((System.Windows.Forms.Control)(object)this.checkEditActivo2).TabIndex = 45;
		this.label8.AutoSize = true;
		this.label8.Location = new System.Drawing.Point(96, 89);
		this.label8.Name = "label8";
		this.label8.Size = new System.Drawing.Size(15, 13);
		this.label8.TabIndex = 34;
		this.label8.Text = "%";
		this.label9.AutoSize = true;
		this.label9.Location = new System.Drawing.Point(8, 31);
		this.label9.Name = "label9";
		this.label9.Size = new System.Drawing.Size(86, 13);
		this.label9.TabIndex = 33;
		this.label9.Text = "Razón del Gasto";
		((System.Windows.Forms.Control)(object)this.txtRazon2).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.txtRazon2).Location = new System.Drawing.Point(11, 47);
		((System.Windows.Forms.Control)(object)this.txtRazon2).Name = "txtRazon2";
		((RepositoryItemButtonEdit)this.txtRazon2.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtRazon2.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Razon", "Razon")
		});
		((RepositoryItem)this.txtRazon2.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtRazon2.Properties).ShowFooter = false;
		this.txtRazon2.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtRazon2).Size = new System.Drawing.Size(457, 20);
		((System.Windows.Forms.Control)(object)this.txtRazon2).TabIndex = 30;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(502, 436);
		base.Controls.Add(this.groupBox2);
		base.Controls.Add(this.groupBox1);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "OtrosGastos_Config";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Gastos Automáticos - Configurar";
		base.Load += new System.EventHandler(this.OtrosGastos_Config_Load);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		this.groupBox1.ResumeLayout(false);
		this.groupBox1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.checkEdit7.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit6.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit5.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit4.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit3.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit2.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEdit1.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditActivo.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtMontoUSD.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtMonto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtRazon.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFechaInicial.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFechaInicial.Properties).EndInit();
		this.groupBox2.ResumeLayout(false);
		this.groupBox2.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtPorciento2.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditActivo2.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtRazon2.Properties).EndInit();
		base.ResumeLayout(false);
	}
}
