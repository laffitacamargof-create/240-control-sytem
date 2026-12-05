using System;
using System.Collections;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Printing;
using System.Threading;
using System.Windows.Forms;
using DevExpress.Data;
using DevExpress.Utils;
using DevExpress.XtraEditors;
using DevExpress.XtraGrid;
using DevExpress.XtraGrid.Columns;
using DevExpress.XtraGrid.Views.Base;
using DevExpress.XtraGrid.Views.Grid;
using DevExpress.XtraPrinting;
using DevExpress.XtraPrintingLinks;
using OptimaVentas.Properties;

namespace OptimaVentas;

public class Existencias : Form
{
	private AdoFacil Ado1 = new AdoFacil();

	private IContainer components = null;

	private GridControl gridControl1;

	private GridView gridView1;

	private ContextMenuStrip contextMenuStrip1;

	private ToolStripMenuItem imprimirToolStripMenuItem;

	private ToolStripMenuItem exportarPDFToolStripMenuItem;

	private CheckEdit checkEditCajas;

	public Existencias()
	{
		InitializeComponent();
	}

	private void Existencias_Load(object sender, EventArgs e)
	{
		Ado1.MDBLocalizacion = Application.StartupPath + "\\data.cab";
		CargarDatos();
	}

	private void checkEditCajas_CheckedChanged(object sender, EventArgs e)
	{
		CargarDatos();
	}

	private void CargarDatos()
	{
		//IL_0096: Unknown result type (might be due to invalid IL or missing references)
		//IL_00a0: Expected Obj, but got Unknown
		gridControl1.DataSource = null;
		((CollectionBase)(object)((ColumnView)gridView1).Columns).Clear();
		if (checkEditCajas.Checked)
		{
			Ado1.SelecionSQL = "SELECT ConsultaExistencias.Dpto, ConsultaExistencias.Familia, ConsultaExistencias.Codigo, ConsultaExistencias.Nombre, ConsultaExistencias.UM, ConsultaExistencias.Saldo, Int(ConsultaExistencias.Saldo/CartasTecnicas_Detalle.Cantidad) AS Cajas, ConsultaExistencias.Saldo-(Int(ConsultaExistencias.Saldo/CartasTecnicas_Detalle.Cantidad)*CartasTecnicas_Detalle.Cantidad) AS Pico, ConsultaExistencias.PCosto, ConsultaExistencias.PCosto*ConsultaExistencias.Saldo AS ImporteCoste\r\n                                    FROM CartasTecnicas INNER JOIN (ConsultaExistencias INNER JOIN CartasTecnicas_Detalle ON ConsultaExistencias.Codigo = CartasTecnicas_Detalle.Codigo) ON CartasTecnicas.IdCartaTecnica = CartasTecnicas_Detalle.IdCartaTecnica\r\n                                    WHERE (((CartasTecnicas.Activa)=True))\r\n                                    GROUP BY ConsultaExistencias.Dpto, ConsultaExistencias.Familia, ConsultaExistencias.Codigo, ConsultaExistencias.Nombre, ConsultaExistencias.UM, ConsultaExistencias.Saldo, ConsultaExistencias.PCosto, CartasTecnicas.IdCartaTecnica, CartasTecnicas_Detalle.Cantidad\r\n                                    HAVING (((Sum(CartasTecnicas_Detalle.Cantidad))>1) AND ((Count(CartasTecnicas_Detalle.Codigo))=1));";
		}
		else
		{
			Ado1.SelecionSQL = "SELECT ConsultaExistencias.Dpto, ConsultaExistencias.Familia, ConsultaExistencias.Codigo, ConsultaExistencias.Nombre, ConsultaExistencias.UM, ConsultaExistencias.Saldo, ConsultaExistencias.PCosto, ConsultaExistencias.PCosto*ConsultaExistencias.Saldo AS ImporteCoste\r\n                                    FROM ConsultaExistencias\r\n                                    WHERE (((ConsultaExistencias.Activo)=True))\r\n                                    ORDER BY ConsultaExistencias.Codigo;";
		}
		Ado1.Inicializar();
		gridControl1.DataSource = Ado1.Tabla;
		((ColumnView)gridView1).Columns["Saldo"].FilterInfo = new ColumnFilterInfo("Saldo!=0");
		((ColumnView)gridView1).Columns["Saldo"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["Saldo"].DisplayFormat.FormatString = "n4";
		((ColumnView)gridView1).Columns["PCosto"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["PCosto"].DisplayFormat.FormatString = "c";
		((ColumnView)gridView1).Columns["ImporteCoste"].DisplayFormat.FormatType = (FormatType)1;
		((ColumnView)gridView1).Columns["ImporteCoste"].DisplayFormat.FormatString = "c";
		((CollectionBase)(object)((ColumnView)gridView1).Columns["ImporteCoste"].Summary).Clear();
		((ColumnView)gridView1).Columns["ImporteCoste"].Summary.Add((SummaryItemType)0, "ImporteCoste", "{0:c}");
		((ColumnView)gridView1).Columns["Dpto"].Group();
		((ColumnView)gridView1).Columns["Familia"].Group();
		gridView1.ExpandAllGroups();
		((ColumnView)gridView1).Columns["Codigo"].BestFit();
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
		if (((CustomRowCellEventArgs)e).RowHandle >= 0 && Convert.ToDecimal(((ColumnView)gridView1).GetRowCellValue(((CustomRowCellEventArgs)e).RowHandle, ((ColumnView)gridView1).Columns["Saldo"])) < 0m)
		{
			e.Appearance.BackColor = Color.Yellow;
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
		//IL_005a: Unknown result type (might be due to invalid IL or missing references)
		//IL_0064: Expected Obj, but got Unknown
		//IL_02bf: Unknown result type (might be due to invalid IL or missing references)
		//IL_02c9: Expected Obj, but got Unknown
		this.components = new System.ComponentModel.Container();
		System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(OptimaVentas.Existencias));
		this.gridControl1 = new GridControl();
		this.contextMenuStrip1 = new System.Windows.Forms.ContextMenuStrip(this.components);
		this.exportarPDFToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.imprimirToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
		this.gridView1 = new GridView();
		this.checkEditCajas = new CheckEdit();
		((System.ComponentModel.ISupportInitialize)this.gridControl1).BeginInit();
		this.contextMenuStrip1.SuspendLayout();
		((System.ComponentModel.ISupportInitialize)this.gridView1).BeginInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditCajas.Properties).BeginInit();
		base.SuspendLayout();
		((System.Windows.Forms.Control)(object)this.gridControl1).ContextMenuStrip = this.contextMenuStrip1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Dock = System.Windows.Forms.DockStyle.Fill;
		((System.Windows.Forms.Control)(object)this.gridControl1).Location = new System.Drawing.Point(0, 0);
		this.gridControl1.MainView = (BaseView)(object)this.gridView1;
		((System.Windows.Forms.Control)(object)this.gridControl1).Name = "gridControl1";
		((System.Windows.Forms.Control)(object)this.gridControl1).Size = new System.Drawing.Size(984, 701);
		((System.Windows.Forms.Control)(object)this.gridControl1).TabIndex = 1;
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
		((System.Windows.Forms.Control)(object)this.checkEditCajas).Anchor = System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Right;
		((System.Windows.Forms.Control)(object)this.checkEditCajas).Location = new System.Drawing.Point(874, 8);
		((System.Windows.Forms.Control)(object)this.checkEditCajas).Name = "checkEditCajas";
		this.checkEditCajas.Properties.Caption = "Mostrar Cajas";
		((System.Windows.Forms.Control)(object)this.checkEditCajas).Size = new System.Drawing.Size(98, 19);
		((System.Windows.Forms.Control)(object)this.checkEditCajas).TabIndex = 48;
		((BaseEdit)this.checkEditCajas).TabStop = false;
		this.checkEditCajas.CheckedChanged += new System.EventHandler(this.checkEditCajas_CheckedChanged);
		base.AutoScaleDimensions = new System.Drawing.SizeF(6f, 13f);
		base.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
		base.ClientSize = new System.Drawing.Size(984, 701);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.checkEditCajas);
		base.Controls.Add((System.Windows.Forms.Control)(object)this.gridControl1);
		base.Icon = (System.Drawing.Icon)resources.GetObject("$this.Icon");
		base.MinimizeBox = false;
		base.Name = "Existencias";
		base.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
		this.Text = "Existencias X Departamentos";
		base.Load += new System.EventHandler(this.Existencias_Load);
		((System.ComponentModel.ISupportInitialize)this.gridControl1).EndInit();
		this.contextMenuStrip1.ResumeLayout(false);
		((System.ComponentModel.ISupportInitialize)this.gridView1).EndInit();
		((System.ComponentModel.ISupportInitialize)this.checkEditCajas.Properties).EndInit();
		base.ResumeLayout(false);
	}
}
