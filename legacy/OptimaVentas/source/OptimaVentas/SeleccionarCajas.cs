using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.XtraEditors;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class SeleccionarCajas : Form
{
	private int IdDpto;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Panel panel1;

	private Button bAceptar;

	public CheckedListBoxControl checkCajas;

	public SeleccionarCajas(int IdDptoP)
	{
		InitializeComponent();
		IdDpto = IdDptoP;
	}

	private void SeleccionarCajas_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		if (IdDpto == 0)
		{
			bAceptar.Text = "Enviar";
			Ado1.SelecionSQL = "SELECT IdCaja, Nombre FROM RedCajas ORDER BY [No]";
		}
		else
		{
			Ado1.SelecionSQL = "SELECT IdCaja, Nombre FROM RedCajas WHERE Departamento=" + IdDpto + " ORDER BY [No]";
		}
		Ado1.Inicializar();
		((BaseListBoxControl)checkCajas).DataSource = Ado1.Tabla;
		((BaseListBoxControl)checkCajas).DisplayMember = "Nombre";
		((BaseListBoxControl)checkCajas).ValueMember = "IdCaja";
		((BaseCheckedListBoxControl)checkCajas).CheckAll();
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		DialogResult = DialogResult.OK;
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
		this.checkCajas = new CheckedListBoxControl();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		((System.ComponentModel.ISupportInitialize)this.checkCajas).BeginInit();
		this.panel1.SuspendLayout();
		base.SuspendLayout();
		((BaseCheckedListBoxControl)this.checkCajas).CheckOnClick = true;
		((System.Windows.Forms.Control)(object)this.checkCajas).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.checkCajas).Location = new System.Drawing.Point(0, 0);
		((System.Windows.Forms.Control)(object)this.checkCajas).Name = "checkCajas";
		((System.Windows.Forms.Control)(object)this.checkCajas).Size = new System.Drawing.Size(380, 133);
		((System.Windows.Forms.Control)(object)this.checkCajas).TabIndex = 0;
		this.panel1.BackColor = System.Drawing.Color.Silver;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 133);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(380, 47);
		this.panel1.TabIndex = 1;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.halar;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(283, 9);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(85, 28);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Halar";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(380, 180);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkCajas);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedDialog;
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "SeleccionarCajas";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Seleccione las Cajas que desea Halar";
		base.Load += new System.EventHandler(this.SeleccionarCajas_Load);
		((System.ComponentModel.ISupportInitialize)this.checkCajas).EndInit();
		this.panel1.ResumeLayout(false);
		base.ResumeLayout(false);
	}
}
