using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Printing;
using System.Windows.Forms;
using DevExpress.Data;
using DevExpress.Utils;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using DevExpress.XtraPrinting;
using DevExpress.XtraPrintingLinks;

namespace OptimaVentas;

public class Ventas_PDF : Form
{
	private int IdVenta;

	private AdoFacil Ado1 = new AdoFacil();

	private bool Consignacion = false;

	private IContainer components = null;

	private Label label1;

	private GridControl gridControl1;

	private GridView gridView1;

	public Ventas_PDF(int IdVentaP)
	{
		InitializeComponent();
		IdVenta = IdVentaP;
	}

	private void TopTen_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT Ventas.IdVenta, Ventas.Fecha, Departamentos.Departamento, ConsultaCartaTecnica.Codigo, ConsultaCartaTecnica.Nombre, Ventas_Detalle.PVenta, Ventas_Detalle.Cantidad, Ventas_Detalle.PVenta*Ventas_Detalle.Cantidad AS Importe, Ventas_Detalle.Salario, Ventas.TotalEfectivo, Ventas.TotalTransferencia, Ventas.Consignacion, Ventas.Cliente, Ventas.Entregado, Ventas.Cajero\r\n                                FROM (Departamentos INNER JOIN Ventas ON Departamentos.IdDpto = Ventas.Departamento) INNER JOIN (ConsultaCartaTecnica INNER JOIN Ventas_Detalle ON ConsultaCartaTecnica.IdCartaTecnica = Ventas_Detalle.IdCartaTecnica) ON Ventas.IdVenta = Ventas_Detalle.IdVenta\r\n                                WHERE (((Ventas.IdVenta)=" + IdVenta + "));";
		Ado1.Inicializar();
		Consignacion = Convert.ToBoolean(Ado1.Registro("Consignacion"));
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["IdVenta"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["Fecha"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["Departamento"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["TotalEfectivo"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["TotalTransferencia"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["Cajero"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["Consignacion"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["Cliente"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["Entregado"].VisibleIndex = -1;
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["PVenta"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatString = "n4";
		((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Importe"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["Salario"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Salario"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["Importe"].Summary.Add((SummaryItemType)0, "Importe", "{0:c}");
		((ColumnView)gridView1).Columns["Salario"].Summary.Add((SummaryItemType)0, "Salario", "{0:c}");
		gridView1.BestFitColumns();
		bImprimir();
	}

	private void bImprimir()
	{
		//IL_0001: Unknown result type (might be due to invalid IL or missing references)
		//IL_000b: Expected Obj, but got Unknown
		//IL_0006: Unknown result type (might be due to invalid IL or missing references)
		//IL_000c: Expected Obj, but got Unknown
		//IL_003d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0047: Expected Obj, but got Unknown
		//IL_0050: Unknown result type (might be due to invalid IL or missing references)
		//IL_005a: Expected Obj, but got Unknown
		PrintableComponentLink val = new PrintableComponentLink(new PrintingSystem());
		((PrintableComponentLinkBase)val).Component = (IPrintable)(object)gridControl1;
		((LinkBase)val).EnablePageDialog = false;
		((LinkBase)val).Margins = new Margins(50, 50, 50, 50);
		((LinkBase)val).CreateReportHeaderArea += pl_CreateReportHeaderArea;
		((LinkBase)val).CreateReportFooterArea += pl_CreateReportFooterArea;
		((LinkBase)val).CreateDocument();
		((LinkBase)val).ExportToPdf(Application.StartupPath + "\\Exportaciones\\Venta No " + Ado1.Registro("IdVenta") + " " + Convert.ToDateTime(Ado1.Registro("Fecha")).ToShortDateString().Replace("/", "-") + ".pdf");
		Process.Start("explorer", Application.StartupPath + "\\Exportaciones\\");
		Close();
	}

	private void pl_CreateReportHeaderArea(object sender, CreateAreaEventArgs e)
	{
		string text = "Venta";
		if (Consignacion)
		{
			text = "Venta por Consignación";
		}
		TextBrick val = e.Graph.DrawString(text + " - No. " + Ado1.Registro("IdVenta"), Color.Black, new RectangleF(0f, 0f, 620f, 50f), (BorderSide)0);
		val.Font = new Font(FontFamily.GenericSansSerif, 14f, FontStyle.Bold);
		TextBrick val2 = e.Graph.DrawString(Ado1.Registro("Departamento") + ", Fecha: " + Convert.ToDateTime(Ado1.Registro("Fecha")).ToShortDateString(), Color.Black, new RectangleF(0f, 30f, 620f, 30f), (BorderSide)0);
		val2.Font = new Font(FontFamily.GenericSansSerif, 12f, FontStyle.Regular);
	}

	private void pl_CreateReportFooterArea(object sender, CreateAreaEventArgs e)
	{
		string text = "  Total Efectivo: " + Convert.ToDecimal(Ado1.Registro("TotalEfectivo")).ToString("c") + "\n  Total Transferencias: " + Convert.ToDecimal(Ado1.Registro("TotalTransferencia")).ToString("c");
		TextBrick val = e.Graph.DrawString(text, Color.Black, new RectangleF(0f, 10f, 300f, 45f), (BorderSide)15);
		val.Font = new Font(FontFamily.GenericSansSerif, 10f, FontStyle.Regular);
		((VisualBrick)val).BackColor = Color.White;
		val.HorzAlignment = (HorzAlignment)1;
		val.VertAlignment = (VertAlignment)2;
		if (Consignacion)
		{
			string text2 = "  Cliente: " + Ado1.Registro("Cliente") + "\n  Entregado a: " + Ado1.Registro("Entregado");
			TextBrick val2 = e.Graph.DrawString(text2, Color.Black, new RectangleF(0f, 60f, 300f, 45f), (BorderSide)15);
			val2.Font = new Font(FontFamily.GenericSansSerif, 10f, FontStyle.Regular);
			((VisualBrick)val2).BackColor = Color.White;
			val2.HorzAlignment = (HorzAlignment)1;
			val2.VertAlignment = (VertAlignment)2;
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
		//IL_001d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0027: Expected Obj, but got Unknown
		//IL_0028: Unknown result type (might be due to invalid IL or missing references)
		//IL_0032: Expected Obj, but got Unknown
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Ventas_PDF));
		this.label1 = new System.Windows.Forms.Label();
		this.gridControl1 = new GridControl();
		this.gridView1 = new GridView();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		base.SuspendLayout();
		this.label1.Location = new System.Drawing.Point(12, 380);
		this.label1.Name = "label1";
		this.label1.Size = new System.Drawing.Size(710, 21);
		this.label1.TabIndex = 3;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(984, 701);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 4;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowAutoFilterRow = true;
		this.gridView1.OptionsView.ShowFooter = true;
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 701);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Controls.Add(this.label1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Ventas_PDF";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Exportar Venta a PDF";
		base.Load += new System.EventHandler(this.TopTen_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		base.ResumeLayout(false);
	}
}
