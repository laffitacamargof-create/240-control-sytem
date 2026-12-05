using System;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Repository;

namespace OptimaVentas;

public class VentasXPeriodos : Form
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

	private Label txtGanancia;

	private Button bSoloHoy;

	private Label label5;

	private LookUpEdit txtProducto;

	private LookUpEdit txtDpto;

	private Label label3;

	private Label txtImporteVenta;

	private Label label4;

	private Label txtMargenComercial;

	private Label txtImporteGastos;

	private Label txtPorCobrar;

	private Label txtExtracciones;

	public VentasXPeriodos()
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
		Ado1.SelecionSQL = "SELECT 0 AS IdCartaTecnica, '( TODOS )' AS Producto FROM CartasTecnicas\r\n                                UNION\r\n                                SELECT IdCartaTecnica, Nombre AS Producto\r\n                                FROM CartasTecnicas\r\n                                WHERE Activa=True";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtProducto.Properties).DisplayMember = "Producto";
		((RepositoryItemLookUpEditBase)txtProducto.Properties).ValueMember = "IdCartaTecnica";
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
		decimal num = 0m;
		Ado1.SelecionSQL = "SELECT Sum(Monto) AS GastoTotal FROM OtrosGastos\r\n                                 WHERE (((Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# AND (Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#));";
		Ado1.Inicializar();
		if (Ado1.Registro("GastoTotal") != "")
		{
			num = Convert.ToDecimal(Ado1.Registro("GastoTotal"));
		}
		txtImporteGastos.Text = "Otros Gastos: " + num.ToString("c");
		decimal num2 = 0m;
		if (Convert.ToInt32(((BaseEdit)txtDpto).EditValue) == 0)
		{
			Ado1.SelecionSQL = "SELECT Sum(Ventas_Extracciones.Cantidad) AS SumaDeCantidad\r\n                                    FROM Ventas INNER JOIN Ventas_Extracciones ON Ventas.IdVenta = Ventas_Extracciones.IdVenta\r\n                                    WHERE (((Ventas_Extracciones.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# And (Ventas_Extracciones.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#) AND ((Ventas.Inventariada)=True));";
			Ado1.Inicializar();
			if (Ado1.Registro("SumaDeCantidad") != "")
			{
				num2 = Convert.ToDecimal(Ado1.Registro("SumaDeCantidad"));
			}
			txtExtracciones.Text = "Extracciones: " + num2.ToString("c");
			if (Convert.ToInt32(((BaseEdit)txtProducto).EditValue) == 0)
			{
				Ado1.SelecionSQL = "SELECT Sum(ImporteCoste) AS ImporteCoste, Sum(ImporteVenta) AS ImporteVenta FROM VentasXPeriodos\r\n                                        WHERE (((Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# AND (Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#));";
			}
			else
			{
				Ado1.SelecionSQL = "SELECT Sum(ImporteCoste) AS ImporteCoste, Sum(ImporteVenta) AS ImporteVenta FROM VentasXPeriodos\r\n                                        WHERE (((Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# AND (Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#)) AND (IdCartaTecnica=" + ((BaseEdit)txtProducto).EditValue.ToString() + ");";
			}
		}
		else
		{
			Ado1.SelecionSQL = "SELECT Sum(Ventas_Extracciones.Cantidad) AS SumaDeCantidad\r\n                                    FROM Ventas INNER JOIN Ventas_Extracciones ON Ventas.IdVenta = Ventas_Extracciones.IdVenta\r\n                                    WHERE (((Ventas_Extracciones.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# And (Ventas_Extracciones.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#) AND ((Ventas.Inventariada)=True) AND ((Ventas.Departamento)=" + ((BaseEdit)txtDpto).EditValue.ToString() + "));";
			Ado1.Inicializar();
			if (Ado1.Registro("SumaDeCantidad") != "")
			{
				num2 = Convert.ToDecimal(Ado1.Registro("SumaDeCantidad"));
			}
			txtExtracciones.Text = "Extracciones: " + num2.ToString("c");
			if (Convert.ToInt32(((BaseEdit)txtProducto).EditValue) == 0)
			{
				Ado1.SelecionSQL = "SELECT Sum(ImporteCoste) AS ImporteCoste, Sum(ImporteVenta) AS ImporteVenta FROM VentasXPeriodos\r\n                                        WHERE (((Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# AND (Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#)) AND ((VentasXPeriodos.Departamento)=" + ((BaseEdit)txtDpto).EditValue.ToString() + ");";
			}
			else
			{
				Ado1.SelecionSQL = "SELECT Sum(ImporteCoste) AS ImporteCoste, Sum(ImporteVenta) AS ImporteVenta FROM VentasXPeriodos\r\n                                        WHERE (((Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# AND (Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#)) AND ((IdCartaTecnica=" + ((BaseEdit)txtProducto).EditValue.ToString() + ")) AND ((VentasXPeriodos.Departamento)=" + ((BaseEdit)txtDpto).EditValue.ToString() + ");";
			}
		}
		Ado1.Inicializar();
		if (Convert.ToInt32(((BaseEdit)txtProducto).EditValue) != 0)
		{
			num2 = 0m;
			num = 0m;
			txtImporteGastos.Text = "Otros Gastos: $0";
			txtExtracciones.Text = "Extracciones: $0";
		}
		try
		{
			txtImporteCoste.Text = "Importe Coste: " + Convert.ToDecimal(Ado1.Registro("ImporteCoste")).ToString("c");
			txtImporteVenta.Text = "Importe Venta: " + Convert.ToDecimal(Ado1.Registro("ImporteVenta")).ToString("c");
			txtGanancia.Text = (Convert.ToDecimal(Ado1.Registro("ImporteVenta")) - Convert.ToDecimal(Ado1.Registro("ImporteCoste")) - num - num2).ToString("c");
			txtMargenComercial.Text = "Margen Comercial: " + (Convert.ToDecimal(Ado1.Registro("ImporteCoste")) / Convert.ToDecimal(Ado1.Registro("ImporteVenta"))).ToString("n2");
		}
		catch
		{
			txtImporteCoste.Text = "Importe Coste: $0";
			txtImporteVenta.Text = "Importe Venta: $0";
			txtExtracciones.Text = "Extracciones: $0";
			txtGanancia.Text = (-num).ToString("c");
			txtMargenComercial.Text = "Margen Comercial: 0.00";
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
		//IL_008b: Unknown result type (might be due to invalid IL or missing references)
		//IL_0095: Expected Obj, but got Unknown
		//IL_0096: Unknown result type (might be due to invalid IL or missing references)
		//IL_00a0: Expected Obj, but got Unknown
		//IL_033a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0340: Expected Obj, but got Unknown
		//IL_0365: Unknown result type (might be due to invalid IL or missing references)
		//IL_036b: Expected Obj, but got Unknown
		//IL_0474: Unknown result type (might be due to invalid IL or missing references)
		//IL_047a: Expected Obj, but got Unknown
		//IL_049f: Unknown result type (might be due to invalid IL or missing references)
		//IL_04a5: Expected Obj, but got Unknown
		//IL_082e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0834: Expected Obj, but got Unknown
		//IL_085e: Unknown result type (might be due to invalid IL or missing references)
		//IL_0864: Expected Obj, but got Unknown
		//IL_0924: Unknown result type (might be due to invalid IL or missing references)
		//IL_092a: Expected Obj, but got Unknown
		//IL_0954: Unknown result type (might be due to invalid IL or missing references)
		//IL_095a: Expected Obj, but got Unknown
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.VentasXPeriodos));
		this.groupBox1 = new System.Windows.Forms.GroupBox();
		this.bSoloHoy = new System.Windows.Forms.Button();
		this.txtFecha2 = new DateEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.txtFecha1 = new DateEdit();
		this.label1 = new System.Windows.Forms.Label();
		this.txtImporteCoste = new System.Windows.Forms.Label();
		this.panel1 = new System.Windows.Forms.Panel();
		this.bAceptar = new System.Windows.Forms.Button();
		this.txtGanancia = new System.Windows.Forms.Label();
		this.label5 = new System.Windows.Forms.Label();
		this.txtProducto = new LookUpEdit();
		this.txtDpto = new LookUpEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.txtImporteVenta = new System.Windows.Forms.Label();
		this.label4 = new System.Windows.Forms.Label();
		this.txtMargenComercial = new System.Windows.Forms.Label();
		this.txtImporteGastos = new System.Windows.Forms.Label();
		this.txtPorCobrar = new System.Windows.Forms.Label();
		this.txtExtracciones = new System.Windows.Forms.Label();
		this.groupBox1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties).BeginInit();
		this.panel1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtProducto.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		base.SuspendLayout();
		this.groupBox1.Controls.Add(this.bSoloHoy);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha2);
		this.groupBox1.Controls.Add(this.label2);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha1);
		this.groupBox1.Controls.Add(this.label1);
		this.groupBox1.Location = new System.Drawing.Point(12, 12);
		this.groupBox1.Name = "groupBox1";
		this.groupBox1.Size = new System.Drawing.Size(494, 74);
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
		this.txtImporteCoste.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtImporteCoste.Location = new System.Drawing.Point(54, 187);
		this.txtImporteCoste.Name = "txtImporteCoste";
		this.txtImporteCoste.Size = new System.Drawing.Size(128, 20);
		this.txtImporteCoste.TabIndex = 1;
		this.txtImporteCoste.Text = "Importe Coste:";
		this.panel1.BackColor = System.Drawing.Color.LightGray;
		this.panel1.Controls.Add(this.bAceptar);
		this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
		this.panel1.Location = new System.Drawing.Point(0, 487);
		this.panel1.Name = "panel1";
		this.panel1.Size = new System.Drawing.Size(518, 50);
		this.panel1.TabIndex = 4;
		this.bAceptar.Anchor = System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Right;
		this.bAceptar.DialogResult = System.Windows.Forms.DialogResult.OK;
		this.bAceptar.Location = new System.Drawing.Point(431, 13);
		this.bAceptar.Name = "bAceptar";
		this.bAceptar.Size = new System.Drawing.Size(75, 25);
		this.bAceptar.TabIndex = 0;
		this.bAceptar.TabStop = false;
		this.bAceptar.Text = "Cerrar";
		this.bAceptar.UseVisualStyleBackColor = true;
		this.txtGanancia.AutoSize = true;
		this.txtGanancia.BorderStyle = System.Windows.Forms.BorderStyle.FixedSingle;
		this.txtGanancia.Font = new System.Drawing.Font("Microsoft Sans Serif", 24f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtGanancia.Location = new System.Drawing.Point(188, 336);
		this.txtGanancia.Name = "txtGanancia";
		this.txtGanancia.Size = new System.Drawing.Size(115, 39);
		this.txtGanancia.TabIndex = 6;
		this.txtGanancia.Text = "$ 0.00";
		this.label5.AutoSize = true;
		this.label5.Location = new System.Drawing.Point(9, 128);
		this.label5.Name = "label5";
		this.label5.Size = new System.Drawing.Size(40, 13);
		this.label5.TabIndex = 14;
		this.label5.Text = "Código";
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
		((System.Windows.Forms.Control)(object)this.txtProducto).Size = new System.Drawing.Size(494, 20);
		((System.Windows.Forms.Control)(object)this.txtProducto).TabIndex = 13;
		((BaseEdit)this.txtProducto).EditValueChanged += new System.EventHandler(this.txtProducto_EditValueChanged);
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
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(494, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 12;
		((BaseEdit)this.txtDpto).EditValueChanged += new System.EventHandler(this.txtDpto_EditValueChanged);
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(9, 89);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(74, 13);
		this.label3.TabIndex = 15;
		this.label3.Text = "Departamento";
		this.txtImporteVenta.AutoSize = true;
		this.txtImporteVenta.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtImporteVenta.Location = new System.Drawing.Point(53, 218);
		this.txtImporteVenta.Name = "txtImporteVenta";
		this.txtImporteVenta.Size = new System.Drawing.Size(129, 20);
		this.txtImporteVenta.TabIndex = 16;
		this.txtImporteVenta.Text = "Importe Venta:";
		this.label4.AutoSize = true;
		this.label4.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.label4.Location = new System.Drawing.Point(82, 345);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(100, 20);
		this.label4.TabIndex = 17;
		this.label4.Text = "Ganancias:";
		this.txtMargenComercial.AutoSize = true;
		this.txtMargenComercial.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtMargenComercial.Location = new System.Drawing.Point(28, 445);
		this.txtMargenComercial.Name = "txtMargenComercial";
		this.txtMargenComercial.Size = new System.Drawing.Size(154, 20);
		this.txtMargenComercial.TabIndex = 18;
		this.txtMargenComercial.Text = "Marger Comercial:";
		this.txtImporteGastos.AutoSize = true;
		this.txtImporteGastos.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtImporteGastos.Location = new System.Drawing.Point(61, 250);
		this.txtImporteGastos.Name = "txtImporteGastos";
		this.txtImporteGastos.Size = new System.Drawing.Size(121, 20);
		this.txtImporteGastos.TabIndex = 19;
		this.txtImporteGastos.Text = "Otros Gastos:";
		this.txtPorCobrar.AutoSize = true;
		this.txtPorCobrar.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtPorCobrar.Location = new System.Drawing.Point(82, 414);
		this.txtPorCobrar.Name = "txtPorCobrar";
		this.txtPorCobrar.Size = new System.Drawing.Size(100, 20);
		this.txtPorCobrar.TabIndex = 23;
		this.txtPorCobrar.Text = "Por Cobrar:";
		this.txtPorCobrar.Visible = false;
		this.txtExtracciones.AutoSize = true;
		this.txtExtracciones.Font = new System.Drawing.Font("Microsoft Sans Serif", 12f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.txtExtracciones.Location = new System.Drawing.Point(65, 281);
		this.txtExtracciones.Name = "txtExtracciones";
		this.txtExtracciones.Size = new System.Drawing.Size(117, 20);
		this.txtExtracciones.TabIndex = 24;
		this.txtExtracciones.Text = "Extracciones:";
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(518, 537);
		base.Controls.Add(this.txtExtracciones);
		base.Controls.Add(this.txtPorCobrar);
		base.Controls.Add(this.txtImporteGastos);
		base.Controls.Add(this.txtMargenComercial);
		base.Controls.Add(this.label4);
		base.Controls.Add(this.txtImporteVenta);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		base.Controls.Add(this.label3);
		base.Controls.Add(this.label5);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.txtProducto);
		base.Controls.Add(this.txtGanancia);
		base.Controls.Add(this.panel1);
		base.Controls.Add(this.txtImporteCoste);
		base.Controls.Add(this.groupBox1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "VentasXPeriodos";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Ventas X Períodos";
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
