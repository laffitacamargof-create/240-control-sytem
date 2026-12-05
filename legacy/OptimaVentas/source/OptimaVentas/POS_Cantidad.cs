using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Repository;

namespace OptimaVentas;

public class POS_Cantidad : Form
{
	private IContainer components = null;

	public SpinEdit txtCantidad;

	private Button bAceptar;

	public POS_Cantidad()
	{
		InitializeComponent();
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
		//IL_0002: Unknown result type (might be due to invalid IL or missing references)
		//IL_000c: Expected Obj, but got Unknown
		//IL_00d1: Unknown result type (might be due to invalid IL or missing references)
		//IL_00d7: Expected Obj, but got Unknown
		this.txtCantidad = new SpinEdit();
		this.bAceptar = new System.Windows.Forms.Button();
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).BeginInit();
		base.SuspendLayout();
		((BaseEdit)this.txtCantidad).EditValue = new decimal(new int[4] { 1, 0, 0, 0 });
		((System.Windows.Forms.Control)(object)this.txtCantidad).Location = new System.Drawing.Point(12, 12);
		((System.Windows.Forms.Control)(object)this.txtCantidad).Name = "txtCantidad";
		((RepositoryItem)this.txtCantidad.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 14f);
		((RepositoryItem)this.txtCantidad.Properties).Appearance.Options.UseFont = true;
		((RepositoryItemButtonEdit)this.txtCantidad.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		this.txtCantidad.Properties.IsFloatValue = false;
		((RepositoryItemTextEdit)this.txtCantidad.Properties).Mask.EditMask = "N00";
		this.txtCantidad.Properties.MaxValue = new decimal(new int[4] { 10000000, 0, 0, 0 });
		this.txtCantidad.Properties.MinValue = new decimal(new int[4] { 1, 0, 0, 0 });
		((System.Windows.Forms.Control)(object)this.txtCantidad).Size = new System.Drawing.Size(186, 29);
		((System.Windows.Forms.Control)(object)this.txtCantidad).TabIndex = 0;
		this.bAceptar.DialogResult = System.Windows.Forms.DialogResult.OK;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Location = new System.Drawing.Point(12, 49);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(186, 48);
		this.bAceptar.TabIndex = 44;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Aceptar";
		this.bAceptar.UseVisualStyleBackColor = true;
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(214, 109);
		base.Controls.Add(this.bAceptar);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCantidad);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "POS_Cantidad";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Cantidad";
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).EndInit();
		base.ResumeLayout(false);
	}
}
