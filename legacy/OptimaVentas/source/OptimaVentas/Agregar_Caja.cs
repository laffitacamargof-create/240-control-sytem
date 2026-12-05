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

public class Agregar_Caja : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Panel panel1;

	private Button bAceptar;

	private Label label1;

	private DXErrorProvider dxErrorProvider1;

	public LookUpEdit txtProducto;

	public TextEdit txtCantidad;

	private Button bProductos;

	public Agregar_Caja()
	{
		InitializeComponent();
	}

	private void Agregar_Productos_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		CargarProductos();
	}

	private void CargarProductos()
	{
		Ado1.SelecionSQL = "SELECT CartasTecnicas.IdCartaTecnica, CartasTecnicas.Codigo, CartasTecnicas.Nombre, Sum(CartasTecnicas_Detalle.Cantidad) AS SumaDeCantidad\r\n                                FROM CartasTecnicas INNER JOIN CartasTecnicas_Detalle ON CartasTecnicas.IdCartaTecnica = CartasTecnicas_Detalle.IdCartaTecnica\r\n                                GROUP BY CartasTecnicas.IdCartaTecnica, CartasTecnicas.Codigo, CartasTecnicas.Nombre, CartasTecnicas.Activa\r\n                                HAVING (((CartasTecnicas.Activa)=True) AND ((Sum(CartasTecnicas_Detalle.Cantidad))>1) AND ((Count(CartasTecnicas_Detalle.Codigo))=1))\r\n                                ORDER BY CartasTecnicas.Codigo;";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DisplayMember = "Nombre";
		((RepositoryItemLookUpEditBase)txtProducto.Properties).ValueMember = "IdCartaTecnica";
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		bool flag = true;
		dxErrorProvider1.ClearErrors();
		if (((Control)(object)txtProducto).Text.Trim() == "")
		{
			dxErrorProvider1.SetError((Control)(object)txtProducto, "Selecione el Producto");
			flag = false;
		}
		if (Convert.ToInt32(((BaseEdit)txtCantidad).EditValue) <= 0)
		{
			dxErrorProvider1.SetError((Control)(object)txtCantidad, "La Cantida no puede ser menor ni igual que cero");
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
		//IL_003e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0048: Expected Obj, but got Unknown
		//IL_0049: Unknown result type (might be due to invalid IL or missing references)
		//IL_0053: Expected Obj, but got Unknown
		//IL_0065: Unknown result type (might be due to invalid IL or missing references)
		//IL_006f: Expected Obj, but got Unknown
		//IL_02bb: Unknown result type (might be due to invalid IL or missing references)
		//IL_02c1: Expected Obj, but got Unknown
		//IL_02ed: Unknown result type (might be due to invalid IL or missing references)
		//IL_02f3: Expected Obj, but got Unknown
		//IL_0301: Unknown result type (might be due to invalid IL or missing references)
		//IL_0307: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Agregar_Caja));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bProductos = new System.Windows.Forms.Button();
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtProducto = new LookUpEdit();
		this.txtCantidad = new TextEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bProductos);
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 89);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(505, 50);
		this.panel1.TabIndex = 3;
		this.bProductos.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left;
		this.bProductos.Location = new System.Drawing.Point(15, 13);
		this.bProductos.Name = "bProductos";
		this.bProductos.Size = new System.Drawing.Size(75, 25);
		this.bProductos.TabIndex = 1;
		this.bProductos.TabStop = false;
		this.bProductos.Text = "Productos";
		this.bProductos.UseVisualStyleBackColor = true;
		this.bProductos.Click += new System.EventHandler(this.bProductos_Click);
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
		this.txtProducto.Properties.Columns.AddRange(new LookUpColumnInfo[2]
		{
			new LookUpColumnInfo("Codigo", 10, "Código"),
			new LookUpColumnInfo("Nombre", 25, "Descripción")
		});
		((RepositoryItem)this.txtProducto.Properties).NullText = "";
		((System.Windows.Forms.Control)(object)this.txtProducto).Size = new System.Drawing.Size(481, 20);
		((System.Windows.Forms.Control)(object)this.txtProducto).TabIndex = 0;
		((BaseEdit)this.txtCantidad).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtCantidad).Location = new System.Drawing.Point(414, 54);
		((System.Windows.Forms.Control)(object)this.txtCantidad).Name = "txtCantidad";
		this.txtCantidad.Properties.Mask.EditMask = "n0";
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
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(505, 139);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCantidad);
		base.Controls.Add(this.label1);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtProducto);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Agregar_Caja";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Agregar Caja";
		base.Load += new System.EventHandler(this.Agregar_Productos_Load);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
