using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Drawing;
using System.IO;
using System.Windows.Forms;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class BuscarFamilia : Form
{
	public struct Productos(string CodigoP, int CantidadP)
	{
		public string Codigo = CodigoP;

		public int Cantidad = CantidadP;
	}

	private AdoFacil Ado1 = new AdoFacil();

	public List<Productos> misProductos = new List<Productos>();

	private bool EnFamilias = true;

	private int Pagina = 0;

	private int Inicio = 0;

	private int Final = 15;

	private IContainer components = null;

	private Button bAceptar;

	private Label txtTitulo;

	private TableLayoutPanel tableLayoutPanel1;

	private Button bAnterior;

	private Button bSiguiente;

	private Button bAtras;

	public BuscarFamilia()
	{
		InitializeComponent();
	}

	private void BuscarCodigo_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		CargarFamilyCard();
	}

	private void CargarFamilyCard()
	{
		Ado1.SelecionSQL = "SELECT TOP 15 IdFamilia, Familia FROM Familias ORDER BY IdFamilia";
		Ado1.Inicializar();
		for (int i = 0; i < Ado1.CantRegistro; i++)
		{
			FamiliaCard familiaCard = new FamiliaCard();
			string text = Ado1.Tabla.Rows[i]["IdFamilia"].ToString();
			familiaCard.Id = Convert.ToInt32(text);
			familiaCard.txtNombre.Text = Ado1.Tabla.Rows[i]["Familia"].ToString();
			familiaCard.OnButtonClick += miFamy_OnButtonClick;
			if (File.Exists(Application.StartupPath + "\\Fotos\\" + text + ".jpg"))
			{
				familiaCard.BackgroundImage = Image.FromFile(Application.StartupPath + "\\Fotos\\" + text + ".jpg");
			}
			tableLayoutPanel1.Controls.Add(familiaCard);
		}
	}

	private void miFamy_OnButtonClick(object sender, EventArgs e)
	{
		bAtras.Enabled = true;
		bAnterior.Enabled = true;
		bSiguiente.Enabled = true;
		txtTitulo.Text = "Productos";
		EnFamilias = false;
		Familia_Clic(((FamiliaCard)sender).Id);
	}

	private void bAtras_Click(object sender, EventArgs e)
	{
		bAtras.Enabled = false;
		bAnterior.Enabled = false;
		bSiguiente.Enabled = false;
		txtTitulo.Text = "Familias";
		SalvarProductos();
		tableLayoutPanel1.Controls.Clear();
		CargarFamilyCard();
		EnFamilias = true;
	}

	private void BuscarCodigo_KeyDown(object sender, KeyEventArgs e)
	{
		if (e.KeyCode == Keys.Escape)
		{
			Close();
		}
	}

	private void Familia_Clic(int IdFamilia)
	{
		tableLayoutPanel1.Controls.Clear();
		Ado1.SelecionSQL = "SELECT Codigo, Nombre, PVenta FROM CartasTecnicas WHERE Familia=" + IdFamilia + " ORDER BY Codigo";
		Ado1.Inicializar();
		CargarProductos(0, 15);
	}

	private void CargarProductos(int Inicio, int Final)
	{
		if (tableLayoutPanel1.Controls.Count != 0)
		{
			return;
		}
		for (int i = Inicio; i < Math.Min(Final, Ado1.CantRegistro); i++)
		{
			decimal num = Convert.ToDecimal(Ado1.Tabla.Rows[i]["PVenta"]);
			ProductoCard miCard = new ProductoCard();
			miCard.Codigo = Ado1.Tabla.Rows[i]["Codigo"].ToString();
			miCard.txtNombre.Text = Ado1.Tabla.Rows[i]["Nombre"].ToString();
			miCard.txtCodigo.Text = miCard.Codigo + " - " + num.ToString("c");
			miCard.Cant = misProductos.Find((Productos x) => x.Codigo == miCard.Codigo).Cantidad;
			miCard.txtCantidad.Text = miCard.Cant.ToString();
			tableLayoutPanel1.Controls.Add(miCard);
		}
	}

	private void bAnterior_Click(object sender, EventArgs e)
	{
		if (Pagina > 0)
		{
			Pagina--;
			if (Pagina == 1)
			{
				Inicio = 15;
			}
			else
			{
				Inicio = 15 * Pagina;
			}
			Final = Inicio + 15;
			SalvarProductos();
			CargarProductos(Inicio, Final);
		}
	}

	private void bSiguiente_Click(object sender, EventArgs e)
	{
		if (Final < Ado1.CantRegistro)
		{
			Pagina++;
			if (Pagina == 1)
			{
				Inicio = 15;
			}
			else
			{
				Inicio = 15 * Pagina;
			}
			Final = Inicio + 15;
			SalvarProductos();
			CargarProductos(Inicio, Final);
		}
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		if (!EnFamilias && tableLayoutPanel1.Controls.Count > 0)
		{
			SalvarProductos();
		}
		DialogResult = DialogResult.OK;
	}

	private void SalvarProductos()
	{
		foreach (ProductoCard item in tableLayoutPanel1.Controls)
		{
			List<Productos> list = misProductos;
			List<Productos> list2 = misProductos;
			Predicate<Productos> match = (Productos x) => x.Codigo == item.Codigo;
			list.Remove(list2.Find(match));
			if (item.Cant > 0)
			{
				misProductos.Add(new Productos(item.Codigo, item.Cant));
			}
		}
		tableLayoutPanel1.Controls.Clear();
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
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.BuscarFamilia));
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtTitulo = new System.Windows.Forms.Label();
		this.tableLayoutPanel1 = new System.Windows.Forms.TableLayoutPanel();
		this.bAnterior = new System.Windows.Forms.Button();
		this.bSiguiente = new System.Windows.Forms.Button();
		this.bAtras = new System.Windows.Forms.Button();
		base.SuspendLayout();
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Location = new System.Drawing.Point(767, 618);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(163, 48);
		this.bAceptar.TabIndex = 48;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Aceptar";
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.txtTitulo.AutoSize = true;
		this.txtTitulo.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, 0);
		this.txtTitulo.Location = new System.Drawing.Point(12, 9);
		this.txtTitulo.Name = "txtTitulo";
		this.txtTitulo.Size = new System.Drawing.Size(79, 24);
		this.txtTitulo.TabIndex = 51;
		this.txtTitulo.Text = "Familias";
		this.tableLayoutPanel1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.tableLayoutPanel1.CellBorderStyle = System.Windows.Forms.TableLayoutPanelCellBorderStyle.Single;
		this.tableLayoutPanel1.ColumnCount = 5;
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 20f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 20f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 20f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 20f));
		this.tableLayoutPanel1.ColumnStyles.Add(new System.Windows.Forms.ColumnStyle(System.Windows.Forms.SizeType.Percent, 20f));
		this.tableLayoutPanel1.Location = new System.Drawing.Point(12, 63);
		this.tableLayoutPanel1.Name = "tableLayoutPanel1";
		this.tableLayoutPanel1.RowCount = 3;
		this.tableLayoutPanel1.RowStyles.Add(new System.Windows.Forms.RowStyle(System.Windows.Forms.SizeType.Percent, 33.33333f));
		this.tableLayoutPanel1.RowStyles.Add(new System.Windows.Forms.RowStyle(System.Windows.Forms.SizeType.Percent, 33.33333f));
		this.tableLayoutPanel1.RowStyles.Add(new System.Windows.Forms.RowStyle(System.Windows.Forms.SizeType.Percent, 33.33333f));
		this.tableLayoutPanel1.Size = new System.Drawing.Size(918, 549);
		this.tableLayoutPanel1.TabIndex = 52;
		this.bAnterior.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.bAnterior.Enabled = false;
		this.bAnterior.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAnterior.Image = OptimaVentas.Properties.Resources.DataContainer_MovePreviousHS;
		this.bAnterior.Location = new System.Drawing.Point(12, 618);
		this.bAnterior.Name = "bAnterior";
		this.bAnterior.Size = new System.Drawing.Size(48, 48);
		this.bAnterior.TabIndex = 53;
		this.bAnterior.TabStop = false;
		this.bAnterior.UseVisualStyleBackColor = true;
		this.bAnterior.Click += new System.EventHandler(this.bAnterior_Click);
		this.bSiguiente.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.bSiguiente.Enabled = false;
		this.bSiguiente.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bSiguiente.Image = OptimaVentas.Properties.Resources.DataContainer_MoveNextHS;
		this.bSiguiente.Location = new System.Drawing.Point(66, 618);
		this.bSiguiente.Name = "bSiguiente";
		this.bSiguiente.Size = new System.Drawing.Size(48, 48);
		this.bSiguiente.TabIndex = 54;
		this.bSiguiente.TabStop = false;
		this.bSiguiente.UseVisualStyleBackColor = true;
		this.bSiguiente.Click += new System.EventHandler(this.bSiguiente_Click);
		this.bAtras.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bAtras.Enabled = false;
		this.bAtras.Font = new System.Drawing.Font("Microsoft Sans Serif", 14f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAtras.Image = OptimaVentas.Properties.Resources.Edit_UndoHS;
		this.bAtras.Location = new System.Drawing.Point(882, 9);
		this.bAtras.Name = "bAtras";
		this.bAtras.Size = new System.Drawing.Size(48, 48);
		this.bAtras.TabIndex = 55;
		this.bAtras.TabStop = false;
		this.bAtras.UseVisualStyleBackColor = true;
		this.bAtras.Click += new System.EventHandler(this.bAtras_Click);
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(942, 678);
		base.Controls.Add(this.bAtras);
		base.Controls.Add(this.bSiguiente);
		base.Controls.Add(this.bAnterior);
		base.Controls.Add(this.tableLayoutPanel1);
		base.Controls.Add(this.txtTitulo);
		base.Controls.Add(this.bAceptar);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.KeyPreview = true;
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "BuscarFamilia";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Buscar por Familia";
		base.Load += new System.EventHandler(this.BuscarCodigo_Load);
		base.KeyDown += new System.Windows.Forms.KeyEventHandler(this.BuscarCodigo_KeyDown);
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
