using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.DXErrorProvider;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;

namespace OptimaVentas;

public class Ventas_Pagado : Form
{
	private IContainer components = null;

	private Panel panel1;

	private Button bAceptar;

	public TextEdit txtPagado;

	public TextEdit txtTotal;

	private Label label1;

	private Label label2;

	private DXErrorProvider dxErrorProvider1;

	public Ventas_Pagado(decimal Importe, decimal Pagado)
	{
		InitializeComponent();
		((BaseEdit)txtTotal).EditValue = Importe;
		((BaseEdit)txtPagado).EditValue = Pagado;
	}

	private void TasaCambio_Load(object sender, EventArgs e)
	{
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
		if (Convert.ToDecimal(((BaseEdit)txtPagado).EditValue) > Convert.ToDecimal(((BaseEdit)txtTotal).EditValue))
		{
			dxErrorProvider1.SetError((Control)(object)txtPagado, "El Total Pagado no puede ser mayor que el Importe Total de la Venta");
		}
		else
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
		//IL_0033: Unknown result type (might be due to invalid IL or missing references)
		//IL_003d: Expected Obj, but got Unknown
		//IL_003e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0048: Expected Obj, but got Unknown
		//IL_0065: Unknown result type (might be due to invalid IL or missing references)
		//IL_006f: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Ventas_Pagado));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtPagado = new TextEdit();
		this.txtTotal = new TextEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.label2 = new System.Windows.Forms.Label();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtPagado.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtTotal.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 104);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(186, 50);
		this.panel1.TabIndex = 4;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Location = new System.Drawing.Point(99, 13);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(75, 25);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Aceptar";
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		TextEdit val = this.txtPagado;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtPagado).Location = new System.Drawing.Point(12, 66);
		((System.Windows.Forms.Control)(object)this.txtPagado).Name = "txtPagado";
		((RepositoryItem)this.txtPagado.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtPagado.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtPagado.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtPagado.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtPagado.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtPagado.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtPagado.Properties.Mask.EditMask = "c";
		this.txtPagado.Properties.Mask.MaskType = (MaskType)3;
		this.txtPagado.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtPagado).Size = new System.Drawing.Size(162, 22);
		((System.Windows.Forms.Control)(object)this.txtPagado).TabIndex = 0;
		TextEdit val2 = this.txtTotal;
		bits = new int[4];
		((BaseEdit)val2).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtTotal).Location = new System.Drawing.Point(12, 25);
		((System.Windows.Forms.Control)(object)this.txtTotal).Name = "txtTotal";
		((RepositoryItem)this.txtTotal.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtTotal.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 9.75f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtTotal.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtTotal.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtTotal.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtTotal.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtTotal.Properties.Mask.EditMask = "c";
		this.txtTotal.Properties.Mask.MaskType = (MaskType)3;
		this.txtTotal.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtTotal.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtTotal).Size = new System.Drawing.Size(162, 22);
		((System.Windows.Forms.Control)(object)this.txtTotal).TabIndex = 5;
		((BaseEdit)this.txtTotal).TabStop = false;
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(12, 9);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(71, 13);
		this.label1.TabIndex = 6;
		this.label1.Text = "Total a Pagar";
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(12, 50);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(44, 13);
		this.label2.TabIndex = 7;
		this.label2.Text = "Pagado";
		this.dxErrorProvider1.ContainerControl = this;
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(186, 154);
		base.Controls.Add(this.label2);
		base.Controls.Add(this.label1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtTotal);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtPagado);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Ventas_Pagado";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Pagado";
		base.Load += new System.EventHandler(this.TasaCambio_Load);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtPagado.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtTotal.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
