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

public class OtrosGastos_Nuevo : Form
{
	private int IdGastos;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Panel panel1;

	private Label label1;

	private Label label2;

	private Label label4;

	private DXErrorProvider dxErrorProvider1;

	private LookUpEdit txtRazon;

	private DateEdit txtFecha;

	private TextEdit txtMonto;

	private MemoEdit txtObservaciones;

	private Label label3;

	private Button bAceptar;

	public OtrosGastos_Nuevo(int IdGastosP)
	{
		InitializeComponent();
		IdGastos = IdGastosP;
	}

	private void OtrosGastos_Nuevo_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT IdRazon, Razon FROM RazonGastos ORDER BY IdRazon";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtRazon.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtRazon.Properties).DisplayMember = "Razon";
		((RepositoryItemLookUpEditBase)txtRazon.Properties).ValueMember = "IdRazon";
		Ado1.SelecionSQL = "SELECT * FROM OtrosGastos WHERE IdGastos=" + IdGastos;
		Ado1.Inicializar();
		if (IdGastos == 0)
		{
			txtFecha.DateTime = DateTime.Today;
			return;
		}
		Text = "Gastos - Modificar";
		txtFecha.DateTime = Convert.ToDateTime(Ado1.Registro("Fecha"));
		((BaseEdit)txtRazon).EditValue = Convert.ToInt32(Ado1.Registro("Razon"));
		((BaseEdit)txtMonto).EditValue = Convert.ToDecimal(Ado1.Registro("Monto"));
		((Control)(object)txtObservaciones).Text = Ado1.Registro("Observaciones");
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
		if (flag)
		{
			if (IdGastos == 0)
			{
				Ado1.Nuevo();
			}
			Ado1.Registro("Fecha", txtFecha.DateTime.ToShortDateString());
			Ado1.Registro("Razon", ((BaseEdit)txtRazon).EditValue.ToString());
			Ado1.Registro("Monto", ((BaseEdit)txtMonto).EditValue.ToString());
			Ado1.Registro("Observaciones", ((Control)(object)txtObservaciones).Text.Trim());
			Ado1.Salvar();
			DialogResult = DialogResult.OK;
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
		//IL_0054: Unknown result type (might be due to invalid IL or missing references)
		//IL_005e: Expected Obj, but got Unknown
		//IL_005f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0069: Expected Obj, but got Unknown
		//IL_007b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0085: Expected Obj, but got Unknown
		//IL_0091: Unknown result type (might be due to invalid IL or missing references)
		//IL_009b: Expected Obj, but got Unknown
		//IL_02dd: Unknown result type (might be due to invalid IL or missing references)
		//IL_02e3: Expected Obj, but got Unknown
		//IL_0308: Unknown result type (might be due to invalid IL or missing references)
		//IL_030e: Expected Obj, but got Unknown
		//IL_0445: Unknown result type (might be due to invalid IL or missing references)
		//IL_044b: Expected Obj, but got Unknown
		//IL_0475: Unknown result type (might be due to invalid IL or missing references)
		//IL_047b: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.OtrosGastos_Nuevo));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtFecha = new DateEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.label2 = new System.Windows.Forms.Label();
		this.txtRazon = new LookUpEdit();
		this.txtMonto = new TextEdit();
		this.label4 = new System.Windows.Forms.Label();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.label3 = new System.Windows.Forms.Label();
		this.txtObservaciones = new MemoEdit();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtRazon.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtMonto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).BeginInit();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 262);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(399, 50);
		this.panel1.TabIndex = 2;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(302, 10);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(85, 28);
		this.bAceptar.TabIndex = 1;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Guardar";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		((BaseEdit)this.txtFecha).EditValue = null;
		((System.Windows.Forms.Control)(object)this.txtFecha).Location = new System.Drawing.Point(15, 25);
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
		((System.Windows.Forms.Control)(object)this.txtFecha).TabIndex = 0;
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(12, 9);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(37, 13);
		this.label1.TabIndex = 6;
		this.label1.Text = "Fecha";
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(12, 48);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(86, 13);
		this.label2.TabIndex = 14;
		this.label2.Text = "Razón del Gasto";
		((System.Windows.Forms.Control)(object)this.txtRazon).Location = new System.Drawing.Point(15, 64);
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
		((System.Windows.Forms.Control)(object)this.txtRazon).Size = new System.Drawing.Size(372, 20);
		((System.Windows.Forms.Control)(object)this.txtRazon).TabIndex = 5;
		((BaseEdit)this.txtMonto).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtMonto).Location = new System.Drawing.Point(15, 103);
		((System.Windows.Forms.Control)(object)this.txtMonto).Name = "txtMonto";
		this.txtMonto.Properties.Mask.EditMask = "c";
		this.txtMonto.Properties.Mask.MaskType = (MaskType)3;
		this.txtMonto.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtMonto).Size = new System.Drawing.Size(79, 20);
		((System.Windows.Forms.Control)(object)this.txtMonto).TabIndex = 7;
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(12, 87);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(37, 13);
		this.label4.TabIndex = 15;
		this.label4.Text = "Monto";
		this.dxErrorProvider1.ContainerControl = this;
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(12, 126);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(78, 13);
		this.label3.TabIndex = 16;
		this.label3.Text = "Observaciones";
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Location = new System.Drawing.Point(15, 142);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Name = "txtObservaciones";
		((RepositoryItemTextEdit)this.txtObservaciones.Properties).CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Size = new System.Drawing.Size(372, 103);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).TabIndex = 17;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(399, 312);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtObservaciones);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtMonto);
		base.Controls.Add(this.label4);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtRazon);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "OtrosGastos_Nuevo";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Otros Gastos - Nuevo";
		base.Load += new System.EventHandler(this.OtrosGastos_Nuevo_Load);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtRazon.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtMonto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
