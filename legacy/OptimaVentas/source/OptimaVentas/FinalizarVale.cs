using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;

namespace OptimaVentas;

public class FinalizarVale : Form
{
	private decimal Importe;

	private decimal TC;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Label label2;

	private TextEdit txtImporteTotal;

	private Label label1;

	private Label label3;

	private Label label5;

	private Label label6;

	private Button bAceptar;

	public TextEdit txtTransferencia;

	public TextEdit txtEfectivo;

	public TextEdit txtCambio;

	private Label label4;

	public TextEdit txtImporteTotalUSD;

	public CheckEdit checkEditCuentaCasa;

	public FinalizarVale(decimal ImporteP, decimal TCP)
	{
		InitializeComponent();
		Importe = ImporteP;
		TC = TCP;
	}

	private void FinalizarVale_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		((BaseEdit)txtImporteTotal).EditValue = Math.Round(Importe, 2);
		((BaseEdit)txtImporteTotalUSD).EditValue = Convert.ToDecimal(((BaseEdit)txtImporteTotal).EditValue) / TC;
	}

	private void checkEditCuentaCasa_CheckedChanged(object sender, EventArgs e)
	{
		if (checkEditCuentaCasa.Checked)
		{
			((BaseEdit)txtImporteTotal).EditValue = 0;
			((BaseEdit)txtImporteTotalUSD).EditValue = 0;
			((BaseEdit)txtEfectivo).EditValue = 0;
			((BaseEdit)txtTransferencia).EditValue = 0;
			bAceptar.Focus();
		}
		else
		{
			((BaseEdit)txtImporteTotal).EditValue = Math.Round(Importe, 2);
			((BaseEdit)txtImporteTotalUSD).EditValue = Convert.ToDecimal(((BaseEdit)txtImporteTotal).EditValue) / TC;
		}
		((Control)(object)txtEfectivo).Enabled = !checkEditCuentaCasa.Checked;
		((Control)(object)txtTransferencia).Enabled = !checkEditCuentaCasa.Checked;
	}

	private void FinalizarVale_KeyDown(object sender, KeyEventArgs e)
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
		decimal num = Convert.ToDecimal(((BaseEdit)txtEfectivo).EditValue) + Convert.ToDecimal(((BaseEdit)txtTransferencia).EditValue);
		((BaseEdit)txtCambio).EditValue = num - Convert.ToDecimal(((BaseEdit)txtImporteTotal).EditValue);
		if (num < Convert.ToDecimal(((BaseEdit)txtImporteTotal).EditValue))
		{
			((Control)(object)txtCambio).BackColor = Color.Red;
		}
		else
		{
			((Control)(object)txtCambio).BackColor = Color.White;
		}
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		if (Convert.ToDecimal(((BaseEdit)txtEfectivo).EditValue) + Convert.ToDecimal(((BaseEdit)txtTransferencia).EditValue) >= Convert.ToDecimal(((BaseEdit)txtImporteTotal).EditValue) && MessageBox.Show("¿ Seguro que desea finalizar esta venta ?", "Atención", MessageBoxButtons.YesNo, MessageBoxIcon.Question) == DialogResult.Yes)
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
		//IL_001d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0027: Expected Obj, but got Unknown
		//IL_003e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0048: Expected Obj, but got Unknown
		//IL_0054: Unknown result type (might be due to invalid IL or missing references)
		//IL_005e: Expected Obj, but got Unknown
		//IL_006a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0074: Expected Obj, but got Unknown
		//IL_008b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0095: Expected Obj, but got Unknown
		//IL_0096: Unknown result type (might be due to invalid IL or missing references)
		//IL_00a0: Expected Obj, but got Unknown
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.FinalizarVale));
		this.label2 = new System.Windows.Forms.Label();
		this.txtImporteTotal = new TextEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.label3 = new System.Windows.Forms.Label();
		this.txtTransferencia = new TextEdit();
		this.label5 = new System.Windows.Forms.Label();
		this.txtEfectivo = new TextEdit();
		this.label6 = new System.Windows.Forms.Label();
		this.txtCambio = new TextEdit();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label4 = new System.Windows.Forms.Label();
		this.txtImporteTotalUSD = new TextEdit();
		this.checkEditCuentaCasa = new CheckEdit();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtTransferencia.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtEfectivo.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtCambio.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotalUSD.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditCuentaCasa.Properties).BeginInit();
		base.SuspendLayout();
		this.label2.AutoSize = true;
		this.label2.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label2.Location = new System.Drawing.Point(8, 9);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(155, 24);
		this.label2.TabIndex = 30;
		this.label2.Text = "A Cobrar en CUP";
		TextEdit val = this.txtImporteTotal;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtImporteTotal).Location = new System.Drawing.Point(12, 36);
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
		this.label1.AutoSize = true;
		this.label1.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label1.Location = new System.Drawing.Point(8, 90);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(147, 24);
		this.label1.TabIndex = 33;
		this.label1.Text = "Cliente paga en:";
		this.label3.AutoSize = true;
		this.label3.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label3.Location = new System.Drawing.Point(213, 114);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(125, 24);
		this.label3.TabIndex = 37;
		this.label3.Text = "Transferencia";
		TextEdit val2 = this.txtTransferencia;
		bits = new int[4];
		((BaseEdit)val2).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtTransferencia).Location = new System.Drawing.Point(216, 141);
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
		this.label5.Location = new System.Drawing.Point(8, 114);
		this.label5.Name = "label5";
		this.label5.Size = new System.Drawing.Size(76, 24);
		this.label5.TabIndex = 35;
		this.label5.Text = "Efectivo";
		TextEdit val3 = this.txtEfectivo;
		bits = new int[4];
		((BaseEdit)val3).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtEfectivo).Location = new System.Drawing.Point(12, 141);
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
		this.label6.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.label6.AutoSize = true;
		this.label6.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label6.Location = new System.Drawing.Point(8, 220);
		this.label6.Name = "label6";
		this.label6.Size = new System.Drawing.Size(197, 24);
		this.label6.TabIndex = 38;
		this.label6.Text = "Vuelto a entregar CUP";
		((System.Windows.Forms.Control)(object)this.txtCambio).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		TextEdit val4 = this.txtCambio;
		bits = new int[4];
		((BaseEdit)val4).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtCambio).Location = new System.Drawing.Point(12, 247);
		((System.Windows.Forms.Control)(object)this.txtCambio).Name = "txtCambio";
		((RepositoryItem)this.txtCambio.Properties).Appearance.BackColor = System.Drawing.Color.Red;
		((RepositoryItem)this.txtCambio.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtCambio.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtCambio.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtCambio.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtCambio.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtCambio.Properties.Mask.EditMask = "c";
		this.txtCambio.Properties.Mask.MaskType = (MaskType)3;
		this.txtCambio.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtCambio.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtCambio).Size = new System.Drawing.Size(186, 29);
		((System.Windows.Forms.Control)(object)this.txtCambio).TabIndex = 39;
		((BaseEdit)this.txtCambio).TabStop = false;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Location = new System.Drawing.Point(216, 315);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(186, 48);
		this.bAceptar.TabIndex = 43;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Aceptar";
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.label4.AutoSize = true;
		this.label4.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label4.Location = new System.Drawing.Point(213, 9);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(48, 24);
		this.label4.TabIndex = 45;
		this.label4.Text = "USD";
		TextEdit val5 = this.txtImporteTotalUSD;
		bits = new int[4];
		((BaseEdit)val5).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtImporteTotalUSD).Location = new System.Drawing.Point(216, 36);
		((System.Windows.Forms.Control)(object)this.txtImporteTotalUSD).Name = "txtImporteTotalUSD";
		((RepositoryItem)this.txtImporteTotalUSD.Properties).Appearance.BackColor = System.Drawing.Color.White;
		((RepositoryItem)this.txtImporteTotalUSD.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		((RepositoryItem)this.txtImporteTotalUSD.Properties).Appearance.Options.UseBackColor = true;
		((RepositoryItem)this.txtImporteTotalUSD.Properties).Appearance.Options.UseFont = true;
		((RepositoryItem)this.txtImporteTotalUSD.Properties).Appearance.Options.UseTextOptions = true;
		((RepositoryItem)this.txtImporteTotalUSD.Properties).Appearance.TextOptions.HAlignment = (HorzAlignment)3;
		this.txtImporteTotalUSD.Properties.Mask.EditMask = "c";
		this.txtImporteTotalUSD.Properties.Mask.MaskType = (MaskType)3;
		this.txtImporteTotalUSD.Properties.Mask.UseMaskAsDisplayFormat = true;
		((RepositoryItem)this.txtImporteTotalUSD.Properties).ReadOnly = true;
		((System.Windows.Forms.Control)(object)this.txtImporteTotalUSD).Size = new System.Drawing.Size(186, 29);
		((System.Windows.Forms.Control)(object)this.txtImporteTotalUSD).TabIndex = 44;
		((BaseEdit)this.txtImporteTotalUSD).TabStop = false;
		((System.Windows.Forms.Control)(object)this.checkEditCuentaCasa).Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		((System.Windows.Forms.Control)(object)this.checkEditCuentaCasa).Location = new System.Drawing.Point(12, 335);
		((System.Windows.Forms.Control)(object)this.checkEditCuentaCasa).Name = "checkEditCuentaCasa";
		((RepositoryItem)this.checkEditCuentaCasa.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 14f);
		((RepositoryItem)this.checkEditCuentaCasa.Properties).Appearance.Options.UseFont = true;
		this.checkEditCuentaCasa.Properties.Caption = " Cuenta Casa";
		((System.Windows.Forms.Control)(object)this.checkEditCuentaCasa).Size = new System.Drawing.Size(139, 28);
		((System.Windows.Forms.Control)(object)this.checkEditCuentaCasa).TabIndex = 47;
		((BaseEdit)this.checkEditCuentaCasa).TabStop = false;
		this.checkEditCuentaCasa.CheckedChanged += new System.EventHandler(this.checkEditCuentaCasa_CheckedChanged);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(419, 380);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditCuentaCasa);
		base.Controls.Add(this.label4);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtImporteTotalUSD);
		base.Controls.Add(this.bAceptar);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCambio);
		base.Controls.Add(this.label6);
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
		base.Name = "FinalizarVale";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Finalizar la Venta";
		base.Load += new System.EventHandler(this.FinalizarVale_Load);
		base.KeyDown += new System.Windows.Forms.KeyEventHandler(this.FinalizarVale_KeyDown);
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotal.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtTransferencia.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtEfectivo.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtCambio.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtImporteTotalUSD.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditCuentaCasa.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
