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

public class Recepciones_Detalle : Form
{
	private int Id;

	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem imprimirToolStripMenuItem;

	private ToolStripMenuItem exportarPDFToolStripMenuItem;

	public Recepciones_Detalle(int IdP)
	{
		InitializeComponent();
		Id = IdP;
	}

	private void Existencias_Load(object sender, EventArgs e)
	{
		Text = "detalle - Recepción No. " + Id;
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		Ado1.SelecionSQL = "SELECT Productos.Codigo, Productos.Nombre, UM.UM, Recepciones_Detalle.Cantidad\r\n                                FROM UM INNER JOIN (Productos INNER JOIN Recepciones_Detalle ON Productos.Codigo = Recepciones_Detalle.Codigo) ON UM.IdUM = Productos.UM\r\n                                WHERE (((Recepciones_Detalle.IdRecepcion)=" + Id + "));";
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Cantidad"].DisplayFormat.FormatString = "n4";
		gridView1.BestFitColumns();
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
			((LinkBase)val).ExportToPdf(Application.StartupPath + "\\Exportaciones\\Existencia " + DateTime.Today.ToShortDateString().Replace("/", "-") + ".pdf");
			Process.Start("explorer", Application.StartupPath + "\\Exportaciones\\");
		}
	}

	public void pl_CreateReportHeaderArea(object sender, CreateAreaEventArgs e)
	{
		TextBrick val = e.Graph.DrawString("Existencia", Color.Black, new RectangleF(0f, 0f, 620f, 50f), (BorderSide)0);
		val.Font = new Font(FontFamily.GenericSansSerif, 14f, FontStyle.Bold);
		TextBrick val2 = e.Graph.DrawString("Fecha: " + DateTime.Today.ToShortDateString(), Color.Black, new RectangleF(0f, 30f, 620f, 30f), (BorderSide)0);
		val2.Font = new Font(FontFamily.GenericSansSerif, 12f, FontStyle.Regular);
	}

	private void gridView1_RowCellStyle(object sender, RowCellStyleEventArgs e)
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
		//IL_001d: Unknown result type (might be due to invalid IL or missing references)
		//IL_0027: Expected Obj, but got Unknown
		//IL_0028: Unknown result type (might be due to invalid IL or missing references)
		//IL_0032: Expected Obj, but got Unknown
		//IL_0165: Unknown result type (might be due to invalid IL or missing references)
		//IL_016f: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Recepciones_Detalle));
		this.gridControl1 = new GridControl();
		this.gridView1 = new GridView();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.exportarPDFToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.imprimirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(787, 297);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 1;
		this.gridControl1.ViewCollection.AddRange(new BaseView[1] { (BaseView)this.gridView1 });
		((BaseView)this.gridView1).GridControl = this.gridControl1;
		((BaseView)this.gridView1).Name = "gridView1";
		((ColumnViewOptionsBehavior)this.gridView1.OptionsBehavior).Editable = false;
		this.gridView1.OptionsView.ShowGroupPanel = false;
		this.gridView1.RowCellStyle += new RowCellStyleEventHandler(this.gridView1_RowCellStyle);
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
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(787, 297);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.FormBorderStyle = System.Windows.Forms.FormBorderStyle.SizableToolWindow;
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MaximizeBox = false;
		base.MinimizeBox = false;
		base.Name = "Recepciones_Detalle";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "detalle";
		base.TopMost = true;
		base.Load += new System.EventHandler(this.Existencias_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		base.ResumeLayout(false);
	}
}
