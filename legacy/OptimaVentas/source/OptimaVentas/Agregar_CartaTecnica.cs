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

public class Agregar_CartaTecnica : Form
{
	private bool Importar;

	private IContainer components = null;

	private Panel panel1;

	private Button bAceptar;

	private Label label1;

	private DXErrorProvider dxErrorProvider1;

	public LookUpEdit txtCartaTecnica;

	public TextEdit txtCantidad;

	public Agregar_CartaTecnica(bool ImportarP)
	{
		InitializeComponent();
		Importar = ImportarP;
	}

	private void Agregar_Productos_Load(object sender, EventArgs e)
	{
		AdoFacil adoFacil = new AdoFacil();
		adoFacil.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		if (Importar)
		{
			Text = "Selecione la Carta Tecnica de la que desee importar sus Productos";
			adoFacil.SelecionSQL = "SELECT IdCartaTecnica, Codigo, Nombre FROM ConsultaCartaTecnica ORDER BY Familia, Codigo";
			((BaseEdit)txtCantidad).EditValue = 1;
			((Control)(object)txtCantidad).Enabled = false;
		}
		else
		{
			adoFacil.SelecionSQL = "SELECT IdCartaTecnica, Codigo, Nombre FROM ConsultaCartaTecnica WHERE Activa<>0 ORDER BY Familia, Codigo";
		}
		adoFacil.Inicializar();
		((RepositoryItemLookUpEditBase)txtCartaTecnica.Properties).DataSource = adoFacil.Tabla;
		((RepositoryItemLookUpEditBase)txtCartaTecnica.Properties).DisplayMember = "Nombre";
		((RepositoryItemLookUpEditBase)txtCartaTecnica.Properties).ValueMember = "IdCartaTecnica";
	}

	private void bAceptar_Click(object sender, EventArgs e)
	{
		bool flag = true;
		dxErrorProvider1.ClearErrors();
		if (((BaseEdit)txtCartaTecnica).EditValue == null)
		{
			dxErrorProvider1.SetError((Control)(object)txtCartaTecnica, "Selecione la Carta Técnica");
			flag = false;
		}
		if (Importar && Convert.ToDouble(((BaseEdit)txtCantidad).EditValue) <= 0.0)
		{
			dxErrorProvider1.SetError((Control)(object)txtCantidad, "La Cantida no puede ser menor o igual que cero");
			flag = false;
		}
		if (flag)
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
		//IL_0033: Unknown result type (might be due to invalid IL or missing references)
		//IL_003d: Expected Obj, but got Unknown
		//IL_003e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0048: Expected Obj, but got Unknown
		//IL_005a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0064: Expected Obj, but got Unknown
		//IL_0201: Unknown result type (might be due to invalid IL or missing references)
		//IL_0207: Expected Obj, but got Unknown
		//IL_0232: Unknown result type (might be due to invalid IL or missing references)
		//IL_0238: Expected Obj, but got Unknown
		//IL_0246: Unknown result type (might be due to invalid IL or missing references)
		//IL_024c: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Agregar_CartaTecnica));
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtCartaTecnica = new LookUpEdit();
		this.txtCantidad = new TextEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.dxErrorProvider1 = new DXErrorProvider(this.components);
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtCartaTecnica.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).BeginInit();
		base.SuspendLayout();
		this.panel1.BackColor = System.Drawing.Color.LightGray;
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
		((System.Windows.Forms.Control)(object)this.txtCartaTecnica).Location = new System.Drawing.Point(12, 12);
		((System.Windows.Forms.Control)(object)this.txtCartaTecnica).Name = "txtCartaTecnica";
		((RepositoryItemButtonEdit)this.txtCartaTecnica.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtCartaTecnica.Properties.Columns.AddRange(new LookUpColumnInfo[2]
		{
			new LookUpColumnInfo("Codigo", 5, "Código"),
			new LookUpColumnInfo("Nombre", 25, "Descripción")
		});
		((RepositoryItem)this.txtCartaTecnica.Properties).NullText = "";
		((System.Windows.Forms.Control)(object)this.txtCartaTecnica).Size = new System.Drawing.Size(481, 20);
		((System.Windows.Forms.Control)(object)this.txtCartaTecnica).TabIndex = 0;
		((BaseEdit)this.txtCantidad).EditValue = "0";
		((System.Windows.Forms.Control)(object)this.txtCantidad).Location = new System.Drawing.Point(414, 54);
		((System.Windows.Forms.Control)(object)this.txtCantidad).Name = "txtCantidad";
		this.txtCantidad.Properties.Mask.EditMask = "n4";
		this.txtCantidad.Properties.Mask.MaskType = (MaskType)3;
		this.txtCantidad.Properties.Mask.UseMaskAsDisplayFormat = true;
		((System.Windows.Forms.Control)(object)this.txtCantidad).Size = new System.Drawing.Size(79, 20);
		((System.Windows.Forms.Control)(object)this.txtCantidad).TabIndex = 7;
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(415, 38);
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
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtCartaTecnica);
		base.Controls.Add(this.panel1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Agregar_CartaTecnica";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Agregar Carta Técnica";
		base.Load += new System.EventHandler(this.Agregar_Productos_Load);
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtCartaTecnica.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtCantidad.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.dxErrorProvider1).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
