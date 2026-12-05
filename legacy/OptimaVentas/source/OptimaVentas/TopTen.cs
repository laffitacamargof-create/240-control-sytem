using System;
using System.Collections;
using System.ComponentModel;
using System.Drawing;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraCharts;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Repository;

namespace OptimaVentas;

public class TopTen : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Label label1;

	private ChartControl chartControl1;

	private GroupBox groupBox1;

	private DateEdit txtFecha2;

	private Label label2;

	private DateEdit txtFecha1;

	private Label label4;

	private GroupBox groupBox3;

	private RadioButton radioButtonImportes;

	private RadioButton radioButtonCantidades;

	public LookUpEdit txtDpto;

	private Label label3;

	private GroupBox groupBox2;

	private Button bSoloHoy;

	public TopTen()
	{
		InitializeComponent();
	}

	private void TopTen_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT 0 AS IdDpto, '( TODOS )' AS Departamento FROM Departamentos UNION SELECT IdDpto, Departamento FROM Departamentos ORDER BY Departamento";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDpto.Properties).ValueMember = "IdDpto";
		((BaseEdit)txtDpto).EditValue = 0;
		txtFecha1.DateTime = new DateTime(DateTime.Today.Year, DateTime.Today.Month, 1);
		txtFecha2.DateTime = new DateTime(DateTime.Today.Year, DateTime.Today.Month, UltimoDia());
		CargarGrafico();
	}

	private void bSoloHoy_Click(object sender, EventArgs e)
	{
		txtFecha1.DateTime = DateTime.Today;
		txtFecha2.DateTime = DateTime.Today;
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

	private void CargarGrafico()
	{
		//IL_049d: Unknown result type (might be due to invalid IL or missing references)
		//IL_04a7: Expected Obj, but got Unknown
		//IL_0262: Unknown result type (might be due to invalid IL or missing references)
		//IL_026c: Expected Obj, but got Unknown
		if (((BaseEdit)txtFecha1).EditValue == null || ((BaseEdit)txtFecha2).EditValue == null)
		{
			return;
		}
		((CollectionBase)(object)chartControl1.Series).Clear();
		if (radioButtonCantidades.Checked)
		{
			((Title)chartControl1.Titles[0]).Text = "Lo más vendido por Cantidades";
			if (Convert.ToInt32(((BaseEdit)txtDpto).EditValue) == 0)
			{
				Ado1.SelecionSQL = "SELECT TOP 10 ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre, Sum(Ventas_Detalle.Cantidad) AS Cantidades, Sum(Ventas_Detalle.PVenta*Ventas_Detalle.Cantidad) AS Importe\r\n                                        FROM Ventas INNER JOIN (ConsultaCartaTecnica INNER JOIN Ventas_Detalle ON ConsultaCartaTecnica.IdCartaTecnica = Ventas_Detalle.IdCartaTecnica) ON Ventas.IdVenta = Ventas_Detalle.IdVenta\r\n                                        WHERE (((Ventas.Inventariada)=True) AND ((Ventas.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# And (Ventas.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#))\r\n                                        GROUP BY ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre ORDER BY Sum(Ventas_Detalle.Cantidad) DESC;";
			}
			else
			{
				Ado1.SelecionSQL = "SELECT TOP 10 ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre, Sum(Ventas_Detalle.Cantidad) AS Cantidades, Sum(Ventas_Detalle.PVenta*Ventas_Detalle.Cantidad) AS Importe\r\n                                        FROM Ventas INNER JOIN (ConsultaCartaTecnica INNER JOIN Ventas_Detalle ON ConsultaCartaTecnica.IdCartaTecnica = Ventas_Detalle.IdCartaTecnica) ON Ventas.IdVenta = Ventas_Detalle.IdVenta\r\n                                        WHERE (((Ventas.Inventariada)=True) AND ((Ventas.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# And (Ventas.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#) AND ((ConsultaCartaTecnica.IdDpto)=" + ((BaseEdit)txtDpto).EditValue.ToString() + "))\r\n                                        GROUP BY ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre ORDER BY Sum(Ventas_Detalle.Cantidad) DESC;";
			}
			Ado1.Inicializar();
			for (int i = 0; i < Ado1.CantRegistro; i++)
			{
				chartControl1.Series.Add(string.Concat(Ado1.Tabla.Rows[i]["Codigo"], " - ", Ado1.Tabla.Rows[i]["Nombre"].ToString()), (ViewType)0);
				chartControl1.Series[i].Points.Add(new SeriesPoint(Ado1.Tabla.Rows[i]["Codigo"], new object[1] { Convert.ToDecimal(Ado1.Tabla.Rows[i]["Cantidades"]).ToString() }));
			}
			return;
		}
		((Title)chartControl1.Titles[0]).Text = "Lo más vendido por Importes";
		if (Convert.ToInt32(((BaseEdit)txtDpto).EditValue) == 0)
		{
			Ado1.SelecionSQL = "SELECT TOP 10 ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre, Sum(Ventas_Detalle.Cantidad) AS Cantidades, Sum(Ventas_Detalle.PVenta*Ventas_Detalle.Cantidad) AS Importe\r\n                                        FROM Ventas INNER JOIN (ConsultaCartaTecnica INNER JOIN Ventas_Detalle ON ConsultaCartaTecnica.IdCartaTecnica = Ventas_Detalle.IdCartaTecnica) ON Ventas.IdVenta = Ventas_Detalle.IdVenta\r\n                                        WHERE (((Ventas.Inventariada)=True) AND ((Ventas.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# And (Ventas.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#))\r\n                                        GROUP BY ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre ORDER BY Sum(Ventas_Detalle.PVenta*Ventas_Detalle.Cantidad) DESC;";
		}
		else
		{
			Ado1.SelecionSQL = "SELECT TOP 10 ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre, Sum(Ventas_Detalle.Cantidad) AS Cantidades, Sum(Ventas_Detalle.PVenta*Ventas_Detalle.Cantidad) AS Importe\r\n                                        FROM Ventas INNER JOIN (ConsultaCartaTecnica INNER JOIN Ventas_Detalle ON ConsultaCartaTecnica.IdCartaTecnica = Ventas_Detalle.IdCartaTecnica) ON Ventas.IdVenta = Ventas_Detalle.IdVenta\r\n                                        WHERE (((Ventas.Inventariada)=True) AND ((Ventas.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# And (Ventas.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#) AND ((ConsultaCartaTecnica.IdDpto)=" + ((BaseEdit)txtDpto).EditValue.ToString() + "))\r\n                                        GROUP BY ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre ORDER BY Sum(Ventas_Detalle.PVenta*Ventas_Detalle.Cantidad) DESC;";
		}
		Ado1.Inicializar();
		for (int i = 0; i < Ado1.CantRegistro; i++)
		{
			chartControl1.Series.Add(string.Concat(Ado1.Tabla.Rows[i]["Codigo"], " - ", Ado1.Tabla.Rows[i]["Nombre"].ToString()), (ViewType)0);
			chartControl1.Series[i].Points.Add(new SeriesPoint(Ado1.Tabla.Rows[i]["Codigo"], new object[1] { Convert.ToDecimal(Ado1.Tabla.Rows[i]["Importe"]).ToString() }));
			((SeriesBase)chartControl1.Series[i]).PointOptions.ValueNumericOptions.Format = (NumericFormat)3;
		}
	}

	private void txtFecha1_EditValueChanged(object sender, EventArgs e)
	{
		CargarGrafico();
	}

	private void txtFecha2_EditValueChanged(object sender, EventArgs e)
	{
		CargarGrafico();
	}

	private void radioButtonCantidades_CheckedChanged(object sender, EventArgs e)
	{
		CargarGrafico();
	}

	private void txtProducto_EditValueChanged(object sender, EventArgs e)
	{
		CargarGrafico();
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
		//IL_0001: Unknown result type (might be due to invalid IL or missing references)
		//IL_0007: Expected Obj, but got Unknown
		//IL_0007: Unknown result type (might be due to invalid IL or missing references)
		//IL_000d: Expected Obj, but got Unknown
		//IL_000d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0013: Expected Obj, but got Unknown
		//IL_0013: Unknown result type (might be due to invalid IL or missing references)
		//IL_0019: Expected Obj, but got Unknown
		//IL_0019: Unknown result type (might be due to invalid IL or missing references)
		//IL_0020: Expected Obj, but got Unknown
		//IL_003d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0047: Expected Obj, but got Unknown
		//IL_0053: Unknown result type (might be due to invalid IL or missing references)
		//IL_005d: Expected Obj, but got Unknown
		//IL_0069: Unknown result type (might be due to invalid IL or missing references)
		//IL_0073: Expected Obj, but got Unknown
		//IL_00a0: Unknown result type (might be due to invalid IL or missing references)
		//IL_00aa: Expected Obj, but got Unknown
		//IL_04b8: Unknown result type (might be due to invalid IL or missing references)
		//IL_04be: Expected Obj, but got Unknown
		//IL_04e6: Unknown result type (might be due to invalid IL or missing references)
		//IL_04ec: Expected Obj, but got Unknown
		//IL_05f8: Unknown result type (might be due to invalid IL or missing references)
		//IL_05fe: Expected Obj, but got Unknown
		//IL_0626: Unknown result type (might be due to invalid IL or missing references)
		//IL_062c: Expected Obj, but got Unknown
		//IL_08e1: Unknown result type (might be due to invalid IL or missing references)
		//IL_08e7: Expected Obj, but got Unknown
		//IL_0914: Unknown result type (might be due to invalid IL or missing references)
		//IL_091a: Expected Obj, but got Unknown
		XYDiagram val = new XYDiagram();
		Series val2 = new Series();
		SideBySideBarSeriesLabel val3 = new SideBySideBarSeriesLabel();
		SideBySideBarSeriesLabel val4 = new SideBySideBarSeriesLabel();
		ChartTitle val5 = new ChartTitle();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.TopTen));
		this.label1 = new System.Windows.Forms.Label();
		this.chartControl1 = new ChartControl();
		this.groupBox1 = new System.Windows.Forms.GroupBox();
		this.txtFecha2 = new DateEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.txtFecha1 = new DateEdit();
		this.label4 = new System.Windows.Forms.Label();
		this.groupBox3 = new System.Windows.Forms.GroupBox();
		this.radioButtonImportes = new System.Windows.Forms.RadioButton();
		this.radioButtonCantidades = new System.Windows.Forms.RadioButton();
		this.txtDpto = new LookUpEdit();
		this.label3 = new System.Windows.Forms.Label();
		this.groupBox2 = new System.Windows.Forms.GroupBox();
		this.bSoloHoy = new System.Windows.Forms.Button();
		((System.ComponentModel.ISupportInitialize)this.chartControl1).BeginInit();
		((System.ComponentModel.ISupportInitialize)val).BeginInit();
		((System.ComponentModel.ISupportInitialize)val2).BeginInit();
		((System.ComponentModel.ISupportInitialize)val3).BeginInit();
		((System.ComponentModel.ISupportInitialize)val4).BeginInit();
		this.groupBox1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties).BeginInit();
		this.groupBox3.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		this.groupBox2.SuspendLayout();
		base.SuspendLayout();
		this.label1.Location = new System.Drawing.Point(12, 380);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(710, 21);
		this.label1.TabIndex = 3;
		((System.Windows.Forms.Control)(object)this.chartControl1).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.chartControl1.AppearanceName = "Chameleon";
		((AxisBase)val.AxisX).Range.ScrollingRange.SideMarginsEnabled = true;
		((AxisBase)val.AxisX).Range.SideMarginsEnabled = true;
		((Title)((Axis2D)val.AxisX).Title).Text = "Códigos";
		((TitleBase)((Axis2D)val.AxisX).Title).Visible = true;
		((Axis2D)val.AxisX).VisibleInPanesSerializable = "-1";
		((AxisBase)val.AxisY).Range.ScrollingRange.SideMarginsEnabled = true;
		((AxisBase)val.AxisY).Range.SideMarginsEnabled = true;
		((Axis2D)val.AxisY).Visible = false;
		((Axis2D)val.AxisY).VisibleInPanesSerializable = "-1";
		this.chartControl1.Diagram = (Diagram)(object)val;
		((System.Windows.Forms.Control)(object)this.chartControl1).Location = new System.Drawing.Point(12, 95);
		((System.Windows.Forms.Control)(object)this.chartControl1).Name = "chartControl1";
		this.chartControl1.PaletteName = "Aspect";
		((BarSeriesLabel)val3).Indent = 5;
		((SeriesLabelBase)val3).LineVisible = true;
		((SeriesBase)val2).Label = (SeriesLabelBase)(object)val3;
		val2.Name = "Series 1";
		this.chartControl1.SeriesSerializable = new Series[1] { val2 };
		((SeriesLabelBase)val4).LineVisible = true;
		this.chartControl1.SeriesTemplate.Label = (SeriesLabelBase)(object)val4;
		((System.Windows.Forms.Control)(object)this.chartControl1).Size = new System.Drawing.Size(960, 594);
		((System.Windows.Forms.Control)(object)this.chartControl1).TabIndex = 20;
		this.chartControl1.Titles.AddRange(new ChartTitle[1] { val5 });
		this.groupBox1.Controls.Add(this.bSoloHoy);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha2);
		this.groupBox1.Controls.Add(this.label2);
		this.groupBox1.Controls.Add((System.Windows.Forms.Control)(object)this.txtFecha1);
		this.groupBox1.Controls.Add(this.label4);
		this.groupBox1.Location = new System.Drawing.Point(12, 12);
		this.groupBox1.Name = "groupBox1";
		this.groupBox1.Size = new System.Drawing.Size(308, 74);
		this.groupBox1.TabIndex = 0;
		this.groupBox1.TabStop = false;
		this.groupBox1.Text = "Rango de Fechas";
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
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(13, 25);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(34, 13);
		this.label4.TabIndex = 8;
		this.label4.Text = "Inicial";
		this.groupBox3.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.groupBox3.Controls.Add(this.radioButtonImportes);
		this.groupBox3.Controls.Add(this.radioButtonCantidades);
		this.groupBox3.Location = new System.Drawing.Point(858, 12);
		this.groupBox3.Name = "groupBox3";
		this.groupBox3.Size = new System.Drawing.Size(114, 74);
		this.groupBox3.TabIndex = 5;
		this.groupBox3.TabStop = false;
		this.groupBox3.Text = "Mostrar por:";
		this.radioButtonImportes.AutoSize = true;
		this.radioButtonImportes.Location = new System.Drawing.Point(23, 45);
		this.radioButtonImportes.Name = "radioButtonImportes";
		this.radioButtonImportes.Size = new System.Drawing.Size(65, 17);
		this.radioButtonImportes.TabIndex = 1;
		this.radioButtonImportes.Text = "Importes";
		this.radioButtonImportes.UseVisualStyleBackColor = true;
		this.radioButtonCantidades.AutoSize = true;
		this.radioButtonCantidades.Checked = true;
		this.radioButtonCantidades.Location = new System.Drawing.Point(23, 22);
		this.radioButtonCantidades.Name = "radioButtonCantidades";
		this.radioButtonCantidades.Size = new System.Drawing.Size(78, 17);
		this.radioButtonCantidades.TabIndex = 0;
		this.radioButtonCantidades.TabStop = true;
		this.radioButtonCantidades.Text = "Cantidades";
		this.radioButtonCantidades.UseVisualStyleBackColor = true;
		this.radioButtonCantidades.CheckedChanged += new System.EventHandler(this.radioButtonCantidades_CheckedChanged);
		((System.Windows.Forms.Control)(object)this.txtDpto).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.txtDpto).Location = new System.Drawing.Point(6, 41);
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
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(514, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 4;
		((BaseEdit)this.txtDpto).EditValueChanged += new System.EventHandler(this.txtProducto_EditValueChanged);
		this.label3.AutoSize = true;
		this.label3.Location = new System.Drawing.Point(6, 25);
		this.label3.Name = "label3";
		this.label3.Size = new System.Drawing.Size(183, 13);
		this.label3.TabIndex = 11;
		this.label3.Text = "Selecione el Departamento a analizar";
		this.groupBox2.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		this.groupBox2.Controls.Add(this.label3);
		this.groupBox2.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		this.groupBox2.Location = new System.Drawing.Point(326, 12);
		this.groupBox2.Name = "groupBox2";
		this.groupBox2.Size = new System.Drawing.Size(526, 74);
		this.groupBox2.TabIndex = 3;
		this.groupBox2.TabStop = false;
		this.groupBox2.Text = "Departamentos";
		this.bSoloHoy.Location = new System.Drawing.Point(234, 39);
		this.bSoloHoy.Name = "bSoloHoy";
		this.bSoloHoy.Size = new System.Drawing.Size(62, 23);
		this.bSoloHoy.TabIndex = 12;
		this.bSoloHoy.Text = "Solo hoy";
		this.bSoloHoy.UseVisualStyleBackColor = true;
		this.bSoloHoy.Click += new System.EventHandler(this.bSoloHoy_Click);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 701);
		base.Controls.Add(this.groupBox3);
		base.Controls.Add(this.groupBox1);
		base.Controls.Add(this.groupBox2);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.chartControl1);
		base.Controls.Add(this.label1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "TopTen";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Top Ventas";
		base.Load += new System.EventHandler(this.TopTen_Load);
		((System.ComponentModel.ISupportInitialize)val).EndInit();
		((System.ComponentModel.ISupportInitialize)val3).EndInit();
		((System.ComponentModel.ISupportInitialize)val2).EndInit();
		((System.ComponentModel.ISupportInitialize)val4).EndInit();
		((System.ComponentModel.ISupportInitialize)this.chartControl1).EndInit();
		this.groupBox1.ResumeLayout(false);
		this.groupBox1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties).EndInit();
		this.groupBox3.ResumeLayout(false);
		this.groupBox3.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		this.groupBox2.ResumeLayout(false);
		this.groupBox2.PerformLayout();
		base.ResumeLayout(false);
	}
}
