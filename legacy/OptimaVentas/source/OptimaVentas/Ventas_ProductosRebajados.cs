using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Printing;
using System.Threading;
using System.Windows.Forms;
using DevExpress.Utils;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using DevExpress.XtraPrinting;
using DevExpress.XtraPrintingLinks;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class Ventas_ProductosRebajados : Form
{
	private int IdVenta;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem exportarPDFToolStripMenuItem;

	private ToolStripMenuItem imprimirToolStripMenuItem;

	public Ventas_ProductosRebajados(int IdVentaP)
	{
		InitializeComponent();
		IdVenta = IdVentaP;
	}

	private void VentasXPeriodos_Load(object sender, EventArgs e)
	{
		Text = "Chequear Existencia - Venta " + IdVenta;
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT CartasTecnicas_Detalle.Codigo, ConsultaExistencias.Nombre, ConsultaExistencias.UM, ConsultaExistencias.Saldo, Sum([Ventas_Detalle].[Cantidad]*[CartasTecnicas_Detalle].[Cantidad]) AS Cantidad\r\n                                FROM ConsultaExistencias INNER JOIN (CartasTecnicas_Detalle INNER JOIN Ventas_Detalle ON CartasTecnicas_Detalle.IdCartaTecnica = Ventas_Detalle.IdCartaTecnica) ON (ConsultaExistencias.Departamento = CartasTecnicas_Detalle.Departamento) AND (ConsultaExistencias.Codigo = CartasTecnicas_Detalle.Codigo)\r\n                                WHERE (((Ventas_Detalle.IdVenta)=" + IdVenta + "))\r\n                                GROUP BY CartasTecnicas_Detalle.Codigo, ConsultaExistencias.Nombre, ConsultaExistencias.UM, ConsultaExistencias.Saldo;";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["Saldo"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Saldo"].DisplayFormat.FormatString = "n4";
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatString = "n4";
		gridView1.ExpandAllGroups();
		gridView1.BestFitColumns();
	}

	private void exportarPDFToolStripMenuItem_Click(object sender, EventArgs e)
	{
		//IL_001a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0024: Expected Obj, but got Unknown
		//IL_001f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0025: Expected Obj, but got Unknown
		//IL_0056: Unknown result type (might be due to invalid IL or missing references)
		//IL_0060: Expected Obj, but got Unknown
		if (Ado1.CantRegistro > 0)
		{
			PrintableComponentLink val = new PrintableComponentLink(new PrintingSystem());
			((PrintableComponentLinkBase)val).Component = (IPrintable)(object)gridControl1;
			((LinkBase)val).EnablePageDialog = false;
			((LinkBase)val).Margins = new Margins(50, 50, 50, 50);
			((LinkBase)val).CreateReportHeaderArea += pl_CreateReportHeaderArea;
			((LinkBase)val).CreateDocument();
			((LinkBase)val).ExportToPdf(Application.StartupPath + "\\Exportaciones\\Chequear Existencia - Venta " + IdVenta + ".pdf");
			Process.Start("explorer", Application.StartupPath + "\\Exportaciones\\");
		}
	}

	public void pl_CreateReportHeaderArea(object sender, CreateAreaEventArgs e)
	{
		TextBrick val = e.Graph.DrawString("Chequear Existencia - Venta " + IdVenta, Color.Black, new RectangleF(0f, 0f, 620f, 50f), (BorderSide)0);
		val.Font = new Font(FontFamily.GenericSansSerif, 14f, FontStyle.Bold);
	}

	private void imprimirToolStripMenuItem_Click(object sender, EventArgs e)
	{
		//IL_0019: Unknown result type (might be due to invalid IL or missing references)
		//IL_001f: Expected Obj, but got Unknown
		if (Ado1.CantRegistro > 0)
		{
			XlsExportOptions val = new XlsExportOptions((TextExportMode)0, true);
			gridControl1.ExportToXls(Application.StartupPath + "\\" + Text + ".xls", val);
			Thread.Sleep(500);
			Process.Start(Application.StartupPath + "\\" + Text + ".xls");
		}
	}

	private void gridView1_RowCellStyle(object sender, RowCellStyleEventArgs e)
	{
		if (((CustomRowCellEventArgs)e).RowHandle >= 0 && Convert.ToDecimal(((ColumnView)gridView1).GetRowCellValue(((CustomRowCellEventArgs)e).RowHandle, ((ColumnView)gridView1).Columns["Saldo"])) < Convert.ToDecimal(((ColumnView)gridView1).GetRowCellValue(((CustomRowCellEventArgs)e).RowHandle, ((ColumnView)gridView1).Columns["Cantidad"])))
		{
			e.Appearance.BackColor = Color.LightPink;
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
		//IL_004f: Unknown result type (might be due to invalid IL or missing references)
		//IL_0059: Expected Obj, but got Unknown
		//IL_02a4: Unknown result type (might be due to invalid IL or missing references)
		//IL_02ae: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Ventas_ProductosRebajados));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.exportarPDFToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.imprimirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(954, 671);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 16;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		this.contextMenuStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[2] { this.exportarPDFToolStripMenuItem, this.imprimirToolStripMenuItem });
		this.contextMenuStrip1.Name = "contextMenuStrip1";
		this.contextMenuStrip1.Size = new System.Drawing.Size(143, 48);
		this.exportarPDFToolStripMenuItem.Image = OptimaVentas.Properties.Resources.MicrosoftEdgePDF_targetsize_32;
		this.exportarPDFToolStripMenuItem.Name = "exportarPDFToolStripMenuItem";
		this.exportarPDFToolStripMenuItem.Size = new System.Drawing.Size(142, 22);
		this.exportarPDFToolStripMenuItem.Text = "Exportar PDF";
		this.exportarPDFToolStripMenuItem.Click += new System.EventHandler(this.exportarPDFToolStripMenuItem_Click);
		this.imprimirToolStripMenuItem.Image = OptimaVentas.Properties.Resources.excel;
		this.imprimirToolStripMenuItem.Name = "imprimirToolStripMenuItem";
		this.imprimirToolStripMenuItem.Size = new System.Drawing.Size(142, 22);
		this.imprimirToolStripMenuItem.Text = "Imprimir";
		this.imprimirToolStripMenuItem.Click += new System.EventHandler(this.imprimirToolStripMenuItem_Click);
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowAutoFilterRow = true;
		this.gridView1.OptionsView.ShowFooter = true;
		this.gridView1.RowCellStyle += new RowCellStyleEventHandler(this.gridView1_RowCellStyle);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(954, 671);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedSingle;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Ventas_ProductosRebajados";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Chequear Existencia";
		base.Load += new System.EventHandler(this.VentasXPeriodos_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		base.ResumeLayout(false);
	}
}
