using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.DXErrorProvider;
using DevExpress.XtraEditors.Mask;
using DevExpress.XtraEditors.Repository;

namespace OptimaVentas;

public class Agregar_Productos : Form
{
	private bool Destino;

	private int IdDpto;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Panel panel1;

	private Button bAceptar;

	private Label label1;

	private DXErrorProvider dxErrorProvider1;

	public LookUpEdit txtProducto;

	public TextEdit txtCantidad;

	private Label labelDpto;

	public LookUpEdit txtDpto;

	private Button bProductos;

	public Agregar_Productos(bool DestinoP, int IdDptoP)
	{
		InitializeComponent();
		Destino = DestinoP;
		IdDpto = IdDptoP;
	}

	private void Agregar_Productos_Load(object sender, EventArgs e)
	{
		((Control)(object)txtDpto).Visible = Destino;
		labelDpto.Visible = Destino;
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Departamentos ORDER BY IdDpto";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDpto.Properties).ValueMember = "IdDpto";
		if (IdDpto != 0)
		{
			((BaseEdit)txtDpto).EditValue = IdDpto;
		}
		CargarProductos();
	}

	private void CargarProductos()
	{
		Ado1.SelecionSQL = "SELECT Codigo, Nombre, UM FROM ConsultaProductos WHERE Activo<>0 ORDER BY Codigo";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DisplayMember = "Nombre";
		((RepositoryItemLookUpEditBase)txtProducto.Properties).ValueMember = "Codigo";
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		bool flag = true;
		dxErrorProvider1.ClearErrors();
		if (Destino && Convert.ToInt32(((BaseEdit)txtDpto).EditValue) == 0)
		{
			dxErrorProvider1.SetError((Control)(object)txtDpto, "Selecione el Departamento de donde se rebajará este Producto cuando se venda");
			flag = false;
		}
		if (((Control)(object)txtProducto).Text.Trim() == "")
		{
			dxErrorProvider1.SetError((Control)(object)txtProducto, "Selecione el Producto");
			flag = false;
		}
		if (Convert.ToDouble(((BaseEdit)txtCantidad).EditValue) < 0.0)
		{
			dxErrorProvider1.SetError((Control)(object)txtCantidad, "La Cantida no puede ser menor que cero");
			flag = false;
		}
		if (flag)
		{
			DialogResult = DialogResult.OK;
		}
	}

	private void bProductos_Click(object sender, EventArgs e)
	{
		Productos productos = new Productos();
		productos.ShowDialog();
		CargarProductos();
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
		//IL_005a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0064: Expected Obj, but got Unknown
		//IL_0065: Unknown result type (might be due to invalid IL or missing references)
		//IL_006f: Expected Obj, but got Unknown
		//IL_024a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0250: Expected Obj, but got Unknown
		//IL_027c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0282: Expected Obj, but got Unknown
		//IL_0290: Unknown result type (might be due to invalid IL or missing references)
		//IL_0296: Expected Obj, but got Unknown
		//IL_02a4: Unknown result type (might be due to invalid IL or missing references)
		//IL_02aa: Expected Obj, but got Unknown
		//IL_0448: Unknown result type (might be due to invalid IL or missing references)
		//IL_044e: Expected Obj, but got Unknown
		//IL_0478: Unknown result type (might be due to invalid IL or missing references)
		//IL_047e: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Agregar_Productos));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtProducto = new LookUpEdit();
		this.txtCantidad = new TextEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.txtDpto = new LookUpEdit();
		this.labelDpto = new System.Windows.Forms.Label();
		this.bProductos = new System.Windows.Forms.Button();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bProductos);
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 89);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(505, 50);
		this.panel1.TabIndex = 3;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Location = new System.Drawing.Point(418, 13);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(75, 25);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Aceptar";
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		((System.Windows.Forms.Control)(object)this.txtProducto).Location = new System.Drawing.Point(12, 12);
		((System.Windows.Forms.Control)(object)this.txtProducto).Name = "txtProducto";
		((RepositoryItemButtonEdit)this.txtProducto.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtProducto.Properties.Columns.AddRange(new LookUpColumnInfo[3]
		{
			new LookUpColumnInfo("Codigo", 10, "Código"),
			new LookUpColumnInfo("Nombre", 25, "Descripción"),
			new LookUpColumnInfo("UM", 10, "UM")
		});
		((RepositoryItem)this.txtProducto.Properties).NullText = "";
		((System.Windows.Forms.Control)(object)this.txtProducto).Size = new System.Drawing.Size(481, 20);
		((System.Windows.Forms.Control)(object)this.txtProducto).TabIndex = 0;
		((BaseEdit)this.txtCantidad).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtCantidad).Location = new System.Drawing.Point(414, 54);
		((System.Windows.Forms.Control)(object)this.txtCantidad).Name = "txtCantidad";
		this.txtCantidad.Properties.Mask.EditMask = "n8";
		this.txtCantidad.Properties.Mask.MaskType = (MaskType)3;
		this.txtCantidad.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtCantidad).Size = new System.Drawing.Size(79, 20);
		((System.Windows.Forms.Control)(object)this.txtCantidad).TabIndex = 7;
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(444, 38);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(49, 13);
		this.label1.TabIndex = 8;
		this.label1.Text = "Cantidad";
		this.dxErrorProvider1.ContainerControl = this;
		((System.Windows.Forms.Control)(object)this.txtDpto).Location = new System.Drawing.Point(12, 54);
		((System.Windows.Forms.Control)(object)this.txtDpto).Name = "txtDpto";
		((RepositoryItemButtonEdit)this.txtDpto.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtDpto.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Departamento", "Departamento")
		});
		((RepositoryItem)this.txtDpto.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtDpto.Properties).ShowFooter = false;
		this.txtDpto.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(225, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 2;
		this.labelDpto.AutoSize = true;
		this.labelDpto.Location = new System.Drawing.Point(12, 38);
		this.labelDpto.Name = "labelDpto";
		this.labelDpto.Size = new System.Drawing.Size(62, 13);
		this.labelDpto.TabIndex = 27;
		this.labelDpto.Text = "Rebajar de:";
		this.bProductos.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.bProductos.Location = new System.Drawing.Point(15, 13);
		this.bProductos.Name = "bProductos";
		this.bProductos.Size = new System.Drawing.Size(75, 25);
		this.bProductos.TabIndex = 1;
		this.bProductos.TabStop = false;
		this.bProductos.Text = "Productos";
		this.bProductos.UseVisualStyleBackColor = true;
		this.bProductos.Click += new System.EventHandler(this.bProductos_Click);
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(505, 139);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		base.Controls.Add(this.labelDpto);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCantidad);
		base.Controls.Add(this.label1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtProducto);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Agregar_Productos";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Agregar Producto";
		base.Load += new System.EventHandler(this.Agregar_Productos_Load);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
