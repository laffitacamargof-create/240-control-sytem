using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;

namespace OptimaVentas;

public class ProductoCard : UserControl
{
	public string Codigo = "";

	public int Cant = 0;

	private IContainer components = null;

	private Button bMenos;

	private Button bMas;

	public Label txtNombre;

	public Label txtCodigo;

	public Label txtCantidad;

	public ProductoCard()
	{
		InitializeComponent();
	}

	private void ProductoCard_Load(object sender, EventArgs e)
	{
		if (Cant > 0)
		{
			txtCantidad.Visible = true;
		}
	}

	private void bMenos_Click(object sender, EventArgs e)
	{
		if (Cant > 0)
		{
			Cant--;
			txtCantidad.Text = Cant.ToString();
			if (Cant == 0)
			{
				txtCantidad.Visible = false;
			}
		}
	}

	private void bMas_Click(object sender, EventArgs e)
	{
		Cant++;
		txtCantidad.Text = Cant.ToString();
		txtCantidad.Visible = true;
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
		this.txtNombre = new System.Windows.Forms.Label();
		this.bMenos = new System.Windows.Forms.Button();
		this.bMas = new System.Windows.Forms.Button();
		this.txtCantidad = new System.Windows.Forms.Label();
		this.txtCodigo = new System.Windows.Forms.Label();
		base.SuspendLayout();
		this.txtNombre.BackColor = System.Drawing.Color.Transparent;
		this.txtNombre.Font = new System.Drawing.Font("Microsoft Sans Serif", 10f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtNombre.Location = new System.Drawing.Point(3, 2);
		this.txtNombre.Name = "txtNombre";
		this.txtNombre.Size = new System.Drawing.Size(169, 34);
		this.txtNombre.TabIndex = 0;
		this.txtNombre.Text = "NOMBRE";
		this.txtNombre.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.bMenos.BackColor = System.Drawing.Color.Red;
		this.bMenos.FlatStyle = System.Windows.Forms.FlatStyle.Flat;
		this.bMenos.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bMenos.Location = new System.Drawing.Point(3, 122);
		this.bMenos.Name = "bMenos";
		this.bMenos.Size = new System.Drawing.Size(50, 50);
		this.bMenos.TabIndex = 2;
		this.bMenos.Text = "-";
		this.bMenos.UseVisualStyleBackColor = false;
		this.bMenos.Click += new System.EventHandler(this.bMenos_Click);
		this.bMas.BackColor = System.Drawing.Color.Lime;
		this.bMas.FlatStyle = System.Windows.Forms.FlatStyle.Flat;
		this.bMas.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bMas.Location = new System.Drawing.Point(122, 122);
		this.bMas.Name = "bMas";
		this.bMas.Size = new System.Drawing.Size(50, 50);
		this.bMas.TabIndex = 3;
		this.bMas.Text = "+";
		this.bMas.UseVisualStyleBackColor = false;
		this.bMas.Click += new System.EventHandler(this.bMas_Click);
		this.txtCantidad.BackColor = System.Drawing.Color.White;
		this.txtCantidad.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtCantidad.Location = new System.Drawing.Point(59, 132);
		this.txtCantidad.Name = "txtCantidad";
		this.txtCantidad.Size = new System.Drawing.Size(57, 30);
		this.txtCantidad.TabIndex = 4;
		this.txtCantidad.Text = "0";
		this.txtCantidad.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.txtCantidad.Visible = false;
		this.txtCodigo.BackColor = System.Drawing.SystemColors.Control;
		this.txtCodigo.Font = new System.Drawing.Font("Microsoft Sans Serif", 8f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtCodigo.Location = new System.Drawing.Point(3, 41);
		this.txtCodigo.Name = "txtCodigo";
		this.txtCodigo.Size = new System.Drawing.Size(169, 19);
		this.txtCodigo.TabIndex = 5;
		this.txtCodigo.Text = "000000 - $ 0.00";
		this.txtCodigo.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		this.BackgroundImageLayout = System.Windows.Forms.ImageLayout.Stretch;
		base.Controls.Add(this.txtCodigo);
		base.Controls.Add(this.txtCantidad);
		base.Controls.Add(this.bMas);
		base.Controls.Add(this.bMenos);
		base.Controls.Add(this.txtNombre);
		base.Name = "ProductoCard";
		base.Size = new System.Drawing.Size(175, 175);
		base.Load += new System.EventHandler(this.ProductoCard_Load);
		base.ResumeLayout(false);
	}
}
