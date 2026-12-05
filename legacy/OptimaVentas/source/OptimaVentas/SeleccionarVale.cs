using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Repository;

namespace OptimaVentas;

public class SeleccionarVale : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Button bAceptar;

	private Label label3;

	private Label label1;

	public LookUpEdit txtVale;

	public SeleccionarVale()
	{
		InitializeComponent();
	}

	private void SeleccionarVale_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT POS.IdVenta\r\n                                FROM POS INNER JOIN POS_Detalle ON POS.IdVenta = POS_Detalle.IdVenta\r\n                                WHERE (((POS_Detalle.Cantidad)>0))\r\n                                GROUP BY POS.IdVenta\r\n                                ORDER BY POS.IdVenta DESC;";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtVale.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtVale.Properties).DisplayMember = "IdVenta";
		((RepositoryItemLookUpEditBase)txtVale.Properties).ValueMember = "IdVenta";
	}

	private void SeleccionarVale_KeyDown(object sender, KeyEventArgs e)
	{
		if (e.KeyCode == Keys.Escape)
		{
			Close();
		}
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		if (Convert.ToInt32(((BaseEdit)txtVale).EditValue) != 0)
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
		//IL_01c5: Unknown result type (might be due to invalid IL or missing references)
		//IL_01cb: Expected Obj, but got Unknown
		//IL_01f5: Unknown result type (might be due to invalid IL or missing references)
		//IL_01fb: Expected Obj, but got Unknown
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.SeleccionarVale));
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtVale = new LookUpEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.label1 = new System.Windows.Forms.Label();
		((System.ComponentModel.ISupportInitialize)this.txtVale.Properties).BeginInit();
		base.SuspendLayout();
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Location = new System.Drawing.Point(114, 59);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(163, 48);
		this.bAceptar.TabIndex = 44;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Aceptar";
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		((System.Windows.Forms.Control)(object)this.txtVale).Location = new System.Drawing.Point(66, 12);
		((System.Windows.Forms.Control)(object)this.txtVale).Name = "txtVale";
		((RepositoryItem)this.txtVale.Properties).Appearance.Font = new System.Drawing.Font("Tahoma", 14f);
		((RepositoryItem)this.txtVale.Properties).Appearance.Options.UseFont = true;
		((RepositoryItemPopupBase)this.txtVale.Properties).AppearanceDropDown.Font = new System.Drawing.Font("Tahoma", 14f);
		((RepositoryItemPopupBase)this.txtVale.Properties).AppearanceDropDown.Options.UseFont = true;
		((RepositoryItemButtonEdit)this.txtVale.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtVale.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("IdVenta", "Vale")
		});
		((RepositoryItem)this.txtVale.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtVale.Properties).ShowFooter = false;
		this.txtVale.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtVale).Size = new System.Drawing.Size(211, 29);
		((System.Windows.Forms.Control)(object)this.txtVale).TabIndex = 0;
		this.label3.AutoSize = true;
		this.label3.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.label3.Location = new System.Drawing.Point(12, 15);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(48, 24);
		this.label3.TabIndex = 46;
		this.label3.Text = "Vale";
		this.label1.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(12, 134);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(206, 13);
		this.label1.TabIndex = 47;
		this.label1.Text = "Solo se muestran los vales del día de hoy.";
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(293, 156);
		base.Controls.Add(this.label1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtVale);
		base.Controls.Add(this.label3);
		base.Controls.Add(this.bAceptar);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.KeyPreview = true;
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "SeleccionarVale";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Seleccionar Vale de donde se va a Devolver";
		base.Load += new System.EventHandler(this.SeleccionarVale_Load);
		base.KeyDown += new System.Windows.Forms.KeyEventHandler(this.SeleccionarVale_KeyDown);
		((System.ComponentModel.ISupportInitialize)this.txtVale.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
