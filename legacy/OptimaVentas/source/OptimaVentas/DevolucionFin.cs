using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;

namespace OptimaVentas;

public class DevolucionFin : Form
{
	private decimal Importe;

	private IContainer components = null;

	private Label label1;

	private Label label3;

	private Label label5;

	private Button bAceptar;

	public TextEdit txtTransferencia;

	public TextEdit txtEfectivo;

	private TextEdit txtImporteTotal;

	private Label label2;

	private Label txtDiferencia;

	public DevolucionFin(decimal ImporteP)
	{
		InitializeComponent();
		Importe = ImporteP;
	}

	private void NuevaVentaFin_Load(object sender, EventArgs e)
	{
		((BaseEdit)txtImporteTotal).EditValue = Math.Round(Importe, 2);
	}

	private void NuevaVentaFin_KeyUp(object sender, KeyEventArgs e)
	{
		if (e.KeyCode == Keys.Escape)
		{
			Close();
		}
	}

	private void txtEfectivoUSD_KeyDown(object sender, KeyEventArgs e)
	{
		if (e.KeyCode == Keys.Return)
		{
			((Control)(object)txtTransferencia).Focus();
		}
	}

	private void txtEfectivoMX_KeyDown(object sender, KeyEventArgs e)
	{
		if (e.KeyCode == Keys.Return)
		{
			bAceptar.Focus();
		}
	}

	private void txtEfectivo_EditValueChanged(object sender, EventArgs e)
	{
		decimal num = Math.Round(Convert.ToDecimal(((BaseEdit)txtEfectivo).EditValue) + Convert.ToDecimal(((BaseEdit)txtTransferencia).EditValue), 2);
		decimal num2 = Math.Round(Convert.ToDecimal(((BaseEdit)txtImporteTotal).EditValue) - num, 2);
		txtDiferencia.Text = "Diferencia: " + num2.ToString("c");
		bAceptar.Enabled = num2 == 0m;
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		if (Convert.ToDecimal(((BaseEdit)txtEfectivo).EditValue) + Convert.ToDecimal(((BaseEdit)txtTransferencia).EditValue) >= Convert.ToDecimal(((BaseEdit)txtImporteTotal).EditValue) && MessageBox.Show("¿ Seguro que desea finalizar esta devolución ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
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
		//IL_0028: Unknown result type (might be due to invalid IL or missing references)
		//IL_0032: Expected Obj, but got Unknown
		//IL_003e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0048: Expected Obj, but got Unknown
		//IL_0054: Unknown result type (might be due to invalid IL or missing references)
		//IL_005e: Expected Obj, but got Unknown
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.DevolucionFin));
		this.label1 = new System.Windows.Forms.Label();
		this.label3 = new System.Windows.Forms.Label();
		this.txtTransferencia = new TextEdit();
		this.label5 = new System.Windows.Forms.Label();
		this.txtEfectivo = new TextEdit();
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtImporteTotal = new TextEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.txtDiferencia = new System.Windows.Forms.Label();
		((System.ComponentModel.ISupportInitialize)this.txtTransferencia.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtEfectivo.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).BeginInit();
		base.SuspendLayout();
		this.label1.AutoSize = true;
		this.label1.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label1.Location = new System.Drawing.Point(12, 90);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(84, 24);
		this.label1.TabIndex = 33;
		this.label1.Text = "Devuelto";
		this.label3.AutoSize = true;
		this.label3.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label3.Location = new System.Drawing.Point(205, 114);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(125, 24);
		this.label3.TabIndex = 37;
		this.label3.Text = "Transferencia";
		TextEdit val = this.txtTransferencia;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtTransferencia).Location = new System.Drawing.Point(208, 141);
		((System.Windows.Forms.Control)(object)this.txtTransferencia).Name = "txtTransferencia";
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtTransferencia.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtTransferencia.Properties.Mask.EditMask = "c";
		this.txtTransferencia.Properties.Mask.MaskType = (MaskType)3;
		this.txtTransferencia.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtTransferencia).Size = new System.Drawing.Size(186, 29);
		((System.Windows.Forms.Control)(object)this.txtTransferencia).TabIndex = 3;
		((BaseEdit)this.txtTransferencia).EditValueChanged += new System.EventHandler(this.txtEfectivo_EditValueChanged);
		((System.Windows.Forms.Control)(object)this.txtTransferencia).KeyDown += new System.Windows.Forms.KeyEventHandler(this.txtEfectivoMX_KeyDown);
		this.label5.AutoSize = true;
		this.label5.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label5.Location = new System.Drawing.Point(12, 114);
		this.label5.Name = "label5";
		this.label5.Size = new System.Drawing.Size(76, 24);
		this.label5.TabIndex = 35;
		this.label5.Text = "Efectivo";
		TextEdit val2 = this.txtEfectivo;
		bits = new int[4];
		((BaseEdit)val2).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtEfectivo).Location = new System.Drawing.Point(16, 141);
		((System.Windows.Forms.Control)(object)this.txtEfectivo).Name = "txtEfectivo";
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtEfectivo.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtEfectivo.Properties.Mask.EditMask = "c";
		this.txtEfectivo.Properties.Mask.MaskType = (MaskType)3;
		this.txtEfectivo.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtEfectivo).Size = new System.Drawing.Size(186, 29);
		((System.Windows.Forms.Control)(object)this.txtEfectivo).TabIndex = 0;
		((BaseEdit)this.txtEfectivo).EditValueChanged += new System.EventHandler(this.txtEfectivo_EditValueChanged);
		((System.Windows.Forms.Control)(object)this.txtEfectivo).KeyDown += new System.Windows.Forms.KeyEventHandler(this.txtEfectivoUSD_KeyDown);
		this.bAceptar.Enabled = false;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Location = new System.Drawing.Point(209, 275);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(186, 48);
		this.bAceptar.TabIndex = 43;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Aceptar";
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		TextEdit val3 = this.txtImporteTotal;
		bits = new int[4];
		((BaseEdit)val3).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Location = new System.Drawing.Point(16, 36);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Name = "txtImporteTotal";
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtImporteTotal.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtImporteTotal.Properties.Mask.EditMask = "c";
		this.txtImporteTotal.Properties.Mask.MaskType = (MaskType)3;
		this.txtImporteTotal.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtImporteTotal.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Size = new System.Drawing.Size(186, 29);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).TabIndex = 29;
		((BaseEdit)this.txtImporteTotal).TabStop = false;
		this.label2.AutoSize = true;
		this.label2.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label2.Location = new System.Drawing.Point(12, 9);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(145, 24);
		this.label2.TabIndex = 30;
		this.label2.Text = "Total a Devolver";
		this.txtDiferencia.AutoSize = true;
		this.txtDiferencia.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.txtDiferencia.Location = new System.Drawing.Point(12, 204);
		this.txtDiferencia.Name = "txtDiferencia";
		this.txtDiferencia.Size = new System.Drawing.Size(99, 24);
		this.txtDiferencia.TabIndex = 44;
		this.txtDiferencia.Text = "Diferencia:";
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(407, 335);
		base.Controls.Add(this.txtDiferencia);
		base.Controls.Add(this.bAceptar);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtTransferencia);
		base.Controls.Add(this.label5);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtEfectivo);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.label2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtImporteTotal);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.KeyPreview = true;
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "DevolucionFin";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Finalizar la Devolución";
		base.Load += new System.EventHandler(this.NuevaVentaFin_Load);
		base.KeyUp += new System.Windows.Forms.KeyEventHandler(this.NuevaVentaFin_KeyUp);
		((System.ComponentModel.ISupportInitialize)this.txtTransferencia.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtEfectivo.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
