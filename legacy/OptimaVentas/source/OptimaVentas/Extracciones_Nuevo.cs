using System;
using System.ComponentModel;
using System.Data;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.DXErrorProvider;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class Extracciones_Nuevo : Form
{
	private decimal Cantidad;

	private string Nota;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Panel panel1;

	private Label label2;

	private Label label4;

	private DXErrorProvider dxErrorProvider1;

	private Button bAceptar;

	private Label label3;

	public LookUpEdit txtTipo;

	public TextEdit txtCantidad;

	public MemoEdit txtObservaciones;

	public Extracciones_Nuevo(decimal CantidadP, string NotaP)
	{
		InitializeComponent();
		Cantidad = CantidadP;
		Nota = NotaP;
	}

	private void OtrosGastos_Nuevo_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		DataTable dataTable = new DataTable("Tipos");
		dataTable.Columns.Add("Tipo");
		dataTable.Rows.Add("Extracción");
		((RepositoryItemLookUpEditBase)txtTipo.Properties).DataSource = dataTable;
		((RepositoryItemLookUpEditBase)txtTipo.Properties).DisplayMember = "Tipo";
		((RepositoryItemLookUpEditBase)txtTipo.Properties).ValueMember = "Tipo";
		if (Cantidad == 0m)
		{
			((BaseEdit)txtTipo).EditValue = "Extracción";
			return;
		}
		Text = "Extracciones - Modificar";
		((BaseEdit)txtTipo).EditValue = "Extracción";
		((BaseEdit)txtCantidad).EditValue = Cantidad;
		((Control)(object)txtObservaciones).Text = Nota;
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
		bool flag = true;
		if (((BaseEdit)txtTipo).EditValue == null)
		{
			dxErrorProvider1.SetError((Control)(object)txtTipo, "Selecione el Tipo");
			flag = false;
		}
		if (Convert.ToDecimal(((BaseEdit)txtCantidad).EditValue) <= 0m)
		{
			dxErrorProvider1.SetError((Control)(object)txtCantidad, "la Cantidad no puede ser menor ni igual a cero");
			flag = false;
		}
		if (flag)
		{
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
		//IL_003e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0048: Expected Obj, but got Unknown
		//IL_0049: Unknown result type (might be due to invalid IL or missing references)
		//IL_0053: Expected Obj, but got Unknown
		//IL_0065: Unknown result type (might be due to invalid IL or missing references)
		//IL_006f: Expected Obj, but got Unknown
		//IL_0070: Unknown result type (might be due to invalid IL or missing references)
		//IL_007a: Expected Obj, but got Unknown
		//IL_0348: Unknown result type (might be due to invalid IL or missing references)
		//IL_034e: Expected Obj, but got Unknown
		//IL_0378: Unknown result type (might be due to invalid IL or missing references)
		//IL_037e: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Extracciones_Nuevo));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label2 = new System.Windows.Forms.Label();
		this.txtTipo = new LookUpEdit();
		this.txtCantidad = new TextEdit();
		this.label4 = new System.Windows.Forms.Label();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.txtObservaciones = new MemoEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtTipo.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).BeginInit();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 195);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(378, 51);
		this.panel1.TabIndex = 10;
		this.panel1.TabStop = true;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(281, 11);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(85, 28);
		this.bAceptar.TabIndex = 1;
		this.bAceptar.Text = "Guardar";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.label2.AutoSize = true;
		this.label2.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label2.Location = new System.Drawing.Point(12, 9);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(28, 13);
		this.label2.TabIndex = 14;
		this.label2.Text = "Tipo";
		((System.Windows.Forms.Control)(object)this.txtTipo).Location = new System.Drawing.Point(12, 25);
		((System.Windows.Forms.Control)(object)this.txtTipo).Name = "txtTipo";
		((RepositoryItemPopupBase)this.txtTipo.Properties).AppearanceDropDown.Font = new System.Drawing.Font("Tahoma", 8.5f);
		((RepositoryItemPopupBase)this.txtTipo.Properties).AppearanceDropDown.Options.UseFont = true;
		((RepositoryItemButtonEdit)this.txtTipo.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtTipo.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Tipo", "Tipo")
		});
		((RepositoryItem)this.txtTipo.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtTipo.Properties).ShowFooter = false;
		this.txtTipo.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtTipo).Size = new System.Drawing.Size(163, 20);
		((System.Windows.Forms.Control)(object)this.txtTipo).TabIndex = 0;
		((BaseEdit)this.txtCantidad).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtCantidad).Location = new System.Drawing.Point(12, 64);
		((System.Windows.Forms.Control)(object)this.txtCantidad).Name = "txtCantidad";
		this.txtCantidad.Properties.Mask.EditMask = "c";
		this.txtCantidad.Properties.Mask.MaskType = (MaskType)3;
		this.txtCantidad.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtCantidad).Size = new System.Drawing.Size(163, 20);
		((System.Windows.Forms.Control)(object)this.txtCantidad).TabIndex = 3;
		this.label4.AutoSize = true;
		this.label4.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label4.Location = new System.Drawing.Point(12, 48);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(49, 13);
		this.label4.TabIndex = 15;
		this.label4.Text = "Cantidad";
		this.dxErrorProvider1.ContainerControl = this;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Location = new System.Drawing.Point(12, 103);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Name = "txtObservaciones";
		((RepositoryItemTextEdit)this.txtObservaciones.Properties).MaxLength = 250;
		((System.Windows.Forms.Control)(object)this.txtObservaciones).Size = new System.Drawing.Size(354, 79);
		((System.Windows.Forms.Control)(object)this.txtObservaciones).TabIndex = 5;
		this.label3.AutoSize = true;
		this.label3.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label3.Location = new System.Drawing.Point(12, 87);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(78, 13);
		this.label3.TabIndex = 18;
		this.label3.Text = "Observaciones";
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(378, 246);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtObservaciones);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCantidad);
		base.Controls.Add(this.label4);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtTipo);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Extracciones_Nuevo";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Extracciones - Nueva";
		base.Load += new System.EventHandler(this.OtrosGastos_Nuevo_Load);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtTipo.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtObservaciones.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
