using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.DXErrorProvider;
using DevExpress.XtraEditors.Mask;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class Familias_Nuevo : Form
{
	private int IdFamilia;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Panel panel1;

	private Button bAceptar;

	private Label Label;

	private Label label1;

	private TextEdit txtFamilia;

	private DXErrorProvider dxErrorProvider1;

	private TextEdit txtIdFamilia;

	public Familias_Nuevo(int IdFamiliaP)
	{
		InitializeComponent();
		IdFamilia = IdFamiliaP;
	}

	private void Productos_Nuevo_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT MAX(IdFamilia) AS Ultimo FROM Familias";
		Ado1.Inicializar();
		int num = 1;
		if (Ado1.Registro("Ultimo") != "")
		{
			num = Convert.ToInt32(Ado1.Registro("Ultimo")) + 1;
		}
		Ado1.SelecionSQL = "SELECT IdFamilia, Familia FROM Familias WHERE IdFamilia=" + IdFamilia;
		Ado1.Inicializar();
		if (IdFamilia == 0)
		{
			((Control)(object)txtIdFamilia).Text = num.ToString();
			return;
		}
		Text = "Familia - Modificar";
		((Control)(object)txtIdFamilia).Text = Ado1.Registro("IdFamilia");
		((Control)(object)txtFamilia).Text = Ado1.Registro("Familia");
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
		bool flag = true;
		if (((Control)(object)txtFamilia).Text.Trim() == "")
		{
			dxErrorProvider1.SetError((Control)(object)txtFamilia, "Teclee el Nombre de la Familia");
			flag = false;
		}
		if (flag)
		{
			if (IdFamilia == 0)
			{
				Ado1.Nuevo();
			}
			Ado1.Registro("IdFamilia", ((Control)(object)txtIdFamilia).Text.Trim());
			Ado1.Registro("Familia", ((Control)(object)txtFamilia).Text.Trim());
			try
			{
				Ado1.Salvar();
				DialogResult = DialogResult.OK;
			}
			catch
			{
				MessageBox.Show("El ''Id'' que está intentando crear ya se usó en otra Familia", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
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
		//IL_0049: Unknown result type (might be due to invalid IL or missing references)
		//IL_0053: Expected Obj, but got Unknown
		//IL_005a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0064: Expected Obj, but got Unknown
		//IL_0065: Unknown result type (might be due to invalid IL or missing references)
		//IL_006f: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Familias_Nuevo));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.Label = new System.Windows.Forms.Label();
		this.label1 = new System.Windows.Forms.Label();
		this.txtFamilia = new TextEdit();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.txtIdFamilia = new TextEdit();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFamilia.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtIdFamilia.Properties).BeginInit();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.Silver;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 104);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(288, 47);
		this.panel1.TabIndex = 0;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(191, 9);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(85, 28);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Guardar";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.Label.AutoSize = true;
		this.Label.Location = new System.Drawing.Point(9, 9);
		this.Label.Name = "Label";
		this.Label.Size = new System.Drawing.Size(197, 13);
		this.Label.TabIndex = 1;
		this.Label.Text = "Id (Tiene que coincidir con el de la Caja)";
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(9, 51);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(39, 13);
		this.label1.TabIndex = 2;
		this.label1.Text = "Familia";
		((System.Windows.Forms.Control)(object)this.txtFamilia).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.txtFamilia).Location = new System.Drawing.Point(12, 67);
		((System.Windows.Forms.Control)(object)this.txtFamilia).Name = "txtFamilia";
		this.txtFamilia.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		this.txtFamilia.Properties.MaxLength = 50;
		((System.Windows.Forms.Control)(object)this.txtFamilia).Size = new System.Drawing.Size(261, 20);
		((System.Windows.Forms.Control)(object)this.txtFamilia).TabIndex = 0;
		this.dxErrorProvider1.ContainerControl = this;
		((System.Windows.Forms.Control)(object)this.txtIdFamilia).Location = new System.Drawing.Point(12, 25);
		((System.Windows.Forms.Control)(object)this.txtIdFamilia).Name = "txtIdFamilia";
		this.txtIdFamilia.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		this.txtIdFamilia.Properties.Mask.EditMask = "n0";
		this.txtIdFamilia.Properties.Mask.MaskType = (MaskType)3;
		this.txtIdFamilia.Properties.MaxLength = 13;
		((System.Windows.Forms.Control)(object)this.txtIdFamilia).Size = new System.Drawing.Size(60, 20);
		((System.Windows.Forms.Control)(object)this.txtIdFamilia).TabIndex = 2;
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(288, 151);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtIdFamilia);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtFamilia);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.Label);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Familias_Nuevo";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Familia - Nueva";
		base.Load += new System.EventHandler(this.Productos_Nuevo_Load);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtFamilia.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtIdFamilia.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
