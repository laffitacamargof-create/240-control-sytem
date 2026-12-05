using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;

namespace OptimaVentas;

public class Acceso : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Panel panel1;

	private Button bAceptar;

	private Label label1;

	private Label label2;

	private TextBox txtUsuario;

	private TextBox txtPassword;

	public Acceso()
	{
		InitializeComponent();
	}

	private void Acceso_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		Ado1.SelecionSQL = "SELECT * FROM Usuarios WHERE Usuario='" + txtUsuario.Text + "' AND Clave='" + txtPassword.Text + "'";
		Ado1.Inicializar();
		if (Ado1.CantRegistro > 0)
		{
			Program.Admin = Convert.ToBoolean(Ado1.Registro("Admin"));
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
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Acceso));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label1 = new System.Windows.Forms.Label();
		this.label2 = new System.Windows.Forms.Label();
		this.txtUsuario = new System.Windows.Forms.TextBox();
		this.txtPassword = new System.Windows.Forms.TextBox();
		this.panel1.SuspendLayout();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 76);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(275, 50);
		this.panel1.TabIndex = 5;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Location = new System.Drawing.Point(188, 13);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(75, 25);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Aceptar";
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(38, 15);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(43, 13);
		this.label1.TabIndex = 6;
		this.label1.Text = "Usuario";
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(20, 41);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(61, 13);
		this.label2.TabIndex = 8;
		this.label2.Text = "Contraseña";
		this.txtUsuario.Location = new System.Drawing.Point(87, 12);
		this.txtUsuario.Name = "txtUsuario";
		this.txtUsuario.Size = new System.Drawing.Size(176, 20);
		this.txtUsuario.TabIndex = 0;
		this.txtPassword.ForeColor = System.Drawing.Color.White;
		this.txtPassword.Location = new System.Drawing.Point(87, 38);
		this.txtPassword.Name = "txtPassword";
		this.txtPassword.Size = new System.Drawing.Size(176, 20);
		this.txtPassword.TabIndex = 1;
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(275, 126);
		base.Controls.Add(this.txtPassword);
		base.Controls.Add(this.txtUsuario);
		base.Controls.Add(this.label2);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Acceso";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Control de Acceso";
		base.Load += new System.EventHandler(this.Acceso_Load);
		this.panel1.ResumeLayout(false);
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
