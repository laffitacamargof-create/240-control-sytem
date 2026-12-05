using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.DXErrorProvider;
using DevExpress.XtraEditors.Repository;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class Productos_Nuevo : Form
{
	private int IdProducto;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Panel panel1;

	private Button bAceptar;

	private Label label1;

	private TextEdit txtNombre;

	private CheckEdit checkEditActivo;

	private DXErrorProvider dxErrorProvider1;

	private SpinEdit txtPCosto;

	private Label label3;

	private Label label4;

	private LookUpEdit txtUM;

	private Button bUM;

	private SpinEdit txtStockMin;

	private Label label2;

	public LookUpEdit txtFamilia;

	private Label label6;

	public Productos_Nuevo(int IdProductoP)
	{
		InitializeComponent();
		IdProducto = IdProductoP;
	}

	private void Productos_Nuevo_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT * FROM Familias ORDER BY IdFamilia";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtFamilia.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtFamilia.Properties).DisplayMember = "Familia";
		((RepositoryItemLookUpEditBase)txtFamilia.Properties).ValueMember = "IdFamilia";
		CargarUMs();
		Ado1.SelecionSQL = "SELECT * FROM Productos WHERE Codigo=" + IdProducto;
		Ado1.Inicializar();
		if (IdProducto == 0)
		{
			checkEditActivo.Checked = true;
			return;
		}
		Text = "Producto - Modificar";
		((BaseEdit)txtFamilia).EditValue = Convert.ToInt16(Ado1.Registro("IdFamilia"));
		((Control)(object)txtNombre).Text = Ado1.Registro("Nombre");
		((BaseEdit)txtUM).EditValue = Convert.ToInt32(Ado1.Registro("UM"));
		((BaseEdit)txtPCosto).EditValue = Convert.ToDecimal(Ado1.Registro("PCosto"));
		((BaseEdit)txtStockMin).EditValue = Convert.ToDecimal(Ado1.Registro("StockMin"));
		checkEditActivo.Checked = Convert.ToBoolean(Ado1.Registro("Activo"));
	}

	private void CargarUMs()
	{
		Ado1.SelecionSQL = "SELECT * FROM UM ORDER BY UM";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtUM.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtUM.Properties).DisplayMember = "UM";
		((RepositoryItemLookUpEditBase)txtUM.Properties).ValueMember = "IdUM";
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		dxErrorProvider1.ClearErrors();
		bool flag = true;
		if (((BaseEdit)txtFamilia).EditValue == null)
		{
			dxErrorProvider1.SetError((Control)(object)txtFamilia, "Selecione la Familia a la que pertenece este Producto");
			flag = false;
		}
		if (((Control)(object)txtNombre).Text.Trim() == "")
		{
			dxErrorProvider1.SetError((Control)(object)txtNombre, "Teclee el Nombre o la Descripción del Producto");
			flag = false;
		}
		if (Convert.ToInt32(((BaseEdit)txtUM).EditValue) == 0)
		{
			dxErrorProvider1.SetError((Control)(object)txtUM, "Selecione la Unidad de Medida");
			flag = false;
		}
		if (Convert.ToDecimal(((BaseEdit)txtPCosto).EditValue) <= 0m)
		{
			dxErrorProvider1.SetError((Control)(object)txtPCosto, "El Precio de Costo no puede ser menor ni igual a cero");
			flag = false;
		}
		if (!flag)
		{
			return;
		}
		if (IdProducto == 0)
		{
			Ado1.SelecionSQL = "SELECT Nombre FROM Productos WHERE Nombre='" + ((Control)(object)txtNombre).Text.Trim() + "'";
			Ado1.Inicializar();
			if (Ado1.CantRegistro > 0)
			{
				MessageBox.Show("Este Nombre ya se usó en otro Producto", "Atención", MessageBoxButtons.OK, MessageBoxIcon.Hand);
				return;
			}
		}
		int num = 1;
		if (IdProducto == 0)
		{
			Ado1.SelecionSQL = "SELECT MAX(Codigo) AS Ultimo FROM Productos";
			Ado1.Inicializar();
			if (Ado1.Registro("Ultimo") != "")
			{
				num = Convert.ToInt32(Ado1.Registro("Ultimo")) + 1;
			}
		}
		Ado1.SelecionSQL = "SELECT * FROM Productos WHERE Codigo=" + IdProducto;
		Ado1.Inicializar();
		if (IdProducto == 0)
		{
			Ado1.Nuevo();
			Ado1.Registro("Codigo", num.ToString());
		}
		Ado1.Registro("IdFamilia", ((BaseEdit)txtFamilia).EditValue.ToString());
		Ado1.Registro("Nombre", ((Control)(object)txtNombre).Text.Trim());
		Ado1.Registro("UM", ((BaseEdit)txtUM).EditValue.ToString());
		Ado1.Registro("PCosto", ((BaseEdit)txtPCosto).EditValue.ToString());
		Ado1.Registro("StockMin", ((BaseEdit)txtStockMin).EditValue.ToString());
		Ado1.Registro("Activo", checkEditActivo.Checked.ToString());
		Ado1.Salvar();
		DialogResult = DialogResult.OK;
	}

	private void bUM_Click(object sender, EventArgs e)
	{
		UM uM = new UM();
		uM.ShowDialog();
		CargarUMs();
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
		//IL_005a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0064: Expected Obj, but got Unknown
		//IL_0065: Unknown result type (might be due to invalid IL or missing references)
		//IL_006f: Expected Obj, but got Unknown
		//IL_0086: Unknown result type (might be due to invalid IL or missing references)
		//IL_0090: Expected Obj, but got Unknown
		//IL_00a7: Unknown result type (might be due to invalid IL or missing references)
		//IL_00b1: Expected Obj, but got Unknown
		//IL_00b2: Unknown result type (might be due to invalid IL or missing references)
		//IL_00bc: Expected Obj, but got Unknown
		//IL_045a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0460: Expected Obj, but got Unknown
		//IL_0616: Unknown result type (might be due to invalid IL or missing references)
		//IL_061c: Expected Obj, but got Unknown
		//IL_0646: Unknown result type (might be due to invalid IL or missing references)
		//IL_064c: Expected Obj, but got Unknown
		//IL_0805: Unknown result type (might be due to invalid IL or missing references)
		//IL_080b: Expected Obj, but got Unknown
		//IL_08d9: Unknown result type (might be due to invalid IL or missing references)
		//IL_08df: Expected Obj, but got Unknown
		//IL_090a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0910: Expected Obj, but got Unknown
		//IL_091c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0922: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Productos_Nuevo));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label1 = new System.Windows.Forms.Label();
		this.txtNombre = new TextEdit();
		this.checkEditActivo = new CheckEdit();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.txtPCosto = new SpinEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.label4 = new System.Windows.Forms.Label();
		this.txtUM = new LookUpEdit();
		this.bUM = new System.Windows.Forms.Button();
		this.label2 = new System.Windows.Forms.Label();
		this.txtStockMin = new SpinEdit();
		this.txtFamilia = new LookUpEdit();
		this.label6 = new System.Windows.Forms.Label();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtNombre.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditActivo.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtPCosto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtUM.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtStockMin.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFamilia.Properties).BeginInit();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.Silver;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 177);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(406, 47);
		this.panel1.TabIndex = 0;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bAceptar.Image = OptimaVentas.Properties.Resources.saveHS;
		this.bAceptar.ImageAlign = System.Drawing.ContentAlignment.MiddleRight;
		this.bAceptar.Location = new System.Drawing.Point(309, 9);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(85, 28);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Guardar";
		this.bAceptar.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bAceptar.UseVisualStyleBackColor = true;
		this.bAceptar.Click += new System.EventHandler(this.bAceptar_Click);
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(9, 48);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(63, 13);
		this.label1.TabIndex = 2;
		this.label1.Text = "Descripción";
		((System.Windows.Forms.Control)(object)this.txtNombre).Location = new System.Drawing.Point(12, 64);
		((System.Windows.Forms.Control)(object)this.txtNombre).Name = "txtNombre";
		this.txtNombre.Properties.CharacterCasing = System.Windows.Forms.CharacterCasing.Upper;
		this.txtNombre.Properties.MaxLength = 50;
		((System.Windows.Forms.Control)(object)this.txtNombre).Size = new System.Drawing.Size(379, 20);
		((System.Windows.Forms.Control)(object)this.txtNombre).TabIndex = 1;
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Location = new System.Drawing.Point(331, 12);
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Name = "checkEditActivo";
		this.checkEditActivo.Properties.Caption = "Activo";
		((System.Windows.Forms.Control)(object)this.checkEditActivo).Size = new System.Drawing.Size(60, 19);
		((System.Windows.Forms.Control)(object)this.checkEditActivo).TabIndex = 9;
		this.dxErrorProvider1.ContainerControl = this;
		SpinEdit val = this.txtPCosto;
		int[] bits = new int[4];
		((BaseEdit)val).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtPCosto).Location = new System.Drawing.Point(12, 142);
		((System.Windows.Forms.Control)(object)this.txtPCosto).Name = "txtPCosto";
		((RepositoryItemButtonEdit)this.txtPCosto.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItem)this.txtPCosto.Properties).DisplayFormat.FormatString = "c";
		((RepositoryItem)this.txtPCosto.Properties).DisplayFormat.FormatType = (FormatType)1;
		((RepositoryItem)this.txtPCosto.Properties).EditFormat.FormatString = "c";
		((RepositoryItem)this.txtPCosto.Properties).EditFormat.FormatType = (FormatType)1;
		((RepositoryItemTextEdit)this.txtPCosto.Properties).Mask.EditMask = "c";
		((System.Windows.Forms.Control)(object)this.txtPCosto).Size = new System.Drawing.Size(81, 20);
		((System.Windows.Forms.Control)(object)this.txtPCosto).TabIndex = 5;
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(9, 126);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(82, 13);
		this.label3.TabIndex = 7;
		this.label3.Text = "Precio de Costo";
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(9, 87);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(30, 13);
		this.label4.TabIndex = 10;
		this.label4.Text = "U.M.";
		((System.Windows.Forms.Control)(object)this.txtUM).Location = new System.Drawing.Point(12, 103);
		((System.Windows.Forms.Control)(object)this.txtUM).Name = "txtUM";
		((RepositoryItemButtonEdit)this.txtUM.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtUM.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("UM", "UM")
		});
		((RepositoryItem)this.txtUM.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtUM.Properties).ShowFooter = false;
		this.txtUM.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtUM).Size = new System.Drawing.Size(81, 20);
		((System.Windows.Forms.Control)(object)this.txtUM).TabIndex = 2;
		this.bUM.Location = new System.Drawing.Point(97, 102);
		this.bUM.Name = "bUM";
		this.bUM.Size = new System.Drawing.Size(27, 21);
		this.bUM.TabIndex = 11;
		this.bUM.TabStop = false;
		this.bUM.Text = "...";
		this.bUM.UseVisualStyleBackColor = true;
		this.bUM.Click += new System.EventHandler(this.bUM_Click);
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(128, 87);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(58, 13);
		this.label2.TabIndex = 12;
		this.label2.Text = "Stock Min.";
		SpinEdit val2 = this.txtStockMin;
		bits = new int[4];
		((BaseEdit)val2).EditValue = new decimal(bits);
		((System.Windows.Forms.Control)(object)this.txtStockMin).Location = new System.Drawing.Point(130, 103);
		((System.Windows.Forms.Control)(object)this.txtStockMin).Name = "txtStockMin";
		((RepositoryItemButtonEdit)this.txtStockMin.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((RepositoryItem)this.txtStockMin.Properties).DisplayFormat.FormatString = "n4";
		((RepositoryItem)this.txtStockMin.Properties).DisplayFormat.FormatType = (FormatType)1;
		((RepositoryItem)this.txtStockMin.Properties).EditFormat.FormatString = "n4";
		((RepositoryItem)this.txtStockMin.Properties).EditFormat.FormatType = (FormatType)1;
		((System.Windows.Forms.Control)(object)this.txtStockMin).Size = new System.Drawing.Size(99, 20);
		((System.Windows.Forms.Control)(object)this.txtStockMin).TabIndex = 3;
		((System.Windows.Forms.Control)(object)this.txtFamilia).Location = new System.Drawing.Point(12, 25);
		((System.Windows.Forms.Control)(object)this.txtFamilia).Name = "txtFamilia";
		((RepositoryItemButtonEdit)this.txtFamilia.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtFamilia.Properties.Columns.AddRange(new LookUpColumnInfo[2]
		{
			new LookUpColumnInfo("IdFamilia", 5, "IdFamilia"),
			new LookUpColumnInfo("Familia", "Familia")
		});
		((RepositoryItem)this.txtFamilia.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtFamilia.Properties).ShowFooter = false;
		this.txtFamilia.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtFamilia).Size = new System.Drawing.Size(224, 20);
		((System.Windows.Forms.Control)(object)this.txtFamilia).TabIndex = 0;
		this.label6.AutoSize = true;
		this.label6.Location = new System.Drawing.Point(12, 9);
		this.label6.Name = "label6";
		this.label6.Size = new System.Drawing.Size(39, 13);
		this.label6.TabIndex = 28;
		this.label6.Text = "Familia";
		base.AcceptButton = this.bAceptar;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(406, 224);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtFamilia);
		base.Controls.Add(this.label6);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtStockMin);
		base.Controls.Add(this.label2);
		base.Controls.Add(this.bUM);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtUM);
		base.Controls.Add(this.label4);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtPCosto);
		base.Controls.Add(this.label3);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditActivo);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtNombre);
		base.Controls.Add(this.label1);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Productos_Nuevo";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Producto - Nuevo";
		base.Load += new System.EventHandler(this.Productos_Nuevo_Load);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtNombre.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditActivo.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtPCosto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtUM.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtStockMin.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFamilia.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
