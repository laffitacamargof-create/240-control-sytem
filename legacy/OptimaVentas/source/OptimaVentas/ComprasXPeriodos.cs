using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Repository;

namespace OptimaVentas;

public class ComprasXPeriodos : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GroupBox groupBox1;

	private DateEdit txtFecha2;

	private Label label2;

	private DateEdit txtFecha1;

	private Label label1;

	private Label txtImporteCoste;

	private Panel panel1;

	private Button bAceptar;

	private Button bSoloHoy;

	private Label label5;

	private LookUpEdit txtProducto;

	private LookUpEdit txtDpto;

	private Label label3;

	private Label txtPCosto;

	private Label txtCantidad;

	public ComprasXPeriodos()
	{
		InitializeComponent();
	}

	private void VentasXPeriodos_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT 0 AS IdDpto, '( TODOS )' AS Departamento FROM Departamentos UNION SELECT IdDpto, Departamento FROM Departamentos ORDER BY Departamento";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDpto.Properties).ValueMember = "IdDpto";
		((BaseEdit)txtDpto).EditValue = 0;
		Ado1.SelecionSQL = "SELECT 0 AS Codigo, '( TODOS )' AS Producto FROM Productos ORDER BY Codigo UNION SELECT Codigo, Nombre AS Producto FROM Productos WHERE Activo=True ORDER BY Codigo";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DisplayMember = "Producto";
		((RepositoryItemLookUpEditBase)txtProducto.Properties).ValueMember = "Codigo";
		((BaseEdit)txtProducto).EditValue = 0;
		txtFecha1.DateTime = new DateTime(DateTime.Today.Year, DateTime.Today.Month, 1);
		txtFecha2.DateTime = new DateTime(DateTime.Today.Year, DateTime.Today.Month, UltimoDia());
	}

	private void txtFecha1_EditValueChanged(object sender, EventArgs e)
	{
		CalcularTodos();
	}

	private void txtFecha2_EditValueChanged(object sender, EventArgs e)
	{
		CalcularTodos();
	}

	private void bSoloHoy_Click(object sender, EventArgs e)
	{
		txtFecha1.DateTime = DateTime.Today;
		txtFecha2.DateTime = DateTime.Today;
	}

	private void txtDpto_EditValueChanged(object sender, EventArgs e)
	{
		CalcularTodos();
	}

	private void txtProducto_EditValueChanged(object sender, EventArgs e)
	{
		CalcularTodos();
	}

	private void CalcularTodos()
	{
		if (((BaseEdit)txtFecha1).EditValue == null || ((BaseEdit)txtFecha2).EditValue == null)
		{
			return;
		}
		if (Convert.ToInt32(((BaseEdit)txtDpto).EditValue) == 0)
		{
			if (Convert.ToInt32(((BaseEdit)txtProducto).EditValue) == 0)
			{
				Ado1.SelecionSQL = "SELECT Sum(ComprasXPeriodos.ImporteCoste) AS ImporteCoste FROM ComprasXPeriodos\r\n                                        WHERE (((ComprasXPeriodos.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# AND (ComprasXPeriodos.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#));";
			}
			else
			{
				Ado1.SelecionSQL = "SELECT Sum(ComprasXPeriodos.ImporteCoste) AS ImporteCoste, ComprasXPeriodos.PromedioDePCosto, Sum(ComprasXPeriodos.SumaDeCantidad) AS SumaDeCantidad FROM ComprasXPeriodos\r\n                                        WHERE (((ComprasXPeriodos.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# AND (ComprasXPeriodos.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#)) AND ((ComprasXPeriodos.Codigo=" + ((BaseEdit)txtProducto).EditValue.ToString() + ")) GROUP BY ComprasXPeriodos.PromedioDePCosto;";
			}
		}
		else if (Convert.ToInt32(((BaseEdit)txtProducto).EditValue) == 0)
		{
			Ado1.SelecionSQL = "SELECT Sum(ComprasXPeriodos.ImporteCoste) AS ImporteCoste FROM ComprasXPeriodos\r\n                                        WHERE (((ComprasXPeriodos.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# AND (ComprasXPeriodos.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#)) AND ((ComprasXPeriodos.Departamento)=" + ((BaseEdit)txtDpto).EditValue.ToString() + ");";
		}
		else
		{
			Ado1.SelecionSQL = "SELECT Sum(ComprasXPeriodos.ImporteCoste) AS ImporteCoste, ComprasXPeriodos.PromedioDePCosto, Sum(ComprasXPeriodos.SumaDeCantidad) AS SumaDeCantidad FROM ComprasXPeriodos\r\n                                        WHERE (((ComprasXPeriodos.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# AND (ComprasXPeriodos.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#)) AND ((ComprasXPeriodos.Codigo=" + ((BaseEdit)txtProducto).EditValue.ToString() + ")) AND ((ComprasXPeriodos.Departamento)=" + ((BaseEdit)txtDpto).EditValue.ToString() + ") GROUP BY ComprasXPeriodos.PromedioDePCosto";
		}
		Ado1.Inicializar();
		try
		{
			txtImporteCoste.Text = "Importe Coste: " + Convert.ToDecimal(Ado1.Registro("ImporteCoste")).ToString("c");
			if (Convert.ToInt32(((BaseEdit)txtProducto).EditValue) == 0)
			{
				txtPCosto.Text = "P. Costo Promedio: - ";
				txtCantidad.Text = "Cantidad: - ";
			}
			else
			{
				txtPCosto.Text = "P. Costo Promedio: " + Convert.ToDecimal(Ado1.Registro("PromedioDePCosto")).ToString("c");
				txtCantidad.Text = "Cantidad: " + Convert.ToDecimal(Ado1.Registro("SumaDeCantidad")).ToString("n4");
			}
		}
		catch
		{
			txtPCosto.Text = "P. Costo Promedio: - ";
			txtCantidad.Text = "Cantidad: - ";
			txtImporteCoste.Text = "Importe Coste: $0";
		}
	}

	private int UltimoDia()
	{
		switch (DateTime.Today.Month)
		{
		case 1:
		case 3:
		case 5:
		case 7:
		case 8:
		case 10:
		case 12:
			return 31;
		case 4:
		case 6:
		case 9:
		case 11:
			return 30;
		default:
			if (DateTime.IsLeapYear(DateTime.Today.Year))
			{
				return 29;
			}
			return 28;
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
		//IL_0028: Unknown result type (might be due to invalid IL or missing references)
		//IL_0032: Expected Obj, but got Unknown
		//IL_003e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0048: Expected Obj, but got Unknown
		//IL_0080: Unknown result type (might be due to invalid IL or missing references)
		//IL_008a: Expected Obj, but got Unknown
		//IL_008b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0095: Expected Obj, but got Unknown
		//IL_0311: Unknown result type (might be due to invalid IL or missing references)
		//IL_0317: Expected Obj, but got Unknown
		//IL_033c: Unknown result type (might be due to invalid IL or missing references)
		//IL_0342: Expected Obj, but got Unknown
		//IL_044b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0451: Expected Obj, but got Unknown
		//IL_0476: Unknown result type (might be due to invalid IL or missing references)
		//IL_047c: Expected Obj, but got Unknown
		//IL_077b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0781: Expected Obj, but got Unknown
		//IL_07ab: Unknown result type (might be due to invalid IL or missing references)
		//IL_07b1: Expected Obj, but got Unknown
		//IL_087f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0885: Expected Obj, but got Unknown
		//IL_08af: Unknown result type (might be due to invalid IL or missing references)
		//IL_08b5: Expected Obj, but got Unknown
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.ComprasXPeriodos));
		this.groupBox1 = new System.Windows.Forms.GroupBox();
		this.bSoloHoy = new System.Windows.Forms.Button();
		this.txtFecha2 = new DateEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.txtFecha1 = new DateEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.txtImporteCoste = new System.Windows.Forms.Label();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.label5 = new System.Windows.Forms.Label();
		this.txtProducto = new LookUpEdit();
		this.txtDpto = new LookUpEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.txtPCosto = new System.Windows.Forms.Label();
		this.txtCantidad = new System.Windows.Forms.Label();
		this.groupBox1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties).BeginInit();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		base.SuspendLayout();
		this.groupBox1.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.groupBox1.Controls.Add(this.bSoloHoy);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha2);
		this.groupBox1.Controls.Add(this.label2);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha1);
		this.groupBox1.Controls.Add(this.label1);
		this.groupBox1.Location = new System.Drawing.Point(12, 12);
		this.groupBox1.Name = "groupBox1";
		this.groupBox1.Size = new System.Drawing.Size(490, 74);
		this.groupBox1.TabIndex = 0;
		this.groupBox1.TabStop = false;
		this.groupBox1.Text = "Rango de Fechas";
		this.bSoloHoy.Location = new System.Drawing.Point(234, 39);
		this.bSoloHoy.Name = "bSoloHoy";
		this.bSoloHoy.Size = new System.Drawing.Size(62, 23);
		this.bSoloHoy.TabIndex = 11;
		this.bSoloHoy.Text = "Solo hoy";
		this.bSoloHoy.UseVisualStyleBackColor = true;
		this.bSoloHoy.Click += new System.EventHandler(this.bSoloHoy_Click);
		((BaseEdit)this.txtFecha2).EditValue = null;
		((System.Windows.Forms.Control)(object)this.txtFecha2).Location = new System.Drawing.Point(125, 41);
		((System.Windows.Forms.Control)(object)this.txtFecha2).Name = "txtFecha2";
		((RepositoryItemTextEdit)this.txtFecha2.Properties).AllowNullInput = (DefaultBoolean)1;
		((RepositoryItemButtonEdit)this.txtFecha2.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemButtonEdit)this.txtFecha2.Properties.VistaTimeProperties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((System.Windows.Forms.Control)(object)this.txtFecha2).Size = new System.Drawing.Size(103, 20);
		((System.Windows.Forms.Control)(object)this.txtFecha2).TabIndex = 9;
		((BaseEdit)this.txtFecha2).EditValueChanged += new System.EventHandler(this.txtFecha2_EditValueChanged);
		this.label2.AutoSize = true;
		this.label2.Location = new System.Drawing.Point(122, 25);
		this.label2.Name = "label2";
		this.label2.Size = new System.Drawing.Size(29, 13);
		this.label2.TabIndex = 10;
		this.label2.Text = "Final";
		((BaseEdit)this.txtFecha1).EditValue = null;
		((System.Windows.Forms.Control)(object)this.txtFecha1).Location = new System.Drawing.Point(16, 41);
		((System.Windows.Forms.Control)(object)this.txtFecha1).Name = "txtFecha1";
		((RepositoryItemTextEdit)this.txtFecha1.Properties).AllowNullInput = (DefaultBoolean)1;
		((RepositoryItemButtonEdit)this.txtFecha1.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		((RepositoryItemButtonEdit)this.txtFecha1.Properties.VistaTimeProperties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton()
		});
		((System.Windows.Forms.Control)(object)this.txtFecha1).Size = new System.Drawing.Size(103, 20);
		((System.Windows.Forms.Control)(object)this.txtFecha1).TabIndex = 7;
		((BaseEdit)this.txtFecha1).EditValueChanged += new System.EventHandler(this.txtFecha1_EditValueChanged);
		this.label1.AutoSize = true;
		this.label1.Location = new System.Drawing.Point(13, 25);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(34, 13);
		this.label1.TabIndex = 8;
		this.label1.Text = "Inicial";
		this.txtImporteCoste.AutoSize = true;
		this.txtImporteCoste.Font = new System.Drawing.Font("Microsoft Sans Serif", 24f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtImporteCoste.Location = new System.Drawing.Point(5, 188);
		this.txtImporteCoste.Name = "txtImporteCoste";
		this.txtImporteCoste.Size = new System.Drawing.Size(240, 37);
		this.txtImporteCoste.TabIndex = 1;
		this.txtImporteCoste.Text = "Importe Coste:";
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 320);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(514, 50);
		this.panel1.TabIndex = 4;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.DialogResult = System.Windows.Forms.DialogResult.OK;
		this.bAceptar.Location = new System.Drawing.Point(427, 13);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(75, 25);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Cerrar";
		this.bAceptar.UseVisualStyleBackColor = true;
		this.label5.AutoSize = true;
		this.label5.Location = new System.Drawing.Point(9, 128);
		this.label5.Name = "label5";
		this.label5.Size = new System.Drawing.Size(50, 13);
		this.label5.TabIndex = 14;
		this.label5.Text = "Producto";
		((System.Windows.Forms.Control)(object)this.txtProducto).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.txtProducto).Location = new System.Drawing.Point(12, 144);
		((System.Windows.Forms.Control)(object)this.txtProducto).Name = "txtProducto";
		((RepositoryItemButtonEdit)this.txtProducto.Properties).Buttons.AddRange(new EditorButton[1]
		{
			new EditorButton((ButtonPredefines)(-5))
		});
		this.txtProducto.Properties.Columns.AddRange(new LookUpColumnInfo[1]
		{
			new LookUpColumnInfo("Producto", "Producto")
		});
		((RepositoryItem)this.txtProducto.Properties).NullText = "";
		((RepositoryItemLookUpEditBase)this.txtProducto.Properties).ShowFooter = false;
		this.txtProducto.Properties.ShowHeader = false;
		((System.Windows.Forms.Control)(object)this.txtProducto).Size = new System.Drawing.Size(490, 20);
		((System.Windows.Forms.Control)(object)this.txtProducto).TabIndex = 13;
		((BaseEdit)this.txtProducto).EditValueChanged += new System.EventHandler(this.txtProducto_EditValueChanged);
		((System.Windows.Forms.Control)(object)this.txtDpto).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.txtDpto).Location = new System.Drawing.Point(12, 105);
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
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(490, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 12;
		((BaseEdit)this.txtDpto).EditValueChanged += new System.EventHandler(this.txtDpto_EditValueChanged);
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(9, 89);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(74, 13);
		this.label3.TabIndex = 15;
		this.label3.Text = "Departamento";
		this.txtPCosto.AutoSize = true;
		this.txtPCosto.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtPCosto.Location = new System.Drawing.Point(76, 253);
		this.txtPCosto.Name = "txtPCosto";
		this.txtPCosto.Size = new System.Drawing.Size(173, 20);
		this.txtPCosto.TabIndex = 19;
		this.txtPCosto.Text = "P. Costo Promedio: -";
		this.txtCantidad.AutoSize = true;
		this.txtCantidad.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtCantidad.Location = new System.Drawing.Point(152, 284);
		this.txtCantidad.Name = "txtCantidad";
		this.txtCantidad.Size = new System.Drawing.Size(97, 20);
		this.txtCantidad.TabIndex = 20;
		this.txtCantidad.Text = "Cantidad: -";
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(514, 370);
		base.Controls.Add(this.txtCantidad);
		base.Controls.Add(this.txtPCosto);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		base.Controls.Add(this.label3);
		base.Controls.Add(this.label5);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtProducto);
		base.Controls.Add(this.panel1);
		base.Controls.Add(this.txtImporteCoste);
		base.Controls.Add(this.groupBox1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "ComprasXPeriodos";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Compras X Períodos";
		base.Load += new System.EventHandler(this.VentasXPeriodos_Load);
		this.groupBox1.ResumeLayout(false);
		this.groupBox1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties).EndInit();
		this.panel1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		base.ResumeLayout(false);
		base.PerformLayout();
	}
}
