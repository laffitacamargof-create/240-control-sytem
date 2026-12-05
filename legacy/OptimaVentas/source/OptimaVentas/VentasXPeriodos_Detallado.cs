using System;
using System.ComponentModel;
using System.Drawing;
using System.Drawing.Printing;
using System.Windows.Forms;
using DevExpress.Data;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraEditors.Controls;
using DevExpress.XtraEditors.Repository;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using DevExpress.XtraPrinting;
using DevExpress.XtraPrintingLinks;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class VentasXPeriodos_Detallado : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private Label label1;

	private GroupBox groupBox1;

	private DateEdit txtFecha2;

	private Label label2;

	private DateEdit txtFecha1;

	private Label label4;

	public LookUpEdit txtDpto;

	private GroupBox groupBox2;

	private Button bSoloHoy;

	private GridControl gridControl1;

	private GridView gridView1;

	private Button bImprimir;

	public VentasXPeriodos_Detallado()
	{
		InitializeComponent();
	}

	private void TopTen_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT 0 AS IdDpto, '( TODOS )' AS Departamento FROM Departamentos UNION SELECT IdDpto, Departamento FROM Departamentos ORDER BY IdDpto";
		Ado1.Inicializar();
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DataSource = Ado1.Tabla;
		((RepositoryItemLookUpEditBase)txtDpto.Properties).DisplayMember = "Departamento";
		((RepositoryItemLookUpEditBase)txtDpto.Properties).ValueMember = "IdDpto";
		((BaseEdit)txtDpto).EditValue = 0;
		txtFecha1.DateTime = new DateTime(DateTime.Today.Year, DateTime.Today.Month, 1);
		txtFecha2.DateTime = new DateTime(DateTime.Today.Year, DateTime.Today.Month, UltimoDia());
		CargarDatos();
		((ColumnView)gridView1).Columns["PCosto"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatString = "n4";
		((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["Importe"].Summary.Add((SummaryItemType)0, "Importe", "{0:c}");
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

	private void CargarDatos()
	{
		if (((BaseEdit)txtFecha1).EditValue != null && ((BaseEdit)txtFecha2).EditValue != null)
		{
			if (Convert.ToInt32(((BaseEdit)txtDpto).EditValue) == 0)
			{
				Ado1.SelecionSQL = "SELECT VentasXPeriodoDetallado.Departamento, VentasXPeriodoDetallado.Familia, VentasXPeriodoDetallado.Codigo, VentasXPeriodoDetallado.Nombre, VentasXPeriodoDetallado.PCosto, VentasXPeriodoDetallado.PVenta, Sum(VentasXPeriodoDetallado.Cantidad) AS Cantidad, Sum(VentasXPeriodoDetallado.Cantidad)*VentasXPeriodoDetallado.PVenta AS Importe\r\n                                    FROM VentasXPeriodoDetallado\r\n                                    WHERE (((VentasXPeriodoDetallado.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# And (VentasXPeriodoDetallado.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#))\r\n                                    GROUP BY VentasXPeriodoDetallado.Departamento, VentasXPeriodoDetallado.Familia, VentasXPeriodoDetallado.Codigo, VentasXPeriodoDetallado.Nombre, VentasXPeriodoDetallado.PCosto, VentasXPeriodoDetallado.PVenta\r\n                                    ORDER BY VentasXPeriodoDetallado.Departamento, VentasXPeriodoDetallado.Familia, VentasXPeriodoDetallado.Codigo;";
			}
			else
			{
				Ado1.SelecionSQL = "SELECT VentasXPeriodoDetallado.Departamento, VentasXPeriodoDetallado.Familia, VentasXPeriodoDetallado.Codigo, VentasXPeriodoDetallado.Nombre, VentasXPeriodoDetallado.PCosto, VentasXPeriodoDetallado.PVenta, Sum(VentasXPeriodoDetallado.Cantidad) AS Cantidad, Sum(VentasXPeriodoDetallado.Cantidad)*VentasXPeriodoDetallado.PVenta AS Importe\r\n                                    FROM VentasXPeriodoDetallado\r\n                                    WHERE (((VentasXPeriodoDetallado.Fecha)>=#" + txtFecha1.DateTime.ToString("MM/dd/yyyy") + "# And (VentasXPeriodoDetallado.Fecha)<=#" + txtFecha2.DateTime.ToString("MM/dd/yyyy") + "#) AND ((VentasXPeriodoDetallado.IdDpto)=" + ((BaseEdit)txtDpto).EditValue.ToString() + "))\r\n                                    GROUP BY VentasXPeriodoDetallado.Departamento, VentasXPeriodoDetallado.Familia, VentasXPeriodoDetallado.Codigo, VentasXPeriodoDetallado.Nombre, VentasXPeriodoDetallado.PCosto, VentasXPeriodoDetallado.PVenta\r\n                                    ORDER BY VentasXPeriodoDetallado.Departamento, VentasXPeriodoDetallado.Familia, VentasXPeriodoDetallado.Codigo;";
			}
			Ado1.Inicializar();
			gridControl1.DataSource = Ado1.Tabla;
			((ColumnView)gridView1).Columns["Departamento"].Group();
			((ColumnView)gridView1).Columns["Familia"].Group();
			gridView1.ExpandAllGroups();
			gridView1.BestFitColumns();
		}
	}

	private void txtFecha1_EditValueChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void txtFecha2_EditValueChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void txtProducto_EditValueChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void bImprimir_Click(object sender, EventArgs e)
	{
		//IL_0001: Unknown result type (might be due to invalid IL or missing references)
		//IL_000b: Expected Obj, but got Unknown
		//IL_0006: Unknown result type (might be due to invalid IL or missing references)
		//IL_000c: Expected Obj, but got Unknown
		//IL_003d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0047: Expected Obj, but got Unknown
		PrintableComponentLink val = new PrintableComponentLink(new PrintingSystem());
		((PrintableComponentLinkBase)val).Component = (IPrintable)(object)gridControl1;
		((LinkBase)val).EnablePageDialog = false;
		((LinkBase)val).Margins = new Margins(50, 50, 50, 50);
		((LinkBase)val).CreateReportHeaderArea += pl_CreateReportHeaderArea;
		((LinkBase)val).CreateDocument();
		val.ShowPreview();
	}

	public void pl_CreateReportHeaderArea(object sender, CreateAreaEventArgs e)
	{
		TextBrick val = e.Graph.DrawString("Ventas X Período Detallado", Color.Black, new RectangleF(0f, 0f, 620f, 50f), (BorderSide)0);
		val.Font = new Font(FontFamily.GenericSansSerif, 14f, FontStyle.Bold);
		TextBrick val2 = e.Graph.DrawString("Desde: " + txtFecha1.DateTime.ToShortDateString() + " hasta: " + txtFecha2.DateTime.ToShortDateString(), Color.Black, new RectangleF(0f, 30f, 620f, 30f), (BorderSide)0);
		val2.Font = new Font(FontFamily.GenericSansSerif, 12f, FontStyle.Regular);
	}

	private void gridView1_CustomColumnDisplayText(object sender, CustomColumnDisplayTextEventArgs e)
	{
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
		//IL_0049: Unknown result type (might be due to invalid IL or missing references)
		//IL_0053: Expected Obj, but got Unknown
		//IL_005f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0069: Expected Obj, but got Unknown
		//IL_0075: Unknown result type (might be due to invalid IL or missing references)
		//IL_007f: Expected Obj, but got Unknown
		//IL_0080: Unknown result type (might be due to invalid IL or missing references)
		//IL_008a: Expected Obj, but got Unknown
		//IL_0337: Unknown result type (might be due to invalid IL or missing references)
		//IL_033d: Expected Obj, but got Unknown
		//IL_0362: Unknown result type (might be due to invalid IL or missing references)
		//IL_0368: Expected Obj, but got Unknown
		//IL_0471: Unknown result type (might be due to invalid IL or missing references)
		//IL_0477: Expected Obj, but got Unknown
		//IL_049c: Unknown result type (might be due to invalid IL or missing references)
		//IL_04a2: Expected Obj, but got Unknown
		//IL_0597: Unknown result type (might be due to invalid IL or missing references)
		//IL_059d: Expected Obj, but got Unknown
		//IL_05c7: Unknown result type (might be due to invalid IL or missing references)
		//IL_05cd: Expected Obj, but got Unknown
		//IL_07c3: Unknown result type (might be due to invalid IL or missing references)
		//IL_07cd: Expected Obj, but got Unknown
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.VentasXPeriodos_Detallado));
		this.label1 = new System.Windows.Forms.Label();
		this.groupBox1 = new System.Windows.Forms.GroupBox();
		this.bSoloHoy = new System.Windows.Forms.Button();
		this.txtFecha2 = new DateEdit();
		this.label2 = new System.Windows.Forms.Label();
		this.txtFecha1 = new DateEdit();
		this.label4 = new System.Windows.Forms.Label();
		this.txtDpto = new LookUpEdit();
		this.groupBox2 = new System.Windows.Forms.GroupBox();
		this.gridControl1 = new GridControl();
		this.gridView1 = new GridView();
		this.bImprimir = new System.Windows.Forms.Button();
		this.groupBox1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties.VistaTimeProperties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).BeginInit();
		this.groupBox2.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		base.SuspendLayout();
		this.label1.Location = new System.Drawing.Point(12, 380);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(710, 21);
		this.label1.TabIndex = 3;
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
		this.bSoloHoy.Location = new System.Drawing.Point(234, 39);
		this.bSoloHoy.Name = "bSoloHoy";
		this.bSoloHoy.Size = new System.Drawing.Size(62, 23);
		this.bSoloHoy.TabIndex = 12;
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
		this.label4.AutoSize = true;
		this.label4.Location = new System.Drawing.Point(13, 25);
		this.label4.Name = "label4";
		this.label4.Size = new System.Drawing.Size(34, 13);
		this.label4.TabIndex = 8;
		this.label4.Text = "Inicial";
		((System.Windows.Forms.Control)(object)this.txtDpto).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.txtDpto).Location = new System.Drawing.Point(6, 19);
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
		((System.Windows.Forms.Control)(object)this.txtDpto).Size = new System.Drawing.Size(451, 20);
		((System.Windows.Forms.Control)(object)this.txtDpto).TabIndex = 4;
		((BaseEdit)this.txtDpto).EditValueChanged += new System.EventHandler(this.txtProducto_EditValueChanged);
		this.groupBox2.Controls.Add((System.Windows.Forms.Control)(object)this.txtDpto);
		this.groupBox2.Location = new System.Drawing.Point(326, 12);
		this.groupBox2.Name = "groupBox2";
		this.groupBox2.Size = new System.Drawing.Size(463, 48);
		this.groupBox2.TabIndex = 3;
		this.groupBox2.TabStop = false;
		this.groupBox2.Text = "Departamentos";
		((System.Windows.Forms.Control)(object)this.gridControl1).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom | System.Windows.Forms.AnchorStyles.Left | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 92);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(984, 609);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 4;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowAutoFilterRow = true;
		this.gridView1.OptionsView.ShowFooter = true;
		((ColumnView)this.gridView1).CustomColumnDisplayText += new CustomColumnDisplayTextEventHandler(this.gridView1_CustomColumnDisplayText);
		this.bImprimir.Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		this.bImprimir.Font = new System.Drawing.Font("Microsoft Sans Serif", 8.25f, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, 0);
		this.bImprimir.Image = OptimaVentas.Properties.Resources.print;
		this.bImprimir.Location = new System.Drawing.Point(927, 12);
		this.bImprimir.Name = "bImprimir";
		this.bImprimir.Size = new System.Drawing.Size(45, 36);
		this.bImprimir.TabIndex = 18;
		this.bImprimir.TabStop = false;
		this.bImprimir.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
		this.bImprimir.UseVisualStyleBackColor = true;
		this.bImprimir.Click += new System.EventHandler(this.bImprimir_Click);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 701);
		base.Controls.Add(this.bImprimir);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Controls.Add(this.groupBox1);
		base.Controls.Add(this.groupBox2);
		base.Controls.Add(this.label1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "VentasXPeriodos_Detallado";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Ventas X Períodos Detallado";
		base.Load += new System.EventHandler(this.TopTen_Load);
		this.groupBox1.ResumeLayout(false);
		this.groupBox1.PerformLayout();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha2.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties.VistaTimeProperties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtFecha1.Properties).EndInit();
		((System.ComponentModel.ISupportInitialize)this.txtDpto.Properties).EndInit();
		this.groupBox2.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		base.ResumeLayout(false);
	}
}
