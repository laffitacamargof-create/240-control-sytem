using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;

namespace OptimaVentas;

public class FamiliaCard : UserControl
{
	public delegate void ButtonClick(object sender, EventArgs e);

	public int Id = 0;

	private IContainer components = null;

	public Label txtNombre;

	public event ButtonClick OnButtonClick;

	public FamiliaCard()
	{
		InitializeComponent();
		EventHandler value = (object sender, EventArgs args) =>
		{
			OnButtonClick(this, null);
		};
		Click += value;
	}

	private void ProductoCard_Load(object sender, EventArgs e)
	{
	}

	private void pictureBox1_MouseEnter(object sender, EventArgs e)
	{
		txtNombre.BackColor = Color.White;
	}

	private void pictureBox1_MouseLeave(object sender, EventArgs e)
	{
		txtNombre.BackColor = Color.Transparent;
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
		base.SuspendLayout();
		this.txtNombre.BackColor = System.Drawing.Color.Transparent;
		this.txtNombre.Font = new System.Drawing.Font("Microsoft Sans Serif", 10f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtNombre.Location = new System.Drawing.Point(3, 2);
		this.txtNombre.Name = "txtNombre";
		this.txtNombre.Size = new System.Drawing.Size(169, 34);
		this.txtNombre.TabIndex = 0;
		this.txtNombre.Text = "FAMILIA";
		this.txtNombre.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
		this.txtNombre.MouseEnter += new System.EventHandler(this.pictureBox1_MouseEnter);
		this.txtNombre.MouseLeave += new System.EventHandler(this.pictureBox1_MouseLeave);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.Controls.Add(this.txtNombre);
		base.Name = "FamiliaCard";
		base.Size = new System.Drawing.Size(175, 175);
		base.Load += new System.EventHandler(this.ProductoCard_Load);
		base.MouseEnter += new System.EventHandler(this.pictureBox1_MouseEnter);
		base.MouseLeave += new System.EventHandler(this.pictureBox1_MouseLeave);
		base.ResumeLayout(false);
	}
}
